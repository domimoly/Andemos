"""Actividades: las que se anotan en datos/actividades.csv, la cartelera de la Cineteca y los calendarios públicos de otros sitios."""
import csv
import html
import io
import json
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone

CLASES = ("exposicion", "pelicula", "documental", "teatro", "danza", "musica", "taller", "feria", "visita")
SEMANA = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")
DIAS = "lunes|martes|miércoles|jueves|viernes|sábado|domingo"
CINETECA = "Cineteca Nacional de Chile"


def plano(texto):
    base = unicodedata.normalize("NFKD", texto or "")
    return " ".join(re.findall(r"[a-z0-9]+", "".join(c for c in base if not unicodedata.combining(c)).lower()))


def dias(texto):
    """De 'mar a jue, sáb' a [2, 3, 4, 6]. El lunes es 1, igual que en el calendario ISO."""
    salida = []
    for desde, hasta in re.findall(r"(lun|mar|mié|jue|vie|sáb|dom)(?: a (lun|mar|mié|jue|vie|sáb|dom))?", texto or ""):
        a = SEMANA.index(desde)
        largo = (SEMANA.index(hasta) - a) % 7 if hasta else 0
        salida += [(a + i) % 7 + 1 for i in range(largo + 1)]
    return sorted(set(salida))


def turnos(horario):
    """De 'mar a vie 10:00-18:00; sáb 11:00-14:00' a {2: [('10:00', '18:00')], ...}. Si un día se repite, vale lo último."""
    salida = {}
    for parte in (horario or "").split(";"):
        horas = re.findall(r"(\d\d:\d\d)-(\d\d:\d\d)", parte)
        for d in dias(parte) or ([] if re.search("festivo|feriado", parte) else range(1, 8)):
            salida[d] = horas
    return {d: h for d, h in sorted(salida.items()) if h}


def leer_fecha(texto):
    """Acepta 2026-12-26 y también 26-12-2026, que es como la deja Excel al guardar."""
    n = [int(x) for x in re.findall(r"\d+", texto)]
    return (date(*n) if n[0] > 31 else date(n[2], n[1], n[0])).isoformat()


def leer_tabla(ruta):
    """Las filas de un CSV con su número, lo haya guardado Excel o un editor de texto. Las vacías se saltan."""
    crudo = ruta.read_bytes()
    try:
        texto = crudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = crudo.decode("cp1252")
    for n, f in enumerate(csv.DictReader(io.StringIO(texto), delimiter=";" if ";" in texto.split("\n")[0] else ","), 2):
        f = {k: (v or "").strip() or None for k, v in f.items() if k}
        if any(f.values()):
            yield n, f


def leer_actividades(ruta, lugares):
    """Devuelve las actividades y la lista de filas que no se pudieron usar, para avisar sin botar la página."""
    por_nombre = {l["nombre"]: l["id"] for l in lugares}
    buenas, malas = [], []
    for n, f in leer_tabla(ruta):
        try:
            a = {"lugar": por_nombre[f["lugar"]], "clase": f["clase"], "titulo": f["titulo"], "quien": f["quien"],
                 "desde": leer_fecha(f["desde"]), "hasta": leer_fecha(f["hasta"] or f["desde"]),
                 "dias": "".join(map(str, dias(f["dias"]))) or None, "hora": f["hora"], "precio": f["precio"],
                 "familia": int(f["familia"] is not None), "enlace": f["enlace"],
                 "dura": int(f["dura"]) if f.get("dura") else None}
        except KeyError:
            malas.append(f"fila {n}: no hay ningún lugar que se llame «{f.get('lugar')}»")
            continue
        except (TypeError, ValueError, IndexError):
            malas.append(f"fila {n}: revisa las fechas y la duración de «{f.get('titulo')}»")
            continue
        if a["clase"] not in CLASES or not a["titulo"] or a["desde"] > a["hasta"]:
            malas.append(f"fila {n}: revisa la clase, el título o las fechas de «{a['titulo']}»")
        else:
            buenas.append(a)
    return buenas, malas


