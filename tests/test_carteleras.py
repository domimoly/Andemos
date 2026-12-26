import json
import urllib.error
from datetime import date

import pytest

from andemos import extraer as modulo
from andemos.carteleras import (juntar, leer_fechas, leer_gam, leer_municipal, leer_nescafe, leer_normandie, leer_sangines,
                                meses_gam, temporada, tramos)

HOY = date(2026, 12, 25)


def corto(a):
    return a["titulo"], a["desde"], a["hasta"], a["dias"], a["hora"]


def test_tramos():
    def de(*dias):
        return [(a.day, b.day, d) for a, b, d in tramos(date(2027, 1, d) for d in dias)]
    assert de(4, 5, 6) == [(4, 6, None)]
    assert de(9, 16, 23, 30) == [(9, 30, "6")]
    assert de(14, 15, 16, 21, 22, 23) == [(14, 23, "456")]
    assert de(12, 14) == [(12, 12, None), (14, 14, None)]


@pytest.mark.parametrize("texto, esperado", [
    ("26 y 27 de diciembre", [("2026-12-26", None), ("2026-12-27", None)]),
    ("7 al 9 de enero - 20:00 horas / 10 de enero - 19:00 horas",
     [("2027-01-07", "20:00"), ("2027-01-08", "20:00"), ("2027-01-09", "20:00"), ("2027-01-10", "19:00")]),
    ("25 de enero y 18 de febrero - 20:00 horas", [("2027-01-25", "20:00"), ("2027-02-18", "20:00")]),
    ("5 y 6 / 12 y 13 de marzo - 19:30 horas", [(f"2027-03-{d}", "19:30") for d in ("05", "06", "12", "13")]),
    ("30 de enero al 1 de febrero - 20:00", [("2027-01-30", "20:00"), ("2027-01-31", "20:00"), ("2027-02-01", "20:00")]),
    ("18 de abril - 15:00 y 18:00 horas", [("2027-04-18", "15:00"), ("2027-04-18", "18:00")])])
def test_fechas_escritas_a_mano(texto, esperado):
    assert [(f.isoformat(), h) for f, h in leer_fechas(texto, HOY)] == esperado


def test_normandie():
    pagina = """<section class="jueves"><h5>Jueves 24</h5><hr><strong>Cerrado<br>¡Felicidades!</strong></section>
      <section class="viernes"><h5>Viernes 25</h5><hr>15:00 hrs. <br><strong><a href="https://pago.cl/1">El extraño mundo de Jack (Doblada)</a><br></strong>
      <hr>16:30 hrs. <br><strong><a href="https://pago.cl/2">La Odisea</a></strong></section>
      <section class="jueves"><h5>Jueves 31 y<br>Viernes 1</h5><hr><strong>Cerrado</strong></section>
      <section class="sabado"><h5>Sábado 2</h5><hr>19:10 hrs.<br>Alguien presenta<br><strong><a href="https://pago.cl/3">All That Jazz<br>El show debe seguir</a></strong></section>
      <h5 class="sc_blogger_item_title entry-title" data-item-number="1"><a href="https://normandie.cl/la-odisea/" rel="bookmark">La Odisea</a></h5>
      <div class="sc_blogger_item_excerpt">Dirección: Christopher Nolan País: Reino Unido Año: 2026</div>"""
    jack, odisea, jazz = leer_normandie(pagina, HOY)
    assert corto(jack) == ("El extraño mundo de Jack", "2026-12-25", "2026-12-25", None, "15:00") and (jack["quien"], jack["familia"]) == ("Doblada al español", 1)
    assert (odisea["quien"], odisea["enlace"]) == ("Christopher Nolan", "https://normandie.cl/la-odisea/")
    assert corto(jazz) == ("All That Jazz", "2027-01-02", "2027-01-02", None, "19:10") and jazz["enlace"] == "https://normandie.cl/cartelera/"


def test_nescafe():
    obra = """<div data-elementor-type="loop-item" class="elementor elementor-825 e-loop-item e-loop-item-1 evento"><a href="{0}"><img></a>
      <h4 class="x"><a href="https://t.cl/categoria" class="categoria">{1}</a></h4><h3 class="x"><a href="{0}">{2}</a></h3><h4 class="x"><a href="{0}">{3}</a></h4></div>"""
    pagina = obra.format("https://t.cl/evento/precoz/", "Teatro", "Precoz", "22 y 23 de enero - 20:00 / 24 de enero 19:00 horas") \
        + obra.format("https://t.cl/evento/manon/", "The Met Live in HD", "Manon", "3 de abril - 13:00 horas")
    viernes, domingo, manon = leer_nescafe(pagina, HOY)
    assert corto(viernes) == ("Precoz", "2027-01-22", "2027-01-23", None, "20:00") and corto(domingo)[1:] == ("2027-01-24", "2027-01-24", None, "19:00")
    assert (manon["clase"], manon["enlace"]) == ("musica", "https://t.cl/evento/manon/")


