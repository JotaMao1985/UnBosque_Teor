#!/usr/bin/env python3
"""Dos arreglos de la plantilla: los enlaces de «Para ampliar» y el pie bajo el botón lateral.

POR QUÉ EXISTE. Los dos salieron al revisar en el navegador el capítulo 4 recién
migrado a citas verificadas (T7.165, 7 dic; observaciones 4 y 5 de
`PLAN_Cap4_Citas.md`), y Javier decidió arreglarlos en la plantilla el 8 dic:

  1. **Los enlaces de «Para ampliar» no parecían enlaces.** El preflight de
     Tailwind quita a todo `<a>` el color y el subrayado, y la hoja no se los
     devolvía en el recuadro `.references`: las citas enlazadas, «versión en
     línea», «acceso abierto», la documentación de scikit-learn o de `survey`
     se leían como texto. Ahora llevan el color principal y subrayado, como los
     enlaces `text-primary underline` que ya hay en la prosa, y se vuelven
     naranjas al pasar el ratón. Las citas del texto corrido no cambian: allí
     son la fuente de una frase, no un destino al que se invita a ir.
  2. **El botón de la barra lateral tapaba el pie.** `#sidebarToggle` va fijo a
     16 px del borde izquierdo y a media altura. El pie de referencias ocupa todo
     el ancho y, por debajo de unos 1340 px, su contenedor deja el texto a 24 o
     32 px del borde: al desplazarse, cada fila del pie (su icono y el comienzo
     de la referencia) pasaba por debajo del botón. Desde 768 px el contenedor
     del pie lleva 4,5 rem de margen interior a cada lado, que dejan libre el
     botón (16 + 40 px). Por debajo de 768 px el botón ya baja a la esquina
     inferior (bloque «móvil» de la plantilla) y esto no se toca.

DÓNDE. En la plantilla y en las diez páginas publicadas que salen de ella (los
ocho capítulos, el preparcial y la guía del proyecto). Las dos portadas tienen
pie pero no botón lateral ni recuadros; el laboratorio πPT no tiene ni lo uno
ni lo otro. El taller 1 sale de la plantilla pero no se publica (está en
`.gitignore`): se pondrá al día la próxima vez que se ensamble.

    python3 ensamblado/retropropaga_enlaces_y_pie.py --seco    # solo comprueba
    python3 ensamblado/retropropaga_enlaces_y_pie.py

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

# Las dos reglas van juntas, justo después de las del recuadro `.references`,
# que es donde un lector las buscará.
ANCLA = """    .references h3::before {
      display: none;
    }
"""
MARCA = "    .references a {"
REGLAS = """
    /* Los enlaces de «Para ampliar» se ven como enlaces. El preflight de
       Tailwind les quita color y subrayado, y en el recuadro se confundían con
       el texto. Mismo aspecto que los enlaces `text-primary underline` de la
       prosa. Las citas del texto corrido siguen sin marcar. */
    .references a {
      color: #012820;
      text-decoration: underline;
    }

    .references a:hover {
      color: #FF6600;
    }

    /* El pie ocupa todo el ancho y el botón de la barra lateral va fijo a 16 px
       del borde, con 40 px de ancho: sin más margen, cada fila del pie pasaba
       por debajo de él. Por debajo de 768 px el botón baja a la esquina. */
    @media (min-width: 768px) {
      footer.usta-header > div {
        padding-left: 4.5rem;
        padding-right: 4.5rem;
      }
    }
"""
# El pie que se protege: si su contenedor cambia, la regla dejaría de servir y
# conviene saberlo en lugar de parchear a ciegas.
REQUISITO_PIE = ('<footer class="usta-header mt-8">\n'
                 '    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">')
REQUISITO_BOTON = 'id="sidebarToggle"'


def parchea(texto: str, nombre: str, fallos: list[str]) -> tuple[str, bool]:
    """Devuelve (texto, aplicado). Un ancla que no casa va a `fallos`."""
    if MARCA in texto:
        return texto, False
    for requisito, que in ((ANCLA, "el ancla del recuadro"), (REQUISITO_PIE, "el contenedor del pie"),
                           (REQUISITO_BOTON, "el botón lateral")):
        if texto.count(requisito) != 1:
            fallos.append(f"{nombre}: {que} aparece {texto.count(requisito)} veces, no 1")
            return texto, False
    return texto.replace(ANCLA, ANCLA + REGLAS, 1), True


def main() -> int:
    seco = "--seco" in sys.argv
    fallos: list[str] = []
    pendientes: list[tuple[Path, str]] = []
    for f in ARCHIVOS:
        if not f.exists():
            fallos.append(f"{f.name}: no existe")
            continue
        antes = len(fallos)
        nuevo, aplicado = parchea(f.read_text(encoding="utf-8"), f.name, fallos)
        nombre = f"{f.parent.name}/{f.name}"
        print(f"  {nombre:<55} {'por parchear' if aplicado else ('FALLA' if len(fallos) > antes else 'ya estaba')}")
        if aplicado:
            pendientes.append((f, nuevo))
    # Todo o nada: con un ancla que no casa no se escribe ningún archivo.
    if fallos:
        print("\n" + "\n".join(f"ABORTA: {x}" for x in fallos), file=sys.stderr)
        return 1
    if not seco:
        for f, nuevo in pendientes:
            f.write_text(nuevo, encoding="utf-8")
            f.chmod(0o644)
        print(f"\n{len(pendientes)} archivo(s) escritos")
    if seco:
        print("\n(en seco: no se escribió nada)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
