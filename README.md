# Asistente laboral

Agente de IA que responde preguntas sobre derecho laboral citando los artículos de la ley del país que elija el usuario.

> En construcción. No es asesoría legal.

## Estado

- [x] Lectura del Código Sustantivo del Trabajo de Colombia, artículo por artículo
- [x] Carga en Postgres con pgvector y búsqueda filtrada por país
- [x] Evaluación de la búsqueda
- [x] Agente con LangGraph: búsqueda, cálculo de indemnización y abstención
- [ ] Interfaz web y publicación
- [ ] México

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

## Resultados

Medidos el 24 de diciembre de 2026 con `gemini-3.5-flash-lite`.

**Búsqueda**, 44 preguntas en lenguaje cotidiano ([evals/colombia.jsonl](evals/colombia.jsonl)):

| Métrica | Resultado |
|---|---|
| Artículo correcto en primer lugar | 93% (41 de 44) |
| Artículo correcto entre los 5 primeros | 100% (44 de 44) |

**Agente**, 18 casos ([evals/colombia_agente.jsonl](evals/colombia_agente.jsonl)):

| Métrica | Resultado |
|---|---|
| Cita un artículo correcto | 7 de 7 |
| Da el monto exacto | 14 de 15 (5 casos, 3 veces cada uno) |
| Se abstiene si la ley no responde | 6 de 6 |

En el monto que faltó, el agente explicó bien la regla pero no dio la cifra.

Límites: son conjuntos pequeños, escritos por el autor del proyecto y usados también para corregir el agente, así que con preguntas nuevas el resultado puede ser menor. Se comprueba que el artículo citado sea el correcto, no cada frase de la respuesta.

## Decisiones

- **Los artículos largos se indexan por partes, pero se entregan completos.** El artículo 57 mezcla obligaciones, luto, votaciones y citas médicas: con un solo vector, "permiso para votar" lo dejaba en el puesto 23.
- **Las citas se verifican con código.** Si el agente cita un artículo que no obtuvo de sus herramientas, tiene una oportunidad de corregir; si insiste, se abstiene.
- **Los montos no los calcula el modelo.** Una función con pruebas aplica el artículo 64 y el modelo solo copia el total.
- **Solo se carga lo vigente.** Se descartan los artículos derogados y el texto que la fuente muestra tachado porque la Corte Constitucional lo declaró inexequible.
- **El país se filtra en SQL, no en el prompt.** El modelo nunca ve leyes de otro país.

## Uso

Requiere Python 3.12 o superior, una clave de [Google AI Studio](https://aistudio.google.com/apikey) y una base de datos de [Neon](https://neon.com). Ambas tienen plan gratuito.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # y completa las dos claves
python -m backend.ingesta co   # descarga y carga la ley
python -m backend.agente co "¿Cuántos días de vacaciones me tocan?"
python -m evals.evaluar co          # mide la búsqueda
python -m evals.evaluar_agente co   # mide el agente
pytest
```

## Fuente

[Código Sustantivo del Trabajo](https://cancilleria.gov.co/normograma/compilacion/docs/codigo_sustantivo_trabajo.htm), normograma de la Cancillería de Colombia.
