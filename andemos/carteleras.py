"""Carteleras que se leen del sitio de cada lugar. Solo se guarda el título, la fecha, la hora, el precio y el enlace."""
import html
import json
import re
from datetime import date, timedelta

from andemos.agenda import MESES, SEMANA, dias, plano

CORTOS = [m[:3] for m in MESES]
ADELANTE = 3  # meses que se piden además del actual
MENORES = {"de", "del", "la", "el", "los", "las", "y", "en", "a"}
GENERICAS = {"el", "la", "los", "las", "ballet", "concierto", "exposicion", "obra", "teatro"}


def limpio(trozo):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", trozo))).strip()


def tramos(fechas):
    """De fechas sueltas a (desde, hasta, días). Si los mismos días se repiten cada semana queda un solo tramo."""
    fechas = sorted(set(fechas))
    semana = {f.isoweekday() for f in fechas}
    corridas = [fechas[0] + timedelta(i) for i in range((fechas[-1] - fechas[0]).days + 1)]
    if corridas == fechas:
        return [(fechas[0], fechas[-1], None)]
    if len(fechas) >= 2 * len(semana) and [f for f in corridas if f.isoweekday() in semana] == fechas:
        return [(fechas[0], fechas[-1], "".join(map(str, sorted(semana))))]
    corte = next(i for i in range(1, len(fechas)) if fechas[i] - fechas[i - 1] > timedelta(1))
    return tramos(fechas[:corte]) + tramos(fechas[corte:])


def agrupar(funciones):
    """Junta las funciones de una misma obra que se dan a la misma hora, para no repetirla una vez por día."""
    obras = {}
    for f in funciones:
        clave = tuple((k, v) for k, v in f.items() if k not in ("fecha", "hora"))
        obras.setdefault(clave, {}).setdefault(f["fecha"], set()).add(f["hora"])
    salida = []
    for clave, por_fecha in obras.items():
        por_hora = {}
        for fecha, horas in por_fecha.items():
            por_hora.setdefault(" y ".join(sorted(h for h in horas if h)) or None, []).append(fecha)
        for hora, fechas in por_hora.items():
            salida += [actividad(**dict(clave), desde=d, hasta=h, dias=s, hora=hora) for d, h, s in tramos(fechas)]
    return sorted(salida, key=lambda a: (a["desde"], a["hora"] or "", a["titulo"]))


def actividad(lugar, clase, titulo, desde, hasta, enlace, quien=None, dias=None, hora=None, precio=None, familia=0):
    return {"lugar": lugar, "clase": clase, "titulo": titulo, "quien": quien, "desde": desde.isoformat(), "hasta": hasta.isoformat(),
            "dias": dias, "hora": hora, "precio": precio, "familia": familia, "enlace": enlace, "dura": None}


def con_anio(dia, mes, hoy):
    """Los sitios no escriben el año: es el primero en que esa fecha no quedó muy atrás."""
    return next(f for f in (date(hoy.year + i, mes, dia) for i in (-1, 0, 1)) if f >= hoy - timedelta(90))


def leer_normandie(pagina, hoy):
    fichas = {plano(limpio(t)): (url, re.search(r"Dirección:\s*(.+?)\s+(?:Protagonistas|País|Año)", limpio(detalle)))
              for url, t, detalle in re.findall(r'entry-title"[^>]*><a href="([^"]+)"[^>]*>(.*?)</a></h5>\s*<div class="sc_blogger_item_excerpt"[^>]*>(.*?)</div>', pagina, re.S)}
    cercanas = [hoy + timedelta(i) for i in range(-10, 60)]
    funciones = []
    for dia, numero, cuerpo in re.findall(r"<h5[^>]*>\s*(\w+) (\d\d?)\s*</h5>(.*?)</section>", pagina, re.S):
        fecha = next((f for f in cercanas if f.day == int(numero) and SEMANA[f.weekday()] == dia.lower()[:3]), None)
        for hora, titulo in re.findall(r"(\d\d:\d\d) hrs.*?<a [^>]*>(.*?)(?:<br|</a>)", cuerpo, re.S):
            nombre = limpio(titulo)
            corto = re.sub(r"\s*\(doblada\)$", "", nombre, flags=re.I)
            url, director = fichas.get(plano(corto), ("https://normandie.cl/cartelera/", None))
            if fecha:
                funciones.append({"lugar": "Cine Arte Normandie", "clase": "pelicula", "titulo": corto, "enlace": url, "fecha": fecha, "hora": hora,
                                  "quien": "Doblada al español" if corto != nombre else director[1] if director else None, "familia": int(corto != nombre)})
    return agrupar(funciones)


