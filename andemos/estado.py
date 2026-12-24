"""Lo que se actualiza solo: el estado de la red, con una fila por cada cambio, y las carteleras."""
import re
import threading
import time

from andemos.base import conectar
from andemos.config import CRUDO, METRO
from andemos.extraer import extraer, pedir
from andemos.limpiar import ALIAS, plano


def leer_red(red):
    """Del JSON del Metro a {(línea, estación): (abierta, detalle)}."""
    salida = {}
    for clave, linea in red.items():
        for e in linea["estaciones"]:
            nombre = re.sub(r" L\d+A?$", "", e["nombre"].strip())
            detalle = (e.get("mensaje") or e.get("descripcion") or "").strip()
            salida[clave.upper(), plano(ALIAS.get(nombre, nombre)).replace(" ", "-")] = (str(e["estado"]) == "1", detalle)
    return salida


def guardar(db, red, ahora=None):
    ahora = ahora or int(time.time())
    actual = {(f["linea"], f["estacion"]): f for f in db.execute("SELECT * FROM estado WHERE hasta IS NULL")}
    cambios = 0
    with db:
        for (linea, estacion), (abierta, detalle) in leer_red(red).items():
            antes = actual.get((linea, estacion))
            if antes and (antes["abierta"], antes["detalle"]) == (int(abierta), detalle):
                continue
            if antes:
                db.execute("UPDATE estado SET hasta = ? WHERE id = ?", (ahora, antes["id"]))
                cambios += 1
            db.execute("INSERT INTO estado (linea, estacion, abierta, detalle, desde) VALUES (?, ?, ?, ?, ?)",
                       (linea, estacion, int(abierta), detalle, ahora))
        db.execute("INSERT INTO consulta VALUES (1, ?) ON CONFLICT (id) DO UPDATE SET momento = excluded.momento", (ahora,))
    return cambios


def resumen(db):
    consulta = db.execute("SELECT momento FROM consulta").fetchone()
    cerradas = db.execute("SELECT linea, estacion, detalle, desde FROM estado WHERE hasta IS NULL AND NOT abierta")
    historial = db.execute("SELECT linea, estacion, detalle, desde, hasta FROM estado WHERE NOT abierta "
                           "ORDER BY desde DESC LIMIT 30")
    return {"consultado": consulta["momento"] if consulta else None, "cerradas": [dict(f) for f in cerradas],
            "historial": [dict(f) for f in historial]}


def vigilar(ruta=None, cada=120):
    """Consulta el estado en segundo plano mientras la página está abierta."""
    def ciclo():
        while True:
            try:
                db = conectar(ruta)
                guardar(db, pedir(METRO, espera=15))
                db.close()
            except Exception as e:
                print(f"Metro no respondió ({e}). Se reintenta en {cada} segundos.")
            time.sleep(cada)
    hilo = threading.Thread(target=ciclo, daemon=True)
    hilo.start()
    return hilo


def refrescar(preparar, cada=86400):
    """Una vez al día vuelve a leer las carteleras que se publican como datos y rehace la base."""
    def ciclo():
        while True:
            for nombre in ("cineteca", "calendarios"):
                if time.time() - (CRUDO / f"{nombre}.json").stat().st_mtime < cada:
                    continue
                try:
                    extraer([nombre])
                    preparar()
                except Exception as e:
                    print(f"No se pudo leer {nombre} ({e}). Se reintenta en una hora.")
            time.sleep(3600)
    hilo = threading.Thread(target=ciclo, daemon=True)
    hilo.start()
    return hilo
