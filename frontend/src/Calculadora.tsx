import { useEffect, useRef, useState, type FormEvent } from "react";
import { calcular, type Pais, type Resultado } from "./api";
import { ElegirPais } from "./ElegirPais";
import { PanelLey, type Lectura } from "./PanelLey";
import { Respuesta } from "./Respuesta";

const CONTRATOS = [
  { valor: "indefinido", nombre: "Indefinido" },
  { valor: "fijo", nombre: "Término fijo" },
  { valor: "obra", nombre: "Obra o labor" },
];

export function Calculadora(props: { paises: Pais[]; pais: Pais; elegirPais: (codigo: string) => void }) {
  const { paises, pais, elegirPais } = props;
  const [salario, setSalario] = useState("");
  const [contrato, setContrato] = useState("indefinido");
  const [desde, setDesde] = useState("");
  const [hasta, setHasta] = useState("");
  const [frontera, setFrontera] = useState(false);
  const [resultado, setResultado] = useState<Resultado>();
  const [lectura, setLectura] = useState<Lectura>();
  const [error, setError] = useState("");
  const [ocupado, setOcupado] = useState(false);

  const salida = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (resultado) salida.current?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [resultado]);

  const colombia = pais.codigo === "co";
  // En término fijo y obra se paga lo que faltaba, no lo trabajado.
  const pagaLoQueFaltaba = colombia && contrato !== "indefinido";
  const formato = new Intl.NumberFormat(colombia ? "es-CO" : "es-MX");

  function limpiar() {
    setError("");
    setResultado(undefined);
    setLectura(undefined);
  }

  async function enviar(e: FormEvent) {
    e.preventDefault();
    setOcupado(true);
    limpiar();
    try {
      const nuevo = await calcular(pais.codigo, {
        salario_mensual: Number(salario),
        desde: pagaLoQueFaltaba ? diaSiguiente(desde) : desde,
        hasta,
        ...(colombia ? { tipo_contrato: contrato } : { frontera_norte: frontera }),
      });
      setResultado(nuevo);
      const [primera] = nuevo.citas;
      if (primera) setLectura({ pais, citas: nuevo.citas, numero: primera.numero, tocado: false });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setOcupado(false);
    }
  }

  return (
    <>
      <main className="calculadora">
        <h1>Calcula tu indemnización</h1>
        <p className="entrada">
          Para despidos sin justa causa. Aplica la fórmula de la ley paso a paso, sin inteligencia artificial.
        </p>
        <form className="formulario" onSubmit={enviar} onChange={limpiar}>
          <ElegirPais paises={paises} pais={pais} elegir={elegirPais} />
          <label className="campo">
            <span>{colombia ? "Salario mensual" : "Salario mensual integrado"}</span>
            <input
              required
              inputMode="numeric"
              autoComplete="off"
              placeholder={formato.format(colombia ? 2_000_000 : 15_000)}
              value={salario && formato.format(Number(salario))}
              onChange={(e) => setSalario(e.target.value.replace(/\D/g, "").replace(/^0+/, "").slice(0, 10))}
            />
            {!colombia && <small>Con aguinaldo, prima vacacional y otras prestaciones.</small>}
          </label>
          {colombia && (
            <fieldset className="campo">
              <legend>Tipo de contrato</legend>
              <div className="opciones">
                {CONTRATOS.map((c) => (
                  <label key={c.valor}>
                    <input
                      type="radio"
                      name="contrato"
                      checked={contrato === c.valor}
                      onChange={() => setContrato(c.valor)}
                    />
                    <span>{c.nombre}</span>
                  </label>
                ))}
              </div>
            </fieldset>
          )}
          <label className="campo">
            <span>{pagaLoQueFaltaba ? "Último día trabajado" : "Primer día de trabajo"}</span>
            <input required type="date" value={desde} max={hasta} onChange={(e) => setDesde(e.target.value)} />
          </label>
          <label className="campo">
            <span>
              {!pagaLoQueFaltaba ? "Último día trabajado" : contrato === "fijo" ? "Fin del contrato" : "Fin previsto de la obra"}
            </span>
            <input required type="date" value={hasta} min={desde} onChange={(e) => setHasta(e.target.value)} />
          </label>
          {!colombia && (
            <label className="casilla">
              <input type="checkbox" checked={frontera} onChange={(e) => setFrontera(e.target.checked)} />
              <span>Trabajo en la Zona Libre de la Frontera Norte</span>
            </label>
          )}
          <button type="submit" className="boton" disabled={ocupado}>
            {ocupado ? "Calculando" : "Calcular"}
          </button>
        </form>
        {error && (
          <p className="nota nota-error" role="alert">
            {error}
          </p>
        )}
        <div aria-live="polite" ref={salida}>
          {resultado && (
            <Respuesta
              resultado={resultado}
              abierto={lectura?.numero}
              abrir={(numero) => setLectura({ pais, citas: resultado.citas, numero, tocado: true })}
            />
          )}
        </div>
      </main>
      <PanelLey pais={pais} lectura={lectura} cambiar={setLectura} />
    </>
  );
}

function diaSiguiente(fecha: string): string {
  const dia = new Date(`${fecha}T00:00:00Z`);
  dia.setUTCDate(dia.getUTCDate() + 1);
  return dia.toISOString().slice(0, 10);
}
