import { useId } from "react";
import type { Pais } from "./api";

type Props = { paises: Pais[]; pais: Pais; elegir: (codigo: string) => void; bloqueado?: boolean };

/** Cada país es un libro con su propio color de cubierta. */
export function ElegirPais({ paises, pais, elegir, bloqueado }: Props) {
  const nombre = useId();
  return (
    <fieldset className="paises" disabled={bloqueado}>
      <legend className="visualmente-oculto">País</legend>
      {paises.map((p) => (
        <label key={p.codigo} data-pais={p.codigo}>
          <input
            type="radio"
            name={nombre}
            checked={p.codigo === pais.codigo}
            onChange={() => elegir(p.codigo)}
          />
          <span className="libro" aria-hidden="true" />
          {p.nombre}
        </label>
      ))}
    </fieldset>
  );
}
