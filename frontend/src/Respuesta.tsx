import { useState } from "react";
import Markdown from "react-markdown";
import type { Resultado } from "./api";
import { enlazarCitas, separarTotal } from "./citas";
import { enFrase } from "./PanelLey";

type Props = { resultado: Resultado; abierto?: string; abrir: (numero: string) => void };

export function Respuesta({ resultado, abierto, abrir }: Props) {
  const { citas } = resultado;
  const calculo = separarTotal(resultado.respuesta);

  return (
    <div className="respuesta">
      {calculo && <p className="total">{calculo.total}</p>}
      <Markdown
        components={{
          a: ({ href, children }) => {
            const numero = decodeURIComponent(href?.replace("#art-", "") ?? "");
            return (
              <button type="button" className="cita" aria-pressed={abierto === numero} onClick={() => abrir(numero)}>
                {children}
              </button>
            );
          },
        }}
      >
        {enlazarCitas(calculo?.detalle ?? resultado.respuesta, citas)}
      </Markdown>
      <ul className="fuentes" aria-label="Artículos citados">
        {citas.map((cita) => (
          <li key={cita.numero}>
            <button type="button" aria-pressed={abierto === cita.numero} onClick={() => abrir(cita.numero)}>
              <strong>Artículo {cita.numero}</strong>
              {cita.titulo && <span>{enFrase(cita.titulo)}</span>}
            </button>
          </li>
        ))}
      </ul>
      <Copiar resultado={resultado} />
    </div>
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
