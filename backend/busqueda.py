"""Búsqueda semántica de artículos, siempre dentro de un solo país."""

from google import genai
from google.genai import types
from psycopg import Connection
from psycopg.rows import dict_row

MODELO = "gemini-embedding-2"
DIMENSIONES = 768
TAMANO_FRAGMENTO = 1200


def fragmentar(texto: str) -> list[str]:
    """Divide por párrafos los artículos largos, que tratan varios temas y si no se vuelven difíciles de encontrar."""
    fragmentos = [""]
    for parrafo in texto.split("\n"):
        if fragmentos[-1] and len(fragmentos[-1]) + len(parrafo) > TAMANO_FRAGMENTO:
            fragmentos.append("")
        fragmentos[-1] += parrafo + "\n"
    return [f.strip() for f in fragmentos]


def embeber(textos: list[str], intentos: int = 3) -> list[list[float]]:
    # El plan gratuito limita las solicitudes por minuto: se reintenta con espera creciente.
    reintentos = types.HttpRetryOptions(attempts=intentos, initial_delay=2)
    opciones = types.HttpOptions(timeout=20_000, retry_options=reintentos)
    with genai.Client(http_options=opciones) as cliente:
        respuesta = cliente.models.embed_content(
            model=MODELO,
            # Un Content por texto: con una lista de str este modelo devuelve un único vector combinado.
            contents=[types.Content(parts=[types.Part.from_text(text=t)]) for t in textos],
            config=types.EmbedContentConfig(output_dimensionality=DIMENSIONES),
        )
    vectores = [e.values for e in respuesta.embeddings]
    if len(vectores) != len(textos):
        raise RuntimeError(f"Se pidieron {len(textos)} vectores y llegaron {len(vectores)}")
    return vectores


def embeber_preguntas(preguntas: list[str]) -> list[list[float]]:
    return embeber([f"task: search result | query: {p}" for p in preguntas])


def buscar(conn: Connection, pais: str, pregunta: str, cantidad: int = 5) -> list[dict]:
    [vector] = embeber_preguntas([pregunta])
    return buscar_por_vector(conn, pais, vector, cantidad)


def buscar_por_vector(conn: Connection, pais: str, vector: list[float], cantidad: int) -> list[dict]:
    # shortcut: recorre todos los artículos del país, agregar índice HNSW al pasar de unos 50.000.
    with conn.cursor(row_factory=dict_row) as cur:
        return cur.execute(
            """
            SELECT * FROM (
                SELECT DISTINCT ON (numero)
                    numero, fragmento, titulo, texto, enlace, consultado,
                    embedding <=> %(vector)s::vector AS distancia
                FROM articulos WHERE pais = %(pais)s ORDER BY numero, distancia
            ) AS mejor_fragmento
            ORDER BY distancia LIMIT %(cantidad)s
            """,
            {"vector": str(vector), "pais": pais, "cantidad": cantidad},
        ).fetchall()
