from datetime import date

import pytest
from langchain_core.messages import AIMessage

from backend import agente


class ModeloFalso:
    """Devuelve respuestas preparadas y guarda lo que recibió."""

    def __init__(self, *respuestas):
        self.respuestas = list(respuestas)
        self.recibido = []

    def bind_tools(self, herramientas):
        self.herramientas = {h.name: h for h in herramientas}
        return self

    def invoke(self, mensajes):
        self.recibido.append(mensajes)
        return self.respuestas.pop(0)


def usa(nombre, **args):
    return AIMessage("", tool_calls=[{"name": nombre, "args": args, "id": "1"}])


BUSCA = usa("buscar_articulos", consulta="vacaciones")


@pytest.fixture(autouse=True)
def busqueda(monkeypatch):
    llamadas = []

    def buscar(conn, pais, consulta):
        llamadas.append((pais, consulta))
        return [
            {"numero": "186", "titulo": "DURACION", "texto": "Quince días.", "enlace": "x#186", "consultado": date.today()}
        ]

    monkeypatch.setattr(agente, "buscar", buscar)
    return llamadas


def responder(*respuestas):
    modelo = ModeloFalso(*respuestas)
    return agente.responder(None, "co", "¿Cuántas vacaciones tengo?", modelo), modelo


def test_responde_con_las_citas_que_obtuvo(busqueda):
    resultado, _ = responder(BUSCA, AIMessage("Son 15 días [art. 186]."))
    assert resultado["respuesta"] == "Son 15 días [art. 186]."
    assert [c["enlace"] for c in resultado["citas"]] == ["x#186"]
    assert busqueda == [("co", "vacaciones")]


def test_muestra_los_pasos_y_recuerda_la_conversacion():
    modelo = ModeloFalso(BUSCA, AIMessage("Son 15 días [art. 186]."))
    pasos = list(agente.conversar(None, "co", "Gano 2 millones", [("¿Cuánto me deben?", "¿Cuánto ganas?")], modelo))
    assert pasos[0] == {"tipo": "paso", "accion": "buscar", "detalle": "vacaciones"}
    assert pasos[-1]["tipo"] == "respuesta"
    assert [m.content for m in modelo.recibido[0][1:]] == ["¿Cuánto me deben?", "¿Cuánto ganas?", "Gano 2 millones"]


def test_corrige_una_cita_que_no_obtuvo():
    resultado, modelo = responder(BUSCA, AIMessage("Son 15 [art. 999]."), AIMessage("Son 15 [art. 186]."))
    assert resultado["respuesta"] == "Son 15 [art. 186]."
    assert "999" in modelo.recibido[-1][-1].content


@pytest.mark.parametrize(
    "respuestas",
    [
        [BUSCA, AIMessage("SIN_RESPALDO")],
        [AIMessage("Son 15 días."), AIMessage("Son 15 días.")],
        [BUSCA, AIMessage("Son 15 [art. 999]."), AIMessage("Son 15 [art. 186] y [art. 999].")],
        [usa("buscar_articulos", consulta="vacaciones") for _ in range(agente.MAXIMO_PASOS)],
    ],
    ids=["sin respaldo", "nunca cita", "insiste en una cita inventada", "no termina"],
)
def test_se_abstiene(respuestas):
    resultado, _ = responder(*respuestas)
    assert resultado["citas"] == []
    assert resultado["respuesta"].startswith("No encontré")


def test_el_modelo_recibe_el_error_de_la_calculadora():
    calcula = usa("calcular_indemnizacion", salario_mensual=0, tipo_contrato="indefinido", anios=1)
    _, modelo = responder(calcula, AIMessage("SIN_RESPALDO"))
    assert "mayor que cero" in modelo.recibido[-1][-1].content


def test_rechaza_fechas_que_el_usuario_no_dio():
    calcula = usa(
        "calcular_indemnizacion", salario_mensual=1, tipo_contrato="fijo", desde="2026-01-01", hasta="2026-05-01"
    )
    _, modelo = responder(calcula, AIMessage("SIN_RESPALDO"))
    assert "no las inventes" in modelo.recibido[-1][-1].content


def test_pide_calcular_si_explica_la_indemnizacion_sin_monto(monkeypatch):
    monkeypatch.setattr(agente.PAISES["co"], "ARTICULOS_INDEMNIZACION", ("186",))
    respuesta = AIMessage("Depende del salario [art. 186].")
    resultado, modelo = responder(BUSCA, respuesta, AIMessage("Me falta tu salario [art. 186]."))
    assert "llama a calcular_indemnizacion" in modelo.recibido[1][-1].content
    assert modelo.recibido[-1][-1].content == agente.FALTA_CALCULO
    assert resultado["respuesta"] == "Me falta tu salario [art. 186]."


def test_lee_las_citas():
    texto = "Sí [art. 64] y [arts. 167A, 185-A y 391-1]; ver artículo 5 [art. 64, parágrafo 2] [art. 62, art. 66]."
    assert agente.citas_en(texto) == ["64", "167A", "185-A", "391-1", "62", "66"]
    assert agente.citas_en("[art. 3o. Bis] [art. 153-F Bis] [art. 5o]") == ["3 Bis", "153-F Bis", "5"]
