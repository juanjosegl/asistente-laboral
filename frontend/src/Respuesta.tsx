import { useEffect, useId, useRef, useState } from "react";
import Markdown from "react-markdown";
import type { Cita, Resultado } from "./api";
import { enlazarCitas, separarTotal } from "./citas";

export function Respuesta({ resultado }: { resultado: Resultado }) {
  const { citas } = resultado;
  const [abierta, setAbierta] = useState(citas[0]?.numero);
  const id = useId();
  const calculo = separarTotal(resultado.respuesta);

  function abrir(numero: string) {
    setAbierta(numero);
    // En pantallas angostas el artículo queda debajo de la respuesta: hay que llevar a la persona hasta él.
    requestAnimationFrame(() =>
      document.getElementById(`${id}-${numero}`)?.scrollIntoView({ block: "nearest", behavior: "smooth" }),
    );
  }

  return (
    <div className="respuesta">
      <div className="respuesta-texto">
        {calculo && <p className="total">{calculo.total}</p>}
        <Markdown
          components={{
            a: ({ href, children }) => {
              const numero = decodeURIComponent(href?.replace("#art-", "") ?? "");
              return (
                <button type="button" className="cita" aria-expanded={abierta === numero} onClick={() => abrir(numero)}>
                  {children}
                </button>
              );
            },
          }}
        >
          {enlazarCitas(calculo?.detalle ?? resultado.respuesta, citas)}
        </Markdown>
        <Copiar resultado={resultado} />
      </div>
      <aside className="margen" aria-label="Artículos citados">
        {citas.map((cita) => (
          <Articulo
            key={cita.numero}
            id={`${id}-${cita.numero}`}
            cita={cita}
            abierto={abierta === cita.numero}
            alternar={() => setAbierta(abierta === cita.numero ? undefined : cita.numero)}
          />
        ))}
      </aside>
    </div>
  );
}

function Articulo(props: { id: string; cita: Cita; abierto: boolean; alternar: () => void }) {
  const { id, cita, abierto, alternar } = props;
  const texto = useRef<HTMLDivElement>(null);
  const destacados = new Set(cita.destacado.split("\n"));
  const parrafos = cita.texto.split("\n");
  // Si todo el artículo coincidió, resaltarlo completo no ayuda a encontrar nada.
  const resaltar = parrafos.some((parrafo) => !destacados.has(parrafo));

  useEffect(() => {
    const marca = texto.current?.querySelector<HTMLElement>("mark");
    if (abierto && marca) texto.current!.scrollTop = marca.offsetTop - texto.current!.offsetTop - 12;
  }, [abierto]);

  return (
    <article id={id} className="articulo">
      <h3>
        <button type="button" aria-expanded={abierto} onClick={alternar}>
          <span className="articulo-numero">Artículo {cita.numero}</span>
          {cita.titulo && <span className="articulo-titulo">{enFrase(cita.titulo)}</span>}
        </button>
      </h3>
      {abierto && (
        <>
          <div className="articulo-texto" ref={texto} tabIndex={0} role="region" aria-label={`Texto del artículo ${cita.numero}`}>
            {parrafos.map((parrafo, i) => (
              <p key={i}>{resaltar && destacados.has(parrafo) ? <mark>{parrafo}</mark> : parrafo}</p>
            ))}
          </div>
          <a href={cita.enlace} target="_blank" rel="noreferrer">
            Ver en la fuente oficial
          </a>
        </>
      )}
    </article>
  );
}

function Copiar({ resultado }: { resultado: Resultado }) {
  const [estado, setEstado] = useState("Copiar respuesta");

  async function copiar() {
    const fuentes = resultado.citas.map((c) => `Artículo ${c.numero}: ${c.enlace}`).join("\n");
    const limpio = resultado.respuesta.replaceAll("**", "");
    try {
      await navigator.clipboard.writeText(`${limpio}\n\n${fuentes}`);
      setEstado("Respuesta copiada");
    } catch {
      setEstado("No se pudo copiar");
    }
    setTimeout(() => setEstado("Copiar respuesta"), 2000);
  }

  return (
    <button type="button" className="boton-texto" onClick={copiar} aria-live="polite">
      {estado}
    </button>
  );
}

/** Los títulos de la ley vienen en mayúsculas sostenidas. */
function enFrase(titulo: string): string {
  return titulo === titulo.toUpperCase() ? titulo.charAt(0) + titulo.slice(1).toLowerCase() : titulo;
}