def leer_fechas(texto, hoy):
    """De '7 al 9 de enero - 20:00 / 10 de enero - 19:00 horas' a [(fecha, hora), ...]. Lo que falta en una parte lo dice la siguiente."""
    salida, mes, horas = [], None, [None]
    for parte in reversed(texto.lower().split("/")):
        horas = re.findall(r"\d\d?:\d\d", parte) or horas
        fechas, sigue = [], False
        for t in reversed(re.findall(rf"{'|'.join(MESES)}|\bal\b|\b\d\d?\b", re.sub(r"\d\d?:\d\d", " ", parte))):
            if t in MESES:
                mes = MESES.index(t) + 1
            elif t == "al":
                sigue = True
            elif mes:
                f = con_anio(int(t), mes, hoy)
                fechas += [f + timedelta(i) for i in range((fechas[-1] - f).days)] if sigue and fechas else [f]
                sigue = False
        salida += [(f, h) for f in fechas for h in horas]
    return sorted(salida, key=lambda x: (x[0], x[1] or ""))


def leer_nescafe(pagina, hoy):
    clases = {"danza": "danza", "musica": "musica", "the met live in hd": "musica"}
    funciones = []
    for obra in re.split(r'class="[^"]*\be-loop-item ', pagina)[1:]:
        tipo = re.search(r'class="categoria"[^>]*>(.*?)</a>', obra, re.S)
        titulo = re.search(r'<h3[^>]*>\s*<a href="([^"]+)"[^>]*>(.*?)</a>', obra, re.S)
        cuando = re.findall(r"<h4[^>]*>(.*?)</h4>", obra, re.S)
        if titulo and cuando:
            funciones += [{"lugar": "Teatro Nescafé de las Artes", "clase": clases.get(plano(limpio(tipo[1])) if tipo else "", "teatro"),
                           "titulo": limpio(titulo[2]), "enlace": titulo[1], "fecha": f, "hora": h} for f, h in leer_fechas(limpio(cuando[-1]), hoy)]
    return agrupar(funciones)


