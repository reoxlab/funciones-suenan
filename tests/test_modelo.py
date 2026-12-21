"""Pruebas del modelo de sonificación de «funciones-suenan»."""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import modelo


def test_frecuencia_extremos_y_octavas():
    """110 Hz en norm 0, 880 Hz en norm 1 y octava exacta a 1/3."""
    assert modelo.frecuencia(0.0) == 110.0
    assert modelo.frecuencia(1.0) == 880.0
    assert abs(modelo.frecuencia(1 / 3) - 220.0) < 1e-9
    assert abs(modelo.frecuencia(2 / 3) - 440.0) < 1e-9


def test_duracion_total_45():
    """La línea de tiempo suma exactamente 45,0 s."""
    assert modelo.DURACION == 45.0
    assert len(modelo.FUNCIONES) == 7


def test_rangos_de_frecuencia():
    """Cada función recorre el rango de tono citado en pantalla."""
    por_id = {f["id"]: f for f in modelo.FUNCIONES}
    assert modelo.rango_frecuencias(por_id["cuadrado"]) == (110.0, 880.0)
    f_min, f_max = modelo.rango_frecuencias(por_id["tangente"])
    assert abs(f_min - 113.9) < 0.2 and abs(f_max - 849.7) < 0.2
    for func in modelo.FUNCIONES:
        f_min, f_max = modelo.rango_frecuencias(func)
        assert 110.0 <= f_min < f_max <= 880.0


def test_cruces_por_cero_x_sen_inv():
    """Cruces de x·sen(1/x): conteo numérico = analítico 1/(kπ)."""
    assert modelo.cruces_por_cero(0.02, 0.35) == 15
    assert modelo.cruces_analiticos(0.02, 0.35) == 15
    assert modelo.cruces_analiticos(0.05, 1.0) == 6
    assert modelo.cruces_analiticos(0.01, 1.0) == 31


def test_normalizada_en_rango():
    """La altura normalizada nunca sale de [0, 1] en los dominios."""
    for func in modelo.FUNCIONES + [modelo.CONTRASTE]:
        for i in range(2001):
            x = func["x0"] + (func["x1"] - func["x0"]) * i / 2000
            assert 0.0 <= modelo.normalizada(func, x) <= 1.0


def test_valores_conocidos():
    """Valores puntuales: sen(π/2)=1, ln(1)=0, x·sen(1/x) en 0 vale 0."""
    por_id = {f["id"]: f for f in modelo.FUNCIONES}
    assert abs(por_id["seno"]["f"](math.pi / 2) - 1.0) < 1e-12
    assert por_id["logaritmo"]["f"](1.0) == 0.0
    assert por_id["x-sen-inv"]["f"](0.0) == 0.0
    assert abs(por_id["exponencial"]["f"](1.0) - math.e) < 1e-12
