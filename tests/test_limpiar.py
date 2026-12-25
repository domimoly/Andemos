from collections import Counter

import pytest

from andemos.extraer import leer_redes
from andemos.limpiar import enlace, horario, limpiar_lugares, metros, minutos, plano, tipo, unir, wikipedia

SIN = {"quitar": [], "cadenas": "^$", "nombres": {}, "cambiar": {}}


def lugar(n, nombre, lat=-33.44, lon=-70.65, **tags):
    return {"type": "node", "id": n, "lat": lat, "lon": lon, "tags": {"amenity": "theatre", "name": nombre, **tags}}


def nombres(*elementos, correcciones=SIN):
    lugares, cuenta = limpiar_lugares({"elements": list(elementos)}, correcciones)
    return [l["nombre"] for l in lugares], cuenta


def test_la_red_completa(limpio):
    assert {l["id"]: len(l["estaciones"]) for l in limpio["lineas"]} == {
        "L1": 27, "L2": 26, "L3": 21, "L4": 23, "L4A": 6, "L5": 30, "L6": 10}
    assert len(limpio["estaciones"]) == 126
    assert limpio["estaciones"]["baquedano"]["lineas"] == ["L1", "L5"]
    assert limpio["estaciones"]["union-latinoamericana"]["nombre"] == "Unión Latinoamericana"


def test_cada_estacion_esta_sobre_su_linea(limpio):
    for l in limpio["lineas"]:
        for id_ in l["estaciones"]:
            assert min(metros(limpio["estaciones"][id_], p) for p in l["trazo"]) < 250, id_


def test_el_trazo_parte_y_termina_en_las_puntas_sin_saltos(limpio):
    for l in limpio["lineas"]:
        t, puntas = l["trazo"], [limpio["estaciones"][l["estaciones"][i]] for i in (0, -1)]
        assert all(min(metros(t[0], p), metros(t[-1], p)) < 250 for p in puntas)
        assert max(metros(a, b) for a, b in zip(t, t[1:])) < 1500


def test_no_quedan_lugares_repetidos_ni_sin_nombre(limpio):
    c = limpio["cuenta"]
    assert c["crudos"] == c["finales"] + c["sin_nombre"] + c["privados"] + c["quitados"] + c["cadenas"] + c["repetidos"] + c["sin_datos"]
    vistos = {}
    for l in limpio["lugares"]:
        assert l["nombre"]
        for otro in vistos.get(plano(l["nombre"]), []):
            assert metros(l, otro) >= 250
        vistos.setdefault(plano(l["nombre"]), []).append(l)


def test_cercanias(limpio):
    lugares = {l["id"]: l["nombre"] for l in limpio["lugares"]}
    bellas = {lugares[l]: m for e, l, _, m in limpio["cercanias"] if e == "bellas-artes"}
    assert bellas["Museo Nacional de Bellas Artes"] <= 3
    assert max(f[3] for f in limpio["cercanias"]) == 15


def test_repetidos():
    assert nombres(lugar(1, "Teatro Azares"), lugar(2, "Azares", lat=-33.4401))[0] == ["Teatro Azares"]
    assert nombres(lugar(1, "Bibliometro"), lugar(2, "Bibliometro", lat=-33.46))[0] == ["Bibliometro"] * 2
    assert len(nombres(lugar(1, "Teatro Mori"), lugar(2, "Teatro Bellavista", lat=-33.4401))[0]) == 2


def test_al_unir_repetidos_se_completan_los_datos():
    a = lugar(1, "Teatro Azares", website="azares.cl")
    b = lugar(2, "Teatro Azares", **{"addr:street": "Bellavista", "addr:housenumber": "10", "fee": "no"})
    lugares, _ = limpiar_lugares({"elements": [a, b]}, SIN)
    assert (lugares[0]["web"], lugares[0]["direccion"], lugares[0]["gratis"]) == ("https://azares.cl", "Bellavista 10", 1)


def test_privados_y_correcciones():
    correcciones = {"quitar": ["Escenario"], "cadenas": "^Cinemark", "nombres": {"Galerí AFA": "Galería AFA"}, "cambiar": {}}
    quedan, cuenta = nombres(lugar(1, "Sala interna", access="private"), lugar(2, "Escenario"), lugar(3, None),
                             lugar(4, "Galerí AFA"), lugar(5, "Cinemark Norte"), correcciones=correcciones)
    assert quedan == ["Galería AFA"]
    assert (cuenta["privados"], cuenta["quitados"], cuenta["sin_nombre"], cuenta["cadenas"]) == (1, 1, 1, 1)


