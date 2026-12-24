"""Mide si la búsqueda encuentra el artículo correcto: python -m evals.evaluar co"""

import json
import os
import sys
from itertools import batched
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from backend.busqueda import buscar_por_vector, embeber_preguntas
from backend.paises import PAISES

CANTIDAD = 5


def posicion(encontrados: list[str], esperados: list[str]) -> int | None:
    """Lugar (desde 1) del primer artículo esperado, o None si no aparece."""
    return next((i for i, numero in enumerate(encontrados, 1) if numero in esperados), None)


def main(pais: str) -> None:
    load_dotenv()
    archivo = Path(__file__).parent / f"{PAISES[pais].NOMBRE.lower()}.jsonl"
    casos = [json.loads(linea) for linea in archivo.read_text(encoding="utf-8").splitlines()]
    vectores = [v for lote in batched(casos, 20) for v in embeber_preguntas([c["pregunta"] for c in lote])]

    posiciones = []
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        for caso, vector in zip(casos, vectores, strict=True):
            encontrados = [r["numero"] for r in buscar_por_vector(conn, pais, vector, CANTIDAD)]
            posiciones.append(posicion(encontrados, caso["articulos"]))
            if posiciones[-1] != 1:
                print(f"[{posiciones[-1] or 'no'}] {caso['pregunta']} esperado {caso['articulos']}, obtuvo {encontrados}")

    total = len(casos)
    print(f"\n{PAISES[pais].NOMBRE}: {total} preguntas")
    print(f"Artículo correcto en primer lugar: {posiciones.count(1) / total:.0%}")
    print(f"Artículo correcto entre los {CANTIDAD} primeros: {sum(p is not None for p in posiciones) / total:.0%}")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in PAISES:
        sys.exit(f"Uso: python -m evals.evaluar <{'|'.join(PAISES)}>")
    main(sys.argv[1])
