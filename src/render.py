"""Render del vídeo «funciones-suenan» (45,0 s, 1080×1920, 30 fps).

Dibuja con Pillow curvas neón que se trazan con un punto brillante y
sintetiza en código el tono que sigue la altura de cada función
(110–880 Hz, sin muestras ni música). El audio se normaliza a
−14 LUFS integrados medidos con ffmpeg loudnorm.
"""

import bisect
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modelo

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANCHO, ALTO, FPS = 1080, 1920, 30
SR = 48000
CARBON = (19, 19, 21)
VINO = (128, 0, 30)
DORADO = (204, 167, 87)
BLANCO = (245, 242, 235)
GRIS = (170, 165, 158)
PLOT = (90, 580, 990, 1400)  # x0, y0, x1, y1 del panel de la gráfica
FUENTE = "/home/rixuko/.fonts/Montserrat-Variable.ttf"
FUENTE_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def fuente(tamano, peso="Bold"):
    """Carga Montserrat en el tamaño y peso pedidos.

    Parámetros: tamano en píxeles; peso, nombre de variación (Bold…).
    Devuelve: ImageFont lista para dibujar; si la variación falla,
    devuelve la fuente variable en su peso por defecto.
    """
    f = ImageFont.truetype(FUENTE, tamano)
    try:
        f.set_variation_by_name(peso)
    except Exception:
        pass
    return f


def fmt(numero, decimales=2):
    """Formatea un número con coma decimal y signo menos tipográfico.

    Parámetros: numero, valor; decimales, cifras tras la coma.
    Devuelve: texto en formato español, p. ej. «−1,23».
    """
    texto = f"{numero:.{decimales}f}".replace(".", ",")
    return texto.replace("-", "−")


def segmentos():
    """Lista ordenada de segmentos del vídeo con su instante inicial.

    Devuelve: lista de diccionarios {tipo, t0, duracion, func, indice}
    que cubre los 45,0 s: gancho, 7 funciones, contraste y cierre.
    """
    lista = [{"tipo": "intro", "t0": 0.0, "duracion": modelo.INTRO,
              "func": modelo.FUNCIONES[0], "indice": 0}]
    t = modelo.INTRO
    for i, func in enumerate(modelo.FUNCIONES):
        lista.append({"tipo": "funcion", "t0": t, "duracion": modelo.POR_FUNCION,
                      "func": func, "indice": i})
        t += modelo.POR_FUNCION
    lista.append({"tipo": "contraste", "t0": t, "duracion": modelo.FINAL_CONTRASTE,
                  "func": modelo.CONTRASTE, "indice": 6})
    t += modelo.FINAL_CONTRASTE
    lista.append({"tipo": "cierre", "t0": t, "duracion": modelo.CIERRE,
                  "func": None, "indice": 6})
    return lista


def estado_en(t):
    """Estado visual/sonoro en el instante t.

    Parámetros: t, segundos desde el inicio.
    Devuelve: (segmento, progreso 0–1 del barrido, x actual del punto).
    En el cierre x vale None. El barrido dura BARRIDO s (2,0 en el
    gancho) y luego el punto se queda al final de la curva.
    """
    for seg in segmentos():
        if t < seg["t0"] + seg["duracion"] or seg is segmentos()[-1]:
            local = t - seg["t0"]
            if seg["tipo"] == "cierre":
                return seg, 1.0, None
            barrido = 2.0 if seg["tipo"] == "intro" else modelo.BARRIDO
            p = min(1.0, max(0.0, local / barrido))
            func = seg["func"]
            x = func["x0"] + (func["x1"] - func["x0"]) * p
            return seg, p, x
    raise ValueError("t fuera del vídeo")


