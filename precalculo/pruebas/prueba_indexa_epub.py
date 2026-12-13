#!/usr/bin/env python3
"""
prueba_indexa_epub.py — dónde acaba un ejemplo en el índice del EPUB

Hasta el 13 dic, indexa_epub.py cortaba un ejemplo en el primer </span> que trajera dentro
(118 de los 180 ejemplos de Lohr 2022 salían de una sola página), y lo cerraba con su <aside>
aunque el EPUB lo cerrara antes del ■. Esta prueba fija los tres casos con HTML mínimo.

Uso:  python3 precalculo/pruebas/prueba_indexa_epub.py
"""
from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "precalculo"))

from indexa_epub import Lector  # noqa: E402


def pb(n: int) -> str:
    return f'<span epub:type="pagebreak" id="p{n}"/>'


def indexa(html: str) -> dict:
    lector = Lector()
    lector.feed(html)
    lector.close()
    lector.fin_de_documento()
    return {k: v["p"] for k, v in lector.loc.items()}


CASOS = [
    ("un </span> dentro del ejemplo no lo corta",
     f'{pb(10)}<aside id="example1_1"><p>Example 1.1. Datos en <span>a.csv</span>.</p>'
     f'<p>Sigue {pb(11)}en la otra página. ■</p></aside>',
     "ejemplo 1.1", ["10", "11"]),
    ("el aside cierra antes del ■: el ejemplo sigue hasta el ■",
     f'{pb(20)}<aside id="example2_1"><p>Example 2.1. Empieza.</p></aside>'
     f'<p>Continúa fuera del aside {pb(21)}y acaba aquí. ■</p>',
     "ejemplo 2.1", ["20", "21"]),
    ("sin ■ y con otro ejemplo antes: se queda donde cerró su aside",
     f'{pb(30)}<aside id="example3_1"><p>Example 3.1. Sin cierre.</p></aside>'
     f'{pb(31)}<aside id="example3_2"><p>Example 3.2. Otro. ■</p></aside>',
     "ejemplo 3.1", ["30", "30"]),
    ("sin ■ y con una sección antes: se queda donde cerró su aside",
     f'{pb(40)}<aside id="example4_1"><p>Example 4.1. Sin cierre.</p></aside>'
     f'{pb(41)}<h2 class="head1">4.2 Otra sección</h2><p>Texto. ■</p>',
     "ejemplo 4.1", ["40", "40"]),
]


def main() -> int:
    fallas = 0
    for nombre, html, clave, esperado in CASOS:
        obtenido = indexa(html).get(clave)
        bien = obtenido == esperado
        fallas += not bien
        print(f"{'OK    ' if bien else 'FALLA '} {nombre}: {clave} → {obtenido}"
              + ("" if bien else f" (se esperaba {esperado})"))
    print(f"{'OK    ' if not fallas else 'FALLA '} prueba_indexa_epub: {len(CASOS) - fallas} de {len(CASOS)}")
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
