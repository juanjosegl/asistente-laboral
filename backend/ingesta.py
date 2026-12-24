"""Descarga la ley de un país y la carga en la base de datos: python -m backend.ingesta co"""

import os
import shelve
import sys
import urllib.request
from itertools import batched
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from google.genai.errors import ClientError

from backend.busqueda import DIMENSIONES, MODELO, embeber, fragmentar
from backend.paises import PAISES

LOTE = 20
CACHE = Path(".cache")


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
                    (pais, a["numero"], i, a["titulo"], a["texto"], a["enlace"], str(v))
                    for (a, i, _), v in zip(_filas(articulos), vectores, strict=True)
                ],
            )


def _filas(articulos: list[dict]) -> list[tuple[dict, int, str]]:
    return [(a, i, f) for a in articulos for i, f in enumerate(fragmentar(a["texto"]))]


def main(pais: str) -> None:
    load_dotenv()
    ley = PAISES[pais]
    # El sitio rechaza el identificador por defecto de Python.
    solicitud = urllib.request.Request(ley.DESCARGA, headers={"User-Agent": "descarga-leyes/1.0"})
    with urllib.request.urlopen(solicitud, timeout=90) as respuesta:
        articulos = ley.leer(respuesta.read())
    if len(articulos) < ley.MINIMO_ARTICULOS:
        sys.exit(f"Solo se leyeron {len(articulos)} artículos: revisa si cambió {ley.DESCARGA}")
    print(f"{ley.LEY}: {len(articulos)} artículos vigentes")
    psycopg.connect(os.environ["DATABASE_URL"]).close()  # falla antes de gastar la cuota de Gemini

    textos = [f"title: {a['titulo'] or 'none'} | text: {fragmento}" for a, _, fragmento in _filas(articulos)]
    CACHE.mkdir(exist_ok=True)
    # Si se agota la cuota a mitad de camino, la próxima vez sigue donde quedó.
    with shelve.open(str(CACHE / f"{MODELO}-{DIMENSIONES}")) as cache:
        faltan = [t for t in dict.fromkeys(textos) if t not in cache]
        print(f"{len(textos)} fragmentos, {len(faltan)} nuevos", flush=True)
        for i, lote in enumerate(batched(faltan, LOTE), 1):
            try:
                cache.update(zip(lote, embeber(list(lote), intentos=8), strict=True))
            except ClientError as error:
                if error.code != 429:
                    raise
                sys.exit("Se agotó la cuota de Gemini. Lo avanzado quedó guardado: repite el comando mañana.")
            print(f"  {min(i * LOTE, len(faltan))}/{len(faltan)}", flush=True)
        vectores = [cache[t] for t in textos]

    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        guardar(conn, pais, articulos, vectores)
    print("Listo")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in PAISES:
        sys.exit(f"Uso: python -m backend.ingesta <{'|'.join(PAISES)}>")
    main(sys.argv[1])
