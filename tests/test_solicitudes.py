import pytest

from andemos import extraer as modulo
from andemos.limpiar import con_lo_minimo, sumar_solicitudes
from andemos.solicitudes import COLUMNAS, leer_solicitudes

SALA = {"nombre": "Sala Nueva", "tipo": "Centro cultural", "direccion": "Agustinas 1", "lat": "-33,4400", "lon": "-70.6500", "web": "https://sala.cl",
        "horario": "mar a jue 10:00-18:00; sáb 11:00-14:00", "entrada": "Gratis", "accesible": "Sí", "resumen": "Una sala", "revisado": "25/12/2026"}


def planilla(*filas):
    def celda(v):
        return '"' + v.replace('"', '""') + '"'
    return "\n".join(",".join(map(celda, f)) for f in [list(COLUMNAS.values()), *([f.get(k, "") for k in COLUMNAS] for f in filas)])


def test_una_solicitud_aprobada():
    (sala,), malas = leer_solicitudes(planilla(SALA, {}))
    assert malas == [] and sala["id"].startswith("pedido/sala-nueva-")
    assert (sala["tipo"], sala["lat"], sala["entrada"], sala["accesible"], sala["revisado"]) == ("centro", -33.44, "gratis", "si", "2026-12-25")


def test_lo_que_no_calza_no_entra():
    malas = [{**SALA, "lat": "40.4", "lon": "-3.7"}, {**SALA, "tipo": "Restaurante"}, {**SALA, "nombre": "X"}, {**SALA, "direccion": ""}, {**SALA, "lat": "=1+1"}]
    buenas, avisos = leer_solicitudes(planilla(*malas, {**SALA, "horario": "cuando quieran", "entrada": "lo que sea"}))
    assert len(avisos) == 5 and len(buenas) == 1
    assert buenas[0]["horario"] is None and buenas[0]["entrada"] is None


def test_un_lugar_que_ya_estaba_no_se_repite():
    pedidos, _ = leer_solicitudes(planilla(SALA, {**SALA, "nombre": "Otra", "lat": "-33.5"}))
    lugares = [{"id": "node/1", "nombre": "Sala Nueva", "lat": -33.4401, "lon": -70.65}]
    fichas = {"lugares": {}}
    sumar_solicitudes(lugares, fichas, pedidos)
    assert [l["nombre"] for l in lugares] == ["Sala Nueva", "Otra"]
    assert fichas["lugares"]["node/1"]["entrada"] == "gratis"


def test_solo_quedan_lugares_con_algun_dato(limpio):
    vacio = dict.fromkeys(("direccion", "web", "wiki", "horario", "resumen", "gratis", "accesible"))
    lugares = [{**vacio, "id": "a", "redes": {}}, {**vacio, "id": "b", "redes": {}, "direccion": "Merced 1"}, {**vacio, "id": "c", "redes": {}}, {**vacio, "id": "d", "redes": {}, "gratis": 0}]
    assert [l["id"] for l in con_lo_minimo(lugares, [{"lugar": "c"}])] == ["b", "c", "d"]
    assert limpio["cuenta"]["sin_datos"] > 0


def test_la_planilla_equivocada_no_borra_nada(monkeypatch):
    monkeypatch.setattr(modulo, "SOLICITUDES", "https://planilla")
    assert modulo.pedir_solicitudes(lambda url: planilla(SALA))["lugares"][0]["nombre"] == "Sala Nueva"
    with pytest.raises(ValueError):
        modulo.pedir_solicitudes(lambda url: "<html>Inicia sesión</html>")


def test_los_datos_no_traen_enlaces_con_codigo(limpio):
    enlaces = [a["enlace"] for a in limpio["actividades"]] + [l["web"] for l in limpio["lugares"]] + [r for l in limpio["lugares"] for r in l["redes"].values()]
    assert all(e.startswith(("https://", "http://")) for e in enlaces if e)
