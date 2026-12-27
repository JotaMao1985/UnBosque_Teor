"""
_contraste.py — el registro de contraste: qué se afirma, de qué obra, y quién lo leyó

Material de Muestreo Estadístico 2026-II (20939). Tarea GD-D3 de PLAN_Gestion_Documental.md.
Norma: Vault/Estandar/Capa de fuentes.md («Registro de contraste»).

`verifica_citas.py` comprueba que un localizador EXISTA. Que diga lo que la frase le atribuye
solo se sabe leyendo, y este registro es la constancia de esa lectura: una entrada por cada
afirmación que exige fuente, en `bibliografia/contraste/capN.yml`. Las dos páginas que no son
capítulos tienen el suyo, con su propia forma de id (`SUELTAS`): el laboratorio πPT,
`contraste/laboratorio-ppt.yml` (`lab-p<pestaña>-<nn>`), y la portada, `contraste/portada.yml`
(`portada-<nn>`).

    afirmaciones:
    - id: c1-m1-03                 # c<capítulo>-m<módulo>-<nn>; no cambia nunca
      tipo: dato                   # definicion · resultado · regla · historica · atribucion · dato
      afirmacion: >-               # con palabras propias: qué dice el material
        El Digest envió diez millones de papeletas en 1936.
      ancla: envió diez millones de papeletas      # literal de la prosa del material, o bien
      hash_texto: 3f9a…            # huella de la prosa envuelta por `data-afirma="c1-m1-03"`
      veredicto: respaldada        # respaldada · con-matiz · discrepa · propia · pendiente · por-reverificar
      motivo: …                    # obligatorio en `pendiente` y `discrepa`
      matiz: …                     # obligatorio en `con-matiz`: en qué difiere la fuente
      redactado_por: material-2026-II
      verificado_por: verificador-opus-01          # nunca quien redactó
      fecha: 2026-11-10
      fuentes:
      - clave: lohr2022sampling
        loc: ejemplo 1.1           # vocabulario cerrado de la norma
        pagina: 1                  # página impresa del ejemplar donde está el pasaje
        hash_pasaje: 0c1d…         # huella del pasaje leído

Si la obra se leyó en la web, la fuente lleva `instantanea: <nombre>` en lugar de `pagina`: el
nombre de la página guardada con `extrae_fuente.py --web` (`bibliografia/instantaneas.yml` guarda
su URL, la fecha de consulta y la huella del texto). El pasaje se busca entonces dentro de la
sección que nombra el localizador.

El repositorio es público, así que el pasaje literal NO va aquí: vive en
`bibliografia/_local/pasajes.yml` (huella → texto), fuera de git, y en el registro queda el
puntero —obra, localizador, página— y la huella. Con el corpus delante, el auditor busca el
pasaje en esa página del ejemplar; sin él dice «no comprobable aquí», que no es aprobar.

El ancla tiene dos formas. Mientras un módulo no se migra, es un literal de su prosa (`ancla`):
no hay que tocar el HTML para empezar a registrar. Al migrarlo, la afirmación se envuelve con
`data-afirma` y manda la huella (`hash_texto`). En los dos casos, si la prosa cambia la entrada
deja de valer hasta que alguien la vuelve a leer.

En una entrada `pendiente`, `fuentes` dice dónde mirar; no respalda nada y no se valida.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import pathlib
import re
import unicodedata

import _fuentes as F

TIPOS = {"definicion", "resultado", "regla", "historica", "atribucion", "dato"}
VEREDICTOS = {"respaldada", "con-matiz", "discrepa", "propia", "pendiente", "por-reverificar"}
CITABLES = {"respaldada", "con-matiz"}
ABIERTOS = {"pendiente", "por-reverificar", "discrepa"}
RE_ID = re.compile(r"^c(\d+)-m(\d+)-(\d{2,})$")
# Las páginas que no son capítulos y pueden tener registro: nombre del archivo de registro →
# (nombre corto de la página en `verifica_citas.py`, forma del id, la forma dicha, capítulo al que
# pertenece para `uso_fuentes.json`). Una página que no esté aquí ni sea un capítulo no puede
# llevar citas con localizador: nadie podría constar que las leyó.
SUELTAS = {
    "laboratorio-ppt": ("laboratorio-ppt", re.compile(r"^lab-p(\d+)-(\d{2,})$"), "lab-p<pestaña>-<nn>", 6),
    "portada": ("muestreo/index", re.compile(r"^portada-(\d{2,})$"), "portada-<nn>", None),
}
MIN_PALABRAS_PASAJE = 5

CABECERA_PASAJES = (
    "# Pasajes leídos, por su huella. Tienen derechos de autor: este archivo vive en\n"
    "# bibliografia/_local/ y no entra a git. Lo escribe `verifica_citas.py --pasaje`.\n"
)


# --------------------------------------------------------------------------- #
def normaliza(texto: str) -> str:
    """Forma canónica para comparar un pasaje con el texto de la fuente, o una prosa consigo misma."""
    t = unicodedata.normalize("NFKC", texto)
    t = re.sub(r"[‐‑‒–—−]", "-", t)
    t = re.sub(r"[“”„«»]", '"', t)
    t = re.sub(r"[‘’‚`´]", "'", t)
    t = re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "", t)      # palabra par-\ntida
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def huella(texto: str) -> str:
    return hashlib.sha256(normaliza(texto).encode("utf-8")).hexdigest()[:16]


def pagina_de_registro(ruta: pathlib.Path) -> str | None:
    """«capitulo-6» para contraste/cap6.yml, «laboratorio-ppt» para el suyo; None si no es de nadie."""
    m = re.fullmatch(r"cap(\d+)", ruta.stem)
    if m:
        return f"capitulo-{int(m.group(1))}"
    return SUELTAS[ruta.stem][0] if ruta.stem in SUELTAS else None


def registro_de_pagina(pagina: str) -> str | None:
    """El archivo de registro que le toca a una página (su nombre corto), o None si no puede tenerlo."""
    m = re.fullmatch(r"capitulo-(\d+)", pagina)
    if m:
        return f"contraste/cap{m.group(1)}.yml"
    return next((f"contraste/{archivo}.yml" for archivo, (nombre, *_) in SUELTAS.items() if nombre == pagina), None)


def capitulo_de_pagina(pagina: str) -> int | None:
    """El capítulo al que pertenece una página: el suyo, o el que declara `SUELTAS` (el laboratorio, el 6)."""
    m = re.fullmatch(r"capitulo-(\d+)", pagina)
    if m:
        return int(m.group(1))
    return next((cap for nombre, _, _, cap in SUELTAS.values() if nombre == pagina), None)


def lee_registros(dir_bib: pathlib.Path) -> dict[str, tuple[str, list[dict]]]:
    """{página: (nombre del archivo, entradas)} de bibliografia/contraste/*.yml.

    Un archivo que no es de ningún capítulo ni de ninguna página de `SUELTAS` se devuelve con la
    clave «?<nombre>», para que el auditor lo señale en lugar de ignorarlo.
    """
    fuera = {}
    for ruta in sorted((dir_bib / "contraste").glob("*.yml")):
        pagina = pagina_de_registro(ruta) or f"?{ruta.stem}"
        fuera[pagina] = (f"contraste/{ruta.name}", (F.lee_yaml(ruta).get("afirmaciones") or []))
    return fuera


def lee_pasajes(dir_bib: pathlib.Path) -> dict[str, str]:
    return F.lee_yaml(dir_bib / "_local" / "pasajes.yml")


def texto_del_ejemplar(dir_bib: pathlib.Path, clave: str, pagina: int, desfase: int) -> str | None:
    """El texto de una página impresa y de la siguiente (un pasaje puede cruzar el salto)."""
    base = dir_bib / "_local" / "texto" / clave
    primera = base / F.nombre_de_pagina(str(pagina + desfase))
    if not primera.is_file():
        return None
    siguiente = base / F.nombre_de_pagina(str(pagina + desfase + 1))
    return primera.read_text("utf-8") + "\n" + (siguiente.read_text("utf-8") if siguiente.is_file() else "")


def guarda_pasaje(dir_bib: pathlib.Path, clave: str, pagina: int, desfase: int, literal: str) -> str:
    """Comprueba que el pasaje está en esa página del ejemplar, lo guarda fuera de git y da su huella."""
    texto = texto_del_ejemplar(dir_bib, clave, pagina, desfase)
    if texto is None:
        raise SystemExit(f"FALLA  no hay texto de la p. {pagina} de «{clave}» en bibliografia/_local/texto/")
    if len(literal.split()) < MIN_PALABRAS_PASAJE:
        raise SystemExit(f"FALLA  el pasaje tiene menos de {MIN_PALABRAS_PASAJE} palabras: no sirve de evidencia")
    if normaliza(literal) not in normaliza(texto):
        raise SystemExit(f"FALLA  el pasaje NO está en la p. {pagina} de «{clave}» (ni a caballo de la siguiente)")
    ruta = dir_bib / "_local" / "pasajes.yml"
    pasajes = F.lee_yaml(ruta)
    pasajes[huella(literal)] = normaliza(literal)
    F.escribe_yaml(ruta, pasajes, CABECERA_PASAJES)
    return huella(literal)


# --------------------------------------------------------------------------- #
# Comprobaciones. Devuelven (código, dónde, qué).
# --------------------------------------------------------------------------- #
def esquema(entradas: list[dict], nombre: str, pagina: str) -> list[tuple[str, str, str]]:
    h, vistos = [], set()
    capitulo = re.fullmatch(r"capitulo-(\d+)", pagina)
    suelta = next(((forma, dicha) for nombre_p, forma, dicha, _ in SUELTAS.values() if nombre_p == pagina),
                  None)
    for e in entradas:
        ident = str(e.get("id", "¿sin id?"))
        donde = f"{nombre} · {ident}"
        if capitulo:
            m = RE_ID.match(ident)
            if not m:
                h.append(("R1", donde, "el id no tiene la forma c<cap>-m<mod>-<nn>"))
            elif int(m.group(1)) != int(capitulo.group(1)):
                h.append(("R1", donde, f"el id es de otro capítulo (este registro es del {int(capitulo.group(1))})"))
        elif suelta and not suelta[0].match(ident):
            h.append(("R1", donde, f"el id no tiene la forma {suelta[1]} (este registro es de {pagina})"))
        if ident in vistos:
            h.append(("R1", donde, "id repetido en el registro"))
        vistos.add(ident)
        for campo in ("afirmacion", "redactado_por"):
            if e.get(campo) in (None, ""):
                h.append(("R1", donde, f"falta `{campo}`"))
        if e.get("tipo") not in TIPOS:
            h.append(("R1", donde, f"`tipo` desconocido: {e.get('tipo')!r}"))
        veredicto = e.get("veredicto")
        if veredicto not in VEREDICTOS:
            h.append(("R1", donde, f"`veredicto` desconocido: {veredicto!r}"))
        if not isinstance(e.get("fecha"), dt.date):
            h.append(("R1", donde, "`fecha` no es una fecha AAAA-MM-DD"))
        if not e.get("ancla") and not e.get("hash_texto"):
            h.append(("R1", donde, "no tiene ancla: ni `ancla` (literal de la prosa) ni `hash_texto`"))
        elif not capitulo and not e.get("hash_texto"):
            h.append(("R1", donde, "fuera de los capítulos no hay módulos donde buscar un `ancla`: la "
                                   "afirmación se envuelve con `data-afirma` y se ancla con `hash_texto`"))
        if veredicto in ("pendiente", "discrepa") and not e.get("motivo"):
            h.append(("R1", donde, f"veredicto `{veredicto}` sin `motivo`"))
        if veredicto == "con-matiz" and not e.get("matiz"):
            h.append(("R1", donde, "veredicto `con-matiz` sin `matiz`: hay que decir en qué difiere la fuente"))
        if veredicto not in CITABLES:
            continue
        fuentes = e.get("fuentes") or []
        if not fuentes:
            h.append(("R1", donde, f"veredicto `{veredicto}` sin ninguna fuente"))
        for n, f in enumerate(fuentes, start=1):
            aqui = f"{donde} · fuente {n}"
            for campo in ("clave", "loc", "hash_pasaje"):
                if not f.get(campo):
                    h.append(("R1", aqui, f"falta `{campo}`"))
            con_pagina, con_web = isinstance(f.get("pagina"), int), bool(f.get("instantanea"))
            if con_pagina and con_web:
                h.append(("R1", aqui, "lleva `pagina` e `instantanea` a la vez: el pasaje se leyó en un sitio"))
            elif not con_pagina and not con_web:
                h.append(("R1", aqui, "falta `pagina` (la página impresa del pasaje, un entero) "
                                      "o `instantanea` (si la obra se leyó en la web)"))
    return h


def _paginas_de_la_cita(cat, clave: str, loc: str) -> list[tuple[int, int]]:
    """Los tramos de páginas que nombra un localizador: los suyos, o los de su sección."""
    tramos = []
    for parte in str(loc).split("; "):
        m = re.fullmatch(r"pp?\. (\d+)(?:–(\d+))?", parte)
        if m:
            tramos.append((int(m.group(1)), int(m.group(2) or m.group(1))))
        elif (p := cat.paginas_de(clave, parte)):
            tramos.append((p[0] - 1, p[-1] + 1))     # el índice sitúa el encabezado, no el renglón
    return tramos


def seccion_de(texto: str, numero: str) -> str | None:
    """El texto de la sección `numero` de una instantánea: de su encabezado al siguiente de su nivel.

    None si el encabezado no está. Una instantánea suele ser un capítulo entero; sin esto «§1.3» y
    «§1.4» serían indistinguibles y lo comprobado sería el capítulo, no el localizador.
    """
    lineas = texto.splitlines()
    encabezado = re.compile(r"^(\d+(?:\.\d+)+)\s{1,4}\S")
    inicio = next((i for i, l in enumerate(lineas)
                   if (e := encabezado.match(l)) and e.group(1) == numero), None)
    if inicio is None:
        return None
    fin = next((i for i in range(inicio + 1, len(lineas))
                if (e := encabezado.match(lineas[i])) and not e.group(1).startswith(numero + ".")),
               len(lineas))
    return "\n".join(lineas[inicio:fin])


def texto_de_instantanea(dir_bib: pathlib.Path, clave: str, nombre: str) -> tuple[str | None, str | None]:
    """(texto, sha256 del archivo) de una instantánea web guardada, o (None, None)."""
    ruta = dir_bib / "_local" / "web" / clave / f"{nombre}.txt"
    if not ruta.is_file():
        return None, None
    crudo = ruta.read_bytes()
    return crudo.decode("utf-8", "replace"), hashlib.sha256(crudo).hexdigest()


def guarda_pasaje_web(dir_bib: pathlib.Path, clave: str, nombre: str, literal: str) -> str:
    """Como `guarda_pasaje`, para una obra leída en la web."""
    texto, _ = texto_de_instantanea(dir_bib, clave, nombre)
    if texto is None:
        raise SystemExit(f"FALLA  no hay instantánea «{nombre}» de «{clave}» en bibliografia/_local/web/")
    if len(literal.split()) < MIN_PALABRAS_PASAJE:
        raise SystemExit(f"FALLA  el pasaje tiene menos de {MIN_PALABRAS_PASAJE} palabras: no sirve de evidencia")
    if normaliza(literal) not in normaliza(texto):
        raise SystemExit(f"FALLA  el pasaje NO está en la instantánea «{nombre}» de «{clave}»")
    ruta = dir_bib / "_local" / "pasajes.yml"
    pasajes = F.lee_yaml(ruta)
    pasajes[huella(literal)] = normaliza(literal)
    F.escribe_yaml(ruta, pasajes, CABECERA_PASAJES)
    return huella(literal)


def evidencia_web(cat, dir_bib: pathlib.Path, f: dict, pasajes: dict[str, str], sin_corpus: bool,
                  cuenta: dict) -> str | None:
    """None si el pasaje está en la sección citada de la instantánea registrada; si no, por qué no."""
    clave, nombre, sello = f["clave"], str(f["instantanea"]), f["hash_pasaje"]
    registrada = (cat.instantaneas.get(clave) or {}).get(nombre)
    if registrada is None:
        return f"la instantánea «{nombre}» de «{clave}» no está en instantaneas.yml"
    tabla = (cat.indices.get(clave) or {}).get("loc", {})
    partes = str(f.get("loc") or "").split("; ")
    ajenas = [p for p in partes if tabla.get(p) != nombre]
    if ajenas:
        return (f"«{ajenas[0]}» no está en la instantánea «{nombre}» de «{clave}»: "
                "el pasaje y el localizador no casan")
    literal = pasajes.get(sello)
    texto, sha = texto_de_instantanea(dir_bib, clave, nombre)
    if literal is None or texto is None:
        cuenta["sin_corpus"] += 1
        if sin_corpus:
            return None
        falta = "el pasaje" if literal is None else f"la instantánea «{nombre}»"
        return (f"falta {falta} de «{clave}» en bibliografia/_local/: no comprobable aquí "
                "(con --sin-corpus se informa y no falla)")
    if sha != registrada.get("sha256"):
        return (f"la instantánea «{nombre}» guardada no es la que se registró (huella distinta): "
                "la página cambió o se volvió a bajar; hay que releer")
    if huella(literal) != sello:
        return "el pasaje guardado en _local/pasajes.yml no es el que se registró (huella distinta)"
    if len(literal.split()) < MIN_PALABRAS_PASAJE:
        return f"el pasaje tiene menos de {MIN_PALABRAS_PASAJE} palabras: no sirve de evidencia"
    donde = []
    for p in partes:
        tramo = seccion_de(texto, p[1:]) if p.startswith("§") else texto
        if tramo is not None:
            donde.append(tramo)
    if not any(normaliza(literal) in normaliza(t) for t in donde):
        return f"el pasaje NO está en «{f.get('loc')}» de la instantánea «{nombre}» de «{clave}»"
    cuenta["comprobadas"] += 1
    return None


def evidencia(cat, dir_bib: pathlib.Path, f: dict, pasajes: dict[str, str], sin_corpus: bool,
              cuenta: dict) -> str | None:
    """None si el pasaje registrado está en esa página del ejemplar; si no, por qué no."""
    clave, pagina, sello = f.get("clave"), f.get("pagina"), f.get("hash_pasaje")
    if f.get("instantanea"):
        if isinstance(pagina, int) or not (clave and sello):
            return None                              # ya lo dijo el esquema
        return evidencia_web(cat, dir_bib, f, pasajes, sin_corpus, cuenta)
    if not (clave and isinstance(pagina, int) and sello):
        return None                                  # ya lo dijo el esquema
    tramos = _paginas_de_la_cita(cat, clave, f.get("loc") or "")
    if tramos and not any(a <= pagina <= b for a, b in tramos):
        return f"la p. {pagina} no cae en «{f.get('loc')}» de «{clave}»: el pasaje y el localizador no casan"
    literal = pasajes.get(sello)
    desfase = (cat.ejemplares.get(clave) or {}).get("desfase") or 0
    texto = texto_del_ejemplar(dir_bib, clave, pagina, desfase)
    if literal is None or texto is None:
        cuenta["sin_corpus"] += 1
        if sin_corpus:
            return None
        falta = "el pasaje" if literal is None else f"el texto de la p. {pagina}"
        return (f"falta {falta} de «{clave}» en bibliografia/_local/: no comprobable aquí "
                "(con --sin-corpus se informa y no falla)")
    if huella(literal) != sello:
        return "el pasaje guardado en _local/pasajes.yml no es el que se registró (huella distinta)"
    if len(literal.split()) < MIN_PALABRAS_PASAJE:
        return f"el pasaje tiene menos de {MIN_PALABRAS_PASAJE} palabras: no sirve de evidencia"
    if normaliza(literal) not in normaliza(texto):
        return f"el pasaje NO está en la p. {pagina} de «{clave}»"
    cuenta["comprobadas"] += 1
    return None


def comprueba(cat, dir_bib: pathlib.Path, pagina, entradas: list[dict], nombre: str,
              comprueba_loc, sin_corpus: bool, cuenta: dict) -> list[tuple[str, str, str]]:
    """Todo lo del registro de una página (un capítulo, el laboratorio, la portada) contra ella.

    `pagina` trae `afirmaciones` ({id: (línea, texto)}), `marcadas` (con `.afirma`), `textos`
    ({«M3»: prosa del módulo}) y `problemas`. `comprueba_loc(clave, loc)` son las mismas
    comprobaciones L1, L2, L4 y V1 de una cita marcada.
    """
    h = esquema(entradas, nombre, pagina.nombre)
    por_id = {str(e.get("id")): e for e in entradas}
    archivo = pagina.ruta.name
    pasajes = lee_pasajes(dir_bib)

    for linea, que in pagina.problemas:
        h.append(("R2", f"{archivo}:{linea}", que))
    for ident, (linea, _) in pagina.afirmaciones.items():
        if ident not in por_id:
            h.append(("R2", f"{archivo}:{linea}", f"`data-afirma=\"{ident}\"` no tiene entrada en {nombre}"))

    # Cada cita marcada con localizador cuelga de una afirmación que alguien leyó.
    for c in pagina.marcadas:
        if not c.loc:
            continue                                  # lectura recomendada: no afirma nada concreto
        donde = f"{archivo}:{c.linea}"
        if not c.afirma:
            h.append(("R2", donde, f"la cita de «{c.clave}» lleva localizador y no está dentro de ninguna "
                                   "afirmación (`data-afirma`): nadie consta que la haya leído"))
            continue
        e = por_id.get(c.afirma)
        if not e:
            continue
        if e.get("veredicto") not in CITABLES:
            h.append(("L6", donde, f"cita con localizador sobre {c.afirma}, cuyo veredicto es "
                                   f"`{e.get('veredicto')}`"))
        leida = c.via or c.clave
        if not any(f.get("clave") == leida and str(f.get("loc")) == c.loc for f in e.get("fuentes") or []):
            h.append(("R2", donde, f"la cita ({leida}, «{c.loc}») no coincide con ninguna fuente de {c.afirma}"))

    for ident, e in por_id.items():
        donde = f"{nombre} · {ident}"
        veredicto = e.get("veredicto")
        cuenta["veredictos"][veredicto] = cuenta["veredictos"].get(veredicto, 0) + 1

        # El ancla: la prosa sigue siendo la que se contrastó.
        m = RE_ID.match(ident)
        if ident in pagina.afirmaciones:
            actual = huella(pagina.afirmaciones[ident][1])
            if not e.get("hash_texto"):
                h.append(("R3", donde, f"el HTML ya la envuelve con `data-afirma` y falta `hash_texto` "
                                       f"(huella actual {actual})"))
            elif veredicto != "por-reverificar" and actual != e["hash_texto"]:
                h.append(("R3", donde, f"la prosa cambió desde que se contrastó (huella actual {actual}): "
                                       "pasa a `por-reverificar`"))
        elif e.get("ancla") and m:
            prosa = normaliza(pagina.textos.get(f"M{int(m.group(2))}", ""))
            if veredicto != "por-reverificar" and normaliza(str(e["ancla"])) not in prosa:
                h.append(("R3", donde, f"el ancla «{str(e['ancla'])[:60]}» ya no está en el módulo "
                                       f"{int(m.group(2))}: la prosa cambió, pasa a `por-reverificar`"))
        elif e.get("hash_texto"):
            h.append(("R2", donde, "no hay ningún `data-afirma` con ese id en el HTML"))

        if veredicto not in CITABLES:
            continue
        # L5 — quien verifica no es quien redactó
        if not e.get("verificado_por"):
            h.append(("L5", donde, "falta `verificado_por`"))
        elif normaliza(str(e["verificado_por"])).lower() == normaliza(str(e.get("redactado_por"))).lower():
            h.append(("L5", donde, "quien verifica es quien redactó"))
        for n, f in enumerate(e.get("fuentes") or [], start=1):
            aqui = f"{donde} · fuente {n}"
            if not (f.get("clave") and f.get("loc")):
                continue
            hallados = comprueba_loc(str(f["clave"]), str(f["loc"]))
            h += [(codigo, aqui, que) for codigo, que in hallados]
            if not hallados and (motivo := evidencia(cat, dir_bib, f, pasajes, sin_corpus, cuenta)):
                h.append(("R4", aqui, motivo))
    return h
