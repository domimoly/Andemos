<picture><source media="(prefers-color-scheme: dark)" srcset="docs/logo-negro.svg"><img src="docs/logo-claro.svg" alt="Andemos" width="420"></picture>

Un mapa del Metro de Santiago que muestra qué museos, teatros, bibliotecas y centros culturales hay cerca de cada estación, cuántos minutos son caminando y si la estación está abierta.

![Mapa de la red de Metro](docs/red.png)

## El problema

Santiago tiene una oferta cultural grande, pero hay que entrar a varias páginas para encontrarla y casi ninguna parte desde donde uno ya está. Mucha gente pasa todos los días por una estación sin saber que tiene un museo a tres minutos.

Andemos da vuelta la búsqueda: partes por la estación y ves lo que hay alrededor. También puedes elegir una línea y ver solo lo que queda cerca de ella.

Al elegirla, cada estación muestra en un número cuántos lugares tiene alrededor.

![Línea 5 con el número de lugares cerca de cada estación](docs/linea.png)

Y si no sabes a dónde ir, **¿Qué hago hoy?** sugiere exposiciones, películas y funciones que todavía alcanzas a ver. Si eliges tu estación, parte por lo que te queda a menos estaciones y transbordos.

![Sugerencias para el día, con el mapa al lado](docs/hoy.png)

**Mi trayecto** muestra lo que hay en el camino que ya haces: eliges de dónde a dónde viajas y aparecen los lugares de cada estación por la que pasas.

![Lugares entre Plaza de Maipú y Tobalaba](docs/trayecto.png)

## Secciones

- **Mapa.** La red completa, una línea o una estación, con un buscador de estaciones, lugares y actividades y filtros por minutos caminando y por tipo de lugar.
- **¿Qué hago hoy?** Sugerencias para hoy o para los próximos seis días, agrupadas por tema. Solo aparece lo que está abierto o no ha empezado, y avisa si la estación más cercana está cerrada. De noche, cuando ya queda poco, suma lo de mañana. Se puede acotar a una línea o a lo gratis, y si una función termina cerca de las 23:00, avisa que la vuelta en Metro queda justa.
- **Mi trayecto.** Los lugares cerca de cada estación del viaje, en el orden en que pasas por ellas. Con un filtro quedan solo los que tienen algo en los próximos 7 días.
- **Lugares.** La lista de los lugares con información, y aparte los que solo tienen ubicación, con búsqueda por nombre, actividad, calle o comuna. Se puede filtrar por lo que está abierto ahora, entrada gratis, acceso en silla de ruedas y actividades. Cada lugar abre una ficha con esos datos, su horario, sus redes y sus actividades por mes.
- **Datos.** Las estaciones con más lugares, las que no tienen ninguno agrupadas por línea, los tipos de lugar y, cuando los hay, los cierres registrados.

Al final de cada página, **Acerca** explica cómo se calculan los minutos y de dónde sale todo.

Cada lugar o actividad se puede guardar en **Quiero ir** y enviar por WhatsApp con la estación y el horario. Las funciones también se agregan a Google Calendar. Tu estación, tu trayecto y lo que guardas quedan solo en ese navegador, sin crear una cuenta.

El botón de accesibilidad cambia el tamaño del texto, el fondo, el contraste y el espaciado, y puede leer la página en voz alta.

![Ficha del Museo Nacional de Bellas Artes](docs/ficha.png)

## Qué muestran los datos

- De 421 lugares culturales registrados en Santiago, 302 están a 15 minutos o menos de una estación.
- Si cada lugar se cuenta solo en su estación más cercana, Quinta Normal es la que tiene más: 22. Contar todo lo que está a 15 minutos infla el centro, porque ahí un mismo lugar puede quedar cerca de 8 estaciones.
- 32 de las 126 estaciones no tienen ninguno, y casi todas están fuera del centro.
- Los 33 cines de cadena no se cuentan: tienen su propia cartelera y tapaban a los cines independientes.

El conteo depende de lo que la comunidad ha registrado en OpenStreetMap, así que puede faltar algo.

## Cómo funciona

```mermaid
flowchart LR
    O[OpenStreetMap] -->|extraer| C[datos/crudo]
    K[Wikidata] -->|extraer| C
    N[Cineteca y Teatro UC] -->|una vez al día| C
    F[datos/fichas.json] --> L
    A[datos/actividades.csv] --> L
    C -->|limpiar| L[líneas, estaciones,<br>lugares y cercanías]
    L -->|cargar| B[(SQLite)]
    M[metro.cl] -->|cada 2 minutos| H[historial de estados]
    H --> B
    B --> W[Flask] --> P[Mapa]
```

