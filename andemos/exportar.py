"""Crea una copia de la página en un solo archivo, con los datos adentro y el último estado guardado."""
import base64
import hashlib
import json
import re
import shutil
import time
import urllib.error

from andemos import historial
from andemos.base import conectar, datos
from andemos.config import PAGINA, RAIZ, REGLAS, WEB
from andemos.estado import resumen
from andemos.extraer import pedir_texto

# El aviso se decide antes de dibujar la página, para que no la empuje al aparecer
AVISO = "try { document.getElementById('franja').hidden = !!localStorage.getItem('andemos-aviso'); } catch { /* en privado se muestra siempre */ }"


def permisos(html):
    """La página solo puede ejecutar su propio código: si algo ajeno se cuela en los datos, el navegador lo bloquea."""
    huellas = " ".join(f"'sha256-{base64.b64encode(hashlib.sha256(g.encode()).digest()).decode()}'"
                       for g in re.findall(r"<script>(.*?)</script>", html, re.S))
    return html.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" content="{REGLAS.format(codigo=huellas)}">', 1)


def sumar_historial(db, pedir):
    """La página en línea no tiene base de datos: su historial viaja con ella y se vuelve a bajar antes de rehacerla."""
    try:
        texto = pedir(PAGINA + "historial.csv")
    except urllib.error.HTTPError as e:
        if e.code != 404:  # si no se puede bajar es mejor no publicar que perderlo
            raise
        return
    with db:
        historial.sumar(db, texto)
        historial.anotar(db)


def exportar(destino=None, publica=False, pedir=pedir_texto):
    """La versión pública va sin el estado de la red: en un sitio sin servidor quedaría detenido en el tiempo."""
    destino = destino or RAIZ / "sitio" / "index.html"
    db = conectar()
    if publica:
        sumar_historial(db, pedir)
    contenido = {"datos": datos(db), "estado": None if publica else resumen(db), "leido": int(time.time())}
    pasadas = historial.leer(db)
    db.close()
    for nombre in ("mapa",) if publica else ("mapa", "calles"):  # en línea las calles se bajan después, para abrir más rápido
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
    if publica:
        for antes, despues in [
            ("</head>", '<link rel="manifest" href="manifest.webmanifest">\n<link rel="apple-touch-icon" href="icono-192.png">\n</head>'),
            ('<html lang="es-CL"', '<html lang="es-CL" class="sin-red"'),
            ('aria-label="Aviso" hidden>', 'aria-label="Aviso">'),
            ("</aside>\n<main", f"</aside>\n<script>{AVISO}</script>\n<main"),
        ]:
            if html.count(antes) != 1:
                raise ValueError(f"No encontré {antes} en index.html")
            html = html.replace(antes, despues)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(permisos(html), encoding="utf-8", newline="\n")
    if publica:
        shutil.copy(WEB / "calles.json", destino.parent)
        shutil.copy(RAIZ / "docs" / "red.png", destino.parent / "portada.png")
        shutil.copytree(WEB / "celular", destino.parent, dirs_exist_ok=True)
        (destino.parent / "historial.csv").write_text(historial.a_csv(pasadas), encoding="utf-8")
    return destino