@pytest.mark.parametrize("tags, esperado", [
    ({"tourism": "gallery", "name": "Museo de Artes Visuales"}, "museo"),
    ({"tourism": "gallery", "name": "Centro Cultural Palacio de La Moneda"}, "centro"),
    ({"amenity": "arts_centre", "name": "Galería CIMA"}, "galeria"),
    ({"amenity": "theatre", "name": "Anfiteatro Pablo Neruda"}, "anfiteatro"),
    ({"tourism": "attraction", "amenity": "library", "name": "Biblioteca de Santiago"}, "biblioteca"),
])
def test_tipo(tags, esperado):
    assert tipo(tags) == esperado


@pytest.mark.parametrize("crudo, esperado", [
    ("Tu-Su 10:00-18:00", "mar a dom 10:00-18:00"),
    ("Tu-Fr 11:00-19:15;Sa,Su 11:30-17:00", "mar a vie 11:00-19:15; sáb, dom 11:30-17:00"),
    ("Mo-Fr 09:00-18:00; PH off", "lun a vie 09:00-18:00; festivos cerrado"),
    ("Fr 09:15-06:45", None), ("Fr 21:00-03:00", "vie 21:00-03:00"), ("Jan-Feb closed", None), (None, None),
])
def test_horario(crudo, esperado):
    assert horario(crudo) == esperado


def test_enlaces():
    assert enlace("www.gam.cl") == "https://www.gam.cl"
    assert enlace("javascript:alert(1)") is None
    assert wikipedia("es:Museo de la Moda") == "https://es.wikipedia.org/wiki/Museo_de_la_Moda"
    assert wikipedia("Museo de la Moda") is None


def test_minutos():
    assert [minutos(m) for m in (0, 308, 923, 1000)] == [1, 5, 15, 16]


def test_unir_tramos_desordenados():
    p = [{"lat": -33.4 - i / 100, "lon": -70.6} for i in range(6)]
    camino = unir([p[2:4], [p[1], p[0]], p[1:3], [p[5], p[4], p[3]]])
    pasos = [round(metros(a, b)) for a, b in zip(camino, camino[1:]) if a != b]
    assert len(pasos) == 5 and max(pasos) < 1200


def test_fichas(limpio):
    lugares = {l["id"]: l for l in limpio["lugares"]}
    bellas_artes = next(l for l in lugares.values() if l["nombre"] == "Museo Nacional de Bellas Artes")
    assert (bellas_artes["gratis"], bellas_artes["mascotas"], bellas_artes["horario"]) == (1, 0, "mar a dom 10:00-18:30")
    assert all(a["lugar"] in lugares for a in limpio["actividades"])


def test_los_nombres_repetidos_se_distinguen(limpio):
    veces = Counter(l["nombre"] for l in limpio["lugares"])
    assert "Bibliometro, Tobalaba" in veces and "Bibliometro, Pajaritos" in veces
    sin_datos = {n for n, v in veces.items() if v > 1}
    assert sin_datos == {"Biblioteca Municipal"}


def test_lo_confirmado_manda_sobre_lo_automatico(limpio):
    lugares = {l["nombre"]: l for l in limpio["lugares"]}
    assert lugares["Museo Histórico Nacional"]["cerrado"] == 1
    assert (lugares["Centro Cultural Gabriela Mistral GAM"]["mascotas"], lugares["Museo Ciudadano Vicuña Mackenna"]["accesible"]) == (2, 2)
    assert lugares["Museo del Carmen"]["redes"] == {"instagram": "https://www.instagram.com/museodelcarmenmaipu"}
    assert lugares["Museo Interactivo Mirador"]["redes"]["instagram"].endswith("/centro.interactivo")
    assert all(url.startswith("https://") for l in lugares.values() for url in l["redes"].values())


def test_redes_de_wikidata():
    def valor(v, rango="normal", **resto):
        return {"rank": rango, "mainsnak": {"datavalue": {"value": v}}, **resto}
    entidades = {"Q1": {"claims": {"P2003": [valor("vieja", "deprecated"), valor("nueva")], "P11245": [valor("canal")]}},
                 "Q2": {"claims": {"P2002": [valor("cerrada", qualifiers={"P582": []})]}}, "Q3": {}}
    assert leer_redes(entidades) == {"Q1": {"instagram": "nueva", "youtube": "@canal"}}


def test_las_bibliotecas_publicas_se_completan_por_grupo(limpio):
    lugares = {l["nombre"]: l for l in limpio["lugares"]}
    assert (lugares["Bibliometro, Tobalaba"]["gratis"], lugares["Biblioteca Municipal de Maipú"]["gratis"]) == (1, 1)
    assert lugares["Biblioteca Municipal de Maipú"]["fuente"].startswith("https://www.chileatiende.gob.cl/")
    assert lugares["Biblioteca UAH"]["gratis"] is None