def envolvente(local, duracion, barrido):
    """Ganancia 0–1 del tono dentro de un segmento.

    Parámetros: local, segundos dentro del segmento; duracion total;
    barrido, cuándo termina de trazarse la curva.
    Devuelve: ataque suave de 60 ms, sostenido durante el barrido y
    caída a cero durante la pausa final del segmento.
    """
    ataque = min(1.0, local / 0.06)
    if local <= barrido:
        caida = 1.0
    else:
        caida = max(0.0, 1.0 - (local - barrido) / max(0.01, duracion - barrido))
        caida = caida * caida
    return ataque * caida


def frecuencia_y_ganancia(t):
    """Frecuencia y ganancia del tono sintetizado en el instante t.

    Parámetros: t, segundos desde el inicio.
    Devuelve: (frecuencia Hz, ganancia 0–1). En el cierre suena bajito
    un último barrido de x² como firma; nada compuesto.
    """
    seg, _p, x = estado_en(t)
    local = t - seg["t0"]
    if seg["tipo"] == "cierre":
        p = min(1.0, local / 1.8)
        func = modelo.FUNCIONES[0]
        xx = func["x0"] + (func["x1"] - func["x0"]) * p
        gan = 0.32 * envolvente(local, seg["duracion"], 1.8)
        return modelo.frecuencia_en(func, xx), gan
    barrido = 2.0 if seg["tipo"] == "intro" else modelo.BARRIDO
    gan = envolvente(local, seg["duracion"], barrido)
    return modelo.frecuencia_en(seg["func"], x), gan


