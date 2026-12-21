# SPEC — funciones-suenan v1.0.0

Vídeo Reox Lab: ¿cómo suena x²? Siete funciones se dibujan en neón
mientras un tono sintetizado en código sigue la altura de la gráfica.
Nada compuesto, sin muestras, sin música techno: la función es el sonido.

- **Agenda:** sáb 22 may 2027 13:00 CST (semana de sonidos 17–23 may;
  hueco libre, ese día 09:00/16:00/19:00 ocupados; sin mover nada).
- **Formato:** 45,0 s, 1080×1920, 30 fps, español, logo v2 dorado en
  cabecera, tarjeta de suscripción solo al final.

## Estructura (45,0 s)

| Tramo | Contenido |
|---|---|
| 0,0–2,5 | Gancho: «¿Cómo suena x²?» con la parábola trazándose y el tono bajando a 110 Hz y volviendo a subir. Promesa: la altura de la gráfica es el tono. |
| 2,5–37,5 | 7 funciones × 5,0 s: x², sen(x), \|x\|, eˣ, ln(x), tan(x), x·sen(1/x). Curva neón dibujándose con punto brillante, rejilla, fórmula grande, lectura x/f(x) y barra de tono con Hz en vivo. Fragmento de código a mitad (eˣ): `f = 110 * 8 ** norm`. |
| 37,5–42,5 | Contraste final: x·sen(1/x) ampliada en [−0,35, 0,35] con envolvente ±\|x\|; la oscilación se acelera cerca de cero. |
| 42,5–45,0 | Tarjeta de suscripción: logo, «Ciencia y tecnología sin humo», @reoxlab, pregunta de comentario. |

## Sonificación (propia, en código)

- Altura normalizada `norm = (f(x) − y0)/(y1 − y0)` en el intervalo
  mostrado; frecuencia exponencial `f = 110·8^norm` Hz (110–880 Hz,
  tres octavas: pasos iguales de altura = pasos iguales de tono).
- Tono: fundamental + armónicos suaves (0,22 y 0,06), fase integrada
  para glissando continuo; ataque/caída suaves por segmento.
- Audio normalizado a −14 LUFS integrados (medido con loudnorm).
- Sin muestras ni música: solo suena la función (en el cierre, un
  último barrido bajito de x² como firma).

## Cifras medidas (verificadas en tests)

- x², sen(x), |x|, eˣ, ln(x): recorrido completo 110 ↔ 880 Hz.
- tan(x) en [−1,4, 1,4]: de 113,9 a 849,7 Hz (en pantalla: 114 a 850 Hz).
- x·sen(1/x): 15 cruces por cero de x = 0,02 a 0,35 y otros 15 del
  otro lado (ceros exactos en x = 1/(kπ); conteo numérico = analítico).
  De x = 0,05 a 1 cruza 6 veces; hasta x = 0,01 ya van 31: se acumulan
  infinitamente al acercarse a cero.

## Entregables

- Proyecto en Magi `~/funciones-suenan/` (src/modelo.py, src/render.py,
  tests 6/6, datos/metricas.json).
- Vídeo y portada (t = 30 s) en `~/workspace/reoxlab/`.
- Textos borrador 6 redes (X ≤ 280) en
  `~/workspace/reoxlab/funciones-suenan-texto-publicacion.md`, sin aprobar.
- Sin crons: FB/YT/X se programan el 24 abr 2027 tras aprobación de textos.
- Repos: GitHub `reoxlab/funciones-suenan` y Gitea `fpena/funciones-suenan`,
  rama `dev` (si es posible en esta sesión).
