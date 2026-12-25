"""Recuerda las actividades que ya pasaron. Los sitios las borran, y sin esto no se podría comparar un mes con otro."""
import csv
import io
import re
from collections import Counter
from datetime import date

CAMPOS = ("id", "lugar", "clase", "titulo", "desde", "hasta")
INICIO = "2026-12"  # antes de ese mes Andemos no existía
ADELANTE = 5
FORMULA = re.compile(r"[=+\-@\t\r]")  # Excel ejecuta las celdas que parten así; con un apóstrofo las muestra como texto


def anotar(db, hoy=None):
    """Lo que todavía no empieza se vuelve a escribir en cada carga: si una función se cancela, no queda en el historial."""
    db.execute("DELETE FROM historial WHERE desde > ?", (hoy or date.today().isoformat(),))
    db.execute("INSERT INTO historial SELECT l.id, l.nombre, a.clase, a.titulo, a.desde, a.hasta FROM actividad a JOIN lugar l ON l.id = a.lugar "
               "WHERE true ON CONFLICT (id, titulo, desde) DO UPDATE SET lugar = excluded.lugar, clase = excluded.clase, hasta = excluded.hasta")


def leer(db):
    return [dict(f) for f in db.execute(f"SELECT {', '.join(CAMPOS)} FROM historial ORDER BY desde, lugar, titulo")]


def a_csv(filas):
    salida = io.StringIO()
    tabla = csv.DictWriter(salida, CAMPOS, delimiter=";", lineterminator="\n")
    tabla.writeheader()
    tabla.writerows({k: f"'{v}" if FORMULA.match(str(v)) else v for k, v in f.items()} for f in filas)
    return "\ufeff" + salida.getvalue()


def sumar(db, texto):
    """Agrega un historial guardado antes, sin tocar lo que ya se sabe."""
    filas = [{k: v[1:] if v and v[0] == "'" and FORMULA.match(v[1:]) else v for k, v in f.items()}
             for f in csv.DictReader(io.StringIO(texto.lstrip("\ufeff")), delimiter=";")]
    db.executemany("INSERT OR IGNORE INTO historial VALUES (:id, :lugar, :clase, :titulo, :desde, :hasta)", filas)


def resumen(db, hoy=None):
    """Cuántas actividades distintas hubo cada mes y en qué lugares hay más."""
    filas, hoy = leer(db), hoy or date.today().isoformat()
    n = int(hoy[:4]) * 12 + int(hoy[5:7]) - 1
    meses = [f"{m // 12}-{m % 12 + 1:02}" for m in range(n - 11, n + ADELANTE + 1)]
    por_mes = [[m, len({(f["id"], f["titulo"]) for f in filas if f["desde"] <= f"{m}-31" and f["hasta"] >= f"{m}-01"})] for m in meses if m >= INICIO]
    return {"meses": por_mes, "lugares": [list(x) for x in Counter(id_ for id_, _ in {(f["id"], f["titulo"]) for f in filas}).most_common(10)]}
