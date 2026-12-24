"""Mide si el agente cita bien, da el monto correcto y sabe abstenerse: python -m evals.evaluar_agente co"""

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from langchain_core.rate_limiters import InMemoryRateLimiter
from langchain_google_genai import ChatGoogleGenerativeAI

from backend.agente import MODELO, responder
from backend.paises import PAISES
from evals.evaluar import registrar


def acierta(caso: dict, resultado: dict) -> bool:
    citados = {c["numero"] for c in resultado["citas"]}
    if not caso["articulos"]:
        return not citados
    esperado = caso.get("monto") or caso.get("dato", "")
    return bool(citados & set(caso["articulos"])) and esperado in resultado["respuesta"]


def main(pais: str) -> None:
    load_dotenv()
    archivo = Path(__file__).parent / f"{pais}_agente.jsonl"
    casos = [json.loads(linea) for linea in archivo.read_text(encoding="utf-8").splitlines()]
    # El plan gratuito permite 15 solicitudes por minuto.
    ritmo = InMemoryRateLimiter(requests_per_second=13 / 60, max_bucket_size=2)
    modelo = ChatGoogleGenerativeAI(model=MODELO, rate_limiter=ritmo)
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as conn, ThreadPoolExecutor(3) as hilos:
        resultados = list(hilos.map(lambda c: responder(conn, pais, c["pregunta"], modelo), casos))

    aciertos = {"cita": [], "monto": [], "abstencion": []}
    fallos = []
    for caso, resultado in zip(casos, resultados, strict=True):
        tipo = "monto" if "monto" in caso else "cita" if caso["articulos"] else "abstencion"
        aciertos[tipo].append(acierta(caso, resultado))
        print(f"[{'ok' if aciertos[tipo][-1] else 'FALLO'}] {tipo}: {caso['pregunta']}\n    {resultado['respuesta']}\n")
        if not aciertos[tipo][-1]:
            fallos.append(f"{caso['pregunta']} Respondió: {resultado['respuesta']}")
    for tipo, lista in aciertos.items():
        print(f"{tipo}: {sum(lista)} de {len(lista)}")
    registrar(pais, {t: {"aciertos": sum(a), "total": len(a)} for t, a in aciertos.items()} | {"fallos": fallos})


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in PAISES:
        sys.exit(f"Uso: python -m evals.evaluar_agente <{'|'.join(PAISES)}>")
    main(sys.argv[1])
