"""Convierte los datos crudos en líneas, estaciones, lugares y cercanías."""
import json
import math
import re
import urllib.parse
from collections import Counter

from andemos.agenda import CINETECA, con_lugar, leer_actividades, plano, turnos
from andemos.carteleras import juntar
from andemos.config import CRUDO, DESVIO, METROS_POR_MINUTO, MINUTOS_MAX, RAIZ, REDES
from andemos.solicitudes import como_lugar, leer_aprobados

ALIAS = {"U.L.A.": "Unión Latinoamericana", "Pdte. Pedro Aguirre Cerda": "Presidente Pedro Aguirre Cerda",
         "Simón Bolivar": "Simón Bolívar"}
TIPOS = {"museum": "museo", "gallery": "galeria", "theatre": "teatro", "arts_centre": "centro", "library": "biblioteca",
         "cinema": "cine", "planetarium": "planetario"}
POR_NOMBRE = [(r"^(centro cultural|casa de la cultura|corporacion cultural|fundacion cultural)", "centro"),
              (r"^(sala )?museo\b", "museo"), (r"^galer", "galeria"), (r"^anfiteatro|al aire libre$", "anfiteatro")]
COMUNES = {"de", "del", "la", "el", "los", "las", "y", "en", "a", "centro", "cultural", "teatro", "sala", "museo",
           "galeria", "arte", "biblioteca", "santiago", "chile"}
DIAS = {"Mo": "lun", "Tu": "mar", "We": "mié", "Th": "jue", "Fr": "vie", "Sa": "sáb", "Su": "dom", "PH": "festivos",
        "off": "cerrado", "closed": "cerrado"}


def leer(nombre):
    return json.loads((CRUDO / f"{nombre}.json").read_text(encoding="utf-8"))


