from flask import Flask, jsonify

from andemos.base import conectar, datos
from andemos.config import REGLAS, WEB
from andemos.estado import resumen


def crear(ruta=None):
    app = Flask(__name__, static_folder=str(WEB), static_url_path="")
    app.json.ensure_ascii = False
    app.json.sort_keys = False

    def con_base(consulta):
        db = conectar(ruta)
        try:
            return jsonify(consulta(db))
        finally:
            db.close()

    @app.after_request
    def proteger(respuesta):
        respuesta.headers["Content-Security-Policy"] = REGLAS.format(codigo="'self'") + "; frame-ancestors 'none'"
        respuesta.headers["X-Content-Type-Options"] = "nosniff"
        respuesta.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return respuesta

    @app.get("/")
    def inicio():
        return app.send_static_file("index.html")

    @app.get("/api/datos")
    def ver_datos():
        return con_base(datos)

    @app.get("/api/estado")
    def ver_estado():
        return con_base(resumen)

    return app
