import json
from pathlib import Path

from evals.evaluar import posicion
from evals.evaluar_agente import acierta


def test_posicion_del_primer_articulo_esperado():
    assert posicion(["64", "62", "65"], ["65", "62"]) == 2
    assert posicion(["64"], ["1"]) is None


def test_los_casos_tienen_pregunta_y_articulos():
    for archivo in Path("evals").glob("*.jsonl"):
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            caso = json.loads(linea)
            assert caso["pregunta"] and isinstance(caso["articulos"], list), linea


def test_acierta_exige_cita_monto_y_abstencion():
    con_monto = {"articulos": ["64"], "monto": "4.666.667"}
    bien = {"respuesta": "Son $4.666.667 [art. 64].", "citas": [{"numero": "64"}]}
    sin_citas = {"respuesta": "Son $4.666.667.", "citas": []}
    assert acierta(con_monto, bien)
    assert not acierta(con_monto, bien | {"respuesta": "Son $5.000.000 [art. 64]."})
    assert not acierta(con_monto, sin_citas)
    assert acierta({"articulos": []}, sin_citas)
    assert not acierta({"articulos": []}, bien)
