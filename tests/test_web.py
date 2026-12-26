import base64
import hashlib
import json
import re
import sqlite3
import urllib.error

import pytest

from andemos import exportar as modulo
from andemos.base import al_dia, cargar, conectar
from andemos.estado import guardar
from andemos.mapa import comprimir, encadenar, largo, simplificar
from andemos.web import crear


def test_datos(ruta, limpio):
    d = crear(ruta).test_client().get("/api/datos").get_json()
    assert [l["id"] for l in d["lineas"]] == ["L1", "L2", "L3", "L4", "L4A", "L5", "L6"]
    assert d["lineas"][0]["estaciones"][0] == "san-pablo"
    assert len(d["lugares"]) == limpio["cuenta"]["finales"]
    ids = {l["id"] for l in d["lugares"]}
    assert all(c[0] in ids for e in d["estaciones"] for c in e["cerca"])
    agenda = {l["nombre"]: len(l.get("actividades", [])) for l in d["lugares"]}
    assert agenda["Centro Cultural Matucana 100"] == 8 and sum(agenda.values()) == len(limpio["actividades"])


def test_estado_y_pagina(ruta, db, red):
    cliente = crear(ruta).test_client()
    assert cliente.get("/api/estado").get_json() == {"consultado": None, "cerradas": [], "historial": []}
    guardar(db, red, 100)
    assert cliente.get("/api/estado").get_json()["consultado"] == 100
    assert "Andemos" in cliente.get("/").get_data(as_text=True)
    assert cliente.get("/mapa.json").status_code == cliente.get("/calles.json").status_code == 200


def test_la_copia_exportada_no_pide_nada_afuera(ruta, tmp_path, monkeypatch):
    conectar = modulo.conectar
    monkeypatch.setattr(modulo, "conectar", lambda: conectar(ruta))
    html = modulo.exportar(tmp_path / "copia.html").read_text(encoding="utf-8")
    assert 'src="' not in html.split("<script>")[0]
    assert "url(fuentes/" not in html and "url(redes/" not in html
    assert "<script src=" not in html
    texto = html.split("window.ANDEMOS=")[1].split("</script>")[0]
    assert set(json.loads(texto)) == {"datos", "estado", "mapa", "calles", "leido"}


def test_la_pagina_solo_ejecuta_su_propio_codigo(ruta, tmp_path, monkeypatch):
    conectar = modulo.conectar
    monkeypatch.setattr(modulo, "conectar", lambda: conectar(ruta))
    html = modulo.exportar(tmp_path / "copia.html").read_text(encoding="utf-8")
    reglas = re.search(r'Content-Security-Policy" content="(.*?)"', html)[1]
    permitido = re.search(r"script-src (.*?);", reglas)[1]
    guiones = re.findall(r"<script>(.*?)</script>", html, re.S)
    assert len(guiones) > 10 and "unsafe" not in permitido
    for g in guiones:
        assert base64.b64encode(hashlib.sha256(g.encode()).digest()).decode() in permitido
    assert html.index("Content-Security-Policy") < html.index("<script>")
    respuesta = crear(ruta).test_client().get("/")
    assert "script-src 'self'" in respuesta.headers["Content-Security-Policy"] and respuesta.headers["X-Content-Type-Options"] == "nosniff"


def test_la_version_en_linea_conserva_el_historial(ruta, tmp_path, monkeypatch):
    conectar = modulo.conectar
    monkeypatch.setattr(modulo, "conectar", lambda: conectar(ruta))

    def primera_vez(url):
        raise urllib.error.HTTPError(url, 404, "no existe", {}, None)
    publica = modulo.exportar(tmp_path / "sitio" / "index.html", True, primera_vez).read_text(encoding="utf-8")
    assert '"estado":null' in publica and 'rel="manifest"' in publica
    assert '"calles":' not in publica and re.search(r'<aside[^>]*id="franja"[^>]*aria-label="Aviso">', publica)
    assert {"portada.png", "calles.json", "manifest.webmanifest", "sw.js", "icono-192.png", "historial.csv"} <= {a.name for a in (tmp_path / "sitio").iterdir()}
    antigua = "id;lugar;clase;titulo;desde;hasta\nx;Museo;exposicion;Ya terminó;2026-12-01;2026-12-02\n"
    modulo.exportar(tmp_path / "sitio" / "index.html", True, lambda url: antigua)
    assert "Ya terminó" in (tmp_path / "sitio" / "historial.csv").read_text(encoding="utf-8")

    def sin_conexion(url):
        raise urllib.error.HTTPError(url, 503, "caído", {}, None)
    with pytest.raises(urllib.error.HTTPError):
        modulo.exportar(tmp_path / "sitio" / "index.html", True, sin_conexion)


def test_simplificar_y_comprimir():
    recta = [{"lat": -33.4, "lon": -70.6 + i / 1000} for i in range(50)]
    assert simplificar(recta, 5) == [recta[0], recta[-1]]
    assert comprimir([{"lat": -33.4, "lon": -70.6}, {"lat": -33.39999, "lon": -70.60002}]) == [-3340000, -7060000, 1, -2]


def test_encadenar():
    p = [{"lat": -33.4, "lon": -70.6 + i / 1000} for i in range(7)]
    cadenas = encadenar([p[2:5], p[0:3], p[4:7]])
    assert len(cadenas) == 1 and round(largo(cadenas[0])) == round(largo(p))


def test_una_base_antigua_se_rehace_sin_perder_el_historial(tmp_path, limpio, red):
    vieja = sqlite3.connect(tmp_path / "vieja.db")
    vieja.execute("CREATE TABLE lugar (id TEXT PRIMARY KEY, nombre TEXT)")
    vieja.close()
    db = conectar(tmp_path / "vieja.db")
    guardar(db, red, 100)
    db.execute("PRAGMA user_version = 1")
    db.close()
    db = conectar(tmp_path / "vieja.db")
    assert not al_dia(db)
    cargar(db, limpio)
    assert al_dia(db)
    db.execute("UPDATE carga SET huella = 'otra'")
    assert not al_dia(db)
    assert db.execute("SELECT count(*) FROM estado").fetchone()[0] == 143
    db.close()
