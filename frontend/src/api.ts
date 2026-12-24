export type Pais = {
  codigo: string;
  nombre: string;
  ley: string;
  fuente: string;
  articulos: number;
  consultado: string;
};

export type Cita = {
  numero: string;
  titulo: string;
  texto: string;
  destacado: string;
  enlace: string;
  consultado: string;
};

export type Resultado = { respuesta: string; citas: Cita[] };
export type Paso = { accion: "buscar" | "calcular"; detalle: string };
export type Turno = { pregunta: string; respuesta: string };

type Evento =
  | ({ tipo: "paso" } & Paso)
  | ({ tipo: "respuesta" } & Resultado)
  | { tipo: "error"; mensaje: string };

const SIN_CONEXION = "No hay conexión con el servidor. Revisa tu internet y vuelve a intentarlo.";

async function pedir(ruta: string, cuerpo?: object, señal?: AbortSignal): Promise<Response> {
  const respuesta = await fetch(ruta, {
    method: cuerpo ? "POST" : "GET",
    headers: cuerpo && { "Content-Type": "application/json" },
    body: cuerpo && JSON.stringify(cuerpo),
    signal: señal,
  }).catch((error: unknown) => {
    if (señal?.aborted) throw error;
    throw new Error(SIN_CONEXION);
  });
  if (!respuesta.ok) {
    const { detail } = await respuesta.json().catch(() => ({ detail: null }));
    throw new Error(typeof detail === "string" ? detail : "No se pudo completar la consulta. Vuelve a intentarlo.");
  }
  return respuesta;
}

export const cargarPaises = async (): Promise<Pais[]> => (await pedir("/api/paises")).json();

export const calcular = async (pais: string, datos: object): Promise<Resultado> =>
  (await pedir("/api/calcular", { pais, datos })).json();

/** Separa los eventos completos de lo que todavía falta por llegar. */
export function separarEventos(recibido: string): { eventos: Evento[]; resto: string } {
  const partes = recibido.split("\n\n");
  const resto = partes.pop() ?? "";
  return { eventos: partes.map((parte) => JSON.parse(parte.replace(/^data: /, ""))), resto };
}

export async function preguntar(
  consulta: { pais: string; pregunta: string; historial: Turno[] },
  alAvanzar: (paso: Paso) => void,
  señal: AbortSignal,
): Promise<Resultado> {
  const respuesta = await pedir("/api/preguntar", consulta, señal);
  const lector = respuesta.body!.pipeThrough(new TextDecoderStream()).getReader();
  let pendiente = "";
  for (;;) {
    const { done, value } = await lector.read();
    if (done) throw new Error("La respuesta se cortó antes de terminar. Vuelve a intentarlo.");
    const { eventos, resto } = separarEventos(pendiente + value);
    pendiente = resto;
    for (const evento of eventos) {
      if (evento.tipo === "paso") alAvanzar(evento);
      else if (evento.tipo === "error") throw new Error(evento.mensaje);
      else return evento;
    }
  }
}
