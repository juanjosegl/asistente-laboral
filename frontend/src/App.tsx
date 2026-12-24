import { useEffect, useState } from "react";
import { cargarPaises, type Pais } from "./api";
import { Calculadora } from "./Calculadora";
import { ComoFunciona } from "./ComoFunciona";
import { Preguntar } from "./Preguntar";

const REPOSITORIO = "https://github.com/juanjosegl/asistente-laboral";
const VISTAS = [
  { ruta: "", nombre: "Preguntar" },
  { ruta: "calculadora", nombre: "Calculadora" },
  { ruta: "como-funciona", nombre: "Cómo funciona" },
];

export function App() {
  const vista = useVista();
  const [paises, setPaises] = useState<Pais[]>([]);
  const [codigo, setCodigo] = useState(() => localStorage.getItem("pais") ?? "co");
  const [error, setError] = useState("");
  const pais = paises.find((p) => p.codigo === codigo) ?? paises[0];

  function cargar() {
    setError("");
    cargarPaises().then(setPaises, (e: Error) => setError(e.message));
  }
  useEffect(cargar, []);

  function elegirPais(nuevo: string) {
    setCodigo(nuevo);
    localStorage.setItem("pais", nuevo);
  }

  return (
    <div className="sitio" data-pais={pais?.codigo} data-partida={!!pais && !error && vista !== "como-funciona"}>
      <header className="cabecera">
        <a className="marca" href="#">
          <span className="libro" aria-hidden="true" />
          Asistente laboral
        </a>
        <nav aria-label="Secciones">
          {VISTAS.map((v) => (
            <a key={v.ruta} href={`#${v.ruta}`} aria-current={vista === v.ruta ? "page" : undefined}>
              {v.nombre}
            </a>
          ))}
        </nav>
      </header>
      {error ? (
        <main>
          <div className="nota nota-error" role="alert">
            <p>{error}</p>
            <button type="button" className="boton-texto" onClick={cargar}>
              Volver a intentar
            </button>
          </div>
        </main>
      ) : !pais ? (
        <main className="cargando" aria-busy="true">
          <span className="libro" aria-hidden="true" />
          <p>Abriendo los códigos. La primera visita del día puede tardar un minuto.</p>
        </main>
      ) : (
        <>
          {/* Se oculta en vez de desmontarse para no perder la conversación al cambiar de sección. */}
          <div className="vista" hidden={vista !== ""}>
            <Preguntar paises={paises} pais={pais} elegirPais={elegirPais} />
          </div>
          {vista === "calculadora" && (
            <Calculadora key={pais.codigo} paises={paises} pais={pais} elegirPais={elegirPais} />
          )}
          {vista === "como-funciona" && <ComoFunciona paises={paises} repositorio={REPOSITORIO} />}
        </>
      )}
    </div>
  );
}

function useVista(): string {
  const leer = () => {
    const ruta = location.hash.slice(1);
    return VISTAS.some((v) => v.ruta === ruta) ? ruta : "";
  };
  const [vista, setVista] = useState(leer);
  useEffect(() => {
    const alCambiar = () => {
      setVista(leer());
      scrollTo(0, 0);
    };
    addEventListener("hashchange", alCambiar);
    return () => removeEventListener("hashchange", alCambiar);
  }, []);
  return vista;
}