def meses_gam(hoy):
    meses = [(hoy.year + (hoy.month - 1 + i) // 12, (hoy.month - 1 + i) % 12 + 1) for i in range(ADELANTE + 1)]
    return [f"https://gam.cl/es/calendario/{m:02}-{a}/" for a, m in meses]


def temporada(cuando):
    """De '2 Dic 2026 al 30 May 2027 Ma a Sá - 10 a 20 h' a (desde, hasta, días, hora)."""
    r = re.search(r"(\d\d?) ([a-z]{3})\w*(?: (\d{4}))? al (\d\d?) (?:de )?([a-z]{3})\w* (\d{4})", plano(cuando))
    if not r or r[2] not in CORTOS or r[5] not in CORTOS:
        return None
    desde, hasta = date(int(r[3] or r[6]), CORTOS.index(r[2]) + 1, int(r[1])), date(int(r[6]), CORTOS.index(r[5]) + 1, int(r[4]))
    completos = {d[:2]: d for d in ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")}
    dia = re.search(r"\b(lu|ma|mi|ju|vi|sa|do) a (lu|ma|mi|ju|vi|sa|do)\b", plano(cuando))
    abre = dias(" a ".join(next(c for k, c in completos.items() if plano(k) == x) for x in dia.groups())) if dia else []
    horas = re.search(r"\b(\d\d?)(?:[.:](\d\d))? a (\d\d?)(?:[.:](\d\d))? h", cuando)
    return desde, hasta, "".join(map(str, abre)) if 0 < len(abre) < 7 else None, \
        f"{int(horas[1]):02}:{horas[2] or '00'} a {int(horas[3]):02}:{horas[4] or '00'}" if horas else None


def leer_gam(paginas, hoy):
    clases = {"teatro": "teatro", "familiar": "teatro", "stand up comedy": "teatro", "danza": "danza", "exposicion": "exposicion",
              "artes visuales y mediales": "exposicion", "nueva opera": "musica"}
    funciones, muestras = [], {}
    for fecha, dia in re.findall(r'data-date="(\d{4}-\d\d-\d\d)"(.*?)(?=data-date="|$)', paginas, re.S):
        fecha, hora = date.fromisoformat(fecha), None
        for h, tipo, titulo, detalle in re.findall(r'g-cal__time">\s*([\d.]+)|g-cal__tags">(.*?)g-cal__title">(.*?)</span>(.*?)</template>', dia, re.S):
            if h:
                hora = h.replace(".", ":").zfill(5)
                continue
            tipo, nombre = plano(limpio(tipo + ">")), re.sub(r"\s*\(FITAM\)$", "", limpio(titulo))
            url = re.search(r'g-pop__foot">\s*<a href="([^"]+)"', detalle)
            if tipo == "convocatoria" or not url:
                continue
            clase = "musica" if tipo.startswith("musica") else clases.get(tipo, "visita")
            base = {"lugar": "Centro Cultural Gabriela Mistral GAM", "clase": clase, "titulo": nombre, "enlace": url[1], "familia": int(tipo == "familiar"),
                    "quien": "Festival Teatro a Mil" if "fitam" in (url[1] + titulo).lower() else None}
            cuando = re.search(r'g-pop__when">(.*?)</div>', detalle, re.S)
            cuando = limpio(cuando[1]) if cuando else ""
            dura = temporada(cuando) if clase == "exposicion" else None
            suyos = {m for m in CORTOS if re.search(rf"\d (de )?{m}", plano(cuando))}
            if dura and dura[0] <= fecha <= dura[1]:
                muestras[url[1]] = actividad(**base, desde=dura[0], hasta=dura[1], dias=dura[2], hora=dura[3])
            elif len(suyos) != 1 or CORTOS[fecha.month - 1] in suyos:  # a veces una función aparece también en un mes que no es
                funciones.append({**base, "fecha": fecha, "hora": hora})
    return [*muestras.values(), *agrupar(funciones)]


def leer_municipal(texto, hoy):
    clases = {"ballet y danza": "danza", "teatro": "teatro", "familiar": "teatro", "visitas guiadas": "visita"}
    funciones = []
    for e in json.loads(texto)["data"]:
        tipo, titulo = plano(e["category"]), limpio(e["title"])
        if tipo == "cartelera digital" or re.match(r"Teatro [\w ]+ - ", titulo):  # es por internet o en otra ciudad
            continue
        precio = re.sub(r" CLP$", "", limpio(e["price"] or ""))
        for f in e["functions"]:
            h = re.fullmatch(r"(\d\d?):(\d\d) ([ap])m", f["hour"] or "")
            funciones.append({"lugar": "Teatro Municipal de Santiago", "clase": clases.get(tipo, "musica"),
                              "titulo": re.sub(r"^C\d+: |\s*\|?\s*20\d\d$", "", titulo), "enlace": e["url"], "fecha": date.fromisoformat(f["date_event"]),
                              "hora": f"{int(h[1]) % 12 + 12 * (h[3] == 'p'):02}:{h[2]}" if h else None, "precio": precio[:1].lower() + precio[1:] or None,
                              "familia": int(tipo == "familiar" or "familiar" in plano(titulo))})
    return agrupar(funciones)


def leer_sangines(pagina, hoy):
    """Su sitio publica solo la próxima fecha de cada obra, sin la hora."""
    salida = []
    for bloque in re.findall(r'<script type="application/ld\+json">(.*?)</script>', pagina, re.S):
        e = json.loads(bloque, strict=False)
        if not isinstance(e, dict) or e.get("@type") != "Event":
            continue
        titulo, sala = limpio(html.unescape(e["name"])), e.get("location", {}).get("name", "")
        if titulo.isupper():
            titulo = " ".join(p.lower() if p.lower() in MENORES else p.capitalize() for p in titulo.split())
        titulo = titulo[0].upper() + titulo[1:]
        precio, dia = str(e.get("offers", {}).get("price") or ""), date.fromisoformat(e["startDate"][:10])
        salida.append(actividad("Centro Cultural Sanginés" if "Centro Cultural" in sala else "Teatro San Ginés", "teatro", titulo, dia, dia, e["url"],
                                precio=f"desde ${int(precio):,}".replace(",", ".") if precio.isdigit() and int(precio) else None))
    return salida


SITIOS = {
    "Cine Arte Normandie": (lambda hoy: ["https://normandie.cl/cartelera/"], leer_normandie),
    "Teatro Nescafé de las Artes": (lambda hoy: ["https://www.teatro-nescafe-delasartes.cl/toda-la-programacion/"], leer_nescafe),
    "GAM": (meses_gam, leer_gam),
    "Teatro Municipal de Santiago": (lambda hoy: ["https://municipal.cl/cms/wp-admin/admin-ajax.php?action=get_calendar&salas_category=&date_ini="
                                                  f"{hoy}&category=&price="], leer_municipal),
    "Teatro San Ginés": (lambda hoy: ["https://www.sangines.cl/cartelera/"], leer_sangines),
}


def de_una_obra(actividades):
    """Los enlaces que llevan a una sola obra, y no a la cartelera completa."""
    titulos = {}
    for a in actividades:
        titulos.setdefault(a["enlace"], set()).add(a["titulo"])
    return {url for url, t in titulos.items() if len(t) == 1}


def misma(a, b, propios):
    """Reconoce una obra aunque esté anotada con otro nombre: por su enlace, si es solo suyo, o por las palabras del título."""
    if a["enlace"] == b["enlace"] and a["enlace"] in propios:
        return True
    pa, pb = (set(plano(x["titulo"]).split()) - GENERICAS or {plano(x["titulo"])} for x in (a, b))
    return pa == pb and (a["clase"] == b["clase"] or "exposicion" not in (a["clase"], b["clase"]))


def juntar(anotadas, leidas):
    """El sitio manda en las fechas y las horas. Lo anotado a mano aporta lo que ahí no sale, como el director o la duración."""
    ultima = {}
    for a in leidas:
        ultima[a["lugar"]] = max(a["hasta"], ultima.get(a["lugar"], ""))
    propios = de_una_obra(anotadas) & de_una_obra(leidas)
    por_lugar, fuera, salida = {}, set(), []
    for i, m in enumerate(anotadas):
        por_lugar.setdefault(m["lugar"], []).append((i, m))
    for a in leidas:
        iguales = [(i, m) for i, m in por_lugar.get(a["lugar"], []) if misma(m, a, propios)]
        encima = [m for _, m in iguales if m["desde"] <= a["hasta"] and a["desde"] <= m["hasta"]]
        if not a["hora"] and any(m["hora"] for m in encima):
            continue
        if iguales:
            m = (encima or [m for _, m in iguales])[0]
            a = {**a, **{k: m[k] for k in ("titulo", "clase", "quien", "familia", "dura") if m[k]}, "precio": a["precio"] or m["precio"]}
        if a["hora"] or encima:
            fuera |= {i for i, m in iguales if m["desde"] <= ultima[a["lugar"]]}
        salida.append(a)
    return [m for i, m in enumerate(anotadas) if i not in fuera] + salida
