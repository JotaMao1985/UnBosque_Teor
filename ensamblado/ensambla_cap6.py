#!/usr/bin/env python3
"""Ensambla sitio/muestreo/capitulo-6-probabilidades-desiguales.html desde la
plantilla, los módulos escritos aparte y las cadenas de código ya ejecutadas.

Mismo mecanismo que ensambla_cap5.py. Este capítulo es NUEVO: cubre las
semanas 12-13, que el material viejo no tocaba.
"""
import html as html_mod
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pie_referencias  # noqa: E402

# Se ejecuta desde la raíz del repositorio (la carpeta Muestreo/).
RAIZ = Path(__file__).resolve().parent.parent
PLANTILLA = RAIZ / "plantilla" / "plantilla-capitulo-muestreo.html"
DESTINO = RAIZ / "sitio" / "muestreo" / "capitulo-6-probabilidades-desiguales.html"


def corta(texto, inicio, fin, que):
    """Devuelve (antes, despues) partiendo por dos anclas. Aborta si no están."""
    i = texto.find(inicio)
    if i < 0:
        sys.exit(f"ABORTA: no encuentro el ancla de inicio de {que}")
    j = texto.find(fin, i)
    if j < 0:
        sys.exit(f"ABORTA: no encuentro el ancla de fin de {que}")
    return texto[:i], texto[j:]


def bloques_de(ruta):
    """Parte una cadena ejecutable en sus bloques, por los marcadores.

    El marcador vive DENTRO de una llamada `cat("\\n###BLOQUE-X###\\n")`, así que
    al partir por él cada cuerpo queda con la cola de esa llamada al principio
    (`\\n")`) y la cabeza de la siguiente al final (`cat("\\n`). Las dos se
    quitan por líneas: si quedaran, el bloque publicado no compilaría.
    """
    texto = ruta.read_text(encoding="utf-8")
    partes = re.split(r'###BLOQUE-([A-Za-z0-9]+)###', texto)
    out = {}
    cola = re.compile(r'^\\n"\)$')
    cabeza = re.compile(r'^(cat|print)\("\\n$')
    for i in range(1, len(partes) - 1, 2):
        lineas = partes[i + 1].split("\n")
        while lineas and (cola.match(lineas[0].strip()) or not lineas[0].strip()):
            lineas.pop(0)
        while lineas and (cabeza.match(lineas[-1].strip()) or not lineas[-1].strip()):
            lineas.pop()
        cuerpo = "\n".join(lineas)
        if not cuerpo.strip():
            sys.exit(f"ABORTA: el bloque {partes[i]} quedó vacío al recortarlo")
        if '###BLOQUE' in cuerpo or 'cat("\\n' in cuerpo or 'print("\\n' in cuerpo:
            sys.exit(f"ABORTA: el bloque {partes[i]} conserva restos del marcador")
        out[partes[i]] = cuerpo
    return out


