from backend.paises.colombia import FUENTE, leer

# Fragmentos con las mismas marcas que usa la página de la Cancillería.
PAGINA = """
<p class="centrado"><a class="bookmarkaj" name="Nivel002">TITULO I.</a></p>
<p><B><A name="46">ART&Iacute;CULO 46. <span class="i_aj">CONTRATOS A T&Eacute;RMINO FIJO.</span></A> </B>&lt;Art&iacute;culo
modificado por el art&iacute;culo <A href="ley_2466_2025.htm#6">6</A> de la Ley 2466 de 2025.&gt; Podr&aacute;n celebrarse.</p>
<p>Segundo p&aacute;rrafo.</p>
<div><a class="caja_vja_encabezado" href="#">Notas de Vigencia</a></div>
<p class="centrado">CAPITULO II.</p>
<p><a class="bookmarkaj" name="40">A</A>RT&Iacute;CULO 40. CARN&Eacute;. Los {empleadores} podr&aacute;n <S>o no</S> expedirlo.</p>
<p><a class="bookmarkaj" name="48">ARTICULO 48. CLAUSULA DE RESERVA.</A> &lt;Art&iacute;culo derogado por el Decreto 2351 de 1965&gt;</p>
<p><a class="bookmarkaj" name="360">ARTICULO 360. AFILIACION.</A> &lt;Art&iacute;culo INEXEQUIBLE&gt;</p>
<p><a class="bookmarkaj" name="273">ARTICULO 273. NOCION.</A> &lt;Art&iacute;culo derogado por La ley 100 de 1993.
El texto original es el siguiente:&gt; La continuidad.</p>
<p><a class="bookmarkaj" name="82">ARTICULO 82. CAPACIDAD.</A> &lt;Ver Notas del Editor - Derogatoria t&aacute;cita a partir
de la Ley 789 de 2002.&gt; Pueden celebrar contrato.</p>
<p><a class="bookmarkaj" name="236">ARTICULO 236. LICENCIA.</A> &lt;Art&iacute;culo CONDICIONALMENTE exequible&gt; Tiene derecho.</p>
<p><a class="bookmarkaj" name="63">ARTICULO 63. PREVIO AVISO.</A> &lt;Art&iacute;culo subrogado. Ver art&iacute;culo 62&gt;</p>
<p><a class="bookmarkaj" name="185-A">ARTICULO &lt;185-A&gt;. LABORES AGROPECUARIAS.</A> Trabajar&aacute;n.</p>
<p class="centrado">COMUNIQUESE Y PUBLIQUESE.</p>
<p>Pie de p&aacute;gina</p>
"""


def test_lee_solo_los_articulos_vigentes():
    articulos = {a["numero"]: a for a in leer(PAGINA.encode())}

    assert list(articulos) == ["46", "40", "236", "185-A"]
    assert articulos["46"] == {
        "numero": "46",
        "titulo": "CONTRATOS A TÉRMINO FIJO",
        "texto": "ARTÍCULO 46. CONTRATOS A TÉRMINO FIJO. <Artículo modificado por el artículo 6 de la Ley 2466 de 2025.>"
        " Podrán celebrarse.\nSegundo párrafo.",
        "enlace": FUENTE + "#46",
    }
    assert articulos["185-A"]["titulo"] == "LABORES AGROPECUARIAS"


def test_quita_el_texto_inexequible():
    [carne] = [a for a in leer(PAGINA.encode()) if a["numero"] == "40"]
    assert carne["texto"] == "ARTÍCULO 40. CARNÉ. Los empleadores podrán expedirlo."
