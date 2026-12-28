#!/usr/bin/env python3
"""Un enlace con `#modulo-N` abre el módulo N, y no siempre el primero.

POR QUÉ EXISTE. Las diapositivas enlazan cada sección con su sitio en el
material (`capitulo-5-conglomerados.html#modulo-4`), pero las páginas arrancaban
siempre con `loadModule(1)` y nadie leía la dirección: todos los enlaces «Leer
en el material» caían en el módulo 1. Salió al cotejar las diapositivas (T7.173)
y Javier aprobó el arreglo el 28 dic de 2026 (T7.174).

QUÉ HACE. Al abrir la página, si la dirección trae `#modulo-N` y ese módulo
existe, se abre ese; si no, el 1, como siempre. Lo mismo si el `#` cambia con la
página ya abierta. Las demás anclas (`#pie-…` del pie de referencias,
`#main-content`) no casan con el patrón y siguen haciendo lo suyo.

DÓNDE. En la plantilla y en las diez páginas publicadas que salen de ella (los
ocho capítulos, el preparcial y la guía del proyecto).

    python3 ensamblado/retropropaga_ancla_modulo.py --seco    # solo comprueba
    python3 ensamblado/retropropaga_ancla_modulo.py

Es idempotente: si un archivo ya está parcheado, lo dice y sigue. Después,
reensamblar las páginas tiene que dar byte a byte lo mismo que este parche.
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PLANTILLA = RAIZ / "plantilla" / "plantilla-capitulo-muestreo.html"
MUESTREO = RAIZ / "sitio" / "muestreo"
ARCHIVOS = [PLANTILLA] + sorted(MUESTREO.glob("capitulo-*.html")) + [
    MUESTREO / "preparcial-corte-1.html",
    MUESTREO / "proyecto-integrador-corte-iii.html",
]

MARCA = "function moduloDeLaDireccion()"
ANCLA = """    document.addEventListener('DOMContentLoaded', () => {
      renderNavigation();
      loadModule(1);
      setupEventListeners();
    });
"""
NUEVO = """    // Un enlace puede llevar a un módulo: «capitulo-N.html#modulo-4», como los
    // «Leer en el material» de las diapositivas. Devuelve 0 si la dirección no
    // nombra un módulo que exista; las demás anclas (#pie-…) no casan.
    function moduloDeLaDireccion() {
      const m = /^#modulo-(\\d+)$/.exec(window.location.hash);
      return m && document.getElementById(`module-${Number(m[1])}`) ? Number(m[1]) : 0;
    }

    document.addEventListener('DOMContentLoaded', () => {
      renderNavigation();
      loadModule(moduloDeLaDireccion() || 1);
      setupEventListeners();
    });

    window.addEventListener('hashchange', () => {
      const id = moduloDeLaDireccion();
      if (id) loadModule(id);
    });
"""


def main() -> int:
    seco = "--seco" in sys.argv
    fallos: list[str] = []
    pendientes: list[tuple[Path, str]] = []
    for f in ARCHIVOS:
        nombre = f"{f.parent.name}/{f.name}"
        if not f.exists():
            fallos.append(f"{nombre}: no existe")
            continue
        texto = f.read_text(encoding="utf-8")
        if MARCA in texto:
            print(f"  {nombre:<55} ya estaba")
        elif texto.count(ANCLA) != 1:
            fallos.append(f"{nombre}: el arranque aparece {texto.count(ANCLA)} veces, no 1")
        else:
            print(f"  {nombre:<55} por parchear")
            pendientes.append((f, texto.replace(ANCLA, NUEVO, 1)))
    # Todo o nada: con un ancla que no casa no se escribe ningún archivo.
    if fallos:
        print("\n" + "\n".join(f"ABORTA: {x}" for x in fallos), file=sys.stderr)
        return 1
    if seco:
        print("\n(en seco: no se escribió nada)")
        return 0
    for f, nuevo in pendientes:
        f.write_text(nuevo, encoding="utf-8")
        f.chmod(0o644)
    print(f"\n{len(pendientes)} archivo(s) escritos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
