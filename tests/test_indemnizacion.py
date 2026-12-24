from datetime import date

import pytest

from backend.paises.colombia import calcular_indemnizacion as calcular


@pytest.mark.parametrize(
    "datos, total",
    [
        # Hasta un año: 30 días fijos, aunque se haya trabajado menos.
        ({"salario_mensual": 1_800_000, "tipo_contrato": "indefinido", "meses": 6}, "1.800.000"),
        ({"salario_mensual": 1_800_000, "tipo_contrato": "indefinido", "anios": 1}, "1.800.000"),
        # 30 + 20 + 20 = 70 días.
        ({"salario_mensual": 2_000_000, "tipo_contrato": "indefinido", "anios": 3}, "4.666.667"),
        # Dos años y medio exactos: 30 + 20 + 10 = 60 días.
        (
            {
                "salario_mensual": 1_800_000,
                "tipo_contrato": "indefinido",
                "desde": date(2023, 1, 15),
                "hasta": date(2025, 7, 14),
            },
            "3.600.000",
        ),
        # Un peso menos de diez mínimos de 2025 (30 + 20 días) y justo diez (20 + 15 días).
        (
            {
                "salario_mensual": 14_234_999,
                "tipo_contrato": "indefinido",
                "desde": date(2023, 7, 1),
                "hasta": date(2025, 6, 30),
            },
            "23.724.998",
        ),
        (
            {
                "salario_mensual": 14_235_000,
                "tipo_contrato": "indefinido",
                "desde": date(2023, 7, 1),
                "hasta": date(2025, 6, 30),
            },
            "16.607.500",
        ),
        ({"salario_mensual": 1_500_000, "tipo_contrato": "fijo", "meses": 4}, "6.000.000"),
        ({"salario_mensual": 3_000_000, "tipo_contrato": "fijo", "dias": 10}, "1.000.000"),
        ({"salario_mensual": 3_000_000, "tipo_contrato": "obra", "dias": 10}, "1.500.000"),
        # Año sin mínimo cargado: un salario bajo no necesita conocerlo.
        (
            {
                "salario_mensual": 2_000_000,
                "tipo_contrato": "indefinido",
                "desde": date(2030, 1, 1),
                "hasta": date(2030, 12, 30),
            },
            "2.000.000",
        ),
    ],
)
def test_montos(datos, total):
    assert calcular(**datos).startswith(f"Indemnización: ${total}.")


@pytest.mark.parametrize(
    "datos",
    [
        {"salario_mensual": 0, "anios": 1},
        {"salario_mensual": 2_000_000},
        {"salario_mensual": 2_000_000, "anios": 2, "meses": -1},
        {"salario_mensual": 2_000_000, "desde": date(2024, 1, 1)},
        {"salario_mensual": 2_000_000, "desde": date(2025, 1, 1), "hasta": date(2024, 1, 1)},
        {"salario_mensual": 2_000_000, "anios": 1, "desde": date(2024, 1, 1), "hasta": date(2025, 1, 1)},
        {"salario_mensual": 2_000_000, "desde": date(1990, 1, 1), "hasta": date(2025, 1, 1)},
        {"salario_mensual": 90_000_000, "desde": date(2030, 1, 1), "hasta": date(2030, 6, 1)},
    ],
)
def test_rechaza_datos_que_no_puede_calcular(datos):
    with pytest.raises(ValueError):
        calcular(tipo_contrato="indefinido", **datos)
