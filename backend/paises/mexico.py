"""Ley Federal del Trabajo, según el PDF de la Cámara de Diputados de México."""

import io
import re
from bisect import bisect_right
from datetime import date, timedelta

NOMBRE = "México"
LEY = "Ley Federal del Trabajo"
FUENTE = "https://www.diputados.gob.mx/LeyesBiblio/pdf/LFT.pdf"
# El servidor oficial no responde fuera de algunas redes: se lee la última copia archivada del mismo PDF.
DESCARGA = f"https://web.archive.org/web/{date.today().year}id_/{FUENTE}"
MINIMO_ARTICULOS = 650
# shortcut: se omite el derecho procesal (685 en adelante), quitar el tope cuando la cuota diaria de embeddings alcance.
ULTIMO_ARTICULO = 684
# Solo lo supera el 513, por su tabla de enfermedades de trabajo.
TEXTO_MAXIMO = 15_000
ARTICULOS_INDEMNIZACION = ("48", "50", "162", "486")

# Salario mínimo diario: (general, Zona Libre de la Frontera Norte). Resoluciones de la CONASAMI en el DOF.
SALARIO_MINIMO = {2025: (278.80, 419.88), 2026: (315.04, 440.87), 2027: (348.12, 462.91)}

MEMBRETE = re.compile(r"\s*LEY FEDERAL DEL TRABAJO\s+CÁMARA DE DIPUTADOS.*?\d+ de \d+ *\n", re.DOTALL)
INICIO_ARTICULO = re.compile(
    r"^ *Art[íi]culo +(\d+)[oº]?(?:\.(?= (?:Bis|Ter)))?(-[A-Z]\b)?( (?:Bis|Ter|Qu[aá]ter)\b)?\s*\.", re.MULTILINE
)
ENCABEZADO = re.compile(
    r"^ *(?:T[IÍ]TULO|T[ií]tulo|CAP[IÍ]TULO|Cap[ií]tulo|SECCI[OÓ]N|Secci[oó]n) +\w+(?: +\w+)? *$", re.MULTILINE
)
NOTA_REFORMA = re.compile(r"^.*\bDOF \d\d-\d\d-\d{4}.*$", re.MULTILINE)
# La jornada de 40 horas se alcanza por etapas hasta 2030: sin este transitorio, los artículos 59 y 66 engañan.
GRADUAL = re.compile(
    r"La duración de la jornada \w+ a que se refiere el artículo (\d+) .*?(?=\n *(?:Tercero|Quinto)\.)", re.DOTALL
)
DEROGADO = re.compile(r"[\s.-]*\(?\s*Se deroga", re.IGNORECASE)


def leer(contenido: bytes) -> list[dict]:
    """Devuelve los artículos vigentes como {numero, titulo, texto, enlace}."""
    from pypdf import PdfReader  # solo se necesita al cargar la ley, no en el servidor

    articulos = leer_paginas([pagina.extract_text() for pagina in PdfReader(io.BytesIO(contenido)).pages])
    if sum("Transitorio" in a["texto"] for a in articulos if a["numero"] in ("59", "66")) != 2:
        raise ValueError("No se encontraron los transitorios de la jornada: revisa si cambió la ley")
    return articulos


def leer_paginas(paginas: list[str]) -> list[dict]:
    paginas = [MEMBRETE.sub("\n", pagina, count=1) for pagina in paginas]
    comienzos = [0]
    for pagina in paginas:
        comienzos.append(comienzos[-1] + len(pagina) + 1)
    todo = "\n".join(paginas)
    fin = re.search(r"^ *TRANSITORIOS *$|\Z", todo, re.MULTILINE).start()
    graduales = {
        g[1]: f"Transitorio, página {bisect_right(comienzos, g.start())} del documento oficial: {' '.join(g[0].split())}"
        for g in GRADUAL.finditer(todo, fin)
    }
    todo = todo[:fin]

    inicios = list(INICIO_ARTICULO.finditer(todo))
    articulos, vistos, capitulo = [], set(), ""
    for inicio, siguiente in zip(inicios, [*inicios[1:], None]):
        numero = "".join(parte or "" for parte in inicio.groups())
        if numero in vistos:
            raise ValueError(f"Artículo {numero} repetido")
        vistos.add(numero)
        if int(inicio[1]) > ULTIMO_ARTICULO:
            break
        bloque = todo[inicio.start() : siguiente.start() if siguiente else len(todo)]
        # Lo que sigue al primer encabezado ya es el título del próximo capítulo.
        encabezado = ENCABEZADO.search(bloque)
        cuerpo = bloque[: encabezado.start()] if encabezado else bloque
        if not DEROGADO.match(bloque, inicio.end() - inicio.start()):
            texto = _recortar(_parrafos(cuerpo))
            articulos.append(
                {
                    "numero": numero,
                    "titulo": capitulo,
                    "texto": f"{texto}\n{graduales[numero]}" if numero in graduales else texto,
                    "enlace": f"{FUENTE}#page={bisect_right(comienzos, inicio.start(1))}",
                }
            )
        if encabezado:
            capitulo = _nombre_capitulo(bloque[encabezado.start() :]) or capitulo
    return articulos