1. **Extraer.** Descarga de OpenStreetMap las líneas, las estaciones, los lugares y las calles, y de Wikidata las redes sociales.
2. **Limpiar.** Ordena los lugares por tipo, une los repetidos y descarta los cines de cadena y los que no tienen nombre o no están abiertos al público. De 515 registros quedan 421. Las correcciones hechas a mano están en `datos/correcciones.json`.
3. **Completar.** Suma lo que se confirmó en el sitio de cada lugar: entrada, mascotas, acceso, horario y redes, con su fuente y la fecha en que se revisó. Está en `datos/fichas.json`, donde las bibliotecas públicas y Bibliometro se completan por grupo. Las actividades se anotan en `datos/actividades.csv`. Las de la Cineteca y el Teatro UC se leen solas de lo que publican como datos.
4. **Calcular.** Mide la distancia de cada estación a cada lugar y la pasa a minutos. Convierte los horarios escritos, como «mar a vie 10:00-18:00», en una fila por día, para saber qué está abierto.
5. **Cargar.** Reemplaza los datos en una sola transacción, sin tocar el historial.
6. **Vigilar.** Consulta el estado de la red y guarda una fila solo cuando una estación cambia. Con el tiempo, eso arma un registro propio de cierres.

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
        int hasta }
```

## Usarlo

Necesitas Python 3.10 o superior.

```bash
python -m pip install -r requirements.txt
python -m andemos
```

Se abre en `http://localhost:5050`. Los datos del mapa ya vienen incluidos; el estado de las estaciones necesita internet.

| Comando | Qué hace |
| --- | --- |
| `python -m andemos` | Abre el mapa |
| `python -m andemos extraer` | Vuelve a descargar los datos de OpenStreetMap |
| `python -m andemos cargar` | Limpia los datos y rehace la base |
| `python -m andemos revisar` | Dice qué lugares se quedan sin actividades, qué fichas están viejas y qué enlaces ya no abren |
| `python -m andemos exportar` | Crea una copia en un solo archivo HTML, con el último estado guardado |

## Anotar una actividad

`datos/actividades.csv` se abre con Excel. Cada fila es una actividad:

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

Al volver a abrir Andemos se cargan los cambios. Si una fila tiene un error, se avisa en la terminal y las demás se cargan igual.

### Sumar el calendario de un sitio

Algunos teatros y centros culturales publican su programación en iCal, el formato para suscribirse desde el teléfono. Para que Andemos la lea sola, se agrega una fila en `datos/calendarios.csv` con el lugar, la clase y el enlace del calendario. Si un día el sitio no responde, se conserva lo último que se leyó.

## Pruebas

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

Son 56. Revisan que cada estación quede sobre su línea, que no haya lugares repetidos, que los horarios se lean bien, que una fila mala no bote las demás, que un calendario caído no borre los otros, que las actividades tengan fechas válidas y fuente, que los cierres y las reaperturas se anoten bien y que la página reciba los datos completos.

## Límites

- Los minutos son aproximados: distancia en línea recta más un 30 %, a 80 metros por minuto.
- Los viajes en Metro se comparan con una estimación: 2 minutos por estación y 5 por transbordo. No considera la espera ni las rutas expresas.
- Para la vuelta se usa el [horario del Metro](https://www.metro.cl/el-viaje/horarios-y-tarifas), que cierra a las 23:00. No considera las noches en que se extiende.
- Los horarios que no se han revisado vienen de OpenStreetMap y pueden estar desactualizados.
- En los feriados irrenunciables se asume que todo cierra, salvo que haya una función anotada. En las vísperas muestra el horario normal y pide confirmarlo.
- El estado de la red sale del mismo archivo que usa la página del Metro. No es un servicio oficial para terceros y podría cambiar.
- Solo algunos lugares tienen ficha completa y actividades, porque se revisan a mano. Lo que falta aparece como «Sin confirmar».
- Los precios y las fechas pueden cambiar: cada ficha muestra cuándo se revisó.

## Fuentes

- Mapa, estaciones y lugares: © colaboradores de [OpenStreetMap](https://www.openstreetmap.org/copyright), con licencia ODbL.
- Redes sociales: [Wikidata](https://www.wikidata.org/), con licencia CC0, y el sitio de cada lugar.
- Entradas y actividades: el sitio de cada lugar, enlazado en su ficha. Las funciones de la [Cineteca Nacional](https://cinetecanacional.gob.cl/cartelera/) se leen de los datos que publica en su página, y las del [Teatro UC](https://teatrouc.uc.cl/eventos/), de su calendario.
- Estado de la red: [metro.cl](https://www.metro.cl/).
- Íconos de redes sociales y WhatsApp: [Simple Icons](https://simpleicons.org/), sin modificar. Cada logo es una marca de su empresa y aquí solo enlaza al perfil del lugar.
- Mapa interactivo: [Leaflet](https://leafletjs.com/). Letra: [Overpass](https://overpassfont.org/); la del logo es [Outfit](https://fonts.google.com/specimen/Outfit).

Proyecto académico independiente. No es un sitio de Metro de Santiago ni tiene relación con la empresa.

© 2026 Dominga Ruiz Curaz. Las condiciones de uso están en [LICENSE](LICENSE).
