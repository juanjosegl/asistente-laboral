"""Descarga la ley de un país y la carga en la base de datos: python -m backend.ingesta co"""

import os
import sys
import urllib.request
from itertools import batched

import psycopg
from dotenv import load_dotenv

from backend.busqueda import DIMENSIONES, embeber
from backend.paises import PAISES

LOTE = 20
TAMANO_FRAGMENTO = 1200


def fragmentar(texto: str) -> list[str]:
    """Divide por párrafos los artículos largos, que tratan varios temas y si no se vuelven difíciles de encontrar."""
    fragmentos = [""]
    for parrafo in texto.split("\n"):
        if fragmentos[-1] and len(fragmentos[-1]) + len(parrafo) > TAMANO_FRAGMENTO:
            fragmentos.append("")
        fragmentos[-1] += parrafo + "\n"
    return [f.strip() for f in fragmentos]


def guardar(conn: psycopg.Connection, pais: str, articulos: list[dict], vectores: list[list[float]]) -> None:
    """Reemplaza la ley del país en una sola transacción: si algo falla, queda la versión anterior.

    Guarda una fila por fragmento, cada una con el artículo completo. Va un vector por fragmento.
    """
    with conn.transaction():
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS articulos (
                pais text, numero text, fragmento int, titulo text NOT NULL, texto text NOT NULL, enlace text NOT NULL,
                consultado date NOT NULL DEFAULT current_date, embedding vector({DIMENSIONES}) NOT NULL,
                PRIMARY KEY (pais, numero, fragmento)
            )""")
        conn.execute("DELETE FROM articulos WHERE pais = %s", [pais])
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO articulos (pais, numero, fragmento, titulo, texto, enlace, embedding)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s::vector)",
                [
                    (pais, a["numero"], i, a["titulo"], a["texto"], PAISES[pais].enlace(a["numero"]), str(v))
                    for (a, i, _), v in zip(_filas(articulos), vectores, strict=True)
                ],
            )


def _filas(articulos: list[dict]) -> list[tuple[dict, int, str]]:
    return [(a, i, f) for a in articulos for i, f in enumerate(fragmentar(a["texto"]))]


def main(pais: str) -> None:
    load_dotenv()
    ley = PAISES[pais]
    # El sitio rechaza el identificador por defecto de Python.
    solicitud = urllib.request.Request(ley.FUENTE, headers={"User-Agent": "descarga-leyes/1.0"})
    with urllib.request.urlopen(solicitud, timeout=60) as respuesta:
        articulos = ley.leer(respuesta.read().decode("utf-8"))
    if len(articulos) < ley.MINIMO_ARTICULOS:
        sys.exit(f"Solo se leyeron {len(articulos)} artículos: revisa si cambió {ley.FUENTE}")
    print(f"{ley.LEY}: {len(articulos)} artículos vigentes")
    psycopg.connect(os.environ["DATABASE_URL"]).close()  # falla antes de gastar la cuota de Gemini

    vectores = []
    filas = _filas(articulos)
    for lote in batched(filas, LOTE):
        vectores += embeber([f"title: {a['titulo'] or 'none'} | text: {fragmento}" for a, _, fragmento in lote])
        print(f"  {len(vectores)}/{len(filas)}")

    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        guardar(conn, pais, articulos, vectores)
    print("Listo")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in PAISES:
        sys.exit(f"Uso: python -m backend.ingesta <{'|'.join(PAISES)}>")
    main(sys.argv[1])
