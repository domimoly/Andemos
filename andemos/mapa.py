"""Prepara el fondo del mapa (calles, río y parques) en un archivo liviano, sin depender de un servicio externo."""
import json
import math

from andemos.config import WEB
from andemos.limpiar import leer, metros

ESCALA = 1e5


def simplificar(puntos, tolerancia):
    """Douglas-Peucker, con la tolerancia en metros."""
    if len(puntos) < 3:
        return puntos
    k = math.cos(math.radians(puntos[0]["lat"]))
    xy = [(p["lon"] * 111320 * k, p["lat"] * 111320) for p in puntos]
    guardar, pila = {0, len(puntos) - 1}, [(0, len(puntos) - 1)]
    while pila:
        a, b = pila.pop()
        (ax, ay), (bx, by) = xy[a], xy[b]
        largo = math.hypot(bx - ax, by - ay)
        peor, cual = tolerancia, None
        for i in range(a + 1, b):
            x, y = xy[i]
            d = (abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / largo) if largo else math.hypot(x - ax, y - ay)
            if d > peor:
                peor, cual = d, i
        if cual:
            guardar.add(cual)
            pila += [(a, cual), (cual, b)]
    return [puntos[i] for i in sorted(guardar)]


def comprimir(puntos):
    """[lat, lon, dlat, dlon, ...] en enteros: cada punto se guarda como diferencia con el anterior."""
    salida, y, x = [], 0, 0
    for p in puntos:
        a, o = round(p["lat"] * ESCALA), round(p["lon"] * ESCALA)
        salida += [a - y, o - x]
        y, x = a, o
    return salida


def encadenar(tramos):
    """Une los tramos de calle que comparten extremo."""
    def punta(p):
        return round(p["lat"], 5), round(p["lon"], 5)
    inicio = {}
    for t in tramos:
        inicio.setdefault(punta(t[0]), []).append(t)
    usados, cadenas = set(), []
    llegadas = {punta(t[-1]) for t in tramos}
    for t in sorted(tramos, key=lambda t: punta(t[0]) in llegadas):
        if id(t) in usados:
            continue
        cadena = list(t)
        usados.add(id(t))
        while True:
            sigue = next((s for s in inicio.get(punta(cadena[-1]), []) if id(s) not in usados), None)
            if not sigue:
                break
            usados.add(id(sigue))
            cadena += sigue[1:]
        cadenas.append(cadena)
    return cadenas


def largo(puntos):
    return sum(metros(a, b) for a, b in zip(puntos, puntos[1:]))


def area(puntos):
    k = 111320 ** 2 * math.cos(math.radians(puntos[0]["lat"]))
    return abs(sum(a["lon"] * b["lat"] - b["lon"] * a["lat"] for a, b in zip(puntos, puntos[1:] + puntos[:1]))) / 2 * k


def por_nombre(tramos, tolerancia, minimo, nombres):
    """Une cada calle por su nombre. Devuelve [número de nombre, lat, lon, dlat, dlon, ...]."""
    grupos = {}
    for nombre, puntos in tramos:
        grupos.setdefault(nombre, []).append(puntos)
    salida = []
    for nombre, grupo in grupos.items():
        for c in encadenar(grupo):
            if largo(c) > minimo:
                salida.append([nombres.setdefault(nombre, len(nombres))] + comprimir(simplificar(c, tolerancia)))
    return salida


def armar_mapa(base, calles):
    vias = {"motorway": "autopistas", "trunk": "autopistas", "primary": "grandes", "secondary": "medianas",
            "tertiary": "medianas"}
    tramos = {"autopistas": [], "grandes": [], "medianas": [], "chicas": []}
    rio, parques = [], []
    for e in base["elements"] + calles["elements"]:
        t = e["tags"]
        if "highway" in t:
            tramos[vias.get(t["highway"], "chicas")].append((t.get("name", ""), e["geometry"]))
        elif t.get("waterway") == "river":
            rio.append(e["geometry"])
        elif t.get("leisure") == "park":
            contornos = [e["geometry"]] if "geometry" in e else encadenar(
                [m["geometry"] for m in e.get("members", []) if m.get("geometry") and m.get("role") != "inner"])
            parques += [c for c in contornos if len(c) > 3 and area(c) > 30000]
    nombres = {}
    fondo = {"autopistas": por_nombre(tramos["autopistas"], 9, 300, nombres),
             "grandes": por_nombre(tramos["grandes"], 7, 120, nombres),
             "rio": [comprimir(simplificar(c, 10)) for c in encadenar(rio) if largo(c) > 300],
             "parques": [comprimir(simplificar(c, 8)) for c in parques]}
    detalle = {"medianas": por_nombre(tramos["medianas"], 6, 60, nombres),
               "chicas": por_nombre(tramos["chicas"], 5, 40, nombres), "nombres": list(nombres)}
    return fondo, detalle


def guardar_mapa():
    fondo, detalle = armar_mapa(leer("base"), leer("calles"))
    for nombre, datos in (("mapa", fondo), ("calles", detalle)):
        ruta = WEB / f"{nombre}.json"
        ruta.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"{ruta.name}: {ruta.stat().st_size // 1024} KB")