def dia_gam(fecha, *eventos):
    def evento(hora, tipo, titulo, cuando, url):
        return f"""{f'<span class="g-cal__time">{hora}</span>' if hora else ''}<button class="g-cal__item" type="button"><span class="g-cal__tags"><span class="g-tag">{tipo}</span></span>
          <span class="g-cal__title">{titulo}</span><template><button class="g-pop__close"></button><div class="g-pop__when"><p><b>{cuando}</b></p></div>
          <div class="g-pop__foot"><a href="https://gam.cl/{url}/">Ver más</a></div></template></button>"""
    return f'<div class="g-cal__day" data-date="{fecha}">' + "".join(evento(*e) for e in eventos) + "</div>"


def test_gam():
    muestra = ("10.00", "Artes Visuales y Mediales", "El Valle de los Moomin", "23 Dic 2026 al 30 Ene 2027<br></b>Ma a Sá — 10 a 18 h", "moomin")
    six = "Ju y Vi — 19 h"
    paginas = dia_gam("2027-01-14", muestra, ("19.00", "Danza", "SIX", f"14 al 16 Ene 2027 {six}", "six")) \
        + dia_gam("2027-01-15", muestra, ("19.00", "Danza", "SIX", f"14 al 16 Ene 2027 {six}", "six"), (None, "convocatoria", "Postula", "15 Ene 2027", "postula")) \
        + dia_gam("2027-01-16", ("17.00", "Danza", "SIX", "14 al 16 Ene 2027", "six"), ("19.00", "Danza", "SIX", "14 al 16 Ene 2027", "six")) \
        + dia_gam("2027-01-21", ("18.00", "Teatro", "Cabeza de elefante (FITAM)", "20 y 21 Ene 2027", "cabeza-fitam2027")) \
        + dia_gam("2027-03-21", ("19.00", "Teatro", "Cabeza de elefante (FITAM)", "20 y 21 Ene 2027", "cabeza-fitam2027"))
    moomin, jueves, sabado, cabeza = leer_gam(paginas, HOY)
    assert corto(moomin) == ("El Valle de los Moomin", "2026-12-23", "2027-01-30", "23456", "10:00 a 18:00")
    assert corto(jueves) == ("SIX", "2027-01-14", "2027-01-15", None, "19:00") and corto(sabado)[4] == "17:00 y 19:00"
    assert (cabeza["titulo"], cabeza["quien"], cabeza["desde"]) == ("Cabeza de elefante", "Festival Teatro a Mil", "2027-01-21")
    assert [u.split("/")[-2] for u in meses_gam(HOY)] == ["12-2026", "01-2027", "02-2027", "03-2027"]
    assert temporada("20 Oct al 30 Dic 2026 Lu a Do— Desde las 9 h.") == (date(2026, 10, 20), date(2026, 12, 30), None, None)


def test_municipal():
    def evento(titulo, tipo, precio, *funciones):
        return {"title": titulo, "category": tipo, "price": precio, "url": "https://m.cl/x/", "functions": [{"date_event": f, "hour": h} for f, h in funciones]}
    texto = json.dumps({"data": [
        evento("C1: Tiempo | 2027", "Conciertos y recitales", "Desde $5.000", ("2027-03-12", "7:00 pm")),
        evento("Estación del canto | 2027", "Familiar", "$14.000", ("2027-06-26", "12:00 pm"), ("2027-06-26", "4:00 pm")),
        evento("Teatro Biobío - Cascanueces / Concepción", "Ballet y danza", "Desde $15.000", ("2027-01-07", "7:00 pm")),
        evento("Giselle | Municipal Delivery 2026", "Cartelera digital", "Gratuito", ("2026-12-24", ""))]})
    tiempo, canto = leer_municipal(texto, HOY)
    assert (tiempo["titulo"], tiempo["clase"], tiempo["hora"], tiempo["precio"]) == ("Tiempo", "musica", "19:00", "desde $5.000")
    assert (canto["hora"], canto["familia"]) == ("12:00 y 16:00", 1)