def _nombre_capitulo(texto: str) -> str:
    lineas = [" ".join(linea.split()) for linea in NOTA_REFORMA.sub("", ENCABEZADO.sub("|", texto)).split("\n")]
    return " ".join(linea for linea in " ".join(lineas).split("|")[-1].split())


def _recortar(texto: str) -> str:
    if len(texto) <= TEXTO_MAXIMO:
        return texto
    return texto[:3_000].rsplit("\n", 1)[0] + "\n[Texto recortado: la tabla completa está en el documento oficial.]"


def _parrafos(texto: str) -> str:
    parrafos: list[str] = []
    for parrafo in re.split(r"\n\s*\n", NOTA_REFORMA.sub("", texto)):
        parrafo = " ".join(parrafo.split())
        # Un cambio de página puede partir una frase: si el anterior no terminó, se unen.
        if parrafos and parrafo and not re.search(r"[.;:]$|[;,] [yo]$", parrafos[-1]):
            parrafos[-1] += f" {parrafo}"
        elif parrafo:
            parrafos.append(parrafo)
    return "\n".join(parrafos)


def calcular_indemnizacion(
    salario_mensual: float,
    anios: int = 0,
    meses: int = 0,
    dias: int = 0,
    desde: date | None = None,
    hasta: date | None = None,
    frontera_norte: bool = False,
) -> str:
    """Calcula en pesos mexicanos lo que corresponde por un despido injustificado (artículos 48, 50, 162 y 486).

    El tiempo TRABAJADO se indica con anios, meses y dias, o con las fechas desde y hasta (AAAA-MM-DD), nunca con ambos.
    Para trabajadores por tiempo indeterminado. frontera_norte solo es verdadero si el usuario dice que trabaja allí.
    No supongas el salario ni el tiempo: si el usuario no los dio, pídeselos.
    """
    if salario_mensual <= 0:
        raise ValueError("El salario debe ser mayor que cero.")
    if (desde is None) != (hasta is None):
        raise ValueError("Se necesitan las dos fechas, desde y hasta.")
    if desde and (anios or meses or dias):
        raise ValueError("Usa las fechas o la duración, no ambas.")
    if min(anios, meses, dias) < 0:
        raise ValueError("El tiempo debe ser mayor que cero.")
    antiguedad = _anios_entre(desde, hasta) if desde and hasta else anios + meses / 12 + dias / 365
    if antiguedad <= 0:
        raise ValueError("El tiempo debe ser mayor que cero.")
    anio = (hasta or date.today()).year
    if anio not in SALARIO_MINIMO:
        raise ValueError(f"No hay salario mínimo cargado para {anio}.")

    minimo = SALARIO_MINIMO[anio][frontera_norte]
    diario = salario_mensual / 30
    tres_meses = 3 * salario_mensual
    prima = 12 * antiguedad * min(max(diario, minimo), 2 * minimo)
    veinte_dias = 20 * antiguedad * diario
    return (
        f"Indemnización: ${tres_meses + prima:,.2f}. Suma tres meses de salario (${tres_meses:,.2f}) [art. 48] y prima de "
        f"antigüedad (${prima:,.2f}: 12 días por año [art. 162], con tope de dos salarios mínimos diarios [art. 486]). "
        f"Si el patrón queda eximido de reinstalar, se agregan 20 días por año: ${veinte_dias:,.2f} [art. 50]. "
        "Incluye la parte proporcional del último año. Debe usarse el salario integrado, con aguinaldo y otras "
        "prestaciones, y pueden sumarse salarios vencidos."
    )


def _anios_entre(desde: date, hasta: date) -> float:
    fin = hasta + timedelta(days=1)
    completos = fin.year - desde.year - ((fin.month, fin.day) < (desde.month, desde.day))
    dia = 28 if (desde.month, desde.day) == (2, 29) else desde.day
    return completos + (fin - date(desde.year + completos, desde.month, dia)).days / 365
