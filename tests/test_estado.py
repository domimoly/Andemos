import copy

from andemos.base import cargar
from andemos.estado import guardar, leer_red, resumen


def cerrar(red, linea, nombre, detalle="Estación cerrada temporalmente"):
    otra = copy.deepcopy(red)
    e = next(e for e in otra[linea]["estaciones"] if e["nombre"] == nombre)
    e.update(estado="2", descripcion=detalle)
    return otra


def test_los_nombres_del_estado_calzan_con_el_mapa(red, limpio):
    paradas = {(l["id"], e) for l in limpio["lineas"] for e in l["estaciones"]}
    assert set(leer_red(red)) == paradas


def test_solo_se_guardan_los_cambios(db, red):
    assert guardar(db, red, 100) == 0
    assert db.execute("SELECT COUNT(*) FROM estado").fetchone()[0] == 143
    assert guardar(db, red, 200) == 0
    assert db.execute("SELECT COUNT(*) FROM estado").fetchone()[0] == 143
    assert resumen(db)["consultado"] == 200


def test_cierre_y_reapertura(db, red):
    guardar(db, red, 100)
    assert guardar(db, cerrar(red, "l2", "Franklin L2"), 200) == 1
    assert resumen(db)["cerradas"] == [
        {"linea": "L2", "estacion": "franklin", "detalle": "Estación cerrada temporalmente", "desde": 200}]
    assert guardar(db, red, 500) == 1
    r = resumen(db)
    assert r["cerradas"] == []
    assert [(h["estacion"], h["desde"], h["hasta"]) for h in r["historial"]] == [("franklin", 200, 500)]


def test_rehacer_el_mapa_no_borra_el_historial(db, red, limpio):
    guardar(db, cerrar(red, "l1", "Manquehue"), 100)
    cargar(db, limpio)
    assert resumen(db)["cerradas"][0]["estacion"] == "manquehue"
    assert db.execute("SELECT COUNT(*) FROM estacion").fetchone()[0] == 126


def test_si_reabre_con_andemos_apagado_no_se_inventa_la_hora(db, red):
    guardar(db, cerrar(red, "l1", "Manquehue"), 1000)
    guardar(db, cerrar(red, "l1", "Manquehue"), 1120)
    guardar(db, red, 80000)
    h = resumen(db)["historial"][0]
    assert (h["desde"], h["hasta"], h["cortado"]) == (1000, 1120, 1)
