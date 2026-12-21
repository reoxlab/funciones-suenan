# funciones-suenan

Vídeo Reox Lab (45,0 s, 1080×1920, 30 fps): ¿cómo suena x²? Siete
funciones —x², sen(x), |x|, eˣ, ln(x), tan(x) y x·sen(1/x)— se dibujan
en neón mientras un tono sintetizado en código sigue la altura de la
gráfica entre 110 y 880 Hz. Nada compuesto y sin muestras: se escucha
la función. Cierre con x·sen(1/x) ampliada cerca de cero, donde la
oscilación se acelera (15 cruces por cero de x = 0,02 a 0,35, y otros
15 del otro lado).

## Uso

```bash
python3 src/render.py        # genera video/ y datos/metricas.json
python3 -m pytest tests/     # pruebas del modelo
```

Requiere Python 3 con NumPy y Pillow, y ffmpeg en el PATH.
Audio normalizado a −14 LUFS integrados (medido con loudnorm).

Simulado con Python. Ciencia y tecnología sin humo. @reoxlab
