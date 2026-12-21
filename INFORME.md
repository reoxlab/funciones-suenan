# Informe — funciones-suenan v1.0.0

Construido y verificado el 2026-12-20 en Magi (Python/NumPy/Pillow +
ffmpeg). Publicación: sáb 22 may 2027 13:00 CST, semana de sonidos.

- Vídeo: 45,0 s exactos, 1080×1920, 30 fps, H.264 + AAC 48 kHz estéreo.
- MD5 mp4: `9692b85209a98e3825637dbc42e21221` (Magi = VM).
- Portada t = 30 s (tan(x), 324 Hz en vivo): MD5
  `904621b2b17c48f0ab1ff55519af3ad2`.
- Audio: sonificación propia sintetizada en código, sin muestras ni
  música; tono exponencial 110–880 Hz según la altura normalizada.
  Sonoridad medida del mp4 final: −14,01 LUFS integrados, pico
  verdadero −12,18 dBTP.
- Tests: 6/6 (`python3 -m pytest tests/`).
- Fotogramas: mosaico 3×3 extraído del mp4 (t = 1, 5, 10, 15, 20, 25,
  30, 35, 40 s) leído y verificado; portada leída a tamaño completo.

## Cifras medidas

- x², sen(x), |x|, eˣ, ln(x): recorrido completo 110 ↔ 880 Hz.
- tan(x) en [−1,4, 1,4]: 113,9–849,7 Hz.
- x·sen(1/x) en [−1, 1]: 248,2–746,3 Hz (la envolvente ±|x| recorta
  los extremos); 15 cruces por cero de x = 0,02 a 0,35 y otros 15 del
  otro lado (ceros en 1/(kπ), conteo numérico = analítico en tests);
  de x = 0,05 a 1 cruza 6 veces y hasta x = 0,01 ya van 31.

Detalle completo en `datos/metricas.json`.
