"""API y sitio web: uvicorn backend.main:app"""

import json
import logging
import os
import time
from collections import defaultdict, deque
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Literal

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from langchain_google_genai.chat_models import GoogleRateLimitError
from pydantic import BaseModel, Field, ValidationError
from psycopg.rows import dict_row

from backend.agente import calcular, conversar
from backend.paises import PAISES

load_dotenv()
registro = logging.getLogger("uvicorn.error")
SITIO = Path(__file__).parent.parent / "frontend" / "dist"

PREGUNTAS_POR_MINUTO = 5
PREGUNTAS_DE_TODOS_POR_MINUTO = 10  # Gemini gratis permite 15 llamadas por minuto
CUOTA_AGOTADA = "Se agotaron las consultas gratuitas de hoy. La calculadora sigue funcionando; vuelve a preguntar mañana."
MUCHAS_CONSULTAS = "Hay demasiadas consultas en este momento. Espera un minuto y vuelve a intentarlo."
# shortcut: límites y caché en memoria, usar Redis si algún día hay más de un proceso.
_visitas: dict[str, deque[float]] = defaultdict(deque)
_respuestas: dict[tuple, list[dict]] = {}
MAXIMO_RESPUESTAS = 200

app = FastAPI(title="Asistente laboral")
Pais = Literal[tuple(PAISES)]


class Turno(BaseModel):
    pregunta: str = Field(max_length=600)
    respuesta: str = Field(max_length=6000)


class Consulta(BaseModel):
    pais: Pais
    pregunta: str = Field(min_length=3, max_length=600)
    historial: list[Turno] = Field(default=[], max_length=4)


class Calculo(BaseModel):
    pais: Pais
    datos: dict


@app.middleware("http")
async def cabeceras_de_seguridad(solicitud: Request, siguiente):
    respuesta = await siguiente(solicitud)
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    respuesta.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if not solicitud.url.path.startswith(("/docs", "/openapi")):
        respuesta.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self' data:; img-src 'self' data:; "
            "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        )
    return respuesta


@app.get("/api/salud")
def salud() -> dict:
    return {"estado": "ok"}


@app.get("/api/paises")
def paises() -> list[dict]:
    with _conectar() as conn, conn.cursor(row_factory=dict_row) as cur:
        cargados = cur.execute(
            "SELECT pais, count(DISTINCT numero) AS articulos, max(consultado) AS consultado FROM articulos GROUP BY pais"
        ).fetchall()
    return [
        {
            "codigo": c["pais"],
            "nombre": PAISES[c["pais"]].NOMBRE,
            "ley": PAISES[c["pais"]].LEY,
            "fuente": PAISES[c["pais"]].FUENTE,
            "articulos": c["articulos"],
            "consultado": c["consultado"],
        }
        for c in sorted(cargados, key=lambda c: c["pais"])
        if c["pais"] in PAISES
    ]


@app.post("/api/preguntar")
def preguntar(consulta: Consulta, solicitud: Request) -> StreamingResponse:
    """Transmite los pasos del agente y, al final, la respuesta con sus citas."""
    clave = (date.today(), consulta.pais, " ".join(consulta.pregunta.lower().split()))
    guardada = _respuestas.get(clave) if not consulta.historial else None
    if not guardada:
        _limitar(solicitud.client.host if solicitud.client else "", PREGUNTAS_POR_MINUTO)
        _limitar("todos", PREGUNTAS_DE_TODOS_POR_MINUTO)
    eventos = iter(guardada) if guardada else _eventos(consulta, clave)
    return StreamingResponse(
        (f"data: {json.dumps(jsonable_encoder(e), ensure_ascii=False)}\n\n" for e in eventos),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/api/calcular")
def calcular_directo(calculo: Calculo) -> dict:
    """La misma calculadora del agente, sin pasar por el modelo."""
    try:
        with _conectar() as conn:
            texto, citas = calcular(conn, calculo.pais, calculo.datos)
    except ValidationError as error:
        raise HTTPException(422, "Revisa los datos: hay un campo vacío o con un formato que no se entiende.") from error
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return {"respuesta": texto, "citas": citas}


def _eventos(consulta: Consulta, clave: tuple) -> Iterator[dict]:
    enviados = []
    try:
        with _conectar() as conn:
            historial = [(t.pregunta, t.respuesta) for t in consulta.historial]
            for evento in conversar(conn, consulta.pais, consulta.pregunta, historial):
                enviados.append(evento)
                yield evento
    except Exception as error:
        yield {"tipo": "error", "mensaje": _explicar(error)}
        return
    if not consulta.historial:
        if len(_respuestas) >= MAXIMO_RESPUESTAS:
            _respuestas.pop(next(iter(_respuestas)))
        _respuestas[clave] = enviados


def _explicar(error: Exception) -> str:
    # Los embeddings usan otro cliente, con su propia excepción.
    if isinstance(error, GoogleRateLimitError) or getattr(error, "code", None) == 429:
        return CUOTA_AGOTADA if "PerDay" in str(error) else MUCHAS_CONSULTAS
    registro.error("Falló una consulta", exc_info=error)
    return "No se pudo completar la consulta. Vuelve a intentarlo."


def _limitar(visitante: str, maximo: int) -> None:
    ahora = time.monotonic()
    for ip in [ip for ip, horas in _visitas.items() if ahora - horas[-1] > 60]:
        del _visitas[ip]
    recientes = _visitas[visitante]
    while recientes and ahora - recientes[0] > 60:
        recientes.popleft()
    if len(recientes) >= maximo:
        raise HTTPException(429, MUCHAS_CONSULTAS)
    recientes.append(ahora)


def _conectar() -> psycopg.Connection:
    return psycopg.connect(os.environ["DATABASE_URL"], autocommit=True)


if SITIO.is_dir():
    app.mount("/", StaticFiles(directory=SITIO, html=True))
