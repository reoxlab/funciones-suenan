"""Modelo de sonificación de funciones para el vídeo «funciones-suenan».

La altura de la gráfica es el tono: cada función se normaliza a [0, 1]
según su rango en el intervalo mostrado y ese valor se mapea de forma
exponencial a frecuencia audible entre 110 y 880 Hz (tres octavas).
Sin muestras ni música compuesta: se escucha la función.
"""

import math

F_MIN = 110.0  # Hz, tono más grave (norm = 0)
F_MAX = 880.0  # Hz, tono más agudo (norm = 1), tres octavas sobre F_MIN


def frecuencia(norm):
    """Convierte un valor normalizado [0, 1] a frecuencia en Hz.

    Parámetros: norm, altura normalizada de la función.
    Devuelve: frecuencia exponencial 110·8^norm (110 a 880 Hz), de modo
    que pasos iguales de altura suenan como pasos iguales de tono.
    """
    norm = min(1.0, max(0.0, norm))
    return F_MIN * (F_MAX / F_MIN) ** norm


def _cuadrado(x):
    """Devuelve x²."""
    return x * x


def _seno(x):
    """Devuelve sen(x), con x en radianes."""
    return math.sin(x)


def _absoluto(x):
    """Devuelve |x|."""
    return abs(x)


def _exponencial(x):
    """Devuelve e^x."""
    return math.exp(x)


def _logaritmo(x):
    """Devuelve ln(x); exige x > 0."""
    return math.log(x)


def _tangente(x):
    """Devuelve tan(x), con x en radianes."""
    return math.tan(x)


def _x_sen_inv(x):
    """Devuelve x·sen(1/x); en x = 0 se define 0 (límite, envolvente ±|x|)."""
    if x == 0.0:
        return 0.0
    return x * math.sin(1.0 / x)


# Cada función: nombre visible, fórmula, dominio [x0, x1], rango de
# dibujo/normalización [y0, y1], color neón y pie de pantalla.
FUNCIONES = [
    {
        "id": "cuadrado", "formula": "f(x) = x²", "nombre": "x²",
        "f": _cuadrado, "x0": -2.0, "x1": 2.0, "y0": 0.0, "y1": 4.0,
        "color": (255, 200, 87),
        "pie": "Baja a 110 Hz en el centro y vuelve a 880 Hz",
    },
    {
        "id": "seno", "formula": "f(x) = sen(x)", "nombre": "sen(x)",
        "f": _seno, "x0": -2 * math.pi, "x1": 2 * math.pi, "y0": -1.0, "y1": 1.0,
        "color": (56, 225, 255),
        "pie": "Dos vueltas completas: 110 ↔ 880 Hz",
    },
    {
        "id": "absoluto", "formula": "f(x) = |x|", "nombre": "|x|",
        "f": _absoluto, "x0": -2.0, "x1": 2.0, "y0": 0.0, "y1": 2.0,
        "color": (255, 93, 162),
        "pie": "Una V: baja en línea recta y rebota en el cero",
    },
    {
        "id": "exponencial", "formula": "f(x) = eˣ", "nombre": "eˣ",
        "f": _exponencial, "x0": -2.0, "x1": 2.0,
        "y0": math.exp(-2.0), "y1": math.exp(2.0),
        "color": (124, 255, 107),
        "pie": "Casi plano… y al final despega hasta 880 Hz",
    },
    {
        "id": "logaritmo", "formula": "f(x) = ln(x)", "nombre": "ln(x)",
        "f": _logaritmo, "x0": 0.05, "x1": 5.0,
        "y0": math.log(0.05), "y1": math.log(5.0),
        "color": (255, 159, 67),
        "pie": "Sube de golpe al principio y luego se cansa",
    },
    {
        "id": "tangente", "formula": "f(x) = tan(x)", "nombre": "tan(x)",
        "f": _tangente, "x0": -1.4, "x1": 1.4, "y0": -6.0, "y1": 6.0,
        "color": (183, 140, 255),
        "pie": "De 114 a 850 Hz, casi vertical en los bordes",
    },
    {
        "id": "x-sen-inv", "formula": "f(x) = x·sen(1/x)", "nombre": "x·sen(1/x)",
        "f": _x_sen_inv, "x0": -1.0, "x1": 1.0, "y0": -1.0, "y1": 1.0,
        "color": (255, 107, 94),
        "pie": "Oscila cada vez más rápido cerca del cero",
    },
]

