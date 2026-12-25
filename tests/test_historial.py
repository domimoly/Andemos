from andemos import historial
from andemos.avisos import avisar


def poner(db, *filas):
    db.execute("DELETE FROM actividad")
    lugar = db.execute("SELECT id FROM lugar ORDER BY id LIMIT 1").fetchone()[0]
    db.executemany("INSERT INTO actividad (lugar, clase, titulo, desde, hasta, familia) VALUES (?, 'teatro', ?, ?, ?, 0)", [(lugar, *f) for f in filas])
    return lugar


def titulos(db):
    return [f["titulo"] for f in historial.leer(db)]


def test_lo_que_paso_queda_y_lo_cancelado_no(db):
    db.execute("DELETE FROM historial")
    poner(db, ("Vieja", "2026-12-20", "2026-12-22"), ("Futura", "2027-01-10", "2027-01-10"), ("Cancelada", "2027-02-01", "2027-02-01"))
    historial.anotar(db, "2026-12-25")
    poner(db, ("Futura", "2027-01-10", "2027-01-12"))
    historial.anotar(db, "2027-01-11")
    assert titulos(db) == ["Vieja", "Futura"]
    assert historial.leer(db)[1]["hasta"] == "2027-01-12"


def test_resumen_por_mes(db):
    db.execute("DELETE FROM historial")
    lugar = poner(db, ("Muestra", "2026-10-01", "2027-01-15"), ("Obra", "2027-01-10", "2027-01-10"), ("Obra", "2027-01-20", "2027-01-20"))
    historial.anotar(db, "2026-12-25")
    r = historial.resumen(db, "2026-12-25")
    assert r["meses"][:3] == [["2026-12", 1], ["2027-01", 2], ["2027-02", 0]] and len(r["meses"]) == 6
    assert r["lugares"] == [[lugar, 2]]


def test_el_historial_viaja_en_un_csv(db):
    db.execute("DELETE FROM historial")
    poner(db, ("Una; con \"todo\"", "2026-12-20", "2026-12-22"))
    historial.anotar(db, "2026-12-25")
    texto = historial.a_csv(historial.leer(db))
    antes = historial.leer(db)
    db.execute("DELETE FROM historial")
    historial.sumar(db, texto)
    historial.sumar(db, texto)
    assert historial.leer(db) == antes


def test_excel_no_ejecuta_un_titulo(db):
    db.execute("DELETE FROM historial")
    poner(db, ('=HYPERLINK("https://malo.cl")', "2026-12-20", "2026-12-22"), ("-18 años", "2026-12-21", "2026-12-22"), ("'Tis", "2026-12-23", "2026-12-23"))
    historial.anotar(db, "2026-12-25")
    texto, antes = historial.a_csv(historial.leer(db)), historial.leer(db)
    assert "'=HYPERLINK" in texto and "'-18 años" in texto
    db.execute("DELETE FROM historial")
    historial.sumar(db, texto)
    assert historial.leer(db) == antes


def test_un_aviso_no_se_repite():
    hechas = []

    def gh(*orden):
        hechas.append(orden[1])
        return '[{"number": 7, "title": "Falla"}]' if orden[1] == "list" else ""
    avisar("Falla", "algo", gh)
    avisar("Otra", "algo", gh)
    avisar("Falla", None, gh)
    avisar("Otra", None, gh)
    assert hechas == ["list", "edit", "list", "create", "list", "close", "list"]
