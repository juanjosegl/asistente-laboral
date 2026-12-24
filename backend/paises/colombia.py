"""Código Sustantivo del Trabajo, según el normograma de la Cancillería de Colombia."""

import re
from datetime import date, timedelta
from html.parser import HTMLParser
from typing import Literal

NOMBRE = "Colombia"
LEY = "Código Sustantivo del Trabajo"
FUENTE = "https://cancilleria.gov.co/normograma/compilacion/docs/codigo_sustantivo_trabajo.htm"
DESCARGA = FUENTE
# Si se leen menos artículos vigentes, la página cambió de formato y no se debe cargar.
MINIMO_ARTICULOS = 380
ARTICULOS_INDEMNIZACION = ("64",)

# Decretos 2613 de 2022, 2292 de 2023, 1572 de 2024 y 1469 de 2025.
SALARIO_MINIMO = {2023: 1_160_000, 2024: 1_300_000, 2025: 1_423_500, 2026: 1_750_905}

ENCABEZADO = re.compile(r"ART[IÍ]CULOS?\.?\s*(?:<?\d+(?:-?[A-Z0-9]+)?>?\s*[o.]*)?\s*([^<\n]*?)\s*(?:\.|<|\n|$)")
NOTAS_INICIALES = re.compile(r"(?:\s*<[^<>]*>[\s.]*)+")
SIN_VIGENCIA = re.compile(
    r"<(?:Artículo |Seguro colectivo )?derogado"
    r"|derógado tácitamente|derogatoria tácita"
    r"|<Artículo INEXEQUIBLE"
    r"|El texto original es el siguiente",
    re.IGNORECASE,
)


def leer(contenido: bytes) -> list[dict]:
    """Devuelve los artículos vigentes como {numero, titulo, texto, enlace}."""
    lector = _Lector()
    lector.feed(contenido.decode("utf-8").partition("COMUNIQUESE Y PUBLIQUESE")[0])
    articulos = []
    for numero, partes in lector.articulos.items():
        lineas = (" ".join(linea.split()) for linea in "".join(partes).split("\n"))
        texto = "\n".join(linea for linea in lineas if linea)
        encabezado = ENCABEZADO.match(texto)
        if not encabezado:
            raise ValueError(f"Artículo {numero} sin encabezado reconocible: {texto[:80]!r}")
        cuerpo = texto[encabezado.end(1):].lstrip(". \n")
        if _vigente(cuerpo):
            enlace = f"{FUENTE}#{numero}"
            articulos.append({"numero": numero, "titulo": encabezado[1], "texto": texto, "enlace": enlace})
    return articulos


def _vigente(cuerpo: str) -> bool:
    notas = NOTAS_INICIALES.match(cuerpo)
    if not notas:
        return bool(cuerpo)
    return notas.end() < len(cuerpo) and not SIN_VIGENCIA.search(notas[0])


def calcular_indemnizacion(
    salario_mensual: int,
    tipo_contrato: Literal["indefinido", "fijo", "obra"],
    anios: int = 0,
    meses: int = 0,
    dias: int = 0,
    desde: date | None = None,
    hasta: date | None = None,
) -> str:
    """Calcula en pesos colombianos la indemnización por despido sin justa causa (artículo 64).

    El tiempo se indica con anios, meses y dias, o con las fechas desde y hasta (AAAA-MM-DD), nunca con ambos.
    - tipo_contrato "indefinido": el tiempo TRABAJADO, del ingreso al despido.
    - tipo_contrato "fijo" u "obra": el tiempo que FALTABA, del despido al final pactado.
    No supongas el salario, el tipo de contrato ni el tiempo: si el usuario no los dio, pídeselos.
    """
    if salario_mensual <= 0:
        raise ValueError("El salario debe ser mayor que cero.")
    if (desde is None) != (hasta is None):
        raise ValueError("Se necesitan las dos fechas, desde y hasta.")
    # Año laboral de 360 días, con meses de 30.
    tiempo = anios * 360 + meses * 30 + dias
    if desde and hasta:
        if tiempo:
            raise ValueError("Usa las fechas o la duración, no ambas.")
        tiempo = (hasta.year - desde.year) * 360 + (hasta.month - desde.month) * 30
        tiempo += min(hasta.day, 30) - min(desde.day, 30) + 1
    if tiempo <= 0 or min(anios, meses, dias) < 0:
        raise ValueError("El tiempo debe ser mayor que cero.")

    if tipo_contrato == "indefinido":
        despido = hasta or date.today()
        ingreso = desde or despido - timedelta(days=tiempo * 365.25 / 360)
        if ingreso <= date(1992, 12, 27):
            raise ValueError("Con diez años de servicio al 27 de diciembre de 2002 aplica otra tabla, no disponible.")
        basicos, adicionales = (20, 15) if _gana_diez_minimos(salario_mensual, despido.year) else (30, 20)
        dias_salario = basicos + adicionales * max(tiempo - 360, 0) / 360
        regla = f"{basicos} días por el primer año y {adicionales} por cada año siguiente, proporcional por fracción"
    elif tipo_contrato == "fijo":
        dias_salario = tiempo
        regla = "los salarios del tiempo que faltaba para terminar el contrato"
    else:
        dias_salario = max(tiempo, 15)
        regla = "los salarios del tiempo que faltaba para terminar la obra, mínimo 15 días"

    total = f"{round(salario_mensual * dias_salario / 30):,}".replace(",", ".")
    equivale = f"{dias_salario:.2f}".rstrip("0").rstrip(".").replace(".", ",")
    return f"Indemnización: ${total}. Equivale a {equivale} días de salario: {regla} [art. 64]."


def _gana_diez_minimos(salario: int, anio: int) -> bool:
    conocidos = [a for a in SALARIO_MINIMO if a <= anio]
    if not conocidos:
        raise ValueError(f"No hay salario mínimo cargado para {anio}.")
    ultimo = max(conocidos)
    supera = salario >= 10 * SALARIO_MINIMO[ultimo]
    # El mínimo sube cada año: quien no llega a diez del último conocido tampoco llega a diez del actual.
    if supera and ultimo != anio:
        raise ValueError(f"Falta el salario mínimo de {anio} para saber qué tabla aplica a este salario.")
    return supera


class _Lector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.articulos: dict[str, list[str]] = {}
        self.partes: list[str] | None = None
        self.omitir: str | None = None

    def handle_starttag(self, tag, attrs):
        if self.omitir:
            return
        attrs = dict(attrs)
        clase = attrs.get("class") or ""
        nombre = attrs.get("name") or ""
        if tag == "a" and re.fullmatch(r"\d+(-?[A-Z0-9]+)?", nombre):
            if nombre in self.articulos:
                raise ValueError(f"Artículo {nombre} repetido")
            self.partes = self.articulos[nombre] = []
        # El texto tachado fue declarado inexequible: ya no es ley.
        # Lo centrado son títulos de capítulo y las cajas, botones de notas.
        elif tag == "s" or (tag == "p" and clase == "centrado") or (tag == "a" and clase.startswith("caja_vja")):
            self.omitir = tag

    def handle_endtag(self, tag):
        if tag == self.omitir:
            self.omitir = None
        elif tag == "p" and self.partes is not None:
            self.partes.append("\n")

    def handle_data(self, data):
        if self.partes is not None and not self.omitir:
            # La fuente encierra entre llaves los términos actualizados: {empleadores}.
            self.partes.append(re.sub(r"[\n{}]", lambda m: " " if m[0] == "\n" else "", data))
