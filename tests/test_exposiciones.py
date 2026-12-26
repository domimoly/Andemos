from datetime import date

import pytest

from andemos.exposiciones import horario, leer_mac, leer_moneda, leer_publico, leer_solidaridad, nombre, persona

HOY = date(2026, 12, 25)

EVENTO = """<article about="{0}" class="node node--evento"><div class="grid__item--header"><div class="field field--name-field-tematica">Artes visuales</div>
  <div class="field field--name-field-tipo-evento">{1}</div><h2 class="destacado__title"><a href="{0}" rel="bookmark">{2}</a></h2></div>
  <div class="grid__item--evento"><div class="field">{3}</div></div>
  <div class="grid__item--institucion"><div class="field">hasta el <time datetime="x">{4}</time><time datetime="x">{5}</time></div>
  <div class="field field--name-institucion">{6} - <a href="/x">{7}</a></div></div></article>"""


def publico(lugar, sitio, *eventos):
    pagina = f'<title>Cartelera | Museo</title><link rel="canonical" href="https://www.{sitio}.gob.cl/cartelera" />' + "".join(EVENTO.format(*e) for e in eventos)
    return leer_publico(lugar)(pagina, HOY)


def corta(a):
    return a["titulo"], a["quien"], a["desde"], a["hasta"], a["hora"]


@pytest.mark.parametrize("crudo, esperado", [
    ("LA OSCURIDAD ES LA PUERTA", "La oscuridad es la puerta"),
    ("ESTRATOS. Cartografías del tiempo", "Estratos. Cartografías del tiempo"),
    ("Colección MAC: Modulaciones de la imagen", "Colección MAC: Modulaciones de la imagen"),
    ("El universo de Matta: Être Cible (Ser el blanco)", "El universo de Matta: Être Cible"),
    ("Pop Art &#038; Design", "Pop Art & Design"),
    ("Vitrina Gabinete de Colecciones en el MNHN", "Vitrina Gabinete de Colecciones"),
    ("Exposición \"Instantes memorables\".", "Instantes memorables"),
    ("Apertura Exposición temporal “Electrizando la mente. La chispa que iluminó el siglo XVIII”", "Electrizando la mente. La chispa que iluminó el siglo XVIII")])
def test_nombre(crudo, esperado):
    assert nombre(crudo) == esperado


def test_persona_y_horario():
    assert persona("CONSTANZA HERMOSILLA URRA") == "Constanza Hermosilla Urra" and persona("Artista: Bernardo de Castro Saavedra") == "Bernardo de Castro Saavedra"
    assert not any(persona(t) for t in ("Rincón de escucha", "Archivo MAC", "Una travesía fotográfica", "Curaduría: Amalia Cross", ""))
    assert horario("10:15 a 18:45 horas") == "10:15 a 18:45" and horario("12:00 - 13:00") is None


def test_museos_publicos():
    a, b = publico("Museo Nacional de Bellas Artes", "mnba",
                   ("/cartelera/a", "Exposición", "Enrique Ramírez. Te creo paisaje", "10:00 - 18:30", "08/Octubre/2026", "28/Febrero/2027", "Ala sur,", "Museo Nacional de Bellas Artes"),
                   ("/cartelera/b", "Exposición", "Taller 99. Memorias inscritas", "10:00 - 17:30", "04/Diciembre/2026", "12/Marzo/2027", "CEDOC", "Museo Nacional de Bellas Artes"),
                   ("/cartelera/c", "Exposición", "En otra ciudad", "10:00 - 19:00", "01/Octubre/2026", "04/Marzo/2027", "Itinerancia", "Otros inmuebles"),
                   ("/cartelera/d", "Exposición", "Ya terminó", "10:00 - 19:00", "01/Octubre/2026", "04/Noviembre/2026", "Hall", "Museo Nacional de Bellas Artes"),
                   ("/cartelera/e", "Charla", "Una charla", "12:00 - 13:00", "02/Enero/2027", "02/Enero/2027", "Hall", "Museo Nacional de Bellas Artes"))
    assert corta(a) == ("Te creo paisaje", "Enrique Ramírez", "2026-10-08", "2027-02-28", "10:00 a 18:30") and a["enlace"] == "https://www.mnba.gob.cl/cartelera/a"
    assert corta(b) == ("Taller 99. Memorias inscritas", None, "2026-12-04", "2027-03-12", "10:00 a 17:30")


