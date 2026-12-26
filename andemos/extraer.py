"""Descarga los datos crudos: OpenStreetMap (Overpass), Wikidata, las carteleras y el estado de metro.cl."""
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date

from andemos import carteleras
from andemos.agenda import leer_calendario, leer_cartelera, leer_tabla
from andemos.config import AGENTE, CAJA, CARTELERA, CONSULTAS, CRUDO, METRO, OVERPASS, PROPIEDADES, RAIZ, WIKIDATA
from andemos.exposiciones import MUSEOS, PUBLICOS

DIARIAS = ("calendarios", "cineteca", "carteleras")
SITIOS = {**carteleras.SITIOS, **MUSEOS}
PAUSA = 60  # segundos antes de volver a los sitios que no respondieron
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


def dos_vueltas(sitios, leer):
    """Pasa por todos los sitios y vuelve una vez a los que no respondieron, salvo que el sitio haya dicho que no."""
    for ultima in (False, True):
        errores = {}
        for sitio in sitios:
            try:
                leer(sitio)
            except Exception as e:
                errores[sitio] = e
        sitios = [s for s, e in errores.items() if not (isinstance(e, urllib.error.HTTPError) and e.code < 500)]
        for sitio, e in errores.items():
            if ultima or sitio not in sitios:
                avisar(sitio, e)
        if ultima or not sitios:
            return
        time.sleep(PAUSA)


def pedir_calendarios(ruta=RAIZ / "datos" / "calendarios.csv", pedir=pedir_texto):
    """Los de datos/calendarios.csv. Si un sitio no responde, se queda con lo último que se leyó de él."""
    antes = CRUDO / "calendarios.json"
    salida = json.loads(antes.read_text(encoding="utf-8")) if antes.exists() else {}
    filas = {f["lugar"]: f for _, f in leer_tabla(ruta)}

    def leer(lugar):
        texto = pedir(filas[lugar]["enlace"])
        if "BEGIN:VCALENDAR" not in texto:
            raise ValueError("no es un calendario")
        salida[lugar] = leer_calendario(texto, filas[lugar]["clase"])
    dos_vueltas(filas, leer)
    return {lugar: salida.get(lugar, []) for lugar in filas}


def pedir_carteleras(pedir=pedir_texto, hoy=None):
    """Las de los sitios que no publican un calendario. Si uno falla o cambia su página, se conserva lo último que se leyó."""
    antes, hoy = CRUDO / "carteleras.json", hoy or date.today()
    salida = json.loads(antes.read_text(encoding="utf-8")) if antes.exists() else {}

    def leer(sitio):
        direcciones, lector = SITIOS[sitio]
        leidas = lector("\n".join(pedir(url) for url in direcciones(hoy)), hoy)
        if not leidas and sitio not in PUBLICOS:  # un museo puede pasar un tiempo sin exposiciones
            raise ValueError("no se encontró ninguna función")
        salida[sitio] = leidas
    dos_vueltas(SITIOS, leer)
    return salida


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
        else:
            datos = pedir(OVERPASS, {"data": f"[out:json][timeout:180][bbox:{CAJA}];{CONSULTAS[nombre]}"}, 200)
            time.sleep(5)  # Overpass es un servicio gratuito y compartido
        if not datos or (isinstance(datos, dict) and datos.get("elements") == []):
            raise ValueError(f"{nombre}: la respuesta vino vacía, se conserva el archivo anterior")
        (CRUDO / f"{nombre}.json").write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        print(f"{nombre}: listo")
