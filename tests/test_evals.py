import json
from pathlib import Path

from evals.evaluar import posicion


def test_posicion_del_primer_articulo_esperado():
    assert posicion(["64", "62", "65"], ["65", "62"]) == 2
    assert posicion(["64"], ["1"]) is None


def test_los_casos_tienen_pregunta_y_articulos():
    for archivo in Path("evals").glob("*.jsonl"):
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            caso = json.loads(linea)
            assert caso["pregunta"] and caso["articulos"], linea
