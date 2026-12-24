import { useEffect, useRef, type ReactNode } from "react";
import type { Cita, Pais } from "./api";
import { sinEncabezado } from "./citas";

/** Lo que está abierto en el libro. `tocado` indica que la persona pidió verlo: en celular se abre encima. */
export type Lectura = { pais: Pais; citas: Cita[]; numero: string; tocado: boolean };

const ANGOSTO = "(max-width: 60rem)";

type Props = { pais: Pais; lectura?: Lectura; cambiar: (lectura: Lectura) => void; children?: ReactNode };

/** El código laboral abierto en el artículo citado. Sin lectura muestra la portada, o lo que reciba dentro. */
export function PanelLey({ pais, lectura, cambiar, children }: Props) {
  const hoja = useRef<HTMLDialogElement>(null);
  const tocado = !!lectura?.tocado;

  useEffect(() => {
    if (tocado && matchMedia(ANGOSTO).matches) hoja.current?.showModal();
  }, [tocado]);

  if (!lectura) {
    return (
      <aside className="ley" data-pais={pais.codigo} aria-label="La ley">
        {children ?? <Portada pais={pais} />}
      </aside>
    );
  }
  const paginas = <Paginas lectura={lectura} cambiar={cambiar} />;
  return (
    <>
      <aside className="ley ley-lectura" data-pais={lectura.pais.codigo} aria-label="Artículos citados">
        {paginas}
      </aside>
      <dialog
        ref={hoja}
        className="hoja"
        data-pais={lectura.pais.codigo}
        aria-label="Artículos citados"
        onClose={() => cambiar({ ...lectura, tocado: false })}
        onClick={(e) => e.target === e.currentTarget && e.currentTarget.close()}
      >
        <div className="hoja-contenido">
          <button type="button" className="hoja-cerrar" onClick={() => hoja.current?.close()}>
            Volver a la respuesta
          </button>
          {tocado && paginas}
        </div>
      </dialog>
    </>
  );
}

function Portada({ pais }: { pais: Pais }) {
  return (
    <div className="portada">
      <p className="portada-ley">{pais.ley}</p>
      <p>{pais.nombre}</p>
      <p className="portada-pie">{pais.articulos.toLocaleString("es-CO")} artículos vigentes</p>
    </div>
  );
}

function Paginas({ lectura, cambiar }: { lectura: Lectura; cambiar: (lectura: Lectura) => void }) {
  const { citas, numero, pais } = lectura;
  const cita = citas.find((c) => c.numero === numero) ?? citas[0]!;
  return (
    <div className="paginas">
      {citas.length > 1 && (
        <div className="separadores">
          {citas.map((c) => (
            <button
              key={c.numero}
              type="button"
              aria-pressed={c.numero === cita.numero}
              onClick={() => cambiar({ ...lectura, numero: c.numero })}
            >
              Art. {c.numero}
            </button>
          ))}
        </div>
      )}
      <Pagina key={`${pais.codigo}-${cita.numero}`} cita={cita} ley={pais.ley} />
    </div>
  );
}

function Pagina({ cita, ley }: { cita: Cita; ley: string }) {
  const texto = useRef<HTMLDivElement>(null);
  const destacados = new Set(cita.destacado.split("\n"));
  const originales = cita.texto.split("\n");
  // Si todo el artículo coincidió, resaltarlo completo no ayuda a encontrar nada.
  const resaltar = originales.some((parrafo) => !destacados.has(parrafo));
  const parrafos = originales
    .map((original, i) => ({
      texto: i === 0 ? sinEncabezado(original, cita.titulo) : original,
      marcado: resaltar && destacados.has(original),
    }))
    .filter((parrafo) => parrafo.texto);

  useEffect(() => {
    const marca = texto.current?.querySelector("mark");
    if (marca) texto.current!.scrollTop = marca.offsetTop - texto.current!.offsetTop - 24;
  }, []);

  return (
    <article className="pagina">
      <p className="pagina-ley">{ley}</p>
      <h2>Artículo {cita.numero}</h2>
      {cita.titulo && <p className="pagina-titulo">{enFrase(cita.titulo)}</p>}
      <div className="pagina-texto" ref={texto} tabIndex={0} role="region" aria-label={`Texto del artículo ${cita.numero}`}>
        {parrafos.map((parrafo, i) => (
          <p key={i}>{parrafo.marcado ? <mark>{parrafo.texto}</mark> : parrafo.texto}</p>
        ))}
      </div>
      <p className="pagina-pie">
        <a href={cita.enlace} target="_blank" rel="noreferrer">
          Ver en la fuente oficial
        </a>
        <span>Consultado el {fechaLarga(cita.consultado)}</span>
      </p>
    </article>
  );
}

/** Los títulos de la ley vienen en mayúsculas sostenidas. */
export function enFrase(titulo: string): string {
  return titulo === titulo.toUpperCase() ? titulo.charAt(0) + titulo.slice(1).toLowerCase() : titulo;
}

export const fechaLarga = (fecha: string) =>
  new Date(`${fecha}T12:00:00`).toLocaleDateString("es-CO", { day: "numeric", month: "long", year: "numeric" });
