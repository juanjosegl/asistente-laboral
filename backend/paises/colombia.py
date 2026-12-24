"""Código Sustantivo del Trabajo, según el normograma de la Cancillería de Colombia."""

import re
from html.parser import HTMLParser

NOMBRE = "Colombia"
LEY = "Código Sustantivo del Trabajo"
FUENTE = "https://cancilleria.gov.co/normograma/compilacion/docs/codigo_sustantivo_trabajo.htm"
# Si se leen menos artículos vigentes, la página cambió de formato y no se debe cargar.
MINIMO_ARTICULOS = 380

ENCABEZADO = re.compile(r"ART[IÍ]CULOS?\.?\s*(?:<?\d+(?:-?[A-Z0-9]+)?>?\s*[o.]*)?\s*([^<\n]*?)\s*(?:\.|<|\n|$)")
NOTAS_INICIALES = re.compile(r"(?:\s*<[^<>]*>[\s.]*)+")
SIN_VIGENCIA = re.compile(
    r"<(?:Artículo |Seguro colectivo )?derogado"
    r"|derógado tácitamente|derogatoria tácita"
    r"|<Artículo INEXEQUIBLE"
    r"|El texto original es el siguiente",
    re.IGNORECASE,
)


def enlace(numero: str) -> str:
    return f"{FUENTE}#{numero}"


def leer(html: str) -> list[dict]:
    """Devuelve los artículos vigentes como {numero, titulo, texto}."""
    lector = _Lector()
    lector.feed(html.partition("COMUNIQUESE Y PUBLIQUESE")[0])
    articulos = []
    for numero, partes in lector.articulos.items():
        lineas = (" ".join(linea.split()) for linea in "".join(partes).split("\n"))
        texto = "\n".join(linea for linea in lineas if linea)
        encabezado = ENCABEZADO.match(texto)
        if not encabezado:
            raise ValueError(f"Artículo {numero} sin encabezado reconocible: {texto[:80]!r}")
        cuerpo = texto[encabezado.end(1):].lstrip(". \n")
        if _vigente(cuerpo):
            articulos.append({"numero": numero, "titulo": encabezado[1], "texto": texto})
    return articulos


def _vigente(cuerpo: str) -> bool:
    notas = NOTAS_INICIALES.match(cuerpo)
    if not notas:
        return bool(cuerpo)
    return notas.end() < len(cuerpo) and not SIN_VIGENCIA.search(notas[0])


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