def leer_cartelera(pagina):
    """Lee las funciones que la Cineteca publica como schema.org/Event dentro de su página."""
    salida = []
    for bloque in re.findall(r'<script type="application/ld\+json">(.*?)</script>', pagina, re.S):
        e = json.loads(bloque)
        if e.get("@type") != "Event":
            continue
        texto = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(e.get("description", ""))))
        inicio = datetime.fromisoformat(e["startDate"])
        inicio = inicio.replace(tzinfo=None) - inicio.utcoffset()  # su sitio descuenta dos veces la diferencia horaria
        dicha = re.search(rf"\b{inicio.day} de {MESES[inicio.month - 1]} \| (\d\d?:\d\d) horas", texto)
        director = re.search(r"(?:Dirección|Director): (.{2,90}?)(?= ?(?:Género|Gui[oó]n|Escritor|Productor|Reparto|Funciones|Cámara|Año|Duración|País|Sinopsis|\.? *$))", texto)
        anio = re.search(r"Año: (\d{4})", texto)
        dura = re.search(r"Duración: (\d+)", texto)
        salida.append({"titulo": html.unescape(e["name"]), "quien": ", ".join(x[1] for x in (director, anio) if x) or None,
                       "clase": "documental" if re.search("género: documental", texto, re.I) else "pelicula" if re.search("Dirección:|Director:", texto) else "visita",
                       "desde": inicio.date().isoformat(), "hora": dicha[1] if dicha else inicio.strftime("%H:%M"),
                       "precio": "gratis" if str(e.get("offers", {}).get("price")) == "0" else None,
                       "familia": int("doblada" in texto.lower()), "enlace": e["url"], "dura": int(dura[1]) if dura else None})
    return sorted(salida, key=lambda a: (a["desde"], a["hora"]))


def leer_momento(texto):
    """De 20270106T203000 a fecha y hora; si viene sin hora es una actividad de todo el día."""
    d = datetime.strptime(texto.rstrip("Z"), "%Y%m%dT%H%M%S" if "T" in texto else "%Y%m%d")
    return d.replace(tzinfo=timezone.utc).astimezone().replace(tzinfo=None) if texto.endswith("Z") else d


def leer_calendario(texto, clase):
    """Lee un calendario iCal, el formato que los sitios publican para suscribirse desde el teléfono."""
    salida = []
    for bloque in re.sub(r"\r?\n[ \t]", "", texto).split("BEGIN:VEVENT")[1:]:
        campos = {}
        for clave, valor in re.findall(r"^([A-Z-]+)(?:;[^:\r\n]*)?:(.*?)\r?$", bloque, re.M):
            campos.setdefault(clave, re.sub(r"\\([,;\\])", r"\1", valor.replace("\\n", "\n")).strip())
        if "DTSTART" not in campos or not campos.get("SUMMARY"):
            continue
        inicio, detalle = leer_momento(campos["DTSTART"]), campos.get("DESCRIPTION", "").replace("\xa0", " ")
        fin, con_hora = leer_momento(campos.get("DTEND", campos["DTSTART"])), "T" in campos["DTSTART"]
        minutos = (fin.hour - inicio.hour) * 60 + fin.minute - inicio.minute
        if fin > inicio and (not con_hora or minutos < 0):  # termina pasada la medianoche o es de todo el día
            fin -= timedelta(1)
            minutos += 1440
        director = re.search(r"Dirección(?: y \w+)?:? ([^|\n]+?) *[|\n]", detalle)
        dias_dichos = re.search(rf"\b({DIAS})s? (a|y) ({DIAS})s?\b", detalle.lower())
        salida.append({"titulo": campos["SUMMARY"], "quien": director[1] if director else None, "clase": clase,
                       "desde": inicio.date().isoformat(), "hasta": fin.date().isoformat(),
                       "dias": "".join(map(str, dias(f"{dias_dichos[1][:3]} {dias_dichos[2]} {dias_dichos[3][:3]}"))) if dias_dichos else None,
                       "hora": inicio.strftime("%H:%M") if con_hora else None, "precio": None, "familia": 0,
                       "enlace": campos.get("URL"), "dura": minutos if con_hora and 0 < minutos < 480 else None})
    return salida


def con_lugar(funciones, nombre, lugares):
    id_ = next((l["id"] for l in lugares if l["nombre"] == nombre), None)
    return [{"hasta": f["desde"], "dias": None, "dura": None, **f, "lugar": id_} for f in funciones if id_]


def por_vencer(actividades, hoy, plazo=14):
    """Lugares que se quedan sin actividades dentro del plazo, con la fecha de la última."""
    ultima = {}
    for a in actividades:
        ultima[a["lugar"]] = max(a["hasta"], ultima.get(a["lugar"], ""))
    limite = (date.fromisoformat(hoy) + timedelta(plazo)).isoformat()
    return sorted(((f, l) for l, f in ultima.items() if f <= limite))
