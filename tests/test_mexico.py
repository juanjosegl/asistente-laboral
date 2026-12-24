from datetime import date

import pytest

from backend.paises.mexico import FUENTE, calcular_indemnizacion, leer_paginas

MEMBRETE = """
LEY FEDERAL DEL TRABAJO

CÁMARA DE DIPUTADOS DEL H. CONGRESO DE LA UNIÓN
Última Reforma DOF 14-05-2026

{} de 2
"""

# Fragmentos con el formato que entrega el PDF de la Cámara de Diputados.
PAGINAS = [
    MEMBRETE.format(1)
    + """TITULO PRIMERO
Principios Generales

Artículo 3o. Bis.- Para efectos de esta Ley
se entiende por:
Artículo adicionado DOF 30-11-2012

a) Hostigamiento, el ejercicio
del poder, conforme al
Artículo 123 Constitucional; y

CAPITULO II
Jornada de
trabajo

Artículo 15-A. Se deroga.
Artículo adicionado DOF 30-11-2012. Derogado DOF 23-04-2021

Artículo 58.- Jornada de trabajo es el tiempo durante el cual el trabajador está a disposición del
""",
    MEMBRETE.format(2)
    + """
patrón para prestar su trabajo.

Artículo 59. A elección de las partes.

Artículo 685. El proceso del derecho del trabajo.

TRANSITORIOS

Artículo 1o.- Esta Ley entrará en vigor.

Segundo. La duración de la jornada laboral a que se refiere el artículo 59 de la Ley se alcanzará
de manera gradual:
2026 48
2027 46

Tercero. Otra cosa.
""",
]


def test_lee_los_articulos_vigentes_con_su_capitulo_y_pagina():
    assert leer_paginas(PAGINAS) == [
        {
            "numero": "3 Bis",
            "titulo": "",
            "texto": "Artículo 3o. Bis.- Para efectos de esta Ley se entiende por:\n"
            "a) Hostigamiento, el ejercicio del poder, conforme al Artículo 123 Constitucional; y",
            "enlace": f"{FUENTE}#page=1",
        },
        {
            "numero": "58",
            "titulo": "Jornada de trabajo",
            "texto": "Artículo 58.- Jornada de trabajo es el tiempo durante el cual el trabajador está a disposición del"
            " patrón para prestar su trabajo.",
            "enlace": f"{FUENTE}#page=1",
        },
        {
            "numero": "59",
            "titulo": "Jornada de trabajo",
            "texto": "Artículo 59. A elección de las partes.\nTransitorio, página 2 del documento oficial: La duración de"
            " la jornada laboral a que se refiere el artículo 59 de la Ley se alcanzará de manera gradual: 2026 48 2027 46",
            "enlace": f"{FUENTE}#page=2",
        },
    ]


FECHAS = {"desde": date(2023, 1, 1), "hasta": date(2025, 12, 31)}


@pytest.mark.parametrize(
    "datos, total, reinstalacion",
    [
        # 3 meses (45.000) + 12 días x 3 años x 500 (18.000); aparte, 20 días x 3 años x 500.
        ({"salario_mensual": 15_000, **FECHAS}, "63,000.00", "30,000.00"),
        # 1.000 diarios superan el tope de 2 x 278,80: 90.000 + 36 x 557,60.
        ({"salario_mensual": 30_000, **FECHAS}, "110,073.60", "60,000.00"),
        # En la frontera el tope es 2 x 419,88: 90.000 + 36 x 839,76.
        ({"salario_mensual": 30_000, "frontera_norte": True, **FECHAS}, "120,231.36", "60,000.00"),
        # Medio año: 45.000 + 12 x 0,5 x 500.
        ({"salario_mensual": 15_000, "desde": date(2024, 7, 2), "hasta": date(2024 + 1, 1, 1)}, "48,", "5,"),
    ],
)
def test_montos(datos, total, reinstalacion):
    texto = calcular_indemnizacion(**datos)
    assert texto.startswith(f"Indemnización: ${total}")
    assert f"20 días por año: ${reinstalacion}" in texto


@pytest.mark.parametrize(
    "datos",
    [
        {"salario_mensual": 0, "anios": 1},
        {"salario_mensual": 9_000},
        {"salario_mensual": 9_000, "anios": 1, "meses": -2},
        {"salario_mensual": 9_000, "desde": date(2024, 1, 1)},
        {"salario_mensual": 9_000, "anios": 1, **FECHAS},
        {"salario_mensual": 9_000, "desde": date(2025, 6, 1), "hasta": date(2025, 1, 1)},
        {"salario_mensual": 9_000, "desde": date(2019, 1, 1), "hasta": date(2020, 1, 1)},
    ],
)
def test_rechaza_datos_que_no_puede_calcular(datos):
    with pytest.raises(ValueError):
        calcular_indemnizacion(**datos)
