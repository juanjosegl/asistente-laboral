import json

import pytest
from fastapi.testclient import TestClient
from google.genai.errors import ClientError

from backend import main

cliente = TestClient(main.app)
CITA = {"numero": "186", "titulo": "DURACION", "texto": "Quince días.", "enlace": "x#186", "destacado": ""}
EVENTOS = [
    {"tipo": "paso", "accion": "buscar", "detalle": "vacaciones"},
    {"tipo": "respuesta", "respuesta": "Son 15 días [art. 186].", "citas": [CITA]},
]


@pytest.fixture(autouse=True)
def agente(monkeypatch):
    class Conexion:
        __enter__ = lambda self: self
        __exit__ = lambda self, *_: None

    llamadas = []

    def conversar(conn, pais, pregunta, historial):
        llamadas.append((pais, pregunta, historial))
        yield from EVENTOS

    monkeypatch.setattr(main, "_conectar", Conexion)
    monkeypatch.setattr(main, "conversar", conversar)
    main._visitas.clear()
    main._respuestas.clear()
    return llamadas


def preguntar(**datos):
    respuesta = cliente.post("/api/preguntar", json={"pais": "co", "pregunta": "¿Vacaciones?"} | datos)
    if respuesta.status_code != 200:
        return respuesta
    return [json.loads(linea.removeprefix("data: ")) for linea in respuesta.text.split("\n\n") if linea]


def test_transmite_los_pasos_y_la_respuesta():
    assert preguntar() == EVENTOS


def test_repetir_una_pregunta_no_gasta_cuota(agente):
    for _ in range(main.PREGUNTAS_POR_MINUTO + 3):
        assert preguntar() == EVENTOS
    preguntar(pais="mx")
    assert len(agente) == 2


def test_el_historial_llega_al_agente_y_no_usa_la_respuesta_guardada(agente):
    preguntar()
    preguntar(historial=[{"pregunta": "Hola", "respuesta": "¿Cuánto ganas?"}])
    assert agente[-1][2] == [("Hola", "¿Cuánto ganas?")]


def test_limita_las_preguntas_por_visitante():
    estados = [preguntar(pregunta=f"pregunta {i}") for i in range(main.PREGUNTAS_POR_MINUTO + 1)]
    assert estados[-2] == EVENTOS
    assert estados[-1].status_code == 429


def test_limita_las_preguntas_de_todos_juntos():
    for i in range(main.PREGUNTAS_DE_TODOS_POR_MINUTO):
        main._limitar(f"visitante {i}", 1)
        main._limitar("todos", main.PREGUNTAS_DE_TODOS_POR_MINUTO)
    assert preguntar().status_code == 429


@pytest.mark.parametrize("datos", [{"pais": "ar"}, {"pregunta": ""}, {"pregunta": "a" * 601}, {"historial": [{}] * 5}])
def test_rechaza_consultas_invalidas(datos):
    assert preguntar(**datos).status_code == 422


@pytest.mark.parametrize(
    "error, mensaje",
    [
        (ClientError(429, {}), main.MUCHAS_CONSULTAS),
        (ClientError(429, {"error": {"details": "EmbedContentRequestsPerDay"}}), main.CUOTA_AGOTADA),
        (RuntimeError("clave secreta"), "No se pudo completar"),
    ],
)
def test_un_fallo_no_expone_detalles_ni_se_guarda(monkeypatch, error, mensaje):
    def falla(*_):
        raise error
        yield

    monkeypatch.setattr(main, "conversar", falla)
    [evento] = preguntar()
    assert evento["tipo"] == "error"
    assert evento["mensaje"].startswith(mensaje)
    assert not main._respuestas


def test_la_calculadora_explica_que_dato_esta_mal(monkeypatch):
    def pedir(**datos):
        return cliente.post("/api/calcular", json={"pais": "co", "datos": datos})

    assert "mayor que cero" in pedir(salario_mensual=0, tipo_contrato="indefinido", anios=1).json()["detail"]
    assert pedir(salario_mensual="mucho").status_code == 422
