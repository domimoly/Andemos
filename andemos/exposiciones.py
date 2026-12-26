"""Exposiciones que se leen del sitio de cada museo. Las que ya terminaron no se guardan."""
import re
from calendar import monthrange
from datetime import date

from andemos.agenda import MESES, plano
from andemos.carteleras import actividad, limpio

PERSONA = r"[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+(?: (?:de |del |la )*[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+){1,3}"

# Museos y bibliotecas del Estado: todos usan la misma página de cartelera
PUBLICOS = {
    "Biblioteca Nacional de Chile": "bibliotecanacional",
    "Biblioteca Patrimonial Recoleta Domínica": "bibliotecadominica",
    "Biblioteca de Santiago": "bibliotecasantiago",
    "Museo Ciudadano Vicuña Mackenna": "museovicunamackenna",
    "Museo Histórico Dominico": "museodominico",
    "Museo Histórico Nacional": "mhn",
    "Museo Nacional de Bellas Artes": "mnba",
    "Museo Nacional de Historia Natural": "mnhn",
    "Museo de Artes Decorativas": "artdec",
    "Museo de la Educación Gabriela Mistral": "museodelaeducacion",
}


def nombre(trozo):
    """El título sin comillas, sin «Exposición temporal» adelante ni aclaraciones al final, y sin gritar."""
    t = re.sub(r"^(?:nueva |apertura )?exposición(?: temporal)? (?=[\"“«])", "", limpio(trozo), flags=re.I)
    t = re.sub(r"\s*\([^()]*\)$| en el M[A-Z]+$", "", t).strip(" .\"“”«»")
    return t.capitalize() if t.isupper() else re.sub(r"\b(?![IVXLCM]+\b)[A-ZÁÉÍÓÚÑ]{5,}\b", lambda m: m[0].capitalize(), t)


def persona(trozo):
    t = re.sub(r"^Artista: ", "", limpio(trozo))
    t = t.title() if t.isupper() else t
    return t if re.fullmatch(PERSONA, t) else None


def fecha(dia, mes, anio):
    mes = int(mes) if mes.isdigit() else MESES.index(plano(mes)) + 1
    return date(int(anio), mes, int(dia or monthrange(int(anio), mes)[1]))


def horario(texto):
    """Lo que dura menos de cuatro horas es la inauguración, no el horario de la muestra."""
    r = re.search(r"(\d\d):(\d\d) (?:-|a) (\d\d):(\d\d)", texto)
    return f"{r[1]}:{r[2]} a {r[3]}:{r[4]}" if r and int(r[3]) - int(r[1]) >= 4 else None


def vigentes(muestras, hoy):
    return [m for m in muestras if m["hasta"] >= hoy.isoformat()]


def leer_publico(lugar):
    def leer(pagina, hoy):
        if "<title>Cartelera" not in pagina:
            raise ValueError("no es la página de su cartelera")
        sitio, salida = re.search(r'rel="canonical" href="(https://[^/"]+)', pagina)[1], []
        for bloque in pagina.split("<article")[1:]:
            enlace = re.search(r'<h2[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', bloque, re.S)
            dias = re.findall(r"<time[^>]*>\s*(\d\d)/(\w+)/(\d{4})", bloque)
            if not enlace or len(dias) != 2 or not re.search(r"tipo-evento[^>]*>\s*Exposición", bloque):
                continue
            donde = re.search(r"field--name-institucion[^>]*>(.*?)</div>", bloque, re.S)
            donde = limpio(donde[1]) if donde else ""
            suyo = lugar if "Otros inmuebles" not in donde else next((n for n in PUBLICOS if n in donde), None)
            if not suyo:
                continue
            titulo = nombre(enlace[2])
            de = re.fullmatch(rf"({PERSONA})\. (.+)", titulo)
            salida.append(actividad(suyo, "exposicion", de[2] if de else titulo, fecha(*dias[0]), fecha(*dias[1]), sitio + enlace[1],
                                    quien=de[1] if de else None, hora=horario(bloque)))
        return vigentes(salida, hoy)
    return leer


def leer_mac(pagina, hoy):
    salida = []
    for bloque in pagina.split("<article")[1:]:
        enlace = re.search(r'title-exposicion[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', bloque, re.S)
        dias = re.search(r"(\d\d?) (\w+), (\d{4}) - (\d\d?) (\w+), (\d{4})", bloque)
        sede = re.search(r"MAC (Parque Forestal|Quinta Normal)", bloque)
        quien = re.search(r'class="expositor[^>]*>(.*?)</p>', bloque, re.S)
        if enlace and dias and sede:
            salida.append(actividad(f"Museo de Arte Contemporáneo, {sede[1]}", "exposicion", nombre(enlace[2]), fecha(*dias.groups()[:3]),
                                    fecha(*dias.groups()[3:]), enlace[1], quien=persona(quien[1]) if quien else None))
    return vigentes(salida, hoy)


def leer_solidaridad(pagina, hoy):
    salida = []
    for bloque in pagina.split('class="title-container')[1:]:
        enlace = re.search(r'<a[^>]*href="([^"]+)"[^>]*>\s*<h3[^>]*>(.*?)</h3>', bloque, re.S)
        dias = re.search(r"DEL (\d\d)/(\d\d)/(\d{4}) HASTA EL (\d\d)/(\d\d)/(\d{4})", bloque)
        quien = re.search(r"exhibition-subtitle[^>]*>(.*?)</h4>", bloque, re.S)
        if enlace and dias:
            salida.append(actividad("Museo de la Solidaridad Salvador Allende", "exposicion", nombre(enlace[2]), fecha(*dias.groups()[:3]),
                                    fecha(*dias.groups()[3:]), enlace[1], quien=persona(quien[1]) if quien else None))
    return vigentes(salida, hoy)


def leer_moneda(pagina, hoy):
    """Cuando arriba va el nombre del artista, el título de la muestra es la línea de abajo."""
    salida = []
    for bloque in pagina.split("module--asymmetric__content")[1:]:
        bloque = bloque.split("</article>")[0]
        enlace = re.search(r'asymmetric__title[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', bloque, re.S)
        dias = re.search(r"(\w+)(?: (\d\d?))?, (\d{4}) [/|] (\w+)(?: (\d\d?))?, (\d{4})", limpio(bloque))
        if not enlace or not dias:
            continue
        abajo = re.search(r"asymmetric__location[^>]*>(.*?)</span>", bloque, re.S)
        abajo, quien = limpio(abajo[1]) if abajo else "", persona(enlace[2])
        salida.append(actividad("Centro Cultural Palacio de La Moneda", "exposicion", nombre(abajo if quien and abajo else enlace[2]),
                                fecha(dias[2] or 1, dias[1], dias[3]), fecha(dias[5], dias[4], dias[6]), enlace[1],
                                quien=quien if abajo else None, hora=horario(bloque), precio="gratis" if "Entrada liberada" in bloque else None))
    return vigentes(salida, hoy)


MUSEOS = {
    **{lugar: (lambda hoy, sitio=sitio: [f"https://www.{sitio}.gob.cl/cartelera"], leer_publico(lugar)) for lugar, sitio in PUBLICOS.items()},
    "Museo de Arte Contemporáneo": (lambda hoy: ["https://mac.uchile.cl/exposiciones/"], leer_mac),
    "Museo de la Solidaridad": (lambda hoy: ["https://www.mssa.cl/exposiciones/"], leer_solidaridad),
    "Centro Cultural La Moneda": (lambda hoy: ["https://www.cclm.cl/exposiciones/"], leer_moneda),
}
