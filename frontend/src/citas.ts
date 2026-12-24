import type { Cita } from "./api";

/** Convierte [art. 64] o [arts. 64, 65 y 3 Bis] en un enlace por cada artículo que llegó con la respuesta. */
export function enlazarCitas(texto: string, citas: Cita[]): string {
  const numeros = new Set(citas.map((cita) => cita.numero));
  return texto.replace(/\[(arts?\.[^\]]+)\]/gi, (_, grupo: string) =>
    grupo
      .split(/,|;|\sy\s/)
      .map((parte) => {
        const m = parte.match(/^\s*(?:arts?\.)?\s*(\d+)[oº]?\.?(-?[A-Z](?![a-záéíóú])|-\d+)?( (?:Bis|Ter|Qu[aá]ter))?/i);
        const numero = m && [m[1], m[2], m[3]].join("");
        return numero && numeros.has(numero) ? `[art. ${numero}](#art-${encodeURIComponent(numero)})` : "";
      })
      .filter(Boolean)
      .join(" "),
  );
}

/** La calculadora empieza por el total: se separa para mostrarlo en grande. */
export function separarTotal(texto: string): { total: string; detalle: string } | null {
  const m = texto.match(/^Indemnización: (\$[\d.,]*\d)\. ([\s\S]+)$/);
  return m ? { total: m[1]!, detalle: m[2]! } : null;
}

/** La página ya muestra el número y el título: se quitan del comienzo del texto para no repetirlos. */
export function sinEncabezado(parrafo: string, titulo: string): string {
  const resto = parrafo.replace(
    /^art[íi]culo \d+[oº]?(?:\.(?= (?:Bis|Ter)))?(?:-?[A-Z]\b|-\d+)?(?: (?:Bis|Ter|Qu[aá]ter)\b)?\s*\.-?\s*/i,
    "",
  );
  const repetido = titulo && resto.toLowerCase().startsWith(`${titulo.toLowerCase()}.`);
  return repetido ? resto.slice(titulo.length + 1).trim() : resto;
}
