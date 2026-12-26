import json
from datetime import date

import pytest

from andemos import extraer
from andemos.agenda import dias, leer_actividades, leer_calendario, leer_cartelera, por_vencer, turnos
from andemos.base import datos
from andemos.extraer import pedir_calendarios
from andemos.revisar import revisar

LUGARES = [{"id": "a", "nombre": "Museo Uno"}, {"id": "b", "nombre": "Cine Dos"}]
COLUMNAS = "lugar;clase;titulo;quien;desde;hasta;dias;hora;precio;familia;enlace;dura\n"


def tabla(tmp_path, filas, codigo="utf-8-sig"):
    ruta = tmp_path / "actividades.csv"
    ruta.write_bytes((COLUMNAS + filas).encode(codigo))
    return leer_actividades(ruta, LUGARES)


@pytest.mark.parametrize("texto, esperado", [
    ("mar a jue", [2, 3, 4]), ("sáb y dom", [6, 7]), ("vie a lun", [1, 5, 6, 7]), ("mié, vie, sáb", [3, 5, 6]), ("", []), (None, [])])
def test_dias(texto, esperado):
    assert dias(texto) == esperado


def test_turnos():
    assert turnos("mar a jue 11:00-19:00; mié 11:00-15:00") == {2: [("11:00", "19:00")], 3: [("11:00", "15:00")], 4: [("11:00", "19:00")]}
    assert turnos("lun 11:00-14:00, 15:00-19:00") == {1: [("11:00", "14:00"), ("15:00", "19:00")]}
    assert list(turnos("10:00-18:00")) == [1, 2, 3, 4, 5, 6, 7]
    assert list(turnos("lun a vie 09:00-18:00; festivos cerrado; lun cerrado")) == [2, 3, 4, 5]
    assert turnos(None) == {}


@pytest.mark.parametrize("codigo", ["utf-8-sig", "utf-8", "cp1252"])
def test_la_tabla_se_lee_como_la_guarde_excel(tmp_path, codigo):
    buenas, malas = tabla(tmp_path, "Museo Uno;exposicion;Año nuevo;;26-12-2026;31/12/2026;mar a sáb;10:00 a 18:00;;si;https://uno.cl;90\n;;;;;;;;;;;\n", codigo)
    assert malas == []
    assert (buenas[0]["titulo"], buenas[0]["desde"], buenas[0]["hasta"], buenas[0]["dias"], buenas[0]["familia"], buenas[0]["dura"]) == (
        "Año nuevo", "2026-12-26", "2026-12-31", "23456", 1, 90)


def test_una_fila_mala_no_bota_las_demas(tmp_path):
    buenas, malas = tabla(tmp_path, "Museo Tres;exposicion;A;;2026-12-26;;;;;;\nMuseo Uno;circo;B;;2026-12-26;;;;;;\n"
                          "Museo Uno;teatro;C;;mañana;;;;;;\nMuseo Uno;teatro;D;;2026-12-26;2026-12-01;;;;;\nCine Dos;pelicula;E;;2026-12-26;;;19:00;;;\n")
    assert [a["titulo"] for a in buenas] == ["E"]
    assert [m.split(":")[0] for m in malas] == ["fila 2", "fila 3", "fila 4", "fila 5"]


def test_cartelera_de_la_cineteca():
    def evento(nombre, inicio, texto):
        return "<script type=\"application/ld+json\">" + json.dumps({"@type": "Event", "name": nombre, "startDate": inicio, "url": "https://c.cl", "offers": {"price": "0"}, "description": texto}) + "</script>"
    pagina = "<html>" + evento("Una &amp; otra", "2026-12-09T14:30:00-03:00", "<p>Año: 2026Duración: 77 minPaís: ChileDirección: Ana PérezGénero: documental</p> Funciones Sábado 5 de diciembre | 20:00 horasMiércoles 9 de diciembre | 17:30 horas") \
        + evento("Sombras", "2026-12-12T12:00:00-03:00", "<p>Director: Luis SotoEscritor: Eva RuizProductor: Leo Díaz</p>") \
        + evento("Cortos", "2026-12-13T12:00:00-03:00", "<p>Dirección: " + "Ana, Luis, Eva, " * 10 + "</p>") \
        + evento("Lanzamiento", "2026-12-22T16:00:00-03:00", "Presentan el libro") + '<script type="application/ld+json">{"@type": "WebSite"}</script>'
    primera, sombras, cortos, segunda = leer_cartelera(pagina)
    assert (cortos["quien"], cortos["clase"]) == (None, "pelicula")
    assert (sombras["quien"], sombras["clase"]) == ("Luis Soto", "pelicula")
    assert (primera["titulo"], primera["desde"], primera["hora"], primera["clase"], primera["quien"], primera["precio"], primera["dura"]) == (
        "Una & otra", "2026-12-09", "17:30", "documental", "Ana Pérez, 2026", "gratis", 77)
    assert (segunda["hora"], segunda["clase"]) == ("19:00", "visita")


