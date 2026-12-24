import resultados from "../../evals/resultados.json";
import type { Pais } from "./api";
import { fechaLarga } from "./PanelLey";

type Medida = { aciertos: number; total: number };
type Medicion = { fecha: string; primero: Medida; entre5: Medida; cita: Medida; monto: Medida; abstencion: Medida; fallos: string[] };

const FILAS: { clave: Exclude<keyof Medicion, "fecha" | "fallos">; nombre: string }[] = [
  { clave: "entre5", nombre: "La búsqueda trae el artículo correcto entre los 5 primeros" },
  { clave: "primero", nombre: "Lo trae en el primer lugar" },
  { clave: "cita", nombre: "La respuesta cita un artículo correcto" },
  { clave: "monto", nombre: "Da el monto exacto de la indemnización" },
  { clave: "abstencion", nombre: "Se abstiene cuando la ley no responde" },
];

const PASOS = [
  {
    titulo: "Busca en la ley de tu país",
    texto: "Compara el sentido de la pregunta con cada artículo vigente. Las leyes de otros países no entran en la búsqueda.",
  },
  {
    titulo: "Calcula si hay que calcular",
    texto: "La indemnización la obtiene una función con pruebas automáticas. El modelo solo entrega los datos y copia el total.",
  },
  {
    titulo: "Comprueba las citas",
    texto: "Si la respuesta cita un artículo que no se consultó, se corrige una vez.",
  },
  {
    titulo: "Responde o lo reconoce",
    texto: "Si no queda un artículo que lo respalde, no se muestra una respuesta inventada.",
  },
];

const TECNOLOGIAS = [
  { parte: "Agente", nombre: "LangGraph y Gemini" },
  { parte: "Búsqueda", nombre: "Embeddings en Postgres con pgvector" },
  { parte: "API", nombre: "Python y FastAPI, con respuestas en vivo" },
  { parte: "Interfaz", nombre: "React, TypeScript y Vite" },
  { parte: "Integración", nombre: "Servidor MCP para Claude y Cursor" },
  { parte: "Calidad", nombre: "Pruebas y evaluaciones con GitHub Actions" },
  { parte: "Publicación", nombre: "Docker en Render" },
];

export function ComoFunciona({ paises, repositorio }: { paises: Pais[]; repositorio: string }) {
  const mediciones = resultados as Record<string, Medicion>;
  const medidos = paises.filter((p) => mediciones[p.codigo]);

  return (
    <main className="como-funciona">
      <h1>Una respuesta solo vale si la ley la respalda</h1>
      <p className="entrada">Así trabaja el asistente cada vez que preguntas, y así se mide si lo hace bien.</p>

      <ol className="recorrido">
        {PASOS.map((paso) => (
          <li key={paso.titulo}>
            <h2>{paso.titulo}</h2>
            <p>{paso.texto}</p>
          </li>
        ))}
      </ol>

      <h2>Qué tan bien responde</h2>
      <p>Se mide con preguntas de respuesta conocida, escritas como habla la gente.</p>
        <div className="tabla">
          <table>
            <thead>
              <tr>
                <th scope="col">Qué se mide</th>
                {medidos.map((p) => (
                  <th scope="col" key={p.codigo}>
                    {p.nombre}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {FILAS.map(({ clave, nombre }) => (
                <tr key={clave}>
                  <th scope="row">{nombre}</th>
                  {medidos.map((p) => {
                    const { aciertos, total } = mediciones[p.codigo]![clave];
                    return (
                      <td key={p.codigo}>
                        <span className="medida" style={{ "--parte": aciertos / total } as React.CSSProperties}>
                          {aciertos} de {total}
                        </span>
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <h2>En qué falló</h2>
        {medidos.map((p) => {
          const { fallos, fecha } = mediciones[p.codigo]!;
          return (
            <section key={p.codigo}>
              <h3>
                {p.nombre}, medición del {fechaLarga(fecha)}
              </h3>
              {fallos.length ? (
                <ul>
                  {fallos.map((f) => (
                    <li key={f}>{f}</li>
                  ))}
                </ul>
              ) : (
                <p>No falló ningún caso del agente.</p>
              )}
            </section>
          );
        })}

        <p>
          Son pocas preguntas y también sirvieron para corregir el asistente, así que con preguntas nuevas puede fallar más.
          Se comprueba el artículo citado, no cada frase de la respuesta.
        </p>

        <h2>Leyes cargadas</h2>
        <ul>
          {paises.map((p) => (
            <li key={p.codigo}>
              <a href={p.fuente}>{p.ley}</a> de {p.nombre}: {p.articulos.toLocaleString("es-CO")} artículos vigentes,
              consultados el {fechaLarga(p.consultado)}.
            </li>
          ))}
        </ul>
        <h2>Con qué está hecho</h2>
        <dl className="tecnologias">
          {TECNOLOGIAS.map(({ parte, nombre }) => (
            <div key={parte}>
              <dt>{parte}</dt>
              <dd>{nombre}</dd>
            </div>
          ))}
        </dl>
        <a className="boton" href={repositorio}>
          Ver el código en GitHub
        </a>
    </main>
  );
}
