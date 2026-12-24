# Asistente laboral

Agente de IA que responde preguntas sobre derecho laboral de Colombia y México. Cada respuesta abre al lado el artículo de la ley en que se basa, y si la ley no responde, lo dice.

**[Probar el asistente](https://asistente-laboral.onrender.com)** (si nadie lo ha usado en un rato, tarda cerca de un minuto en despertar)

![Inicio: la pregunta a la izquierda y el artículo de la ley a la derecha](frontend/public/vista-previa.jpg)

![Una pregunta sobre despido con el monto calculado y el artículo 64 abierto al lado](docs/respuesta.jpg)

> Orienta, pero no es asesoría legal.
>
> México está en carga: su lectura, calculadora y preguntas de evaluación ya están listas, y sus mediciones se publicarán al terminar.

## Qué hace

- Responde en lenguaje cotidiano y cita artículos con enlace a la fuente oficial.
- Calcula la indemnización por despido con una función probada, no con el modelo.
- Recuerda la conversación: si falta el salario, lo pide y sigue.
- Muestra en vivo qué está buscando.
- Publica sus propias mediciones, con los fallos incluidos.
- Ofrece las mismas herramientas por MCP para usarlas desde Claude o Cursor.

## Cómo funciona

```mermaid
flowchart LR
    P[Pregunta] --> M[Modelo]
    M -->|necesita datos| H[buscar_articulos<br/>calcular_indemnizacion]
    H --> M
    M -->|responde| R{¿Citas válidas?}
    R -->|sí| S[Respuesta con enlaces]
    R -->|no, primera vez| M
    R -->|no, o sin respaldo| A[Se abstiene]
```

| Parte | Tecnología |
|---|---|
| Agente | LangGraph y Gemini (`gemini-3.5-flash-lite`) |
| Búsqueda | Embeddings de Gemini en Postgres con pgvector (Neon) |
| API | FastAPI, con respuestas transmitidas por SSE |
| Interfaz | React, TypeScript y Vite |
| Calidad | pytest, Vitest, evaluaciones propias y GitHub Actions |
| Publicación | Docker en Render |

Todo funciona con planes gratuitos.

## Resultados

Colombia, medido el 24 de diciembre de 2026 con preguntas en lenguaje cotidiano ([búsqueda](evals/co.jsonl), [agente](evals/co_agente.jsonl)):

| Qué se mide | Resultado |
|---|---|
| La búsqueda trae el artículo correcto entre los 5 primeros | 44 de 44 |
| Lo trae en el primer lugar | 41 de 44 |
| La respuesta cita un artículo correcto | 7 de 7 |
| Da el monto exacto | 14 de 15 (5 casos, 3 veces cada uno) |
| Se abstiene si la ley no responde | 6 de 6 |

En el monto que faltó, el agente explicó bien la regla pero no dio la cifra.

Límites: son conjuntos pequeños, escritos para este proyecto y usados también para corregir el agente, así que con preguntas nuevas el resultado puede ser menor. Se comprueba que el artículo citado sea el correcto, no cada frase de la respuesta.

## Decisiones

- **Los artículos largos se indexan por partes, pero se entregan completos.** El artículo 57 mezcla obligaciones, luto, votaciones y citas médicas: con un solo vector, "permiso para votar" lo dejaba en el puesto 23.
- **Las citas se verifican con código.** Si el agente cita un artículo que no obtuvo de sus herramientas, tiene una oportunidad de corregir; si insiste, se abstiene.
- **Los montos no los calcula el modelo.** Una función con pruebas aplica la fórmula de cada ley y el modelo solo copia el total.
- **Solo se carga lo vigente.** Se descartan los artículos derogados y el texto que la fuente muestra tachado porque la Corte Constitucional lo declaró inexequible.
- **El país se filtra en SQL, no en el prompt.** El modelo nunca ve leyes de otro país.
- **Los transitorios también cuentan.** La ley mexicana ya dice 40 horas semanales, pero un transitorio la aplica por etapas: 48 en 2026 y 46 en 2027. Ese texto se une al artículo para no citar bien y responder mal.
- **Las fechas no se inventan.** Si la pregunta no menciona una fecha, el código rechaza las que proponga el modelo. Antes calculaba 121 días donde eran 120.
- **Un límite agotado se explica.** El plan gratuito tiene cuota por minuto y por día. Hay límite por visitante, límite global y respuestas guardadas en memoria.

## Uso

Requiere Python 3.12 o superior, Node 24, una clave de [Google AI Studio](https://aistudio.google.com/apikey) y una base de datos de [Neon](https://neon.com).

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env   # y completa las dos claves
python -m backend.ingesta co   # descarga y carga la ley (también mx)
npm --prefix frontend ci
npm --prefix frontend run build
uvicorn backend.main:app       # abre http://localhost:8000
```

Para trabajar en la interfaz con recarga automática, deja la API corriendo y ejecuta `npm --prefix frontend run dev`.

```powershell
pytest
npm --prefix frontend test
python -m evals.evaluar co          # mide la búsqueda
python -m evals.evaluar_agente co   # mide el agente
```

La cuota gratuita permite unos 1.000 fragmentos al día. Si se agota durante la carga, el avance queda guardado y basta con repetir el comando al día siguiente.

### Servidor MCP

```json
{
  "mcpServers": {
    "asistente-laboral": {
      "command": "C:/ruta/asistente-laboral/.venv/Scripts/python.exe",
      "args": ["-m", "backend.servidor_mcp"],
      "env": { "PYTHONPATH": "C:/ruta/asistente-laboral" }
    }
  }
}
```

### Agregar un país

Crea un módulo en [backend/paises](backend/paises) con la lectura de la ley y la calculadora, regístralo en `PAISES`, agrega sus preguntas en `evals` y ejecuta la carga.

## Fuentes

- Colombia: [Código Sustantivo del Trabajo](https://cancilleria.gov.co/normograma/compilacion/docs/codigo_sustantivo_trabajo.htm), normograma de la Cancillería.
- México: [Ley Federal del Trabajo](https://www.diputados.gob.mx/LeyesBiblio/pdf/LFT.pdf), Cámara de Diputados. Se cargan los artículos 1 a 684; el derecho procesal queda por fuera.
