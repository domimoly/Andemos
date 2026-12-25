"""Esquema y carga de la base SQLite."""
import hashlib
import sqlite3
import time

from andemos import historial
from andemos.config import BASE, RAIZ

VERSION = 7
DEL_MAPA = ("apertura", "excepcion", "perfil", "actividad", "cercania", "parada", "trazo", "comuna", "lugar", "estacion", "linea")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS linea (id TEXT PRIMARY KEY, nombre TEXT NOT NULL, color TEXT NOT NULL, orden INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS estacion (id TEXT PRIMARY KEY, nombre TEXT NOT NULL, lat REAL NOT NULL, lon REAL NOT NULL);
CREATE TABLE IF NOT EXISTS parada (linea TEXT NOT NULL REFERENCES linea, estacion TEXT NOT NULL REFERENCES estacion,
  orden INTEGER NOT NULL, codigo TEXT NOT NULL, PRIMARY KEY (linea, estacion));
CREATE TABLE IF NOT EXISTS trazo (linea TEXT NOT NULL REFERENCES linea, orden INTEGER NOT NULL, lat REAL NOT NULL,
  lon REAL NOT NULL, PRIMARY KEY (linea, orden));
CREATE TABLE IF NOT EXISTS lugar (id TEXT PRIMARY KEY, nombre TEXT NOT NULL, tipo TEXT NOT NULL, direccion TEXT,
  comuna TEXT, web TEXT, wiki TEXT, horario TEXT, gratis INTEGER, precio TEXT, mascotas INTEGER, nota TEXT,
  accesible INTEGER, cerrado INTEGER NOT NULL, familia INTEGER NOT NULL, resumen TEXT, fuente TEXT, revisado TEXT, lat REAL NOT NULL, lon REAL NOT NULL);
CREATE TABLE IF NOT EXISTS actividad (id INTEGER PRIMARY KEY, lugar TEXT NOT NULL REFERENCES lugar, clase TEXT NOT NULL,
  titulo TEXT NOT NULL, quien TEXT, desde TEXT NOT NULL, hasta TEXT NOT NULL, dias TEXT, hora TEXT, precio TEXT,
  familia INTEGER NOT NULL, enlace TEXT, dura INTEGER, CHECK (desde <= hasta));
CREATE TABLE IF NOT EXISTS apertura (lugar TEXT NOT NULL REFERENCES lugar, dia INTEGER NOT NULL CHECK (dia BETWEEN 1 AND 7),
  abre TEXT NOT NULL, cierra TEXT NOT NULL, PRIMARY KEY (lugar, dia, abre));
CREATE TABLE IF NOT EXISTS excepcion (lugar TEXT NOT NULL REFERENCES lugar, fecha TEXT NOT NULL, abre TEXT, cierra TEXT,
  PRIMARY KEY (lugar, fecha));
CREATE TABLE IF NOT EXISTS perfil (lugar TEXT NOT NULL REFERENCES lugar, red TEXT NOT NULL, url TEXT NOT NULL,
  PRIMARY KEY (lugar, red));
CREATE TABLE IF NOT EXISTS cercania (estacion TEXT NOT NULL REFERENCES estacion, lugar TEXT NOT NULL REFERENCES lugar,
  metros INTEGER NOT NULL, minutos INTEGER NOT NULL, PRIMARY KEY (estacion, lugar));
CREATE TABLE IF NOT EXISTS comuna (nombre TEXT PRIMARY KEY, lat REAL NOT NULL, lon REAL NOT NULL);
CREATE TABLE IF NOT EXISTS carga (id INTEGER PRIMARY KEY, momento INTEGER NOT NULL, crudos INTEGER, sin_nombre INTEGER,
  privados INTEGER, quitados INTEGER, cadenas INTEGER, repetidos INTEGER, sin_datos INTEGER, finales INTEGER, huella TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS estado (id INTEGER PRIMARY KEY, linea TEXT NOT NULL, estacion TEXT NOT NULL,
  abierta INTEGER NOT NULL, detalle TEXT, desde INTEGER NOT NULL, hasta INTEGER, cortado INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS historial (id TEXT NOT NULL, lugar TEXT NOT NULL, clase TEXT NOT NULL, titulo TEXT NOT NULL,
  desde TEXT NOT NULL, hasta TEXT NOT NULL, PRIMARY KEY (id, titulo, desde));
CREATE TABLE IF NOT EXISTS consulta (id INTEGER PRIMARY KEY CHECK (id = 1), momento INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS estado_actual ON estado (hasta, linea, estacion);
"""


def conectar(ruta=None):
    db = sqlite3.connect(ruta or BASE, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    if db.execute("PRAGMA user_version").fetchone()[0] != VERSION:
        for tabla in (*DEL_MAPA, "carga"):
            db.execute(f"DROP TABLE IF EXISTS {tabla}")
        db.execute(f"PRAGMA user_version = {VERSION}")
    db.executescript(ESQUEMA)
    if "cortado" not in [c["name"] for c in db.execute("PRAGMA table_info(estado)")]:
        db.execute("ALTER TABLE estado ADD COLUMN cortado INTEGER NOT NULL DEFAULT 0")
    return db


def huella():
    """Resume lo que dicen los archivos de datos. La fecha no sirve: un ZIP descomprimido trae la suya."""
    h = hashlib.sha256()
    for a in sorted((RAIZ / "datos").rglob("*.*")):
        if a.suffix in (".json", ".csv"):
            h.update(a.read_bytes())
    return h.hexdigest()


def al_dia(db):
    """Falso si la base está vacía o si algún archivo de datos cambió desde la última carga."""
    ultima = db.execute("SELECT huella FROM carga ORDER BY id DESC LIMIT 1").fetchone()
    return ultima is not None and ultima[0] == huella()


def cargar(db, d):
    """Reemplaza los datos del mapa en una sola transacción. El historial no se borra."""
    with db:
        for tabla in DEL_MAPA:
            db.execute(f"DELETE FROM {tabla}")
        db.executemany("INSERT INTO linea VALUES (?, ?, ?, ?)",
                       [(l["id"], l["nombre"], l["color"], i) for i, l in enumerate(d["lineas"])])
        db.executemany("INSERT INTO estacion VALUES (:id, :nombre, :lat, :lon)", list(d["estaciones"].values()))
        db.executemany("INSERT INTO parada VALUES (?, ?, ?, ?)",
                       [(l["id"], e, i, d["estaciones"][e]["codigos"][l["id"]])
                        for l in d["lineas"] for i, e in enumerate(l["estaciones"])])
        db.executemany("INSERT INTO trazo VALUES (?, ?, ?, ?)",
                       [(l["id"], i, p["lat"], p["lon"]) for l in d["lineas"] for i, p in enumerate(l["trazo"])])
        db.executemany("INSERT INTO lugar VALUES (:id, :nombre, :tipo, :direccion, :comuna, :web, :wiki, :horario, "
                       ":gratis, :precio, :mascotas, :nota, :accesible, :cerrado, :familia, :resumen, :fuente, :revisado, :lat, :lon)", d["lugares"])
        db.executemany("INSERT INTO perfil VALUES (?, ?, ?)",
                       [(l["id"], red, url) for l in d["lugares"] for red, url in l["redes"].items()])
        db.executemany("INSERT INTO apertura VALUES (?, ?, ?, ?)",
                       [(l["id"], dia, *t) for l in d["lugares"] for dia, horas in l["turnos"].items() for t in horas])
        db.executemany("INSERT INTO excepcion VALUES (?, ?, ?, ?)",
                       [(l["id"], fecha, *(horas[0] if horas else (None, None))) for l in d["lugares"] for fecha, horas in l["fechas"].items()])
        db.executemany("INSERT INTO actividad (lugar, clase, titulo, quien, desde, hasta, dias, hora, precio, familia, enlace, dura) VALUES "
                       "(:lugar, :clase, :titulo, :quien, :desde, :hasta, :dias, :hora, :precio, :familia, :enlace, :dura)", d["actividades"])
        historial.anotar(db)
        db.executemany("INSERT INTO cercania VALUES (?, ?, ?, ?)", d["cercanias"])
        db.executemany("INSERT INTO comuna VALUES (:nombre, :lat, :lon)", d["comunas"])
        db.execute("INSERT INTO carga (momento, crudos, sin_nombre, privados, quitados, cadenas, repetidos, sin_datos, finales, huella) "
                   "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (int(time.time()), *(d["cuenta"][k] for k in
                                        ("crudos", "sin_nombre", "privados", "quitados", "cadenas", "repetidos", "sin_datos", "finales")), huella()))


def datos(db):
    """Todo lo que necesita la página, en un solo objeto."""
    def filas(sql):
        return [dict(f) for f in db.execute(sql)]

    def filas_de(lugar):
        return [{k: f[k] for k in f.keys() if f[k] not in (None, 0)} for f in db.execute(
            "SELECT clase, titulo, quien, desde, hasta, dias, hora, precio, familia, enlace, dura FROM actividad "
            "WHERE lugar = ? ORDER BY hasta, desde, hora", (lugar,))]
    lineas = filas("SELECT id, nombre, color FROM linea ORDER BY orden")
    for l in lineas:
        l["estaciones"] = [f["estacion"] for f in db.execute(
            "SELECT estacion FROM parada WHERE linea = ? ORDER BY orden", (l["id"],))]
        l["trazo"] = [[round(f["lat"], 5), round(f["lon"], 5)] for f in db.execute(
            "SELECT lat, lon FROM trazo WHERE linea = ? ORDER BY orden", (l["id"],))]
    estaciones = filas("SELECT id, nombre, lat, lon FROM estacion ORDER BY nombre")
    for e in estaciones:
        e["lineas"] = [l["id"] for l in lineas if e["id"] in l["estaciones"]]
        e["cerca"] = [[f["lugar"], f["metros"], f["minutos"]] for f in db.execute(
            "SELECT lugar, metros, minutos FROM cercania WHERE estacion = ? ORDER BY metros", (e["id"],))]
    lugares = [{k: v for k, v in l.items() if v is not None} for l in filas("SELECT * FROM lugar ORDER BY nombre")]
    for l in lugares:
        redes = {f["red"]: f["url"] for f in db.execute("SELECT red, url FROM perfil WHERE lugar = ?", (l["id"],))}
        if redes:
            l["redes"] = redes
        for f in db.execute("SELECT dia, abre, cierra FROM apertura WHERE lugar = ? ORDER BY dia, abre", (l["id"],)):
            l.setdefault("abre", {}).setdefault(str(f["dia"]), []).append([f["abre"], f["cierra"]])
        for f in db.execute("SELECT fecha, abre, cierra FROM excepcion WHERE lugar = ?", (l["id"],)):
            l.setdefault("fechas", {})[f["fecha"]] = [[f["abre"], f["cierra"]]] if f["abre"] else []
        agenda = filas_de(l["id"])
        if agenda:
            l["actividades"] = agenda
    return {"lineas": lineas, "estaciones": estaciones, "lugares": lugares, "comunas": filas("SELECT * FROM comuna"),
            "historial": historial.resumen(db)}
