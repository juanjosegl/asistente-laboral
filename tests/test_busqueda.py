import os

import psycopg
import pytest

from backend.busqueda import DIMENSIONES, buscar_por_vector
from backend.ingesta import guardar
from backend.paises import PAISES

URL = os.environ.get("TEST_DATABASE_URL")


def vector(posicion: int) -> list[float]:
    return [1.0 if i == posicion else 0.0 for i in range(DIMENSIONES)]


def articulo(numero: str) -> dict:
    return {"numero": numero, "titulo": f"Título {numero}", "texto": f"Texto {numero}"}


@pytest.mark.skipif(not URL, reason="requiere TEST_DATABASE_URL")
def test_busca_solo_en_el_pais_elegido_y_reemplaza_la_version_anterior(monkeypatch):
    monkeypatch.setitem(PAISES, "xx", PAISES["co"])
    with psycopg.connect(URL) as conn:
        guardar(conn, "co", [articulo("1"), articulo("2")], [vector(0), vector(1)])
        guardar(conn, "xx", [articulo("99")], [vector(0)])

        resultados = buscar_por_vector(conn, "co", vector(0), 5)
        assert [r["numero"] for r in resultados] == ["1", "2"]
        assert resultados[0]["enlace"].endswith("#1")

        guardar(conn, "co", [articulo("3")], [vector(0)])
        assert [r["numero"] for r in buscar_por_vector(conn, "co", vector(0), 5)] == ["3"]
        assert [r["numero"] for r in buscar_por_vector(conn, "xx", vector(0), 5)] == ["99"]
