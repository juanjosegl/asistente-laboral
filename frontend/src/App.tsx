import { useEffect, useState } from "react";
import { cargarPaises, type Pais } from "./api";
import { Calculadora } from "./Calculadora";
import { Preguntar } from "./Preguntar";
import { Resultados } from "./Resultados";

const REPOSITORIO = "https://github.com/juanjosegl/asistente-laboral";
const VISTAS = [
  { ruta: "", nombre: "Preguntar" },
  { ruta: "calculadora", nombre: "Calculadora" },
  { ruta: "resultados", nombre: "Resultados" },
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
    <>
      <header className="cabecera">
        <div className="contenido">
          <a className="marca" href="#">
            Asistente laboral
          </a>
          <nav aria-label="Secciones">
            {VISTAS.map((v) => (
              <a key={v.ruta} href={`#${v.ruta}`} aria-current={vista === v.ruta ? "page" : undefined}>
                {v.nombre}
              </a>
            ))}
          </nav>
        </div>
      </header>
      {error ? (
        <main className="pagina">
          <div className="contenido">
            <div className="nota-error" role="alert">
              <p>{error}</p>
              <button type="button" onClick={cargar}>
                Volver a intentar
              </button>
            </div>
          </div>
        </main>
      ) : !pais ? (
        <main className="cargando" aria-busy="true">
          <p className="contenido">Abriendo las leyes</p>
        </main>
      ) : (
        <>
          {/* Se oculta en vez de desmontarse para no perder la conversación al cambiar de sección. */}
          <div hidden={vista !== ""}>
            <Preguntar paises={paises} pais={pais} elegirPais={elegirPais} />
          </div>
          {vista === "calculadora" && (
            <Calculadora key={pais.codigo} paises={paises} pais={pais} elegirPais={elegirPais} />
          )}
          {vista === "resultados" && <Resultados paises={paises} />}
        </>
      )}
      <footer className="pie">
        <div className="contenido">
          <p>Esta información orienta, pero no reemplaza la asesoría de un abogado.</p>
          <a href={REPOSITORIO}>Código en GitHub</a>
        </div>
      </footer>
    </>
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
