"""Descarga los datos crudos: OpenStreetMap (Overpass), Wikidata, las carteleras y el estado de metro.cl."""
import json
import time
import urllib.parse
import urllib.request
from datetime import date

from andemos.agenda import leer_calendario, leer_cartelera, leer_tabla
from andemos.carteleras import SITIOS
from andemos.config import AGENTE, CAJA, CARTELERA, CONSULTAS, CRUDO, METRO, OVERPASS, PROPIEDADES, RAIZ, SOLICITUDES, WIKIDATA
from andemos.solicitudes import leer_solicitudes

DIARIAS = ("calendarios", "cineteca", "carteleras") + (("solicitudes",) if SOLICITUDES else ())
TOPE = 20_000_000  # ninguna de estas páginas pesa tanto: si llega algo así, no se lee
fallas = []


def avisar(nombre, error):
    fallas.append(nombre)
    print(f"{nombre} no respondió ({error})")


def pedir_texto(url, datos=None, espera=30):
    cuerpo = urllib.parse.urlencode(datos).encode() if datos else None
    pedido = urllib.request.Request(url, cuerpo, {"User-Agent": AGENTE, "Accept": "application/json, text/html"})
    with urllib.request.urlopen(pedido, timeout=espera) as r:
        cuerpo = r.read(TOPE + 1)
    if len(cuerpo) > TOPE:
        raise ValueError("la respuesta es demasiado grande")
    return cuerpo.decode("utf-8")


def pedir(url, datos=None, espera=30):
    return json.loads(pedir_texto(url, datos, espera))


def leer_redes(entidades):
    """De la respuesta de Wikidata a {id: {red: usuario}}, sin los valores que ya no se usan."""
    salida = {}
    for id_, e in entidades.items():
        for propiedad, red in PROPIEDADES.items():
            vigentes = [c for c in e.get("claims", {}).get(propiedad, [])
                        if c["rank"] != "deprecated" and "P582" not in c.get("qualifiers", {}) and "datavalue" in c["mainsnak"]]
            if vigentes:
                usuario = vigentes[0]["mainsnak"]["datavalue"]["value"]
                salida.setdefault(id_, {})[red] = f"@{usuario}" if red == "youtube" else usuario
    return salida


def pedir_redes():
    lugares = json.loads((CRUDO / "lugares.json").read_text(encoding="utf-8"))["elements"]
    ids = sorted({e["tags"]["wikidata"] for e in lugares if "wikidata" in e["tags"]})
    redes = {}
    for i in range(0, len(ids), 50):
        consulta = {"action": "wbgetentities", "format": "json", "props": "claims", "ids": "|".join(ids[i:i + 50])}
        redes.update(leer_redes(pedir(f"{WIKIDATA}?{urllib.parse.urlencode(consulta)}")["entities"]))
    return redes


def pedir_calendarios(ruta=RAIZ / "datos" / "calendarios.csv", pedir=pedir_texto):
    """Los de datos/calendarios.csv. Si un sitio no responde, se queda con lo último que se leyó de él."""
    antes = CRUDO / "calendarios.json"
    salida = json.loads(antes.read_text(encoding="utf-8")) if antes.exists() else {}
    filas = [f for _, f in leer_tabla(ruta)]
    for f in filas:
        try:
            texto = pedir(f["enlace"])
            if "BEGIN:VCALENDAR" not in texto:
                raise ValueError("no es un calendario")
            salida[f["lugar"]] = leer_calendario(texto, f["clase"])
        except Exception as e:
            avisar(f["lugar"], e)
    return {f["lugar"]: salida.get(f["lugar"], []) for f in filas}


def pedir_carteleras(pedir=pedir_texto, hoy=None):
    """Las de los sitios que no publican un calendario. Si uno falla o cambia su página, se conserva lo último que se leyó."""
    antes, hoy = CRUDO / "carteleras.json", hoy or date.today()
    salida = json.loads(antes.read_text(encoding="utf-8")) if antes.exists() else {}
    for sitio, (direcciones, leer) in SITIOS.items():
        try:
            leidas = leer("\n".join(pedir(url) for url in direcciones(hoy)), hoy)
            if not leidas:
                raise ValueError("no se encontró ninguna función")
            salida[sitio] = leidas
        except Exception as e:
            avisar(sitio, e)
    return salida


def pedir_solicitudes(pedir=pedir_texto):
    texto = pedir(SOLICITUDES)
    if "Nombre del lugar" not in texto:
        raise ValueError("no es la planilla de solicitudes")
    buenas, malas = leer_solicitudes(texto)
    for problema in malas:
        print(f"solicitudes, {problema}")
    return {"lugares": buenas}


def extraer(nombres=None):
    CRUDO.mkdir(parents=True, exist_ok=True)
    for nombre in nombres or [*CONSULTAS, "wikidata", *DIARIAS, "estado"]:
        if nombre == "estado":
            datos = pedir(METRO)
        elif nombre == "wikidata":
            datos = pedir_redes()
        elif nombre == "cineteca":
            datos = leer_cartelera(pedir_texto(CARTELERA))
        elif nombre == "calendarios":
            datos = pedir_calendarios()
        elif nombre == "carteleras":
            datos = pedir_carteleras()
        elif nombre == "solicitudes":
            datos = pedir_solicitudes()
        else:
            datos = pedir(OVERPASS, {"data": f"[out:json][timeout:180][bbox:{CAJA}];{CONSULTAS[nombre]}"}, 200)
            time.sleep(5)  # Overpass es un servicio gratuito y compartido
        if not datos or (isinstance(datos, dict) and datos.get("elements") == []):
            raise ValueError(f"{nombre}: la respuesta vino vacía, se conserva el archivo anterior")
        (CRUDO / f"{nombre}.json").write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        print(f"{nombre}: listo")