# Contraste final: la misma x·sen(1/x) ampliada cerca del cero.
CONTRASTE = {
    "id": "contraste", "formula": "x·sen(1/x)", "nombre": "x·sen(1/x)",
    "f": _x_sen_inv, "x0": -0.35, "x1": 0.35, "y0": -0.35, "y1": 0.35,
    "color": (255, 107, 94),
    "pie": "Ampliada: la oscilación se acelera al acercarse a cero",
}

# Línea de tiempo del vídeo (segundos). Suma exacta: 45,0 s.
INTRO = 2.5          # gancho «¿Cómo suena x²?»
POR_FUNCION = 5.0    # cada una de las 7 funciones
FINAL_CONTRASTE = 5.0
CIERRE = 2.5         # tarjeta de suscripción
DURACION = INTRO + 7 * POR_FUNCION + FINAL_CONTRASTE + CIERRE
BARRIDO = 4.3        # tiempo en que el punto recorre la curva (de 5,0 s)


def normalizada(func, x):
    """Altura normalizada [0, 1] de la función en x según su rango [y0, y1].

    Parámetros: func, diccionario de FUNCIONES/CONTRASTE; x, abscisa.
    Devuelve: (f(x) − y0)/(y1 − y0) recortado a [0, 1].
    """
    y = func["f"](x)
    return min(1.0, max(0.0, (y - func["y0"]) / (func["y1"] - func["y0"])))


def frecuencia_en(func, x):
    """Frecuencia en Hz que suena cuando el punto está en x.

    Parámetros: func, diccionario de función; x, abscisa.
    Devuelve: frecuencia exponencial de la altura normalizada.
    """
    return frecuencia(normalizada(func, x))


def rango_frecuencias(func, muestras=20001):
    """Frecuencias mínima y máxima reales de la función en su dominio.

    Parámetros: func, diccionario de función; muestras, puntos de barrido.
    Devuelve: tupla (f_min, f_max) en Hz medidas sobre el barrido denso.
    """
    valores = [
        frecuencia_en(func, func["x0"] + (func["x1"] - func["x0"]) * i / (muestras - 1))
        for i in range(muestras)
    ]
    return min(valores), max(valores)


def cruces_por_cero(a, b, muestras=400001):
    """Cuenta cruces por cero de x·sen(1/x) en [a, b] por cambios de signo.

    Parámetros: a, b, extremos con 0 < a < b (sin tocar el cero, donde
    los cruces se acumulan infinitamente).
    Devuelve: número de cambios de signo en el barrido denso; los ceros
    exactos están en x = 1/(kπ), así que el conteo es verificable.
    """
    cruces = 0
    anterior = _x_sen_inv(a)
    for i in range(1, muestras):
        x = a + (b - a) * i / (muestras - 1)
        actual = _x_sen_inv(x)
        if anterior == 0.0 or anterior * actual < 0:
            cruces += 1
        anterior = actual
    return cruces


def cruces_analiticos(a, b):
    """Cuenta ceros exactos 1/(kπ) de x·sen(1/x) dentro de [a, b], a > 0.

    Parámetros: a, b, extremos positivos.
    Devuelve: cantidad de enteros k ≥ 1 con a ≤ 1/(kπ) ≤ b.
    """
    k_min = math.ceil(1.0 / (math.pi * b))
    k_max = math.floor(1.0 / (math.pi * a))
    return max(0, k_max - k_min + 1)


def metricas():
    """Calcula todas las cifras medidas que se citan en vídeo y textos.

    Devuelve: diccionario con rangos de frecuencia por función y conteos
    de cruces por cero de x·sen(1/x) en los intervalos citados.
    """
    datos = {"funciones": {}}
    for func in FUNCIONES:
        f_min, f_max = rango_frecuencias(func)
        datos["funciones"][func["id"]] = {
            "formula": func["formula"],
            "dominio": [func["x0"], func["x1"]],
            "f_min_hz": round(f_min, 1),
            "f_max_hz": round(f_max, 1),
        }
    datos["cruces_0_02_a_0_35"] = cruces_por_cero(0.02, 0.35)
    datos["cruces_0_02_a_0_35_analitico"] = cruces_analiticos(0.02, 0.35)
    datos["cruces_0_01_a_1"] = cruces_analiticos(0.01, 1.0)
    datos["cruces_0_05_a_1"] = cruces_analiticos(0.05, 1.0)
    datos["duracion_s"] = DURACION
    return datos
