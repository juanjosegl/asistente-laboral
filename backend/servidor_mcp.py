"""Las mismas herramientas del agente para Claude, Cursor u otro cliente MCP: python -m backend.servidor_mcp"""

import os
from collections.abc import Callable
from functools import wraps
from typing import Literal

import psycopg
from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from backend.busqueda import buscar
from backend.paises import PAISES

servidor = MCPServer(
    "asistente-laboral",
    instructions="Leyes laborales vigentes de Colombia (co) y México (mx). Cita siempre el número y el enlace del artículo.",
)


@servidor.tool()
def buscar_articulos(pais: Literal[tuple(PAISES)], consulta: str) -> list[dict]:
    """Busca los cinco artículos de la ley laboral del país más relacionados con la consulta."""
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as conn:
        articulos = buscar(conn, pais, consulta)
    return [
        {campo: a[campo] for campo in ("numero", "titulo", "texto", "enlace")} | {"consultado": str(a["consultado"])}
        for a in articulos
    ]


def _explicando_errores(calcular: Callable[..., str]) -> Callable[..., str]:
    """MCP solo muestra al cliente los mensajes de ToolError."""

    @wraps(calcular)
    def envoltura(**datos) -> str:
        try:
            return calcular(**datos)
        except ValueError as error:
            raise ToolError(str(error)) from error

    return envoltura


for codigo, ley in PAISES.items():
    servidor.tool(name=f"calcular_indemnizacion_{codigo}")(_explicando_errores(ley.calcular_indemnizacion))


if __name__ == "__main__":
    load_dotenv()
    servidor.run()
