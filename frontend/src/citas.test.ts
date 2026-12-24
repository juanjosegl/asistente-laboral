import { expect, test } from "vitest";
import { separarEventos, type Cita } from "./api";
import { enlazarCitas, separarTotal, sinEncabezado } from "./citas";

const citas = ["64", "167A", "3 Bis", "185-A"].map((numero) => ({ numero }) as Cita);

test("enlaza cada artículo citado que llegó con la respuesta", () => {
  expect(enlazarCitas("Sí [art. 64, parágrafo 2].", citas)).toBe("Sí [art. 64](#art-64).");
  expect(enlazarCitas("[arts. 167A, 185-A y 3o. Bis]", citas)).toBe(
    "[art. 167A](#art-167A) [art. 185-A](#art-185-A) [art. 3 Bis](#art-3%20Bis)",
  );
  expect(enlazarCitas("Nada [art. 999].", citas)).toBe("Nada .");
});

test("separa el total de la calculadora en los dos formatos de moneda", () => {
  expect(separarTotal("Indemnización: $4.666.667. Equivale a 70 días.")).toEqual({
    total: "$4.666.667",
    detalle: "Equivale a 70 días.",
  });
  expect(separarTotal("Indemnización: $63,000.00. Suma tres meses.")?.total).toBe("$63,000.00");
  expect(separarTotal("Son 15 días [art. 186].")).toBeNull();
});

test("espera a que el evento llegue completo", () => {
  const { eventos, resto } = separarEventos('data: {"tipo":"error","mensaje":"x"}\n\ndata: {"ti');
  expect(eventos).toEqual([{ tipo: "error", mensaje: "x" }]);
  expect(resto).toBe('data: {"ti');
});

test("quita del texto el número y el título que la página ya muestra", () => {
  expect(sinEncabezado("ARTICULO 186. DURACION.", "DURACION")).toBe("");
  expect(sinEncabezado("Artículo 3o. Bis.- Para efectos de esta Ley", "")).toBe("Para efectos de esta Ley");
  expect(sinEncabezado("Artículo 330-E.- En modalidad", "Teletrabajo")).toBe("En modalidad");
  expect(sinEncabezado("El artículo 5. aplica", "")).toBe("El artículo 5. aplica");
});
