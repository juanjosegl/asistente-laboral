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


def guardar(conn: psycopg.Connection, pais: str, articulos: list[dict], vectores: list[list[float]]) -> None:
    """Reemplaza la ley del país en una sola transacción: si algo falla, queda la versión anterior."""
    with conn.transaction():
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS articulos (
                pais text, numero text, titulo text NOT NULL, texto text NOT NULL, enlace text NOT NULL,
                consultado date NOT NULL DEFAULT current_date, embedding vector({DIMENSIONES}) NOT NULL,
                PRIMARY KEY (pais, numero)
            )""")
        conn.execute("DELETE FROM articulos WHERE pais = %s", [pais])
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO articulos (pais, numero, titulo, texto, enlace, embedding)"
                " VALUES (%s, %s, %s, %s, %s, %s::vector)",
                [
                    (pais, a["numero"], a["titulo"], a["texto"], PAISES[pais].enlace(a["numero"]), str(v))
                    for a, v in zip(articulos, vectores, strict=True)
                ],
            )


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
    for lote in batched(articulos, LOTE):
        vectores += embeber([f"title: {a['titulo'] or 'none'} | text: {a['texto']}" for a in lote])
        print(f"  {len(vectores)}/{len(articulos)}")

    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        guardar(conn, pais, articulos, vectores)
    print("Listo")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in PAISES:
        sys.exit(f"Uso: python -m backend.ingesta <{'|'.join(PAISES)}>")
    main(sys.argv[1])
