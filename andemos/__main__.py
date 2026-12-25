import argparse
import webbrowser

from andemos.base import al_dia, cargar, conectar


def main():
    p = argparse.ArgumentParser(prog="python -m andemos", description="Lugares culturales cerca de cada estación del Metro")
    ordenes = p.add_subparsers(dest="orden")
    abrir = ordenes.add_parser("abrir", help="abre la página (es lo que hace si no escribes nada)")
    abrir.add_argument("--puerto", type=int, default=5050)
    bajar = ordenes.add_parser("extraer", help="vuelve a descargar los datos de OpenStreetMap y del Metro")
    bajar.add_argument("cuales", nargs="*", help="solo algunos, por ejemplo: cineteca calendarios carteleras")
    bajar.add_argument("--diarias", action="store_true", help="solo lo que cambia todos los días: carteleras y calendarios")
    ordenes.add_parser("cargar", help="limpia los datos y rehace la base")
    ordenes.add_parser("revisar", help="dice qué actividades vencen y qué enlaces dejaron de abrir")
    copia = ordenes.add_parser("exportar", help="crea sitio/index.html, una copia que funciona sola")
    copia.add_argument("--publica", action="store_true", help="sin el estado de la red, para subirla a internet")
    args = p.parse_args()

    if args.orden == "extraer":
        from andemos.extraer import DIARIAS, avisar, extraer, fallas
        from andemos.mapa import guardar_mapa
        if args.diarias:
            args.cuales = DIARIAS
        for nombre in args.cuales or [None]:
            try:
                extraer([nombre] if nombre else None)
            except Exception as e:
                if not nombre:
                    raise
                avisar(nombre, e)
        if not args.cuales:
            guardar_mapa()
    db = conectar()
    pendiente = args.orden in ("extraer", "cargar") or not al_dia(db)
    db.close()
    if pendiente:
        preparar()
    if args.orden == "extraer" and fallas:
        raise SystemExit(f"No se pudo leer: {', '.join(fallas)}. Se conserva lo último que se leyó.")
    if args.orden == "revisar":
        from andemos.limpiar import limpiar
        from andemos.revisar import mostrar, revisar
        mostrar(revisar(limpiar()))
    if args.orden == "exportar":
        from andemos.exportar import exportar
        print("Listo:", exportar(publica=args.publica))
    if args.orden in (None, "abrir"):
        servir(getattr(args, "puerto", 5050))


def preparar():
    from andemos.limpiar import limpiar
    d = limpiar()
    for problema in d["filas_malas"]:
        print(f"actividades.csv, {problema}")
    db = conectar()
    cargar(db, d)
    db.close()
    c = d["cuenta"]
    print(f"{c['crudos']} lugares leídos: {c['sin_nombre']} sin nombre, {c['privados']} privados, {c['quitados']} que no "
          f"corresponden, {c['cadenas']} cines de cadena, {c['repetidos']} repetidos y {c['sin_datos']} sin ningún dato. Quedan {c['finales']}.")


def servir(puerto):
    from andemos.estado import refrescar, vigilar
    from andemos.web import crear
    vigilar()
    refrescar(preparar)
    print(f"Abierto en http://localhost:{puerto}  (Ctrl+C para cerrar)")
    webbrowser.open(f"http://localhost:{puerto}")
    crear().run(port=puerto, threaded=True)


if __name__ == "__main__":
    main()