CALENDARIO = """BEGIN:VCALENDAR
BEGIN:VEVENT
DTSTART;TZID=America/Santiago:20270107T200000
DTEND;TZID=America/Santiago:20270109T210000
SUMMARY:Una obra\\, en dos
  actos
DESCRIPTION:De jueves a sábado\\, 20:00 horas.\\nDirección\xa0Ana Pérez\xa0 | Elenco Luis Soto
URL:https://teatro.cl/obra
END:VEVENT
BEGIN:VEVENT
DTSTART;TZID=America/Santiago:20270115T230000
DTEND;TZID=America/Santiago:20270116T003000
SUMMARY:Trasnoche
END:VEVENT
BEGIN:VEVENT
DTSTART;VALUE=DATE:20270201
DTEND;VALUE=DATE:20270204
SUMMARY:Feria
END:VEVENT
END:VCALENDAR
""".replace("\n", "\r\n")


def test_calendario_de_un_teatro():
    obra, trasnoche, feria = leer_calendario(CALENDARIO, "teatro")
    assert (obra["titulo"], obra["quien"], obra["desde"], obra["hasta"], obra["dias"], obra["hora"], obra["dura"]) == (
        "Una obra, en dos actos", "Ana Pérez", "2027-01-07", "2027-01-09", "456", "20:00", 60)
    assert (trasnoche["desde"], trasnoche["hasta"], trasnoche["dura"]) == ("2027-01-15", "2027-01-15", 90)
    assert (feria["desde"], feria["hasta"], feria["hora"], feria["dura"]) == ("2027-02-01", "2027-02-03", None, None)


def test_un_calendario_caido_no_borra_los_demas(tmp_path, monkeypatch):
    monkeypatch.setattr(extraer, "PAUSA", 0)
    ruta = tmp_path / "calendarios.csv"
    ruta.write_text("lugar;clase;enlace\nTeatro UC;teatro;https://malo.cl\nTeatro Uno;teatro;https://uno.cl\n", encoding="utf-8")
    salida = pedir_calendarios(ruta, lambda url: CALENDARIO if "uno" in url else "<html>Error</html>")
    assert len(salida["Teatro Uno"]) == 3 and salida["Teatro UC"]


def test_los_datos_que_vienen_no_tienen_filas_malas(limpio):
    assert limpio["filas_malas"] == []
    for a in limpio["actividades"]:
        assert date.fromisoformat(a["desde"]) <= date.fromisoformat(a["hasta"])
        assert a["enlace"].startswith("https://")


def test_la_pagina_recibe_los_horarios_por_dia(db):
    lugares = {l["nombre"]: l for l in datos(db)["lugares"]}
    mssa = lugares["Museo de la Solidaridad Salvador Allende"]
    assert (mssa["abre"]["2"], mssa["abre"]["7"], "1" in mssa["abre"]) == ([["10:00", "18:00"]], [["11:00", "18:00"]], False)
    assert mssa["fechas"]["2026-12-24"] == [["10:00", "13:00"]]
    assert lugares["Cine Arte Normandie"]["fechas"]["2026-12-24"] == []


def test_revisar(limpio):
    r = revisar(limpio, "2026-12-30", probar=lambda url: ("elbiografo" not in url, "error 404"))
    assert r["por_vencer"] == []  # el Normandie y la Cineteca terminan antes, pero se leen solos
    assert revisar(limpio, "2027-01-05", probar=lambda url: (True, ""))["por_vencer"][0][0] == "Planetario Chile"
    assert "Archivo Central Andrés Bello" in [n for n, _, _ in r["vacios"]]
    assert {n for n, _, _ in r["rotos"]} == {"El Biógrafo"}
    assert r["viejas"] == []
    assert len(revisar(limpio, "2027-04-01", probar=lambda url: (True, ""))["viejas"]) > 50


def test_por_vencer():
    actividades = [{"lugar": "a", "hasta": "2026-12-20"}, {"lugar": "a", "hasta": "2027-03-01"}, {"lugar": "b", "hasta": "2026-12-28"}]
    assert por_vencer(actividades, "2026-12-23") == [("2026-12-28", "b")]