def test_sangines():
    pagina = "".join(f'<script type="application/ld+json">{json.dumps({"@type": "Event", "name": n, "startDate": "2027-01-15", "url": "https://s.cl/", "location": {"name": s}, "offers": {"price": "20000"}})}</script>'
                     for n, s in (("LA CASA DE LA MAGIA &#8211; ANA", "Centro Cultural Mallinkrodt 76"), ("los resolvedores", "Sala 2")))
    magia, otra = leer_sangines(pagina, HOY)
    assert (magia["titulo"], magia["lugar"], magia["precio"], magia["hora"]) == ("La Casa de la Magia – Ana", "Centro Cultural Sanginés", "desde $20.000", None)
    assert (otra["titulo"], otra["lugar"]) == ("Los resolvedores", "Teatro San Ginés")


def fila(titulo, desde, hasta=None, hora="20:00", enlace="https://t.cl/", **mas):
    return {"lugar": "a", "clase": "teatro", "titulo": titulo, "quien": None, "desde": desde, "hasta": hasta or desde, "dias": None, "hora": hora,
            "precio": None, "familia": 0, "enlace": enlace, "dura": None, **mas}


def test_el_sitio_manda_en_las_fechas_y_lo_anotado_completa():
    anotadas = [fila("El Cascanueces", "2027-01-03", quien="Ballet de Santiago", precio="$1", dura=90), fila("Otra", "2027-01-05")]
    unida, otra = sorted(juntar(anotadas, [fila("Cascanueces", "2027-01-04", precio="$2"), fila("Nueva", "2027-02-01")])[:2], key=lambda a: a["desde"])
    assert (unida["titulo"], unida["desde"], unida["quien"], unida["precio"], unida["dura"]) == ("El Cascanueces", "2027-01-04", "Ballet de Santiago", "$2", 90)
    assert otra["titulo"] == "Otra"


def test_si_el_sitio_no_da_la_hora_queda_lo_anotado():
    anotadas = [fila("Inti Illimani", "2026-12-26"), fila("Inti Illimani", "2026-12-27", hora="19:00")]
    assert juntar(anotadas, [fila("Inti Illimani", "2026-12-26", "2026-12-27", hora=None)]) == anotadas


def test_no_confunde_una_pelicula_con_su_segunda_parte():
    anotadas = [fila("Mi pobre angelito", "2026-12-27", quien="Doblada"), fila("Batman regresa", "2026-12-26")]
    assert len(juntar(anotadas, [fila("Mi pobre angelito 2: Perdido en Nueva York", "2026-12-27")])) == 3


def test_un_sitio_caido_conserva_lo_ultimo_que_se_leyo(monkeypatch):
    monkeypatch.setattr(modulo, "fallas", [])
    monkeypatch.setattr(modulo, "PAUSA", 0)

    def pedir(url):
        if "normandie" in url:
            raise OSError("sin conexión")
        return "<html>La página cambió</html>"
    antes = json.loads((modulo.CRUDO / "carteleras.json").read_text(encoding="utf-8"))
    assert modulo.pedir_carteleras(pedir, HOY) == antes
    assert len(modulo.fallas) == len(modulo.SITIOS)


def test_vuelve_una_vez_al_sitio_que_no_respondio(monkeypatch):
    monkeypatch.setattr(modulo, "fallas", [])
    monkeypatch.setattr(modulo, "PAUSA", 0)
    visitas, leidos = [], []

    def leer(sitio):
        visitas.append(sitio)
        if sitio == "caído" or sitio == "lento" and visitas.count("lento") == 1:
            raise TimeoutError("se demoró demasiado")
        if sitio == "cerrado":
            raise urllib.error.HTTPError("https://x.cl", 403, "Forbidden", {}, None)
        leidos.append(sitio)
    modulo.dos_vueltas(["bueno", "lento", "caído", "cerrado"], leer)
    assert leidos == ["bueno", "lento"]
    assert visitas == ["bueno", "lento", "caído", "cerrado", "lento", "caído"]
    assert sorted(modulo.fallas) == ["caído", "cerrado"]


def test_las_carteleras_calzan_con_un_lugar_del_mapa(limpio):
    nombres = {l["nombre"] for l in limpio["lugares"]}
    guardadas = json.loads((modulo.CRUDO / "carteleras.json").read_text(encoding="utf-8"))
    assert {a["lugar"] for f in guardadas.values() for a in f} <= nombres
    vistas = [(a["lugar"], a["titulo"], a["desde"], a["hora"]) for a in limpio["actividades"]]
    assert len(vistas) == len(set(vistas))
