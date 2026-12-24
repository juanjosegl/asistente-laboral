import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { preguntar, type Pais, type Paso, type Resultado } from "./api";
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
    "cuánto me deben si me echaron sin justa causa después de 3 años, con contrato indefinido y 2 millones de sueldo",
    "cuánto me pagan de más por trabajar un domingo",
    "si me pueden descontar un daño del sueldo sin mi permiso",
    "cuántos días me dan si se muere un familiar",
  ],
  mx: [
    "cuánto me toca si me despidieron sin causa después de 3 años ganando 15 mil al mes",
    "cuántos días de vacaciones me tocan el primer año",
    "cuándo me tienen que pagar el aguinaldo",
    "qué debe darme la empresa si hago teletrabajo",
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
  const cancelar = useRef<AbortController>(null);
  const ultima = useRef<HTMLElement>(null);
  const campo = useRef<HTMLTextAreaElement>(null);
  const actual = consultas.at(-1);
  const ocupado = !!actual && !actual.resultado && !actual.error;

  useEffect(() => () => cancelar.current?.abort(), []);
  useEffect(() => {
    // Con llaves: scrollIntoView devuelve una promesa en Chrome y React la tomaría como función de limpieza.
    ultima.current?.scrollIntoView({ block: "start", behavior: "smooth" });
  }, [actual?.id]);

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
    cancelar.current = new AbortController();
    const { signal } = cancelar.current;
    try {
      const resultado = await preguntar(
        { pais: pais.codigo, pregunta, historial },
        (paso) => cambiar((c) => ({ pasos: [...c.pasos, paso] })),
        signal,
      );
      cambiar(() => ({ resultado }));
    } catch (error) {
      if (!signal.aborted) cambiar(() => ({ error: (error as Error).message }));
    }
  }

  function reiniciar() {
    cancelar.current?.abort();
    setConsultas([]);
    setTexto("");
    requestAnimationFrame(() => campo.current?.focus());
  }

  const selector = (
    <select aria-label="País" value={pais.codigo} onChange={(e) => elegirPais(e.target.value)} disabled={ocupado}>
      {paises.map((p) => (
        <option key={p.codigo} value={p.codigo}>
          {p.nombre}
        </option>
      ))}
    </select>
  );
  const bolsillo = (
    <Bolsillo
      campo={campo}
      texto={texto}
      cambiar={setTexto}
      enviar={() => enviar(texto)}
      ocupado={ocupado}
      ejemplo={consultas.length ? "Sigue preguntando" : "cuántos días de vacaciones me tocan"}
    />
  );

  if (!consultas.length) {
    return (
      <main className="inicio">
        <div className="contenido">
          <h1>Trabajo en {selector} y quiero saber</h1>
          {bolsillo}
          <p className="aviso">
            Respondo con los artículos de la {nombreLey(pais)} al margen, para que puedas comprobarlo. No escribas nombres
            ni datos personales: Google puede usar las consultas para mejorar sus productos.
          </p>
          <ul className="ejemplos" aria-label="Preguntas de ejemplo">
            {EJEMPLOS[pais.codigo]?.map((ejemplo) => (
              <li key={ejemplo}>
                <button type="button" onClick={() => enviar(ejemplo)}>
                  {ejemplo}
                </button>
              </li>
            ))}
          </ul>
        </div>
      </main>
    );
  }

  return (
    <main className="conversacion">
      <div className="contenido">
        {consultas.map((c, i) => (
          <section key={c.id} className="consulta" ref={i === consultas.length - 1 ? ultima : undefined}>
            <h2>{c.pregunta}</h2>
            <p className="consulta-ley">
              {c.pais.ley}, {c.pais.nombre}
            </p>
            {!c.resultado && !c.error && <Pasos pasos={c.pasos} ley={c.pais.ley} />}
            {c.error && (
              <div className="nota-error" role="alert">
                <p>{c.error}</p>
                <button type="button" onClick={() => enviar(c.pregunta, consultas.slice(0, -1))} disabled={i !== consultas.length - 1}>
                  Volver a intentar
                </button>
              </div>
            )}
            {c.resultado &&
              (c.resultado.citas.length ? (
                <Respuesta resultado={c.resultado} />
              ) : (
                <SinRespaldo texto={c.resultado.respuesta} pais={c.pais} />
              ))}
          </section>
        ))}
      </div>
      <div className="barra">
        <div className="contenido">
          <div className="barra-pais">
            <span>Trabajo en {selector}</span>
            <button type="button" className="boton-texto" onClick={reiniciar}>
              Empezar de nuevo
            </button>
          </div>
          {bolsillo}
        </div>
      </div>
      <p className="visualmente-oculto" aria-live="polite">
        {actual?.resultado ? "Respuesta lista" : ""}
      </p>
    </main>
  );
}

function Bolsillo(props: {
  campo: React.RefObject<HTMLTextAreaElement | null>;
  texto: string;
  cambiar: (texto: string) => void;
  enviar: () => void;
  ocupado: boolean;
  ejemplo: string;
}) {
  function alEnviar(e: FormEvent) {
    e.preventDefault();
    props.enviar();
  }
  function alTeclear(e: KeyboardEvent) {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      props.enviar();
    }
  }
  return (
    <form className="bolsillo" onSubmit={alEnviar}>
      <textarea
        ref={props.campo}
        aria-label="Tu pregunta"
        rows={1}
        maxLength={600}
        value={props.texto}
        placeholder={props.ejemplo}
        onChange={(e) => props.cambiar(e.target.value)}
        onKeyDown={alTeclear}
      />
      <button type="submit" disabled={props.ocupado || props.texto.trim().length < 3}>
        Preguntar
      </button>
    </form>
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
    <div className="sin-respaldo">
      <p>{texto}</p>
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

const nombreLey = (pais: Pais) => (pais.ley.startsWith("Ley") ? pais.ley : `ley (${pais.ley})`);
