import { useEffect, useRef, useState } from "react";
import { preguntar, type Pais, type Paso, type Resultado } from "./api";
import { Ejemplo } from "./Ejemplo";
import { ElegirPais } from "./ElegirPais";
import { PanelLey, type Lectura } from "./PanelLey";
import { Respuesta } from "./Respuesta";

type Consulta = {
  id: number;
  pais: Pais;
  pregunta: string;
  pasos: Paso[];
  resultado?: Resultado;
  error?: string;
};

const EJEMPLOS: Record<string, string[]> = {
  co: [
    "Me echaron sin justa causa después de 3 años, con contrato indefinido y 2 millones de sueldo. ¿Cuánto me deben?",
    "¿Cuánto me pagan de más por trabajar un domingo?",
    "¿Me pueden descontar un daño del sueldo sin mi permiso?",
    "¿Cuántos días me dan si se muere un familiar?",
  ],
  mx: [
    "Me despidieron sin causa después de 3 años ganando 15 mil al mes. ¿Cuánto me toca?",
    "¿Cuántas horas a la semana puedo trabajar?",
    "¿Cuándo me tienen que pagar el aguinaldo?",
    "¿Qué debe darme la empresa si hago teletrabajo?",
  ],
};

const AYUDA: Record<string, { nombre: string; enlace: string }> = {
  co: { nombre: "el Ministerio del Trabajo", enlace: "https://www.mintrabajo.gov.co" },
  mx: { nombre: "la Procuraduría Federal de la Defensa del Trabajo", enlace: "https://www.gob.mx/profedet" },
};

const TURNOS_RECORDADOS = 3;

