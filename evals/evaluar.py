"""Mide si la búsqueda encuentra el artículo correcto: python -m evals.evaluar co"""

import json
import os
import sys
from datetime import date
from itertools import batched
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from backend.busqueda import buscar_por_vector, embeber_preguntas
from backend.paises import PAISES

CANTIDAD = 5
RESULTADOS = Path(__file__).parent / "resultados.json"


def posicion(encontrados: list[str], esperados: list[str]) -> int | None:
    """Lugar (desde 1) del primer artículo esperado, o None si no aparece."""
    return next((i for i, numero in enumerate(encontrados, 1) if numero in esperados), None)


def registrar(pais: str, medidas: dict) -> None:
    """Guarda las medidas que muestra la página de resultados."""
    todos = json.loads(RESULTADOS.read_text(encoding="utf-8"))
    todos[pais] = todos.get(pais, {}) | medidas | {"fecha": date.today().isoformat()}
    RESULTADOS.write_text(json.dumps(todos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def main(pais: str) -> None:
    load_dotenv()
    archivo = Path(__file__).parent / f"{pais}.jsonl"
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
    primero, entre_todos = posiciones.count(1), sum(p is not None for p in posiciones)
    print(f"Artículo correcto en primer lugar: {primero / total:.0%}")
    print(f"Artículo correcto entre los {CANTIDAD} primeros: {entre_todos / total:.0%}")
    registrar(
        pais,
        {"primero": {"aciertos": primero, "total": total}, "entre5": {"aciertos": entre_todos, "total": total}},
    )


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in PAISES:
        sys.exit(f"Uso: python -m evals.evaluar <{'|'.join(PAISES)}>")
    main(sys.argv[1])
