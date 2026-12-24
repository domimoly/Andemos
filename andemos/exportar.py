"""Crea una copia de la página en un solo archivo, con los datos adentro y el último estado guardado."""
import base64
import json
import re
import shutil

from andemos.base import conectar, datos
from andemos.config import RAIZ, WEB
from andemos.estado import resumen


def exportar(destino=None, publica=False):
    """La versión pública va sin el estado de la red: en un sitio sin servidor quedaría detenido en el tiempo."""
    destino = destino or RAIZ / "sitio" / "index.html"
    db = conectar()
    contenido = {"datos": datos(db), "estado": None if publica else resumen(db)}
    db.close()
    for nombre in ("mapa", "calles"):
        contenido[nombre] = json.loads((WEB / f"{nombre}.json").read_text(encoding="utf-8"))

    def leer(ruta):
        return (WEB / ruta).read_text(encoding="utf-8")
    fuente = base64.b64encode((WEB / "fuentes" / "overpass.woff2").read_bytes()).decode()
    icono = base64.b64encode((WEB / "favicon.svg").read_bytes()).decode()
    estilo = leer("estilo.css").replace("fuentes/overpass.woff2", "data:font/woff2;base64," + fuente)
    estilo = re.sub(r"url\((redes/\w+\.svg)\)", lambda m: f"url(data:image/svg+xml;base64,{base64.b64encode((WEB / m[1]).read_bytes()).decode()})", estilo)
    texto = json.dumps(contenido, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    html = leer("index.html")
    for antes, despues in [
        ('href="favicon.svg"', f'href="data:image/svg+xml;base64,{icono}"'),
        ('<link rel="stylesheet" href="leaflet/leaflet.css">', f"<style>{leer('leaflet/leaflet.css')}</style>"),
        ('<link rel="stylesheet" href="estilo.css">',
         f"<style>{estilo}</style>"),
    ]:
        if antes not in html:
            raise ValueError(f"No encontré {antes} en index.html")
        html = html.replace(antes, despues)
    html = re.sub(r'<script src="([^"]+)"></script>', lambda m: f"<script>{leer(m[1])}</script>", html)
    html = html.replace("<script>", f"<script>window.ANDEMOS={texto}</script>\n<script>", 1)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(html, encoding="utf-8")
    if publica:
        shutil.copy(RAIZ / "docs" / "red.png", destino.parent / "portada.png")
    return destino
