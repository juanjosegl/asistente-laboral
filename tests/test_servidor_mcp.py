import asyncio

from mcp import Client

from backend.servidor_mcp import servidor


def test_expone_la_busqueda_y_una_calculadora_por_pais():
    async def probar():
        async with Client(servidor) as cliente:
            nombres = {h.name for h in (await cliente.list_tools()).tools}
            datos = {"salario_mensual": 2_000_000, "tipo_contrato": "indefinido", "anios": 3}
            bien = await cliente.call_tool("calcular_indemnizacion_co", datos)
            mal = await cliente.call_tool("calcular_indemnizacion_co", datos | {"salario_mensual": 0})
            return nombres, bien, mal

    nombres, bien, mal = asyncio.run(probar())
    assert nombres == {"buscar_articulos", "calcular_indemnizacion_co", "calcular_indemnizacion_mx"}
    assert "$4.666.667" in bien.content[0].text
    assert mal.is_error and "mayor que cero" in mal.content[0].text
