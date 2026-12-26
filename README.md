<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/logo-negro.svg">
  <img src="docs/logo-claro.svg" alt="Andemos" width="360">
</picture>

# Cultura a pasos del Metro de Santiago

Elige tu estación y mira qué museos, teatros, bibliotecas y centros culturales tienes cerca, a cuántos minutos caminando y qué actividades hay.

### [Abrir Andemos](https://domimoly.github.io/Andemos/)

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?style=flat-square&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=flat-square&logo=javascript&logoColor=black)
![Leaflet](https://img.shields.io/badge/Leaflet-199900?style=flat-square&logo=leaflet&logoColor=white)

</div>

![Mapa de la red de Metro](docs/red.png)

Mucha gente pasa todos los días por una estación sin saber que tiene un museo a tres minutos. La oferta está repartida en muchas páginas y casi ninguna parte desde donde uno ya está. Andemos sí.

> Proyecto personal de datos, sin relación con Metro de Santiago. Los horarios y precios pueden cambiar: confírmalos en el sitio de cada lugar.

## Qué puedes hacer

- **Mapa.** Ver la red, una línea o una estación, con los lugares que hay a 5, 10 o 15 minutos.
- **¿Qué hago hoy?** Encontrar lo que todavía alcanzas a ver, partiendo por lo más fácil de llegar desde tu estación.
- **Mi trayecto.** Descubrir qué hay en las estaciones por las que ya pasas.
- **Lugares.** Buscar por horario, entrada gratis, acceso en silla de ruedas o actividades.
- **Datos.** Comparar qué líneas y estaciones tienen más oferta y cuáles no tienen nada.
- **Colabora.** Pedir que se sume un lugar que falta.

Se instala en el celular, abre sin internet y tiene un menú de accesibilidad. No pide cuenta.

| | |
|---|---|
| ![Lugares cerca de cada estación de la Línea 5](docs/linea.png) | ![Actividades para hoy, con el mapa al lado](docs/hoy.png) |
| ![Lugares entre Plaza de Maipú y Tobalaba](docs/trayecto.png) | ![Ficha del Museo Nacional de Bellas Artes](docs/ficha.png) |

## Qué muestran los datos

| Pregunta | Respuesta |
|---|---|
| ¿Cuántos lugares están a 15 minutos o menos del Metro? | 256 de 337 |
| ¿Qué estación tiene más? | Quinta Normal, con 21 |
| ¿Cuántas estaciones no tienen ninguno? | 39 de 126, casi todas fuera del centro |

Cada lugar se cuenta en la estación que le queda más cerca. No se incluyen los 33 cines de cadena, y puede faltar algún lugar que nadie ha registrado en OpenStreetMap.

## Con qué está hecho

| Parte | Tecnología |
|---|---|
| Página | HTML, CSS y JavaScript, **sin ningún framework**. El mapa usa la biblioteca Leaflet |
| Datos | Python y SQLite |
| API propia | Flask, un microframework de Python. Solo se usa en la versión del computador |
| Publicación | GitHub Actions y GitHub Pages. La versión en línea no necesita servidor |

### API propia

Andemos tiene su propia API, que entrega todo en JSON. La página la usa para dibujar el mapa cuando se abre en el computador:

| Ruta | Qué entrega |
|---|---|
| `GET /api/datos` | Líneas, estaciones, lugares con sus actividades e historial |
| `GET /api/estado` | Las estaciones cerradas y los últimos cierres |

En línea no hay un servidor que la responda, así que los mismos datos viajan dentro de la página.

## Cómo funciona

```mermaid
flowchart LR
    O[OpenStreetMap<br>y Wikidata] --> L[Limpiar<br>y cruzar]
    C[Carteleras<br>de 21 lugares] -->|cada día| L
    F[Fichas y actividades<br>revisadas a mano] --> L
    L --> B[(SQLite)]
    M[metro.cl] -->|cada 2 minutos| B
    B --> W[En tu computador<br>con su API en Flask]
    B --> P[En línea<br>con GitHub Pages]
```

| Paso | Qué hace | Dónde |
|---|---|---|
| Extraer | Descarga la red, los lugares y las carteleras | `extraer.py`, `carteleras.py`, `exposiciones.py` |
| Limpiar | Une repetidos y descarta los que no sirven: de 515 registros quedan 337 | `limpiar.py` |
| Cruzar | Suma lo revisado a mano y calcula los minutos a cada estación | `agenda.py`, `limpiar.py` |
| Guardar | Carga la base y conserva las actividades pasadas y los cierres de estaciones | `base.py`, `historial.py`, `estado.py` |
| Entregar | La API propia, para la versión del computador | `web.py` |
| Publicar | GitHub Actions corre las pruebas y rehace la versión en línea cada día | `exportar.py` |

Si un sitio no responde, se intenta una vez más. Si sigue igual, se conserva lo último que se leyó y se abre un aviso en los issues. El historial de actividades se puede descargar en [historial.csv](https://domimoly.github.io/Andemos/historial.csv).

<details>
<summary><b>Modelo de datos</b></summary>

```mermaid
erDiagram
    LINEA ||--o{ PARADA : tiene
    ESTACION ||--o{ PARADA : "está en"
    LINEA ||--o{ TRAZO : "se dibuja con"
    ESTACION ||--o{ CERCANIA : "tiene cerca"
    LUGAR ||--o{ CERCANIA : "queda cerca de"
    LUGAR ||--o{ ACTIVIDAD : ofrece
    LUGAR ||--o{ PERFIL : "tiene en redes"
    LUGAR ||--o{ APERTURA : "abre los"
    LUGAR ||--o{ EXCEPCION : "cambia el"
    LUGAR ||--o{ HISTORIAL : "tuvo antes"
    ESTACION ||--o{ ESTADO : cambia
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
        int accesible }
    ACTIVIDAD { int id PK
        text lugar FK
        text titulo
        text desde
        text hasta
        text hora }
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

</details>

## Cómo probarlo

Con Python 3.10 o superior:

```powershell
python -m pip install -r requirements.txt
python -m andemos
```

Se abre en <http://localhost:5050>.

| Comando | Qué hace |
|---|---|
| `python -m andemos extraer` | Vuelve a descargar los datos; con `--diarias`, solo las carteleras |
| `python -m andemos cargar` | Limpia los datos y rehace la base |
| `python -m andemos revisar` | Dice qué fichas están viejas y qué enlaces ya no abren |
| `python -m andemos exportar` | Crea una copia en un solo archivo HTML |

Las 114 pruebas (103 de los datos y 11 de la página) se corren así:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
node --test tests/pagina.test.mjs
```

<details>
<summary><b>Cómo agregar actividades y lugares</b></summary>

Las tablas de `datos/` se abren con Excel y se cargan al volver a abrir Andemos. Si una fila tiene un error, se avisa y las demás siguen.

**`actividades.csv`**, una fila por actividad:

| Columna | Qué va |
|---|---|
| `lugar`, `titulo`, `quien` | El lugar tal como sale en Andemos, el nombre y el artista o director |
| `clase` | exposicion, pelicula, documental, teatro, danza, musica, taller, feria o visita |
| `desde`, `hasta`, `dias` | Las fechas y, si no es todos los días, algo como «mar a sáb» |
| `hora`, `dura` | «19:00» o «10:00 a 18:00», y los minutos que dura |
| `precio`, `familia`, `enlace` | Lo que cuesta, «si» cuando es para niños y la página de donde salió |

**`aprobados.csv`**, los lugares pedidos en Colabora y ya revisados. Las solicitudes llegan por correo con [Web3Forms](https://web3forms.com/) y el contacto de quien escribe no se guarda aquí:

| Columna | Qué va |
|---|---|
| `nombre`, `tipo` | El nombre y museo, galeria, teatro, centro, biblioteca, cine, anfiteatro o planetario |
| `direccion`, `comuna`, `lat`, `lon` | Dónde queda, por ejemplo -33.4411 y -70.6502 |
| `horario` | «mar a sáb 10:00-18:00; dom 11:00-14:00» |
| `entrada`, `accesible` | gratis, pagada o mixta, y si, no o parcial |
| `web`, `resumen`, `revisado` | Su página, una frase y la fecha en que se confirmó |

**`calendarios.csv`**, los sitios que publican su programación en iCal: el lugar, la clase y el enlace.

</details>

## Límites

- Los minutos son aproximados: línea recta más un 30 %, a 80 metros por minuto. En Metro se cuentan 2 minutos por estación y 5 por transbordo.
- La versión en línea no muestra las estaciones cerradas, porque eso necesita un servidor. La que se instala en el computador, sí.
- Solo algunos lugares tienen su ficha revisada. Los demás horarios vienen de OpenStreetMap y pueden estar desactualizados.
- El estado del Metro y las carteleras se leen de páginas que pueden cambiar sin aviso.
- GitHub pausa la actualización diaria si el repositorio pasa 60 días sin cambios. Se reactiva en la pestaña Actions.

## Seguridad y privacidad

- No usa cookies, anuncios ni contadores. Tu ubicación y lo que guardas no salen de tu navegador.
- Lo que escribes en Colabora se envía solo al apretar «Enviar». Web3Forms borra su copia después de 7 días.
- La página solo ejecuta su propio código y muestra como texto todo lo que viene de otros sitios.
- En el repositorio no hay contraseñas ni claves privadas. La de Web3Forms es pública: solo sirve para enviar.

## Fuentes

**API que se consultan.** Todas son gratuitas y ninguna necesita una clave privada:

| API | Qué entrega | Cuándo se usa |
|---|---|---|
| [Overpass](https://overpass-api.de/), de [OpenStreetMap](https://www.openstreetmap.org/copyright) | Estaciones, líneas, lugares y calles | Al actualizar los datos |
| [Wikidata](https://www.wikidata.org/) | Las redes sociales de los lugares | Al actualizar los datos |
| [metro.cl](https://www.metro.cl/) | Las estaciones cerradas | Cada 2 minutos, solo en el computador |
| [Wikipedia](https://es.wikipedia.org/) | El resumen de algunos lugares | Al abrir su ficha |
| [Web3Forms](https://web3forms.com/) | El envío del formulario | Al apretar «Enviar» en Colabora |

**Carteleras que se leen del sitio de cada lugar**, una vez al día:

- **Teatros y cines:** [Cineteca Nacional](https://cinetecanacional.gob.cl/cartelera/), [Teatro UC](https://teatrouc.uc.cl/eventos/), [GAM](https://gam.cl/es/calendario/), [Normandie](https://normandie.cl/cartelera/), [Teatro Municipal de Santiago](https://municipal.cl/espectaculos/), [Nescafé de las Artes](https://www.teatro-nescafe-delasartes.cl/toda-la-programacion/) y [San Ginés](https://www.sangines.cl/cartelera/).
- **Museos y centros:** [La Moneda](https://www.cclm.cl/exposiciones/), [Bellas Artes](https://www.mnba.gob.cl/cartelera), [Historia Natural](https://www.mnhn.gob.cl/cartelera), [Histórico Nacional](https://www.mhn.gob.cl/cartelera), [MAC](https://mac.uchile.cl/exposiciones/) en sus dos sedes, [Solidaridad Salvador Allende](https://www.mssa.cl/exposiciones/), [Artes Decorativas](https://www.artdec.gob.cl/cartelera), [Histórico Dominico](https://www.museodominico.gob.cl/cartelera), [Vicuña Mackenna](https://www.museovicunamackenna.gob.cl/cartelera) y [Educación Gabriela Mistral](https://www.museodelaeducacion.gob.cl/cartelera).
- **Bibliotecas:** [Nacional](https://www.bibliotecanacional.gob.cl/cartelera), [de Santiago](https://www.bibliotecasantiago.gob.cl/cartelera) y [Recoleta Domínica](https://www.bibliotecadominica.gob.cl/cartelera).

**Diseño:** [Leaflet](https://leafletjs.com/), [Overpass](https://overpassfont.org/) (la letra, que se llama igual que la API), [Outfit](https://fonts.google.com/specimen/Outfit) y los logos de [Simple Icons](https://simpleicons.org/), que son marcas de sus empresas.

Los datos de OpenStreetMap son © de sus colaboradores, con licencia ODbL. Los de Wikidata son CC0 y los textos de Wikipedia, CC BY-SA.

## Autora

**Dominga Ruiz** ([domimoly](https://github.com/domimoly)), 2026. Es un proyecto personal. Las condiciones de uso están en [LICENSE](LICENSE).
