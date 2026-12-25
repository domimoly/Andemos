"""Lugares que pidieron sumarse desde la página. La planilla entrega solo las filas que ya se aprobaron."""
import csv
import io
import re

from andemos.agenda import leer_fecha, plano, turnos
from andemos.config import CAJA

COLUMNAS = {"nombre": "Nombre del lugar", "tipo": "Tipo de lugar", "direccion": "Dirección", "lat": "Latitud", "lon": "Longitud",
            "web": "Sitio web o red social", "horario": "Horario", "entrada": "Entrada", "accesible": "Silla de ruedas",
            "resumen": "Descripción", "revisado": "Aprobado el"}
TIPOS = ("museo", "galeria", "teatro", "centro", "biblioteca", "cine", "anfiteatro", "planetario")
SUR, OESTE, NORTE, ESTE = map(float, CAJA.split(","))


def leer_solicitudes(texto):
    """Devuelve los lugares y las filas que no se pudieron usar. Aunque estén aprobadas se revisan igual: las escribió otra persona."""
    buenas, malas = [], []
    for n, fila in enumerate(csv.DictReader(io.StringIO(texto.lstrip("\ufeff"))), 2):
        f = {k: re.sub(r"\s+", " ", fila.get(titulo) or "").strip() for k, titulo in COLUMNAS.items()}
        if not any(f.values()):
            continue
        try:
            lat, lon = (float(f[k].replace(",", ".")) for k in ("lat", "lon"))
            tipo = plano(f["tipo"]).replace("centro cultural", "centro")
            if not 3 <= len(f["nombre"]) <= 90 or tipo not in TIPOS or not (SUR < lat < NORTE and OESTE < lon < ESTE) or not f["direccion"]:
                raise ValueError
            buenas.append({"id": f"pedido/{plano(f['nombre']).replace(' ', '-')}-{abs(round(lat * 1e4))}", "nombre": f["nombre"], "tipo": tipo, "direccion": f["direccion"][:120],
                           "lat": round(lat, 6), "lon": round(lon, 6), "web": f["web"][:300], "horario": f["horario"] if turnos(f["horario"]) else None,
                           "entrada": f["entrada"].lower() if f["entrada"].lower() in ("gratis", "pagada", "mixta") else None,
                           "accesible": {"si": "si", "no": "no", "parcial": "parcial"}.get(plano(f["accesible"])),
                           "resumen": f["resumen"][:160] or None, "revisado": leer_fecha(f["revisado"]) if f["revisado"] else None})
        except (ValueError, IndexError):
            malas.append(f"fila {n}: revisa el nombre, el tipo, la dirección o el punto en el mapa de «{f['nombre']}»")
    return buenas, malas


def como_lugar(s):
    """Lo mismo que se sabe de un lugar de OpenStreetMap, más su ficha."""
    lugar = {**{k: s[k] for k in ("id", "nombre", "tipo", "direccion", "lat", "lon")},
             **dict.fromkeys(("comuna", "web", "wiki", "horario", "gratis", "accesible", "mascotas", "wikidata"))}
    return lugar, {k: s[k] for k in ("nombre", "web", "horario", "entrada", "accesible", "resumen", "revisado") if s[k]}