def sintetizar_audio(ruta_wav):
    """Sintetiza el audio completo y lo guarda como WAV estéreo 48 kHz.

    Parámetros: ruta_wav, destino del WAV (16 bits).
    Devuelve: (pico lineal, RMS lineal) medidos de la mezcla antes de
    la normalización a −14 LUFS que hace ffmpeg al montar.
    Tono: fundamental + armónicos suaves (0,22 y 0,06), fase integrada
    para que el glissando sea continuo, sin muestras.
    """
    n = int(modelo.DURACION * SR)
    freqs = np.full(n, modelo.F_MIN)
    ganancias = np.zeros(n)
    np_f = {"cuadrado": lambda x: x ** 2, "seno": np.sin, "absoluto": np.abs,
            "exponencial": np.exp, "logaritmo": np.log, "tangente": np.tan,
            "x-sen-inv": lambda x: np.where(x == 0, 0.0, x * np.sin(1.0 / np.where(x == 0, 1.0, x))),
            "contraste": lambda x: np.where(x == 0, 0.0, x * np.sin(1.0 / np.where(x == 0, 1.0, x)))}
    for seg in segmentos():
        i0 = int(seg["t0"] * SR)
        i1 = min(n, int((seg["t0"] + seg["duracion"]) * SR))
        local = (np.arange(i0, i1) - i0) / SR
        if seg["tipo"] == "cierre":
            func, barrido, escala = modelo.FUNCIONES[0], 1.8, 0.32
        else:
            func = seg["func"]
            barrido = 2.0 if seg["tipo"] == "intro" else modelo.BARRIDO
            escala = 1.0
        p = np.clip(local / barrido, 0.0, 1.0)
        xs = func["x0"] + (func["x1"] - func["x0"]) * p
        norm = np.clip((np_f[func["id"]](xs) - func["y0"]) / (func["y1"] - func["y0"]), 0, 1)
        freqs[i0:i1] = modelo.F_MIN * 8.0 ** norm
        ganancias[i0:i1] = escala * np.array(
            [envolvente(float(v), seg["duracion"], barrido) for v in local])
    fase = 2 * np.pi * np.cumsum(freqs) / SR
    onda = (np.sin(fase) + 0.22 * np.sin(2 * fase) + 0.06 * np.sin(3 * fase))
    onda = onda * ganancias
    pico = float(np.max(np.abs(onda)))
    onda = onda / pico * 0.7
    rms = float(np.sqrt(np.mean(onda ** 2)))
    estereo = np.repeat(onda[:, None], 2, axis=1)
    pcm = (estereo * 32767).astype(np.int16)
    with wave.open(ruta_wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return pico, rms


def logo_recortado(tamano):
    """Logo v2 dorado recortado al motivo y redimensionado.

    Parámetros: tamano, lado en píxeles del cuadrado resultante.
    Devuelve: imagen RGB del logo (fondo oscuro propio, se pega con
    máscara circular sobre el fondo carbón).
    """
    logo = Image.open(os.path.join(RAIZ, "assets", "logo-v2.png")).convert("RGB")
    lado = logo.width
    recorte = logo.crop((int(lado * 0.16), int(lado * 0.13),
                         int(lado * 0.86), int(lado * 0.87)))
    return recorte.resize((tamano, tamano), Image.LANCZOS)


def pegar_logo(img, centro, tamano):
    """Pega el logo con máscara circular y anillo dorado.

    Parámetros: img, imagen destino; centro (x, y); tamano, diámetro.
    Devuelve: nada; modifica img en el sitio.
    """
    logo = logo_recortado(tamano)
    mascara = Image.new("L", (tamano, tamano), 0)
    ImageDraw.Draw(mascara).ellipse((0, 0, tamano, tamano), fill=255)
    img.paste(logo, (centro[0] - tamano // 2, centro[1] - tamano // 2), mascara)
    d = ImageDraw.Draw(img)
    r = tamano // 2
    d.ellipse((centro[0] - r, centro[1] - r, centro[0] + r, centro[1] + r),
              outline=DORADO, width=3)


def fondo_base():
    """Fondo común: degradado carbón→vino, puntos tenues, cabecera y pie.

    Devuelve: imagen RGB 1080×1920 reutilizable en todos los fotogramas
    (logo v2 en cabecera, REOX LAB, pastilla SONIFICACIÓN y crédito de
    herramientas al pie).
    """
    yy = np.linspace(0, 1, ALTO)[:, None]
    xx = np.linspace(0, 1, ANCHO)[None, :]
    arr = np.zeros((ALTO, ANCHO, 3), dtype=np.float64)
    vino_oscuro = np.array([46, 4, 18], dtype=np.float64)
    carbon = np.array(CARBON, dtype=np.float64)
    mezcla = np.clip(1.15 - np.sqrt((xx - 0.5) ** 2 + ((yy - 0.42) * 0.62) ** 2) * 1.5, 0, 1)
    for c in range(3):
        arr[:, :, c] = vino_oscuro[c] * (1 - mezcla) + carbon[c] * mezcla
    img = Image.fromarray(arr.astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    for gx in range(60, ANCHO, 90):
        for gy in range(60, ALTO, 90):
            d.ellipse((gx - 2, gy - 2, gx + 2, gy + 2), fill=(255, 255, 255, 14))
    pegar_logo(img, (112, 112), 150)
    d = ImageDraw.Draw(img, "RGBA")
    d.text((212, 78), "REOX LAB", font=fuente(56, "ExtraBold"), fill=BLANCO)
    d.text((214, 142), "Ciencia y tecnología sin humo", font=fuente(30, "Medium"), fill=GRIS)
    pastilla = "SONIFICACIÓN"
    f_past = fuente(30, "Bold")
    ancho_p = d.textlength(pastilla, font=f_past) + 44
    d.rounded_rectangle((ANCHO - 56 - ancho_p, 66, ANCHO - 56, 122), 28,
                        fill=(128, 0, 30, 220), outline=DORADO, width=2)
    d.text((ANCHO - 56 - ancho_p / 2, 94), pastilla, font=f_past, fill=BLANCO, anchor="mm")
    d.text((ANCHO // 2, 1852), "Simulado con Python · síntesis propia, sin muestras",
           font=fuente(30, "Medium"), fill=GRIS, anchor="mm")
    return img


def puntos_curva(func):
    """Puntos (x, y) densos de la curva para dibujarla sin escalones.

    Parámetros: func, diccionario de función.
    Devuelve: listas (xs, ys) ordenadas por x. En x·sen(1/x) se añade
    muestreo geométrico cerca de cero para resolver la oscilación.
    """
    xs = list(np.linspace(func["x0"], func["x1"], 2400))
    if func["id"] in ("x-sen-inv", "contraste"):
        for signo in (-1, 1):
            geo = np.geomspace(0.0004, abs(func["x1"]), 2600) * signo
            xs.extend(float(v) for v in geo if func["x0"] <= v <= func["x1"])
        xs = sorted(set(xs))
    ys = [func["f"](x) for x in xs]
    return xs, ys


def a_pixel(func, x, y):
    """Convierte coordenadas matemáticas a píxeles del panel PLOT.

    Parámetros: func (para dominios), x, y matemáticos.
    Devuelve: (px, py) con y recortada al rango de dibujo [y0, y1].
    """
    px = PLOT[0] + (x - func["x0"]) / (func["x1"] - func["x0"]) * (PLOT[2] - PLOT[0])
    y_rec = min(func["y1"], max(func["y0"], y))
    py = PLOT[3] - (y_rec - func["y0"]) / (func["y1"] - func["y0"]) * (PLOT[3] - PLOT[1])
    return px, py


def panel_funcion(func):
    """Panel estático de una función: rejilla, ejes y curva fantasma.

    Parámetros: func, diccionario de función.
    Devuelve: (imagen RGBA del panel completo, xs, pixeles de la curva)
    para reutilizar en cada fotograma del segmento.
    """
    img = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle((PLOT[0] - 26, PLOT[1] - 26, PLOT[2] + 26, PLOT[3] + 26), 36,
                        fill=(24, 22, 28, 235), outline=(204, 167, 87, 90), width=2)
    for i in range(9):
        gx = PLOT[0] + (PLOT[2] - PLOT[0]) * i / 8
        gy = PLOT[1] + (PLOT[3] - PLOT[1]) * i / 8
        d.line((gx, PLOT[1], gx, PLOT[3]), fill=(255, 255, 255, 26), width=1)
        d.line((PLOT[0], gy, PLOT[2], gy), fill=(255, 255, 255, 26), width=1)
    if func["x0"] < 0 < func["x1"]:
        px0, _ = a_pixel(func, 0.0, func["y0"])
        d.line((px0, PLOT[1], px0, PLOT[3]), fill=(255, 255, 255, 90), width=2)
    if func["y0"] < 0 < func["y1"]:
        _, py0 = a_pixel(func, func["x0"], 0.0)
        d.line((PLOT[0], py0, PLOT[2], py0), fill=(255, 255, 255, 90), width=2)
    if func["id"] in ("x-sen-inv", "contraste"):
        for signo in (1, -1):
            env = [a_pixel(func, x, signo * abs(x))
                   for x in np.linspace(func["x0"], func["x1"], 200)]
            for a, b in zip(env[::2], env[1::2]):
                d.line((a, b), fill=(255, 255, 255, 70), width=2)
    xs, ys = puntos_curva(func)
    pixeles = [a_pixel(func, x, y) for x, y in zip(xs, ys)]
    d.line(pixeles, fill=func["color"] + (46,), width=5, joint="curve")
    f_et = fuente(32, "Medium")
    d.text((PLOT[0], PLOT[3] + 44), "x = " + fmt(func["x0"], 2 if abs(func["x0"]) < 10 else 0),
           font=f_et, fill=GRIS, anchor="lm")
    d.text((PLOT[2], PLOT[3] + 44), "x = " + fmt(func["x1"], 2 if abs(func["x1"]) < 10 else 0),
           font=f_et, fill=GRIS, anchor="rm")
    return img, xs, pixeles


def texto_centrado(d, centro_x, y, texto, fnt, color):
    """Dibuja texto centrado admitiendo el superíndice «ˣ» de eˣ.

    Parámetros: d, ImageDraw; centro_x, y (centro vertical); texto;
    fnt, fuente; color RGB.
    Devuelve: nada. Montserrat no trae ˣ, así que se dibuja una x
    pequeña y elevada con la misma fuente.
    """
    if "ˣ" not in texto:
        d.text((centro_x, y), texto, font=fnt, fill=color, anchor="mm")
        return
    antes, despues = texto.split("ˣ", 1)
    f_sup = fuente(int(fnt.size * 0.55), "Bold")
    ancho = d.textlength(antes, font=fnt) + d.textlength("x", font=f_sup) \
        + d.textlength(despues, font=fnt)
    x = centro_x - ancho / 2
    d.text((x, y), antes, font=fnt, fill=color, anchor="lm")
    x += d.textlength(antes, font=fnt)
    d.text((x, y - fnt.size * 0.30), "x", font=f_sup, fill=color, anchor="lm")
    x += d.textlength("x", font=f_sup)
    d.text((x, y), despues, font=fnt, fill=color, anchor="lm")


def partir_texto(d, texto, fnt, ancho_max):
    """Parte un pie en líneas que caben en ancho_max píxeles.

    Parámetros: d, ImageDraw; texto; fnt; ancho_max.
    Devuelve: lista de líneas (máximo razonable para el pie).
    """
    lineas, actual = [], ""
    for palabra in texto.split():
        prueba = (actual + " " + palabra).strip()
        if d.textlength(prueba, font=fnt) <= ancho_max or not actual:
            actual = prueba
        else:
            lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


def dibujar_barra_tono(d, func, norm, freq):
    """Barra de tono en vivo: posición logarítmica 110–880 Hz y lectura.

    Parámetros: d, ImageDraw; func (color); norm 0–1; freq en Hz.
    Devuelve: nada. Dibuja pista, relleno hasta el marcador, círculo
    brillante y la cifra «NNN Hz» grande a la derecha.
    """
    x0, x1, y = 90, 700, 1568
    d.text((x1, y - 58), "TONO", font=fuente(30, "Bold"), fill=GRIS, anchor="rm")
    d.rounded_rectangle((x0, y - 16, x1, y + 16), 16, fill=(255, 255, 255, 34))
    mx = x0 + (x1 - x0) * norm
    if mx > x0 + 8:
        d.rounded_rectangle((x0, y - 16, mx, y + 16), 16, fill=func["color"] + (255,))
    d.ellipse((mx - 24, y - 24, mx + 24, y + 24), fill=BLANCO,
              outline=func["color"], width=6)
    d.text((x0, y + 52), "110 Hz", font=fuente(30, "Medium"), fill=GRIS, anchor="lm")
    d.text((x1, y + 52), "880 Hz", font=fuente(30, "Medium"), fill=GRIS, anchor="rm")
    d.text((990, y), f"{freq:.0f} Hz", font=fuente(76, "ExtraBold"),
           fill=func["color"], anchor="rm")


def dibujar_progreso(d, indice_activo):
    """Fila inferior con las 7 funciones; la activa va en dorado.

    Parámetros: d, ImageDraw; indice_activo 0–6.
    Devuelve: nada.
    """
    nombres = [f["nombre"] for f in modelo.FUNCIONES]
    fnt = fuente(31, "Bold")
    anchos = [d.textlength(n.replace("ˣ", "x"), font=fnt) + 34 for n in nombres]
    total = sum(anchos)
    x = (ANCHO - total) / 2
    for i, (nombre, ancho) in enumerate(zip(nombres, anchos)):
        color = DORADO if i == indice_activo else (120, 116, 110)
        if i == indice_activo:
            d.rounded_rectangle((x, 1706, x + ancho - 12, 1766), 30,
                                fill=(128, 0, 30, 200), outline=DORADO, width=2)
        texto_centrado(d, x + (ancho - 12) / 2, 1736, nombre, fnt, color)
        x += ancho


def fotograma(t, base, paneles):
    """Compone el fotograma completo del instante t.

    Parámetros: t, segundos; base, fondo común; paneles, caché por id
    de función con (panel, xs, pixeles).
    Devuelve: imagen RGB 1080×1920 lista para ffmpeg.
    """
    seg, _p, x = estado_en(t)
    img = base.copy()
    d = ImageDraw.Draw(img, "RGBA")
    if seg["tipo"] == "cierre":
        pegar_logo(img, (ANCHO // 2, 640), 460)
        d = ImageDraw.Draw(img, "RGBA")
        d.text((ANCHO // 2, 1010), "Ciencia y tecnología", font=fuente(72, "ExtraBold"),
               fill=BLANCO, anchor="mm")
        d.text((ANCHO // 2, 1100), "sin humo", font=fuente(72, "ExtraBold"),
               fill=DORADO, anchor="mm")
        d.text((ANCHO // 2, 1230), "@reoxlab", font=fuente(58, "Bold"),
               fill=BLANCO, anchor="mm")
        d.text((ANCHO // 2, 1400), "¿Cuál función sonó mejor?", font=fuente(46, "Medium"),
               fill=GRIS, anchor="mm")
        d.text((ANCHO // 2, 1470), "Coméntalo abajo", font=fuente(46, "Medium"),
               fill=GRIS, anchor="mm")
        return img
    func = seg["func"]
    panel, xs, pixeles = paneles[func["id"]]
    img.paste(panel, (0, 0), panel)
    d = ImageDraw.Draw(img, "RGBA")
    if seg["tipo"] == "intro":
        d.text((ANCHO // 2, 330), "¿Cómo suena x²?", font=fuente(104, "ExtraBold"),
               fill=BLANCO, anchor="mm")
        pie = "La altura de la gráfica es el tono. Nada compuesto: se escucha la función."
    elif seg["tipo"] == "contraste":
        texto_centrado(d, ANCHO // 2, 330, "Y cerca de cero…", fuente(88, "ExtraBold"), BLANCO)
        pie = "15 cruces por cero de x = 0,02 a 0,35, y otros 15 del otro lado"
    else:
        texto_centrado(d, ANCHO // 2, 330, func["formula"], fuente(118, "ExtraBold"), BLANCO)
        pie = func["pie"]
    f_pie = fuente(43, "Medium")
    for i, linea in enumerate(partir_texto(d, pie, f_pie, 990)):
        d.text((ANCHO // 2, 452 + i * 56), linea, font=f_pie, fill=(225, 220, 210), anchor="mm")
    # Curva trazada hasta el punto actual, con resplandor neón.
    corte = bisect.bisect_right(xs, x)
    trazado = pixeles[:max(2, corte)]
    capa = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    dc = ImageDraw.Draw(capa)
    dc.line(trazado, fill=func["color"] + (52,), width=26, joint="curve")
    dc.line(trazado, fill=func["color"] + (110,), width=13, joint="curve")
    dc.line(trazado, fill=func["color"] + (255,), width=6, joint="curve")
    img.paste(capa, (0, 0), capa)
    d = ImageDraw.Draw(img, "RGBA")
    px, py = a_pixel(func, x, func["f"](x))
    d.line((PLOT[0], py, px, py), fill=(255, 255, 255, 80), width=2)
    for radio, alfa in ((52, 36), (34, 70), (20, 130)):
        d.ellipse((px - radio, py - radio, px + radio, py + radio),
                  fill=func["color"] + (alfa,))
    d.ellipse((px - 13, py - 13, px + 13, py + 13), fill=BLANCO,
              outline=func["color"], width=5)
    norm = modelo.normalizada(func, x)
    freq = modelo.frecuencia(norm)
    d.text((90, 1492), f"x = {fmt(x)}    f(x) = {fmt(func['f'](x))}",
           font=fuente(38, "Bold"), fill=BLANCO, anchor="lm")
    dibujar_barra_tono(d, func, norm, freq)
    if seg["tipo"] == "funcion" and func["id"] == "exponencial":
        codigo = "f = 110 * 8 ** norm   # norm = altura normalizada"
        f_cod = ImageFont.truetype(FUENTE_MONO, 31)
        ancho_c = d.textlength(codigo, font=f_cod) + 48
        d.rounded_rectangle(((ANCHO - ancho_c) / 2, 1636, (ANCHO + ancho_c) / 2, 1692), 18,
                            fill=(10, 10, 12, 225), outline=(204, 167, 87, 140), width=2)
        d.text((ANCHO // 2, 1664), codigo, font=f_cod, fill=(160, 255, 170), anchor="mm")
    dibujar_progreso(d, seg["indice"])
    return img


def medir_lufs(ruta_wav):
    """Mide la sonoridad integrada del WAV con ffmpeg loudnorm.

    Parámetros: ruta_wav.
    Devuelve: (LUFS integrados, pico verdadero dBTP) medidos.
    """
    salida = subprocess.run(
        ["ffmpeg", "-i", ruta_wav, "-af", "loudnorm=print_format=json",
         "-f", "null", "-"], capture_output=True, text=True)
    texto = salida.stderr
    inicio = texto.rfind("{")
    datos = json.loads(texto[inicio:texto.rfind("}") + 1])
    return float(datos["input_i"]), float(datos["input_tp"])


def main():
    """Renderiza vídeo y audio, normaliza a −14 LUFS y guarda métricas.

    Devuelve: 0 si todo salió bien. Deja en video/ el mp4 final y la
    portada (t = 30 s), y en datos/ las métricas medidas en JSON.
    """
    os.makedirs(os.path.join(RAIZ, "video"), exist_ok=True)
    os.makedirs(os.path.join(RAIZ, "datos"), exist_ok=True)
    ruta_wav = os.path.join(RAIZ, "video", "audio.wav")
    pico, rms = sintetizar_audio(ruta_wav)
    lufs, tp = medir_lufs(ruta_wav)
    ganancia_db = -14.0 - lufs
    print(f"audio: pico={pico:.3f} rms={rms:.4f} LUFS={lufs:.2f} TP={tp:.2f} "
          f"ganancia={ganancia_db:+.2f} dB", flush=True)
    base = fondo_base()
    paneles = {}
    for func in modelo.FUNCIONES + [modelo.CONTRASTE]:
        paneles[func["id"]] = panel_funcion(func)
    ruta_video = os.path.join(RAIZ, "video", "funciones-suenan-9x16-v100.mp4")
    comando = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{ANCHO}x{ALTO}",
        "-r", str(FPS), "-i", "-",
        "-i", ruta_wav,
        "-filter:a", f"volume={ganancia_db:.3f}dB",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-t", f"{modelo.DURACION:.1f}", "-movflags", "+faststart",
        ruta_video,
    ]
    proceso = subprocess.Popen(comando, stdin=subprocess.PIPE,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    total = int(modelo.DURACION * FPS)
    for n in range(total):
        img = fotograma(n / FPS, base, paneles)
        proceso.stdin.write(img.tobytes())
        if n % 150 == 0:
            print(f"fotograma {n}/{total}", flush=True)
    proceso.stdin.close()
    proceso.wait()
    if proceso.returncode != 0:
        raise RuntimeError("ffmpeg falló al montar el vídeo")
    portada = fotograma(30.0, base, paneles)
    portada.save(os.path.join(RAIZ, "video", "funciones-suenan-portada.png"))
    metricas = modelo.metricas()
    metricas["audio"] = {"lufs_antes": round(lufs, 2), "ganancia_db": round(ganancia_db, 2),
                         "lufs_objetivo": -14.0}
    with open(os.path.join(RAIZ, "datos", "metricas.json"), "w", encoding="utf-8") as fh:
        json.dump(metricas, fh, ensure_ascii=False, indent=2)
    print(json.dumps(metricas, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
