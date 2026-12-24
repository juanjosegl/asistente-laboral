import resultados from "../../evals/resultados.json";
import type { Pais } from "./api";

type Medida = { aciertos: number; total: number };
type Medicion = { fecha: string; primero: Medida; entre5: Medida; cita: Medida; monto: Medida; abstencion: Medida; fallos: string[] };

const FILAS: { clave: Exclude<keyof Medicion, "fecha" | "fallos">; nombre: string }[] = [
  { clave: "entre5", nombre: "La búsqueda trae el artículo correcto entre los 5 primeros" },
  { clave: "primero", nombre: "Lo trae en el primer lugar" },
  { clave: "cita", nombre: "La respuesta cita un artículo correcto" },
  { clave: "monto", nombre: "Da el monto exacto de la indemnización" },
  { clave: "abstencion", nombre: "Se abstiene cuando la ley no responde" },
];

export function Resultados({ paises }: { paises: Pais[] }) {
  const mediciones = resultados as Record<string, Medicion>;
  const medidos = paises.filter((p) => mediciones[p.codigo]);

  return (
    <main className="pagina">
      <div className="contenido">
        <h1>Qué tan bien responde</h1>
        <p className="entrada">
          Cada versión se mide con preguntas de respuesta conocida, escritas como habla la gente. Aquí están los aciertos y
          también los fallos.
        </p>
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

        <h2>Cómo se controla una respuesta</h2>
        <ul>
          <li>La búsqueda solo recorre la ley del país elegido. El filtro está en la base de datos, no en el modelo.</li>
          <li>Si el modelo cita un artículo que no consultó, se le pide corregir. Si insiste, no se muestra la respuesta.</li>
          <li>Los montos los calcula una función con pruebas automáticas. El modelo no hace cuentas.</li>
        </ul>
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
      </div>
    </main>
  );
}

const fechaLarga = (fecha: string) =>
  new Date(`${fecha}T12:00:00`).toLocaleDateString("es-CO", { day: "numeric", month: "long", year: "numeric" });