export function Preguntar(props: { paises: Pais[]; pais: Pais; elegirPais: (codigo: string) => void }) {
  const { paises, pais, elegirPais } = props;
  const [consultas, setConsultas] = useState<Consulta[]>([]);
  const [texto, setTexto] = useState("");
  const [lectura, setLectura] = useState<Lectura>();
  const cancelar = useRef<AbortController>(null);
  const ultima = useRef<HTMLElement>(null);
  const campo = useRef<HTMLTextAreaElement>(null);
  const actual = consultas.at(-1);
  const ocupado = !!actual && !actual.resultado && !actual.error;

  useEffect(() => () => cancelar.current?.abort(), []);
  useEffect(() => {
    // Con llaves: scrollIntoView devuelve una promesa en Chrome y React la tomaría como función de limpieza.
    ultima.current?.scrollIntoView({ block: "start", behavior: "smooth" });
  }, [actual?.id, ocupado]);

  async function enviar(pregunta: string, anteriores = consultas) {
    pregunta = pregunta.trim();
    if (pregunta.length < 3 || ocupado) return;
    const id = Date.now();
    const cambiar = (cambio: (c: Consulta) => Partial<Consulta>) =>
      setConsultas((todas) => todas.map((c) => (c.id === id ? { ...c, ...cambio(c) } : c)));

    // Solo se recuerda la conversación del mismo país.
    const corte = anteriores.findLastIndex((c) => c.pais.codigo !== pais.codigo) + 1;
    const historial = anteriores
      .slice(corte)
      .filter((c) => c.resultado)
      .slice(-TURNOS_RECORDADOS)
      .map((c) => ({ pregunta: c.pregunta, respuesta: c.resultado!.respuesta }));

    setConsultas([...anteriores, { id, pais, pregunta, pasos: [] }]);
    setTexto("");
    setLectura(undefined);
    cancelar.current = new AbortController();
    const { signal } = cancelar.current;
    try {
      const resultado = await preguntar(
        { pais: pais.codigo, pregunta, historial },
        (paso) => cambiar((c) => ({ pasos: [...c.pasos, paso] })),
        signal,
      );
      cambiar(() => ({ resultado }));
      const [primera] = resultado.citas;
      if (primera) setLectura({ pais, citas: resultado.citas, numero: primera.numero, tocado: false });
    } catch (error) {
      if (!signal.aborted) cambiar(() => ({ error: (error as Error).message }));
    }
  }

  function reiniciar() {
    cancelar.current?.abort();
    setConsultas([]);
    setLectura(undefined);
    setTexto("");
    requestAnimationFrame(() => campo.current?.focus());
  }

  const redactor = (
    <form
      className="redactor"
      onSubmit={(e) => {
        e.preventDefault();
        enviar(texto);
      }}
    >
      <textarea
        ref={campo}
        aria-label="Tu pregunta"
        rows={1}
        maxLength={600}
        value={texto}
        placeholder={consultas.length ? "Sigue preguntando" : "Cuéntame qué pasó o qué quieres saber"}
        onChange={(e) => setTexto(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
            e.preventDefault();
            enviar(texto);
          }
        }}
      />
      <div className="redactor-pie">
        <ElegirPais paises={paises} pais={pais} elegir={elegirPais} bloqueado={ocupado} />
        <button type="submit" className="boton enviar" disabled={ocupado || texto.trim().length < 3}>
          <span>Preguntar</span>
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12 20V5M5.5 11.5 12 5l6.5 6.5" />
          </svg>
        </button>
      </div>
    </form>
  );

  if (!consultas.length) {
    return (
      <>
        <main className="inicio">
          <h1>Pregunta por tus derechos en el trabajo</h1>
          <p className="entrada">Te respondo con palabras simples y te muestro el artículo de la ley que lo dice.</p>
          {redactor}
          <p className="aviso">
            No escribas nombres ni datos personales: Google puede usar las consultas para mejorar sus productos.
          </p>
          <h2>Para empezar</h2>
          <ul className="sugerencias">
            {EJEMPLOS[pais.codigo]?.map((ejemplo) => (
              <li key={ejemplo}>
                <button type="button" onClick={() => enviar(ejemplo)}>
                  {ejemplo}
                </button>
              </li>
            ))}
          </ul>
        </main>
        <PanelLey pais={pais} cambiar={setLectura}>
          <Ejemplo pais={pais.codigo} ley={pais.ley} />
        </PanelLey>
      </>
    );
  }

  return (
    <>
      <main className="conversacion">
        <div className="consultas">
          {consultas.map((c, i) => (
            <section key={c.id} ref={i === consultas.length - 1 ? ultima : undefined} data-pais={c.pais.codigo}>
              <h2 className="pregunta">{c.pregunta}</h2>
              {!c.resultado && !c.error && <Pasos pasos={c.pasos} ley={c.pais.ley} />}
              {c.error && (
                <div className="nota nota-error" role="alert">
                  <p>{c.error}</p>
                  {i === consultas.length - 1 && (
                    <button type="button" className="boton-texto" onClick={() => enviar(c.pregunta, consultas.slice(0, -1))}>
                      Volver a intentar
                    </button>
                  )}
                </div>
              )}
              {c.resultado &&
                (c.resultado.citas.length ? (
                  <Respuesta
                    resultado={c.resultado}
                    abierto={lectura?.citas === c.resultado.citas ? lectura.numero : undefined}
                    abrir={(numero) =>
                      setLectura({ pais: c.pais, citas: c.resultado!.citas, numero, tocado: true })
                    }
                  />
                ) : (
                  <SinRespaldo texto={c.resultado.respuesta} pais={c.pais} />
                ))}
            </section>
          ))}
        </div>
        <div className="barra">
          {redactor}
          <p>
            Orienta, pero no reemplaza a un abogado.{" "}
            <button type="button" className="boton-texto" onClick={reiniciar}>
              Empezar de nuevo
            </button>
          </p>
        </div>
        <p className="visualmente-oculto" aria-live="polite">
          {actual?.resultado ? "Respuesta lista" : ""}
        </p>
      </main>
      <PanelLey pais={pais} lectura={lectura} cambiar={setLectura} />
    </>
  );
}

function Pasos({ pasos, ley }: { pasos: Paso[]; ley: string }) {
  const lineas = ["Leyendo tu pregunta", ...pasos.map((p) => describir(p, ley))];
  return (
    <ol className="pasos" aria-live="polite">
      {lineas.map((linea, i) => (
        <li key={i} data-activo={i === lineas.length - 1}>
          {linea}
        </li>
      ))}
    </ol>
  );
}

function describir(paso: Paso, ley: string): string {
  return paso.accion === "calcular" ? "Calculando la indemnización" : `Buscando “${paso.detalle}” en ${ley}`;
}

function SinRespaldo({ texto, pais }: { texto: string; pais: Pais }) {
  const ayuda = AYUDA[pais.codigo];
  return (
    <div className="nota">
      <p>
        <strong>{texto}</strong>
      </p>
      <p>
        Prefiero decírtelo antes que inventar una respuesta. Prueba a preguntarlo con otras palabras
        {ayuda && (
          <>
            {" "}
            o consulta con <a href={ayuda.enlace}>{ayuda.nombre}</a>, que orienta gratis
          </>
        )}
        .
      </p>
    </div>
  );
}
