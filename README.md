<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/logo-negro.svg">
  <img src="docs/logo-claro.svg" alt="Andemos" width="360">
</picture>

# Andemos

### Cultura a pasos del Metro de Santiago

Un mapa que muestra qué museos, teatros, bibliotecas y centros culturales hay cerca de cada estación, cuántos minutos son caminando, qué actividades tienen y si la estación está abierta.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3-000000?style=for-the-badge&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-sin_framework-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![Leaflet](https://img.shields.io/badge/Leaflet-1.9-199900?style=for-the-badge&logo=leaflet&logoColor=white)
![OpenStreetMap](https://img.shields.io/badge/OpenStreetMap-datos-7EBC6F?style=for-the-badge&logo=openstreetmap&logoColor=white)

### [Abrir Andemos en línea](https://domimoly.github.io/Andemos/)

</div>

**Proyecto personal de datos** · 2026.

> Proyecto independiente. No es un sitio de Metro de Santiago ni tiene relación con la empresa. Los horarios y precios pueden cambiar: conviene confirmarlos en el sitio de cada lugar.

![Mapa de la red de Metro](docs/red.png)

## El problema

Santiago tiene una oferta cultural grande, pero hay que entrar a varias páginas para encontrarla y casi ninguna parte desde donde uno ya está. Mucha gente pasa todos los días por una estación sin saber que tiene un museo a tres minutos. Andemos da vuelta la búsqueda: partes por la estación y ves lo que hay alrededor.

## Vistas

**Mapa.** La red completa, una línea o una estación, con un buscador de estaciones, lugares y actividades y filtros por minutos caminando y tipo de lugar. Al elegir una línea, cada estación muestra cuántos lugares tiene cerca.

![Línea 5 con el número de lugares cerca de cada estación](docs/linea.png)

**¿Qué hago hoy?** Exposiciones, películas y funciones que todavía alcanzas a ver, hoy o en los próximos seis días. Si eliges tu estación, parte por lo que queda a menos estaciones y transbordos. También avisa si la estación está cerrada o si la función termina muy cerca de las 23:00 para volver en Metro.

![Sugerencias para el día, con el mapa al lado](docs/hoy.png)

**Mi trayecto.** Eliges de dónde a dónde viajas y aparecen los lugares de cada estación por la que pasas, en orden. Con un filtro quedan solo los que tienen algo en los próximos 7 días.

![Lugares entre Plaza de Maipú y Tobalaba](docs/trayecto.png)

**Lugares.** La lista completa, con búsqueda y filtros por lo que está abierto ahora, entrada gratis, acceso en silla de ruedas y actividades. Cada lugar abre una ficha con su horario, sus redes y su programación por mes.

<p align="center"><img src="docs/ficha.png" alt="Ficha del Museo Nacional de Bellas Artes" width="380"></p>

**Datos.** Las estaciones con más lugares, las que no tienen ninguno, los lugares por línea y por tipo, cuántas actividades hay cada mes, qué lugares tienen más y los cierres registrados.

Las actividades se guardan en **Quiero ir**, se envían por WhatsApp y se agregan a Google Calendar, sin crear una cuenta. Todas las vistas tienen un menú de accesibilidad con tamaño de texto, fondo claro, más contraste, lectura más fácil y lectura en voz alta. Cada ficha tiene un enlace para **sugerir un dato** que falte o haya cambiado.

La versión en línea se puede **instalar en el celular** y abre sin internet con la última cartelera que se leyó, para usarla también dentro del Metro.

## Qué muestran los datos

| Pregunta | Respuesta |
|---|---|
| ¿Cuántos lugares culturales están a 15 minutos o menos del Metro? | 256 de 337 |
| ¿Qué estación tiene más? | Quinta Normal, con 21, si cada lugar se cuenta solo en la que le queda más cerca |
| ¿Cuántas estaciones no tienen ninguno? | 39 de 126, casi todas fuera del centro |

Contar todo lo que está a 15 minutos infla el centro, porque ahí un mismo lugar puede quedar cerca de 8 estaciones. Los 33 cines de cadena no se cuentan: tienen su propia cartelera y tapaban a los independientes. El conteo depende de lo que la comunidad ha registrado en OpenStreetMap, así que puede faltar algo.

## Arquitectura

```mermaid
flowchart LR
    O[OpenStreetMap] -->|extraer| C[datos/crudo]
    K[Wikidata] -->|extraer| C
    N[Carteleras de 7 lugares] -->|una vez al día| C
    F[datos/fichas.json] --> L
    A[datos/actividades.csv] --> L
    S[datos/aprobados.csv] --> L
    C -->|limpiar| L[líneas, estaciones,<br>lugares y cercanías]
    L -->|cargar| B[(SQLite)]
    M[metro.cl] -->|cada 2 minutos| H[historial de estados]
    H --> B
    L -->|lo que ya pasó| I[historial de actividades]
    I --> B
    B --> W[Flask] --> P[Mapa]
```

| Paso | Qué hace | Dónde |
|---|---|---|
| Extraer | Descarga líneas, estaciones, lugares y calles de OpenStreetMap, y redes sociales de Wikidata | `extraer.py` |
| Limpiar | Une los repetidos y descarta los que no tienen nombre o no están abiertos al público: de 515 registros quedan 337. También saca los que no tienen dirección ni ningún dato con que comprobarlos | `limpiar.py` |
| Completar | Suma lo confirmado en el sitio de cada lugar, con su fuente y la fecha en que se revisó | `datos/fichas.json` |
| Programar | Reúne las actividades anotadas a mano con las que se leen solas del sitio de cada lugar, sin repetirlas. El sitio manda en las fechas, las horas y el precio; lo anotado aporta lo que ahí no sale, como el director o la duración | `agenda.py` y `carteleras.py` |
| Calcular | Mide la distancia a cada estación y convierte horarios como «mar a vie 10:00-18:00» en una fila por día | `limpiar.py` |
| Cargar | Reemplaza los datos en una sola transacción, sin tocar el historial | `base.py` |
| Vigilar | Guarda una fila solo cuando una estación cambia de estado, y así arma un registro propio de cierres. Si una reabre mientras Andemos está apagado, lo dice en vez de inventar la hora | `estado.py` |
| Recordar | Conserva las actividades que ya pasaron, porque los sitios las borran, para comparar un mes con otro | `historial.py` |

- Las carteleras se vuelven a leer una vez al día. Si un sitio no responde o cambia su página, se conserva lo último que se leyó y se abre un aviso en los issues, que se cierra solo cuando vuelve a funcionar.
- Una fila mala en la tabla de actividades se avisa en la terminal y no bota las demás.
- El mapa, la letra y los datos vienen incluidos: solo el estado de la red y las carteleras necesitan internet.
- La versión en línea es una demostración en GitHub Pages. GitHub Actions corre las pruebas, lee las carteleras y la rehace una vez al día. Como ahí no hay servidor, no muestra las estaciones cerradas y enlaza a metro.cl.
- Los lunes, GitHub Actions corre `revisar` y deja en un issue lo que hay que poner al día.
- El historial de actividades de la versión en línea se publica en [historial.csv](https://domimoly.github.io/Andemos/historial.csv) y crece con cada actualización.

## Modelo de datos

```mermaid
erDiagram
    LINEA ||--o{ PARADA : tiene
    ESTACION ||--o{ PARADA : "está en"
    ESTACION ||--o{ CERCANIA : "tiene cerca"
    LUGAR ||--o{ CERCANIA : "queda cerca de"
    LUGAR ||--o{ ACTIVIDAD : ofrece
    LUGAR ||--o{ PERFIL : "tiene en redes"
    LUGAR ||--o{ APERTURA : "abre los"
    LUGAR ||--o{ EXCEPCION : "cambia el"
    ESTACION ||--o{ ESTADO : cambia
    LUGAR ||--o{ HISTORIAL : "tuvo antes"
    LINEA ||--o{ TRAZO : "se dibuja con"
    ESTACION { text id PK
        text nombre
        real lat
        real lon }
    LUGAR { text id PK
        text nombre
        text tipo
        text direccion
        text horario
        int gratis
        int mascotas
        int accesible
        int cerrado }
    PERFIL { text lugar FK
        text red
        text url }
    ACTIVIDAD { int id PK
        text lugar FK
        text clase
        text titulo
        text desde
        text hasta
        text dias
        text hora
        int dura }
    APERTURA { text lugar FK
        int dia
        text abre
        text cierra }
    EXCEPCION { text lugar FK
        text fecha
        text abre
        text cierra }
    CERCANIA { text estacion FK
        text lugar FK
        int metros
        int minutos }
    ESTADO { text linea
        text estacion
        int abierta
        int desde
        int hasta
        int cortado }
    HISTORIAL { text id
        text lugar
        text clase
        text titulo
        text desde
        text hasta }
```

## Cómo probarlo

Requisitos: Python 3.10 o superior.

```powershell
python -m pip install -r requirements.txt
python -m andemos
```

Se abre en <http://localhost:5050>.

| Comando | Qué hace |
|---|---|
| `python -m andemos` | Abre el mapa |
| `python -m andemos extraer` | Vuelve a descargar los datos. Con nombres descarga solo algunos: `extraer cineteca calendarios carteleras` |
| `python -m andemos extraer --diarias` | Lee solo lo que cambia todos los días: carteleras y calendarios |
| `python -m andemos cargar` | Limpia los datos y rehace la base |
| `python -m andemos revisar` | Dice qué lugares se quedan sin actividades, cuáles conviene completar, qué fichas están viejas y qué enlaces ya no abren |
| `python -m andemos exportar` | Crea una copia en un solo archivo HTML, con el último estado guardado. Con `--publica` va sin el estado, para subirla a internet |

### Anotar una actividad

`datos/actividades.csv` se abre con Excel y cada fila es una actividad. Los cambios se cargan al volver a abrir Andemos.

| Columna | Qué va |
| --- | --- |
| `lugar` | El nombre tal como sale en Andemos |
| `clase` | exposicion, pelicula, documental, teatro, danza, musica, taller, feria o visita |
| `titulo`, `quien` | El nombre y, si quieres, el artista o director |
| `desde`, `hasta` | Las fechas. Si es un solo día, `hasta` puede ir vacío |
| `dias` | Solo si no es todos los días, por ejemplo «mar a sáb» |
| `hora` | «19:00» si es una función, «10:00 a 18:00» si es una visita |
| `precio`, `familia`, `enlace` | Lo que cuesta, «si» cuando es para niños y la página de donde salió |
| `dura` | Los minutos que dura, si se sabe. Sirve para avisar si alcanzas a volver en Metro |

### Sumar un lugar

La sección Colabora tiene un formulario de cuatro preguntas para pedir que se sume un lugar: nombre, dirección, qué hacen y un contacto. Cada solicitud llega por correo con [Web3Forms](https://web3forms.com/) y no se publica sola. La clave está en `web/js/colabora.js` y es pública; si se deja en `null`, la sección no se muestra.

Si se aprueba, el lugar se anota en `datos/aprobados.csv`, que también se abre con Excel. El contacto de quien escribió no se guarda ahí.

| Columna | Qué va |
| --- | --- |
| `nombre`, `tipo` | El nombre y museo, galeria, teatro, centro, biblioteca, cine, anfiteatro o planetario |
| `direccion`, `comuna` | La calle y el número, y la comuna |
| `lat`, `lon` | El punto en el mapa, por ejemplo -33.4411 y -70.6502 |
| `horario` | Si se sabe: «mar a sáb 10:00-18:00; dom 11:00-14:00» |
| `entrada`, `accesible` | gratis, pagada o mixta, y si, no o parcial |
| `web`, `resumen`, `revisado` | Su página, una frase y la fecha en que se confirmó |

### Sumar el calendario de un sitio

Algunos teatros y centros culturales publican su programación en iCal, el formato para suscribirse desde el teléfono. Para que se lea sola, se agrega una fila en `datos/calendarios.csv` con el lugar, la clase y el enlace.

Los que no lo tienen se leen de su página en `andemos/carteleras.py`: el GAM, el Normandie, el Teatro Municipal de Santiago, el Nescafé de las Artes y el San Ginés. Solo se toma el título, la fecha, la hora, el precio y el enlace. Si uno rediseña su sitio, hay que ajustar su función.

## Límites

- Los minutos a pie son aproximados: distancia en línea recta más un 30 %, a 80 metros por minuto.
- Los viajes en Metro se comparan con 2 minutos por estación y 5 por transbordo. No considera la espera ni las rutas expresas.
- Para la vuelta se usa el [horario del Metro](https://www.metro.cl/el-viaje/horarios-y-tarifas), que cierra a las 23:00. No considera las noches en que se extiende.
- El estado de la red sale del mismo archivo que usa la página del Metro. No es un servicio oficial para terceros y podría cambiar.
- El San Ginés publica solo la próxima fecha de cada obra y sin la hora, así que sus funciones también se anotan a mano.
- GitHub pausa la actualización diaria si el repositorio pasa 60 días sin cambios. Se reactiva en la pestaña Actions, y mientras tanto la página avisa de cuándo es la cartelera.
- Solo algunos lugares tienen ficha completa, porque se revisan a mano. Los horarios sin revisar vienen de OpenStreetMap y pueden estar desactualizados.
- En los feriados irrenunciables se asume que todo cierra, salvo que haya una función anotada.

## Pruebas

Son 95: 86 en pytest para los datos y 9 en Node para la página. Las de pytest revisan que cada estación quede sobre su línea, que no haya lugares repetidos, que los horarios, los calendarios y las carteleras se lean bien, que cada actividad tenga fechas válidas y fuente, que el historial no se pierda y que los cierres y las reaperturas se anoten bien.

Las de Node revisan lo que decide la página: si un lugar está abierto, qué alcanzas a ver hoy, los transbordos y la vuelta en Metro.

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
node --test tests/pagina.test.mjs
```

## Seguridad

- La página solo puede ejecutar su propio código. Los textos que vienen de otros sitios se muestran como texto, y un enlace que no sea una dirección web se descarta.
- No usa cookies, anuncios ni contadores. Lo que guardas queda en tu navegador, y tu ubicación no sale de ahí.
- De lo que escribes en la página solo se envía la solicitud de Colabora, y solo al apretar «Enviar». Web3Forms borra su copia después de 7 días.
- En GitHub Actions cada tarea tiene solo el permiso que usa, y las acciones están fijas en una versión exacta. La que lee otros sitios no puede publicar ni escribir en el repositorio.
- Las respuestas de otros sitios tienen un tamaño máximo, y si una falla se conserva lo último que se leyó.

## Estructura

```
andemos/   Extracción, limpieza, carteleras, base de datos, historial, estado de la red y servidor
datos/     Datos crudos, fichas, actividades, lugares aprobados y correcciones
web/       La página: estilo, mapa, un archivo por vista en js/ y lo que la hace instalable en celular/
tests/     Pruebas
docs/      Imágenes de este documento
```

## Fuentes

| Qué | De dónde |
|---|---|
| Mapa, estaciones y lugares | © colaboradores de [OpenStreetMap](https://www.openstreetmap.org/copyright), ODbL |
| Redes sociales | [Wikidata](https://www.wikidata.org/), CC0, y el sitio de cada lugar |
| Entradas y actividades | El sitio de cada lugar, enlazado en su ficha |
| Funciones que se leen solas | [Cineteca Nacional](https://cinetecanacional.gob.cl/cartelera/), [Teatro UC](https://teatrouc.uc.cl/eventos/), [GAM](https://gam.cl/es/calendario/), [Normandie](https://normandie.cl/cartelera/), [Teatro Municipal de Santiago](https://municipal.cl/espectaculos/), [Nescafé de las Artes](https://www.teatro-nescafe-delasartes.cl/toda-la-programacion/) y [San Ginés](https://www.sangines.cl/cartelera/) |
| Estado de la red | [metro.cl](https://www.metro.cl/) |
| Íconos de redes y WhatsApp | [Simple Icons](https://simpleicons.org/), sin modificar. Cada logo es una marca de su empresa |
| Mapa interactivo y letra | [Leaflet](https://leafletjs.com/), [Overpass](https://overpassfont.org/) y [Outfit](https://fonts.google.com/specimen/Outfit) |

## Autora

**Dominga Ruiz** ([domimoly](https://github.com/domimoly)). Las condiciones de uso están en [LICENSE](LICENSE).
