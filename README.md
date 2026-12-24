# Asistente laboral

Agente de IA que responde preguntas sobre derecho laboral citando los artículos de la ley del país que elija el usuario.

> En construcción. No es asesoría legal.

## Estado

- [x] Lectura del Código Sustantivo del Trabajo de Colombia, artículo por artículo
- [x] Carga en Postgres con pgvector y búsqueda filtrada por país
- [ ] Evaluación de la búsqueda
- [ ] Agente con LangGraph: búsqueda, cálculo de indemnización y abstención
- [ ] Interfaz web y publicación
- [ ] México

## Decisiones

- **Un artículo es un fragmento.** Así cada resultado se puede citar tal cual y enlazar a la fuente oficial.
- **Solo se carga lo vigente.** Se descartan los artículos derogados y el texto que la fuente muestra tachado porque la Corte Constitucional lo declaró inexequible.
- **El país se filtra en SQL, no en el prompt.** El modelo nunca ve leyes de otro país.

## Uso

Requiere Python 3.12 o superior, una clave de [Google AI Studio](https://aistudio.google.com/apikey) y una base de datos de [Neon](https://neon.com). Ambas tienen plan gratuito.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # y completa las dos claves
python -m backend.ingesta co
pytest
```

## Fuente

[Código Sustantivo del Trabajo](https://cancilleria.gov.co/normograma/compilacion/docs/codigo_sustantivo_trabajo.htm), normograma de la Cancillería de Colombia.
