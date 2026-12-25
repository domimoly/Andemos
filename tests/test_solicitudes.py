from andemos.config import RAIZ
from andemos.limpiar import con_lo_minimo, sumar_aprobados
from andemos.solicitudes import leer_aprobados

COLUMNAS = (RAIZ / "datos" / "aprobados.csv").read_text(encoding="utf-8-sig").split("\n")[0].split(";")
SALA = {"nombre": "Sala Nueva", "tipo": "Centro cultural", "direccion": "Agustinas 1", "comuna": "Santiago", "lat": "-33,4400", "lon": "-70.6500", "web": "https://sala.cl",
        "horario": "mar a jue 10:00-18:00; sáb 11:00-14:00", "entrada": "Gratis", "accesible": "Sí", "resumen": "Una sala", "revisado": "25/12/2026"}


def leer(tmp_path, *filas, codigo="utf-8-sig"):
    ruta = tmp_path / "aprobados.csv"
    ruta.write_bytes("\n".join([";".join(COLUMNAS), *(";".join(f'"{f.get(c, "")}"' for c in COLUMNAS) for f in filas)]).encode(codigo))
    return leer_aprobados(ruta)


def test_un_lugar_aprobado(tmp_path):
    for codigo in ("utf-8-sig", "cp1252"):
        (sala,), malas = leer(tmp_path, SALA, {}, codigo=codigo)
        assert malas == [] and sala["id"].startswith("aprobado/sala-nueva-")
        assert (sala["tipo"], sala["lat"], sala["entrada"], sala["accesible"], sala["revisado"]) == ("centro", -33.44, "gratis", "si", "2026-12-25")


def test_basta_con_lo_minimo(tmp_path):
    (sala,), malas = leer(tmp_path, {k: SALA[k] for k in ("nombre", "tipo", "direccion", "lat", "lon")})
    lugares, fichas = [], {"lugares": {}}
    sumar_aprobados(lugares, fichas, [sala])
    assert malas == [] and lugares[0]["direccion"] == "Agustinas 1" and fichas["lugares"][sala["id"]] == {"nombre": "Sala Nueva"}


def test_lo_que_no_calza_avisa_y_no_entra(tmp_path):
    cambios = [{"lat": "40.4", "lon": "-3.7"}, {"tipo": "Restaurante"}, {"nombre": ""}, {"direccion": ""}, {"lat": "=1+1"}, {"horario": "cuando quieran"}, {"entrada": "barata"}]
    buenos, malas = leer(tmp_path, *({**SALA, **c} for c in cambios), SALA)
    assert len(buenos) == 1 and len(malas) == len(cambios)
    assert malas[1] == "fila 3: revisa los datos de «Sala Nueva»"


def test_un_lugar_que_ya_estaba_no_se_repite(tmp_path):
    aprobados, _ = leer(tmp_path, SALA, {**SALA, "nombre": "Otra", "lat": "-33.5"})
    lugares = [{"id": "node/1", "nombre": "Sala Nueva", "lat": -33.4401, "lon": -70.65}]
    fichas = {"lugares": {}}
    sumar_aprobados(lugares, fichas, aprobados)
    assert [l["nombre"] for l in lugares] == ["Sala Nueva", "Otra"]
    assert fichas["lugares"]["node/1"]["entrada"] == "gratis"


def test_solo_quedan_lugares_con_algun_dato(limpio):
    vacio = dict.fromkeys(("direccion", "web", "wiki", "horario", "resumen", "gratis", "accesible"))
    lugares = [{**vacio, "id": "a", "redes": {}}, {**vacio, "id": "b", "redes": {}, "direccion": "Merced 1"}, {**vacio, "id": "c", "redes": {}}, {**vacio, "id": "d", "redes": {}, "gratis": 0}]
    assert [l["id"] for l in con_lo_minimo(lugares, [{"lugar": "c"}])] == ["b", "c", "d"]
    assert limpio["cuenta"]["sin_datos"] > 0


def test_los_datos_no_traen_enlaces_con_codigo(limpio):
    enlaces = [a["enlace"] for a in limpio["actividades"]] + [l["web"] for l in limpio["lugares"]] + [r for l in limpio["lugares"] for r in l["redes"].values()]
    assert all(e.startswith(("https://", "http://")) for e in enlaces if e)
