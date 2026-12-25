"""Lugares que pidieron sumarse desde la página y ya se aprobaron. Están en datos/aprobados.csv."""
from andemos.agenda import leer_fecha, leer_tabla, plano, turnos
from andemos.config import CAJA

TIPOS = ("museo", "galeria", "teatro", "centro", "biblioteca", "cine", "anfiteatro", "planetario")
SUR, OESTE, NORTE, ESTE = map(float, CAJA.split(","))


def leer_aprobados(ruta):
    """Devuelve los lugares y la lista de filas que no se pudieron usar, para avisar sin botar la página."""
    buenos, malas = [], []
    for n, f in leer_tabla(ruta):
        try:
            lat, lon = (float(f[k].replace(",", ".")) for k in ("lat", "lon"))
            tipo, entrada, accesible = (plano(f[k] or "") for k in ("tipo", "entrada", "accesible"))
            tipo = tipo.replace("centro cultural", "centro")
            if tipo not in TIPOS or not f["nombre"] or not f["direccion"] or not (SUR < lat < NORTE and OESTE < lon < ESTE) \
                    or f["horario"] and not turnos(f["horario"]) or entrada not in ("", "gratis", "pagada", "mixta") or accesible not in ("", "si", "no", "parcial"):
                raise ValueError
            buenos.append({**f, "id": f"aprobado/{plano(f['nombre']).replace(' ', '-')}-{abs(round(lat * 1e4))}", "tipo": tipo, "lat": round(lat, 6), "lon": round(lon, 6),
                           "entrada": entrada, "accesible": accesible, "revisado": leer_fecha(f["revisado"]) if f["revisado"] else None})
        except (AttributeError, IndexError, KeyError, TypeError, ValueError):
            malas.append(f"fila {n}: revisa los datos de «{f.get('nombre')}»")
    return buenos, malas


def como_lugar(s):
    """Lo mismo que se sabe de un lugar de OpenStreetMap, más su ficha."""
    lugar = {**{k: s[k] for k in ("id", "nombre", "tipo", "direccion", "comuna", "lat", "lon")},
             **dict.fromkeys(("web", "wiki", "horario", "gratis", "accesible", "mascotas", "wikidata"))}
    return lugar, {k: s[k] for k in ("nombre", "web", "horario", "entrada", "accesible", "resumen", "revisado") if s[k]}
