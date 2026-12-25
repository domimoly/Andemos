from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CRUDO = RAIZ / "datos" / "crudo"
WEB = RAIZ / "web"
BASE = RAIZ / "datos" / "andemos.db"

REGLAS = ("default-src 'none'; script-src {codigo}; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; "
          "connect-src 'self' https://es.wikipedia.org https://docs.google.com; manifest-src 'self'; worker-src 'self'; base-uri 'none'; form-action 'none'")
AGENTE = "andemos/1.0 (proyecto personal)"
OVERPASS = "https://overpass-api.de/api/interpreter"
WIKIDATA = "https://www.wikidata.org/w/api.php"
METRO = "https://www.metro.cl/api/estadoRedDetalle.php"
PAGINA = "https://domimoly.github.io/Andemos/"
SOLICITUDES = None  # el enlace a la hoja «Aprobadas» publicada como CSV
CARTELERA = "https://cinetecanacional.gob.cl/cartelera/"

CAJA = "-33.75,-70.90,-33.25,-70.40"
CONSULTAS = {
    "lineas": 'relation["route"="subway"]["network"="Metro de Santiago"]["ref"~"^L[1-6]A?$"]["name"~"^Línea"];out geom;',
    "estaciones": 'node["station"="subway"];out;',
    "lugares": '(nwr["tourism"~"^(museum|gallery)$"];'
               'nwr["amenity"~"^(theatre|arts_centre|library|cinema|planetarium)$"];);out center;',
    "comunas": 'relation["boundary"="administrative"]["admin_level"="8"];out center tags;',
    "base": '(way["highway"~"^(motorway|trunk|primary)$"];way["waterway"="river"]["name"];'
            'way["leisure"="park"](if:length()>1200);relation["leisure"="park"];);out geom;',
    "calles": 'node["station"="subway"]->.m;(way["highway"~"^(secondary|tertiary)$"](around.m:1500);'
              'way["highway"~"^(residential|pedestrian|unclassified|living_street)$"]["name"](around.m:950););out geom;',
}

REDES = {"instagram": "https://www.instagram.com/", "facebook": "https://www.facebook.com/", "x": "https://x.com/",
         "youtube": "https://www.youtube.com/", "tiktok": "https://www.tiktok.com/@"}
PROPIEDADES = {"P2003": "instagram", "P2013": "facebook", "P2002": "x", "P11245": "youtube", "P7085": "tiktok"}

MINUTOS_MAX = 15
METROS_POR_MINUTO = 80
DESVIO = 1.3  # las calles no van en línea recta: se camina cerca de un 30 % más