def main():
    html = PLANTILLA.read_text(encoding="utf-8")

    # ---------------------------------------------------------------- cabecera
    reemplazos = [
        ('content="Plantilla base para los capítulos del material de Muestreo Estadístico '
         '(Universidad El Bosque): cajas, código R/Python en pestañas, simuladores con Chart.js, '
         'autoevaluación y ejercicios guiados."',
         'content="Capítulo 6 del material de Muestreo Estadístico (Universidad El Bosque): '
         'muestreo con probabilidades desiguales, estimador de Hansen-Hurwitz y de '
         'Horvitz-Thompson, diseños PPT y de Poisson, varianza de Sen-Yates-Grundy, diseños '
         'autoponderados y muestreo por importancia, con simuladores y código en R y Python."'),
        ('<meta name="keywords" content="muestreo estadístico, muestreo probabilístico, '
         'Horvitz-Thompson, probabilidades de inclusión, estratificado, conglomerados, PPT, survey, '
         'R, Python, UnBosque">',
         '<meta name="keywords" content="probabilidades desiguales, PPT, PPS, Hansen-Hurwitz, '
         'Horvitz-Thompson, Sen-Yates-Grundy, muestreo de Poisson, metodo de Lahiri, metodo '
         'acumulativo, inclusion forzosa, diseno autoponderado, muestreo por importancia, active '
         'learning, survey, sampling, R, Python, Lohr, Gutiérrez, UnBosque">'),
        ('<title>Plantilla de capítulo — Muestreo Estadístico</title>',
         '<title>Capítulo 6 · Probabilidades desiguales — Muestreo Estadístico</title>'),
        # Tailwind (CDN) inyecta su preflight después de este <style> y, con la
        # misma especificidad, gana: `p { margin: 0 }` pega los párrafos seguidos
        # y `h3 { font-size: inherit }` deja los subtítulos como texto normal. La
        # prosa del cap. 6 va en párrafos cortos con subtítulos (T7.104), así que
        # se restituyen aquí, solo para los hijos directos del módulo, sin tocar
        # la plantilla que comparten los demás capítulos.
        # El preflight también quita número, viñeta y sangría a las listas (los
        # pasos de los algoritmos parecían párrafos sueltos) y el margen de los
        # párrafos dentro de las cajas (T7.107). Esas dos reglas van con
        # especificidad (0,0,2): ganan al preflight (0,0,1) y pierden ante
        # cualquier clase o estilo en línea, como las de la plantilla. Además,
        # el `display: flex` de los h3 de la plantilla hace de cada trozo de
        # texto y cada fórmula un ítem aparte, que a 375 px se parten en
        # columnas; y las piezas absolutas de KaTeX escapaban del recorte de las
        # tablas y ensanchaban la página.
        # La caja plegable «Para profundizar» de los módulos 5 y 7 (T7.109) lleva
        # su propio estilo: la de la plantilla, `details`, es para las pistas.
        # Para proyectar (T7.110): la tabla-ranking, el diagrama y la etiqueta del
        # quiz tenían letra de 10 a 11 px, y las áreas de trazado de los gráficos
        # medían unos 150 px de alto (la altura en línea de cada módulo se pisa con
        # !important). La prosa de una caja de fórmula salía en Fira Code y
        # centrada. Y una fórmula en bloque que no cabe a 375 px se cortaba en el
        # borde sin aviso: simuladores.js marca cuáles desbordan y por qué lado
        # siguen, y aquí se desvanecen por ese lado.
        ('  </style>',
         '    .animate-fade-in > p {\n'
         '      margin-bottom: 1rem;\n'
         '    }\n\n'
         '    body :where(.definition, .note, .warning, .formula, .ejercicio-guiado, .ejercicio-solucion) p {\n'
         '      margin-bottom: 0.75rem;\n'
         '    }\n\n'
         '    body :where(.animate-fade-in) ul,\n'
         '    body :where(.animate-fade-in) ol {\n'
         '      margin-left: 1.5rem;\n'
         '      margin-bottom: 1.5rem;\n'
         '    }\n\n'
         '    body :where(.animate-fade-in) ul {\n'
         '      list-style-type: disc;\n'
         '    }\n\n'
         '    body :where(.animate-fade-in) ol {\n'
         '      list-style-type: decimal;\n'
         '    }\n\n'
         '    .animate-fade-in > h3 {\n'
         '      display: block;\n'
         '      font-size: 1.25rem;\n'
         '      font-weight: 700;\n'
         '      margin-top: 2rem;\n'
         '      margin-bottom: 1rem;\n'
         '    }\n\n'
         '    .animate-fade-in > h3::before {\n'
         '      vertical-align: -0.3rem;\n'
         '      margin-right: 0.5rem;\n'
         '    }\n\n'
         '    .animate-fade-in table {\n'
         '      position: relative;\n'
         '    }\n\n'
         '    details.profundizar {\n'
         '      padding: 0;\n'
         '      margin: 2rem 0;\n'
         '      background: #f8fafc;\n'
         '      border: 1px solid #cbd5e1;\n'
         '      border-left: 4px solid #012820;\n'
         '      border-radius: 0.5rem;\n'
         '    }\n\n'
         '    details.profundizar > summary {\n'
         '      padding: 0.85rem 1rem;\n'
         '      font-weight: 700;\n'
         '      color: #012820;\n'
         '    }\n\n'
         '    details.profundizar[open] > summary {\n'
         '      border-bottom: 1px solid #e2e8f0;\n'
         '    }\n\n'
         '    .profundizar-cuerpo {\n'
         '      padding: 1rem 1.25rem 0.25rem;\n'
         '    }\n\n'
         '    .profundizar-cuerpo > p {\n'
         '      margin-bottom: 1rem;\n'
         '    }\n\n'
         '    .profundizar-cuerpo > h4 {\n'
         '      font-size: 1.1rem;\n'
         '      font-weight: 700;\n'
         '      color: #012820;\n'
         '      margin: 1.5rem 0 0.75rem;\n'
         '    }\n\n'
         '    .glosario-panel td code {\n'
         '      white-space: normal;\n'
         '      overflow-wrap: anywhere;\n'
         '    }\n\n'
         '    .tabla-ranking table {\n'
         '      font-size: 0.875rem;\n'
         '    }\n\n'
         '    .tabla-ranking thead th,\n'
         '    .tabla-ranking caption {\n'
         '      font-size: 0.8125rem;\n'
         '    }\n\n'
         '    .tabla-ranking-titulo,\n'
         '    .tabla-ranking-flecha,\n'
         '    .quiz-tipo {\n'
         '      font-size: 0.75rem;\n'
         '    }\n\n'
         '    .diagrama-diseno-unidad,\n'
         '    .diagrama-diseno-cifra,\n'
         '    .diagrama-diseno-formula .rotulo,\n'
         '    .diagrama-diseno-acumulado .rotulo {\n'
         '      font-size: 0.8125rem;\n'
         '    }\n\n'
         '    .simulador .grafico-wrapper {\n'
         '      height: 300px !important;\n'
         '    }\n\n'
         '    @media (min-width: 1024px) {\n'
         '      .simulador .grafico-wrapper {\n'
         '        height: 360px !important;\n'
         '      }\n'
         '    }\n\n'
         '    .formula p:not(.formula-titulo) {\n'
         "      font-family: 'Montserrat', 'Helvetica Neue', Helvetica, Arial, sans-serif;\n"
         '      text-align: left;\n'
         '    }\n\n'
         '    .katex-display.desborda {\n'
         '      -webkit-mask-image: linear-gradient(to right, #000 calc(100% - 2.5rem), transparent);\n'
         '      mask-image: linear-gradient(to right, #000 calc(100% - 2.5rem), transparent);\n'
         '    }\n\n'
         '    .katex-display.desborda.en-medio {\n'
         '      -webkit-mask-image: linear-gradient(to right, transparent, #000 2.5rem, #000 calc(100% - 2.5rem), transparent);\n'
         '      mask-image: linear-gradient(to right, transparent, #000 2.5rem, #000 calc(100% - 2.5rem), transparent);\n'
         '    }\n\n'
         '    .katex-display.desborda.al-final {\n'
         '      -webkit-mask-image: linear-gradient(to left, #000 calc(100% - 2.5rem), transparent);\n'
         '      mask-image: linear-gradient(to left, #000 calc(100% - 2.5rem), transparent);\n'
         '    }\n'
         '  </style>'),
        # La tabla-ranking formatea con toLocaleString('es-CO'), que escribe
        # «457.576» en un capítulo que escribe «457 576»: aquí usa fmtNum, el
        # formato de simuladores.js (T7.110), sin tocar la plantilla común.
        ("        return Number(valor).toLocaleString('es-CO', {\n"
         "          minimumFractionDigits: d, maximumFractionDigits: d\n"
         "        }) + (columna.sufijo || '');",
         "        return fmtNum(Number(valor), d) + (columna.sufijo || '');"),
        ('<p class="text-xs text-white/70 font-medium tracking-wide" style="margin:0; text-align:left;">PLANTILLA BASE •\n'
         '              4 MÓDULOS DE DEMOSTRACIÓN • UNBOSQUE</p>',
         '<p class="text-xs text-white/70 font-medium tracking-wide" style="margin:0; text-align:left;">CAPÍTULO 6 •\n'
         '              PROBABILIDADES DESIGUALES • SEMANAS 12–13 • UNBOSQUE</p>'),
        ('<p class="text-xs mt-1 text-white/60" style="text-align:center;">Plantilla de capítulo • UnBosque 2026\n        </p>',
         '<p class="text-xs mt-1 text-white/60" style="text-align:center;">Muestreo Estadístico • Capítulo 6 • UnBosque 2026-II\n        </p>'),
        ('<i class="fas fa-layer-group text-xl text-white" aria-hidden="true"></i>',
         '<i class="fas fa-scale-unbalanced text-xl text-white" aria-hidden="true"></i>'),
    ]
    for viejo, nuevo in reemplazos:
        if viejo not in html:
            sys.exit(f"ABORTA: no encuentro en la plantilla el texto:\n{viejo[:110]}...")
        html = html.replace(viejo, nuevo, 1)

    # Componentes que este capítulo necesita de la plantilla.
    for marca, quien in [(".glosario-notacion {", "el CSS del glosario"),
                         (".arbol-error {", "el CSS del árbol del error"),
                         (".diagrama-diseno {", "el CSS del diagrama de diseño"),
                         ("const GLOSARIOS", "el motor del glosario"),
                         ("const ARBOLES_ERROR", "el motor del árbol del error"),
                         ("const DIAGRAMAS_DISENO", "el motor del diagrama de diseño"),
                         ("iniciarDiagramasDiseno();", "la llamada al diagrama en loadModule")]:
        if marca not in html:
            sys.exit(f"ABORTA: la plantilla no trae {quien}. Ejecuta antes "
                     f"ensamblado/retropropaga_diagrama_diseno.py")

    # ---------------------------------------------------------------- módulos
    modulos = "".join((RAIZ / "ensamblado" / "modulos" / "cap6" / f).read_text(encoding="utf-8")
                      for f in ["modulos_1_3.html", "modulos_4_6.html",
                                "modulos_7_9.html", "modulos_10_11.html"])
    antes, despues = corta(
        html,
        "  <!-- ============================================================ -->\n  <!-- MÓDULO 1 · Cajas y tipografía",
        "\n  <script>\n    // ================================================================\n    // Configuración del capítulo",
        "los templates de los módulos")
    html = antes + modulos + despues

    # El pie de referencias propio del capítulo, si ya se generó (si no, queda el de la plantilla).
    html = pie_referencias.aplica(html, RAIZ / "ensamblado" / "modulos" / "cap6")

    # ---------------------------------------------------------------- courseData + datos
    datos = json.loads((RAIZ / "precalculo" / "salidas" / "cap6_datos.json").read_text(encoding="utf-8"))
    course = """    const courseData = {
      title: "Probabilidades desiguales",
      modules: [
        { id: 1, title: "¿Por qué probabilidades desiguales?", shortTitle: "Por qué", duration: "25 min" },
        { id: 2, title: "El estimador de Hansen–Hurwitz", shortTitle: "Hansen–Hurwitz", duration: "25 min" },
        { id: 3, title: "Cómo se sortea: acumulativo y Lahiri", shortTitle: "Selección", duration: "22 min" },
        { id: 4, title: "Sin reemplazo: Horvitz–Thompson otra vez", shortTitle: "HT sin reemplazo", duration: "25 min" },
        { id: 5, title: "El diseño πPT y cuándo gana", shortTitle: "πPT", duration: "45 min" },
        { id: 6, title: "El diseño de Poisson", shortTitle: "Poisson", duration: "25 min" },
        { id: 7, title: "Estimar la varianza del HT", shortTitle: "Varianza del HT", duration: "35 min" },
        { id: 8, title: "Cuándo el HT se comporta mal", shortTitle: "El elefante", duration: "22 min" },
        { id: 9, title: "PPT en dos etapas", shortTitle: "Dos etapas", duration: "25 min" },
        { id: 10, title: "Importancia y active learning", shortTitle: "Importancia", duration: "22 min" },
        { id: 11, title: "Autoevaluación y ejercicios guiados", shortTitle: "Autoevaluación", duration: "60 min" }
      ]
    };

    // ================================================================
    // Datos del capítulo, generados por precalculo/genera_cap6.R con
    // semilla %d. Ninguna cifra se escribió a mano: si hay que cambiar
    // algo se vuelve a correr el script y se pega la salida.
    // ================================================================
    const DATOS_CAP6 = %s;
""" % (datos["meta"]["semilla"], json.dumps(datos, ensure_ascii=False, separators=(",", ":")))

    antes, despues = corta(
        html,
        "    const courseData = {",
        "    // ================================================================\n    // Estado y elementos del DOM",
        "courseData")
    html = antes + course + "\n" + despues

    # ---------------------------------------------------------------- simuladores + quiz
    sims = (RAIZ / "ensamblado" / "modulos" / "cap6" / "simuladores.js").read_text(encoding="utf-8")
    antes, despues = corta(
        html,
        "    // ================================================================\n    // Simuladores de demostración",
        "  </script>\n\n</body>",
        "los simuladores de demostración")
    html = antes + sims + "\n" + despues

    # ---------------------------------------------------------------- código
    codigo = {}
    codigo.update(bloques_de(RAIZ / "ensamblado" / "codigo" / "cap6" / "cadena.R"))
    codigo.update(bloques_de(RAIZ / "ensamblado" / "codigo" / "cap6" / "cadena.py"))
    faltan = []
    for marca in re.findall(r'⟦([A-Za-z0-9]+)⟧', html):
        if marca not in codigo:
            faltan.append(marca)
    if faltan:
        sys.exit(f"ABORTA: no tengo código para los marcadores {sorted(set(faltan))}")
    usados = set()

    def sustituye(m):
        usados.add(m.group(1))
        return html_mod.escape(codigo[m.group(1)], quote=False)

    html = re.sub(r'⟦([A-Za-z0-9]+)⟧', sustituye, html)

    sin_usar = sorted(set(codigo) - usados)
    if sin_usar:
        print(f"  aviso: bloques ejecutados que no se insertaron: {sin_usar}")

    DESTINO.write_text(html, encoding="utf-8")
    DESTINO.chmod(0o644)
    # Solo las registraciones reales: `SIMULADORES['id']` aparece también dentro
    # de un comentario de documentación, y contarlo inflaría el total.
    n_sim = len(re.findall(r"\n    SIMULADORES\['", html))
    n_cod = len(re.findall(r'class="language-', html))
    n_preg = len(re.findall(r'\n        tipo: ', html))
    print("  escrito {}: {:,} caracteres, {} módulos, {} simuladores, {} bloques de código, "
          "{} preguntas".format(DESTINO.name, len(html), html.count("<template id="),
                                n_sim, n_cod, n_preg))


if __name__ == "__main__":
    main()
