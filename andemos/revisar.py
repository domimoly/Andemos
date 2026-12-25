"""Muestra lo que hay que poner al día: actividades por vencer, lugares sin información, fichas viejas y enlaces que ya no abren."""
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from andemos.agenda import por_vencer
from andemos.config import AGENTE

VIEJA = 60


def abre(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": f"Mozilla/5.0 {AGENTE}"}), timeout=15):
            return True, ""
    except urllib.error.HTTPError as e:
        return e.code in (401, 403, 429), f"error {e.code}"  # esos responden, solo que no a un programa
    except Exception as e:
        return False, str(getattr(e, "reason", e))[:80]


def revisar(d, hoy=None, probar=abre):
    hoy = hoy or date.today().isoformat()
    nombres = {l["id"]: l["nombre"] for l in d["lugares"]}
    vigentes = [a for a in d["actividades"] if a["hasta"] >= hoy]
    viejas = [l["nombre"] for l in d["lugares"] if l["revisado"] and (date.fromisoformat(hoy) - date.fromisoformat(l["revisado"])).days > VIEJA]
    solos, al_dia = {a["lugar"] for a in d["leidas"] if a["hora"]}, {a["enlace"] for a in d["leidas"]}  # esos se actualizan todos los días
    minutos = {}
    for _, lugar, _, m in d["cercanias"]:
        minutos[lugar] = min(m, minutos.get(lugar, m))
    con_agenda = {a["lugar"] for a in d["actividades"]}
    vacios = [l for l in d["lugares"] if l["id"] in minutos and l["web"] and l["id"] not in con_agenda and not l["horario"] and l["gratis"] is None]
    enlaces = {}
    for l in d["lugares"]:
        for url in filter(None, (l["web"], l["fuente"])):
            enlaces.setdefault(url, l["nombre"])
    for a in vigentes:
        if a["enlace"] not in al_dia:
            enlaces.setdefault(a["enlace"], nombres[a["lugar"]])
    enlaces.pop(None, None)
    with ThreadPoolExecutor(12) as grupo:
        rotos = [(url, por_que) for url, (bien, por_que) in zip(enlaces, grupo.map(probar, enlaces)) if not bien]
    return {"vigentes": len(vigentes), "filas": d["filas_malas"], "viejas": viejas,
            "por_vencer": [(nombres[l], f) for f, l in por_vencer(vigentes, hoy) if l not in solos],
            "vacios": [(l["nombre"], minutos[l["id"]], l["web"]) for l in sorted(vacios, key=lambda l: minutos[l["id"]])],
            "enlaces": len(enlaces), "rotos": [(enlaces[url], url, por_que) for url, por_que in rotos]}


def mostrar(r):
    def lista(titulo, filas):
        print(f"\n{titulo}: {len(filas)}")
        for f in filas:
            print("  " + f)
    print(f"{r['vigentes']} actividades vigentes")
    lista("Filas con problemas en actividades.csv", r["filas"])
    lista("Lugares que se quedan sin actividades en 14 días", [f"{n} (hasta el {f[8:]}-{f[5:7]})" for n, f in r["por_vencer"]])
    lista("Lugares cerca del Metro sin horario ni entrada, y su sitio para completarlos", [f"{n}, a {m} min: {url}" for n, m, url in r["vacios"]])
    lista(f"Fichas con más de {VIEJA} días sin revisar", r["viejas"])
    if len(r["rotos"]) == r["enlaces"]:
        return print("\nNo se pudo abrir ningún enlace. Revisa tu conexión.")
    lista(f"Enlaces que no abren, de {r['enlaces']}", [f"{n}: {url} ({por_que})" for n, url, por_que in r["rotos"]])
