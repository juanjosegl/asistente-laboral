/** La misma pregunta en cada país: enseña qué hace el asistente antes de usarlo. */
const EJEMPLOS: Record<string, { numero: string; antes: string; clave: string; despues: string; simple: string }> = {
  co: {
    numero: "186",
    antes: "Los trabajadores que hubieren prestado sus servicios durante un año tienen derecho a ",
    clave: "quince (15) días hábiles consecutivos de vacaciones remuneradas",
    despues: ".",
    simple: "15 días hábiles pagados por cada año",
  },
  mx: {
    numero: "76",
    antes:
      "Las personas trabajadoras que tengan más de un año de servicios disfrutarán de un periodo anual de vacaciones pagadas, que ",
    clave: "en ningún caso podrá ser inferior a doce días laborables",
    despues: ", y que aumentará en dos días laborables, hasta llegar a veinte, por cada año subsecuente de servicios.",
    simple: "12 días laborables el primer año",
  },
};

export function Ejemplo({ pais, ley }: { pais: string; ley: string }) {
  const ejemplo = EJEMPLOS[pais];
  if (!ejemplo) return null;
  return (
    <div className="ejemplo">
      <p className="ejemplo-pregunta">¿Cuántos días de vacaciones me tocan?</p>
      <article className="pagina" key={pais}>
        <p className="pagina-ley">{ley}</p>
        <h2>Artículo {ejemplo.numero}</h2>
        <p className="pagina-texto">
          {ejemplo.antes}
          <mark>{ejemplo.clave}</mark>
          {ejemplo.despues}
        </p>
      </article>
      <p className="ejemplo-simple">{ejemplo.simple}</p>
    </div>
  );
}