def metros(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a["lat"], a["lon"], b["lat"], b["lon"]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


def minutos(distancia):
    return max(1, round(distancia * DESVIO / METROS_POR_MINUTO))


def limpiar_estaciones(estado, osm):
    """Los nombres y el orden vienen del Metro; las coordenadas, de OpenStreetMap."""
    puntos = {}
    for e in osm["elements"]:
        if e["tags"].get("network") == "Metro de Santiago":
            puntos.setdefault(plano(e["tags"].get("name")), []).append(e)
    lineas, estaciones = [], {}
    for clave, linea in estado.items():
        ids = []
        for e in linea["estaciones"]:
            nombre = re.sub(r" L\d+A?$", "", e["nombre"].strip())
            nombre = ALIAS.get(nombre, nombre)
            id_ = plano(nombre).replace(" ", "-")
            if id_ not in estaciones:
                p = puntos.get(plano(nombre))
                if not p:
                    raise ValueError(f"Falta la ubicación de la estación {nombre}")
                estaciones[id_] = {"id": id_, "nombre": nombre, "lineas": [], "codigos": {},
                                   "lat": round(sum(x["lat"] for x in p) / len(p), 6),
                                   "lon": round(sum(x["lon"] for x in p) / len(p), 6)}
            estaciones[id_]["lineas"].append(clave.upper())
            estaciones[id_]["codigos"][clave.upper()] = e["codigo"]
            ids.append(id_)
        lineas.append({"id": clave.upper(), "nombre": "Línea " + clave[1:].upper(), "estaciones": ids})
    return lineas, estaciones


def unir(tramos):
    """Junta los tramos de una línea en un solo recorrido, aunque vengan desordenados o al revés."""
    tramos = [t for t in tramos if len(t) > 1]
    camino = tramos.pop(0)
    while tramos:
        i, modo, _ = min(((i, m, metros(a, b)) for i, t in enumerate(tramos) for m, a, b in (
            ("final", camino[-1], t[0]), ("final_rev", camino[-1], t[-1]),
            ("inicio", camino[0], t[-1]), ("inicio_rev", camino[0], t[0]))), key=lambda x: x[2])
        t = tramos.pop(i)
        if modo.endswith("rev"):
            t = t[::-1]
        camino = camino + t if modo.startswith("final") else t + camino
    return camino


def recortar(trazo, a, b):
    """Deja el trazo solo entre la primera y la última estación, sin las colas de maniobra."""
    i, j = sorted(min(range(len(trazo)), key=lambda k: metros(trazo[k], e)) for e in (a, b))
    return trazo[i:j + 1]


def trazar_lineas(lineas, estaciones, osm):
    for linea in lineas:
        r = next(e for e in osm["elements"] if e["tags"]["ref"] == linea["id"])
        linea["color"] = r["tags"]["colour"]
        trazo = unir([m["geometry"] for m in r["members"] if m["type"] == "way" and not m["role"]])
        linea["trazo"] = recortar(trazo, *(estaciones[linea["estaciones"][i]] for i in (0, -1)))


def tipo(tags):
    t = tags.get("tourism") if tags.get("tourism") in TIPOS else tags.get("amenity")
    nombre = plano(tags.get("name"))
    return next((v for patron, v in POR_NOMBRE if re.search(patron, nombre)), TIPOS[t])


def direccion(t):
    calle = t.get("addr:street") or t.get("addr:full")
    return " ".join(x for x in (calle, t.get("addr:housenumber")) if x) if calle else None


def enlace(url):
    url = (url or "").split(";")[0].strip()
    if not url:
        return None
    url = url if re.match(r"https?://", url) else "https://" + url
    return url if re.match(r"https?://[\w.-]+\.\w{2,}(/|$|\?)", url) else None


def wikipedia(valor):
    m = re.fullmatch(r"(\w{2}):(.+)", valor or "")
    return f"https://{m[1]}.wikipedia.org/wiki/{urllib.parse.quote(m[2].replace(' ', '_'))}" if m else None


def horario(valor):
    """Pasa 'Tu-Su 10:00-18:00' a 'mar a dom 10:00-18:00'. Los formatos raros se descartan."""
    if not valor or not re.fullmatch(r"(?:(?:Mo|Tu|We|Th|Fr|Sa|Su|PH|off|closed|\d\d:\d\d)|[ ,;-])+", valor):
        return None
    if any("04:00" < fin < inicio for inicio, fin in re.findall(r"(\d\d:\d\d)-(\d\d:\d\d)", valor)):
        return None  # cierra antes de abrir: está mal escrito en el origen
    texto = re.sub(r"(Mo|Tu|We|Th|Fr|Sa|Su)-(Mo|Tu|We|Th|Fr|Sa|Su)", r"\1 a \2", valor)
    return re.sub(r"[A-Za-z]{2,6}", lambda m: DIAS.get(m[0], m[0]), texto).replace(",", ", ").replace(";", "; ").replace("  ", " ")


def mismos(a, b):
    """Un mismo lugar suele estar dos veces: como punto y como edificio, o con el nombre más corto."""
    d = metros(a, b)
    pa, pb = set(plano(a["nombre"]).split()), set(plano(b["nombre"]).split())
    if pa == pb:
        return d < 250
    corto, largo = sorted((pa, pb), key=len)
    return d < 120 and corto <= largo and bool(corto - COMUNES)


def limpiar_lugares(osm, correcciones):
    cuenta = Counter(crudos=len(osm["elements"]))
    lugares = []
    for e in osm["elements"]:
        t = {**e["tags"], **correcciones["cambiar"].get(f"{e['type']}/{e['id']}", {})}
        t["name"] = correcciones["nombres"].get(t.get("name"), t.get("name"))
        if not t["name"]:
            cuenta["sin_nombre"] += 1
        elif t.get("access") in ("private", "permit", "no"):
            cuenta["privados"] += 1
        elif t["name"] in correcciones["quitar"]:
            cuenta["quitados"] += 1
        elif re.search(correcciones["cadenas"], t["name"]):
            cuenta["cadenas"] += 1
        else:
            centro = e.get("center", e)
            lugares.append({
                "id": f"{e['type']}/{e['id']}", "nombre": t["name"].strip(), "tipo": tipo(t),
                "direccion": direccion(t), "comuna": correcciones["nombres"].get(t.get("addr:city"), t.get("addr:city")),
                "web": enlace(t.get("website") or t.get("contact:website")), "wiki": wikipedia(t.get("wikipedia")),
                "horario": horario(t.get("opening_hours")), "gratis": {"no": 1, "yes": 0}.get(t.get("fee")),
                "accesible": {"yes": 1, "limited": 2, "no": 0}.get(t.get("wheelchair")),
                "mascotas": {"yes": 1, "leashed": 1, "no": 0}.get(t.get("dog")), "wikidata": t.get("wikidata"),
                "lat": round(centro["lat"], 6), "lon": round(centro["lon"], 6)})
    unicos = []
    for l in sorted(lugares, key=lambda l: (-sum(v is not None for v in l.values()), -len(l["nombre"]), l["id"])):
        repetido = next((u for u in unicos if mismos(l, u)), None)
        if repetido:
            cuenta["repetidos"] += 1
            for k, v in l.items():
                if repetido[k] is None:
                    repetido[k] = v
        else:
            unicos.append(l)
    cuenta["finales"] = len(unicos)
    return sorted(unicos, key=lambda l: plano(l["nombre"])), cuenta


def completar(lugares, fichas, wikidata):
    """Agrega lo que se confirmó en el sitio de cada lugar. Eso manda por sobre OpenStreetMap y Wikidata."""
    por_id = {l["id"]: l for l in lugares}
    for l in lugares:
        l.update(dict.fromkeys(("resumen", "precio", "nota", "fuente", "revisado")), cerrado=0, familia=0, fechas={})
        l["redes"] = {red: REDES[red] + usuario for red, usuario in wikidata.get(l.pop("wikidata"), {}).items()}
    sueltas = [(l["id"], g) for l in lugares for g in fichas["grupos"] if re.search(g["nombre"], l["nombre"])]
    for id_, f in [*((id_, {**g, "nombre": por_id[id_]["nombre"]}) for id_, g in sueltas), *fichas["lugares"].items()]:
        l = por_id[id_]
        l.update({k: f[k] for k in ("nombre", "resumen", "precio", "nota", "horario", "web", "fuente") if k in f})
        l["redes"].update(f.get("redes", {}))
        l["cerrado"], l["familia"] = int(f.get("cerrado", False)), int(f.get("familia", False))
        l["fechas"] = {fecha: [tuple(t.split("-")) for t in horas.split(", ")] if horas != "cerrado" else [] for fecha, horas in f.get("fechas", {}).items()}
        l["revisado"] = f.get("revisado", fichas["revisado"])
        if "entrada" in f:
            l["gratis"] = {"gratis": 1, "pagada": 0, "mixta": 2}[f["entrada"]]
        if "mascotas" in f:
            l["mascotas"] = {"no": 0, "si": 1, "afuera": 2}[f["mascotas"]]
        if "accesible" in f:
            l["accesible"] = {"no": 0, "si": 1, "parcial": 2}[f["accesible"]]
    for l in lugares:
        l["turnos"] = turnos(l["horario"])


def sumar_aprobados(lugares, fichas, aprobados):
    """Los que ya estaban en el mapa no se repiten: solo completan su ficha si no tenía una."""
    for s in aprobados:
        lugar, ficha = como_lugar(s)
        igual = next((l for l in lugares if mismos(l, lugar)), None)
        if igual is None:
            lugares.append(lugar)
        fichas["lugares"].setdefault((igual or lugar)["id"], ficha)


def con_lo_minimo(lugares, actividades):
    """Un lugar se muestra si se sabe su dirección o algún dato con que comprobarlo. Con solo un punto en el mapa no basta."""
    con_agenda = {a["lugar"] for a in actividades}
    datos = ("direccion", "web", "wiki", "horario", "resumen", "gratis", "accesible")
    return [l for l in lugares if any(l[k] is not None for k in datos) or l["redes"] or l["id"] in con_agenda]


def distinguir(lugares, estaciones, cercanias):
    """Hay 6 Bibliometro y varias bibliotecas municipales: se les suma la estación, la comuna o la calle."""
    cerca = {}
    for estacion, lugar, _, min_ in cercanias:
        if lugar not in cerca or min_ < cerca[lugar][1]:
            cerca[lugar] = (estaciones[estacion]["nombre"], min_)
    veces = Counter(l["nombre"] for l in lugares)
    usados = set()
    for l in lugares:
        if veces[l["nombre"]] == 1:
            continue
        estacion, min_ = cerca.get(l["id"], (None, 99))
        opciones = [estacion if min_ <= 2 else None, l["comuna"], estacion, l["direccion"]]
        nombre = next((n for n in (f"{l['nombre']}, {x}" for x in opciones if x) if n not in usados), l["nombre"])
        usados.add(nombre)
        l["nombre"] = nombre


def calcular_cercanias(estaciones, lugares):
    filas = []
    for e in estaciones.values():
        for l in lugares:
            if abs(e["lat"] - l["lat"]) < 0.02 and abs(e["lon"] - l["lon"]) < 0.02:
                d = metros(e, l)
                if minutos(d) <= MINUTOS_MAX:
                    filas.append((e["id"], l["id"], round(d), minutos(d)))
    return sorted(filas, key=lambda f: (f[0], f[2]))


def limpiar():
    correcciones = json.loads((RAIZ / "datos" / "correcciones.json").read_text(encoding="utf-8"))
    lineas, estaciones = limpiar_estaciones(leer("estado"), leer("estaciones"))
    trazar_lineas(lineas, estaciones, leer("lineas"))
    lugares, cuenta = limpiar_lugares(leer("lugares"), correcciones)
    fichas = json.loads((RAIZ / "datos" / "fichas.json").read_text(encoding="utf-8"))
    aprobados, sin_leer = leer_aprobados(RAIZ / "datos" / "aprobados.csv")
    sumar_aprobados(lugares, fichas, aprobados)
    completar(lugares, fichas, leer("wikidata"))
    for l in lugares:
        l["web"] = enlace(l["web"])
    anotadas, mal_anotadas = leer_actividades(RAIZ / "datos" / "actividades.csv", lugares)
    filas_malas = [f"actividades.csv, {f}" for f in mal_anotadas] + [f"aprobados.csv, {f}" for f in sin_leer]
    leidas = []
    for nombre, funciones in {CINETECA: leer("cineteca"), **leer("calendarios")}.items():
        leidas += con_lugar(funciones, nombre, lugares)
    for funciones in leer("carteleras").values():
        for f in funciones:
            leidas += con_lugar([f], f["lugar"], lugares)
    actividades = juntar(anotadas, leidas)
    for a in actividades:
        a["enlace"] = enlace(a["enlace"])  # viene de otros sitios: solo puede ser una dirección web
    todos, lugares = len(lugares), con_lo_minimo(lugares, actividades)
    cuenta["sin_datos"], cuenta["finales"] = todos - len(lugares), len(lugares)
    cercanias = calcular_cercanias(estaciones, lugares)
    distinguir(lugares, estaciones, cercanias)
    comunas = [{"nombre": c["tags"]["name"], **c["center"]} for c in leer("comunas")["elements"]]
    return {"lineas": lineas, "estaciones": estaciones, "lugares": lugares, "comunas": comunas, "cuenta": cuenta,
            "cercanias": cercanias, "actividades": actividades, "filas_malas": filas_malas, "leidas": leidas}
