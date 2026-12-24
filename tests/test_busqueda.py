import os

import psycopg
import pytest

from backend.busqueda import DIMENSIONES, buscar_por_vector
from backend.ingesta import TAMANO_FRAGMENTO, fragmentar, guardar
from backend.paises import PAISES

URL = os.environ.get("TEST_DATABASE_URL")


def vector(posicion: int) -> list[float]:
    return [1.0 if i == posicion else 0.0 for i in range(DIMENSIONES)]


def articulo(numero: str) -> dict:
    return {"numero": numero, "titulo": f"Título {numero}", "texto": f"Texto {numero}"}


def test_fragmenta_solo_los_articulos_largos_sin_perder_texto():
    assert fragmentar("corto\nsegundo") == ["corto\nsegundo"]
    largo = "\n".join(str(i) * 500 for i in range(6))
    assert len(fragmentar(largo)) == 3
    assert "\n".join(fragmentar(largo)) == largo


@pytest.mark.skipif(not URL, reason="requiere TEST_DATABASE_URL")
def test_busca_solo_en_el_pais_elegido_y_reemplaza_la_version_anterior(monkeypatch):
    monkeypatch.setitem(PAISES, "xx", PAISES["co"])
    with psycopg.connect(URL) as conn:
        guardar(conn, "co", [articulo("1"), articulo("2")], [vector(0), vector(1)])
        guardar(conn, "xx", [articulo("99")], [vector(0)])

        resultados = buscar_por_vector(conn, "co", vector(0), 5)
        assert [r["numero"] for r in resultados] == ["1", "2"]
        assert resultados[0]["enlace"].endswith("#1")

        # Un artículo largo ocupa varias filas, pero aparece una vez, completo y con su mejor fragmento.
        largo = articulo("5") | {"texto": "\n".join("abc"[i] * TAMANO_FRAGMENTO for i in range(3))}
        guardar(conn, "co", [articulo("4"), largo], [vector(1), vector(2), vector(0), vector(3)])
        resultados = buscar_por_vector(conn, "co", vector(0), 5)
        assert [r["numero"] for r in resultados] == ["5", "4"]
        assert resultados[0]["texto"] == largo["texto"]

        guardar(conn, "co", [articulo("3")], [vector(0)])
        assert [r["numero"] for r in buscar_por_vector(conn, "co", vector(0), 5)] == ["3"]
        assert [r["numero"] for r in buscar_por_vector(conn, "xx", vector(0), 5)] == ["99"]