def test_una_muestra_en_otro_museo_queda_en_el_que_corresponde():
    a, = publico("Museo Histórico Nacional", "mhn", ("/x", "Exposición", "Electrizando la mente", "10:00 - 17:00", "24/Octubre/2026", "23/Enero/2027",
                                                    "Biblioteca Patrimonial Recoleta Domínica", "Otros inmuebles"))
    assert a["lugar"] == "Biblioteca Patrimonial Recoleta Domínica"


def test_un_museo_puede_no_tener_nada_pero_no_otra_pagina():
    assert publico("Biblioteca de Santiago", "bibliotecasantiago") == []
    with pytest.raises(ValueError):
        leer_publico("Biblioteca de Santiago")("<title>Sitio en mantención</title>", HOY)


def test_mac():
    obra = """<article class="col-6 col-lg-4"><header class="entry-header"><h3 class="entry-title title-exposicion"><a href="https://mac.uchile.cl/exposiciones/{0}/">{1}</a></h3>
      <p class="expositor">{2}</p><div class="fecha-content"><p class="fecha mb-0">{3}</p></div><p class="sede-sala">MAC {4} - 1</p></header></article>"""
    a, b = leer_mac(obra.format("a", "LOVE FROM AFAR", "BRUCE WEBER", "7 Noviembre, 2026 - 24 Enero, 2027", "Parque Forestal")
                    + obra.format("b", "De la luz a los datos", "", "18 Julio, 2026 - 27 Septiembre, 2026", "Quinta Normal")
                    + obra.format("c", "ESTRATOS. Cartografías", "Archivo MAC", "26 Septiembre, 2026 - 24 Enero, 2027", "Quinta Normal"), HOY)
    assert corta(a) == ("Love from afar", "Bruce Weber", "2026-11-07", "2027-01-24", None) and a["lugar"].endswith("Parque Forestal")
    assert b["lugar"].endswith("Quinta Normal") and b["quien"] is None


def test_solidaridad():
    obra = """<div class="title-container"><a href="https://www.mssa.cl/exposicion/{0}/"><h3 class="exhibition-title">{1}</h3></a>
      <h4 class="exhibition-subtitle">{2}</h4><div class="dato periodo">DEL {3} HASTA EL {4}</div></div>"""
    a, = leer_solidaridad(obra.format("a", "Del espacio de acá", "Natalia Babarovic", "10/10/2026", "31/01/2027")
                          + obra.format("b", "En mi memoria están", "", "08/09/2026", "13/09/2026"), HOY)
    assert corta(a) == ("Del espacio de acá", "Natalia Babarovic", "2026-10-10", "2027-01-31", None)


def test_la_moneda():
    obra = """<article class="module--asymmetric__content gutter"><h3 class="module--asymmetric__title"><a href="https://www.cclm.cl/exposicion/{0}/">{1}</a></h3>
      <span class="module--asymmetric__location">{2}</span><span class="module--asymmetric__time"><span>10:15 a 18:45 horas</span></span>
      <span class="calendar">{3}</span><span class="module--asymmetric__price">Entrada liberada</span></article>"""
    a, b, c = leer_moneda(obra.format("a", "Damián Ortega", "Materia y energía", "Diciembre 16, 2026 / Marzo 28, 2027")
                          + obra.format("b", "Persistencia nativa", "Una travesía fotográfica", "Diciembre 23, 2026 | Marzo 28, 2027")
                          + obra.format("c", "La ronda del Sol y la Luna", "Creada por la artista Andrea Franco", "Junio 11, 2026 / mayo, 2027"), HOY)
    assert corta(a) == ("Materia y energía", "Damián Ortega", "2026-12-16", "2027-03-28", "10:15 a 18:45") and a["precio"] == "gratis"
    assert (b["titulo"], b["quien"], c["hasta"]) == ("Persistencia nativa", None, "2027-05-31")
