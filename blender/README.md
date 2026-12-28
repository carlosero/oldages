# De los datos a las maquetas

No hace falta correr nada de esto para usar el sitio: los modelos ya están en `public/scenes/`. Sirve para cambiarlos o para hacer otra maqueta.

Todo lo que se ve está hecho con estos programas. Hace falta Blender 5.2 LTS, Python 3.12 y Node. Los comandos se corren desde la carpeta del proyecto.

- `blender/comun/` es el taller: lo que sirve para cualquier maqueta.
- `blender/<lugar>/` es cada maqueta: sus medidas, sus obras y lo que solo hay allí.

## Preparar Python

Si ya hiciste los mapas, la primera línea sobra.

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r blender/requirements.txt
```

## Rehacer la maqueta de Giza

Bajar el relieve y los materiales. Son 20 MB.

```bash
python3 -I pipeline/download.py giza-relieve giza-materiales
```

Preparar el terreno:

```bash
.venv/bin/python -I blender/giza/relief.py
```

Pintar el suelo y las piedras:

```bash
.venv/bin/python -I blender/giza/textures.py
```

Levantar «Lo medido», calcular su luz y exportarla. Tarda unos minutos en un M2 Max. Con `--samples 48` sale en menos de uno, con grano.

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/giza/build.py -- measured --bake --samples 512
```

Lo mismo para la versión de Alterwelt:

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/giza/build.py -- tale --bake --samples 512
```

Pasar las imágenes a WebP:

```bash
.venv/bin/python -I blender/giza/images.py
```

Empaquetar los dos modelos:

```bash
node scripts/pack-scene.mjs giza measured
```

```bash
node scripts/pack-scene.mjs giza tale
```

Avisar a la página de que los archivos cambiaron:

```bash
npm run content
```

Para ver un cambio sin esperar a la luz, `--view` hace una foto. Los encuadres están en `VIEWS`, dentro de `build.py`.

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/giza/build.py -- measured --view sureste --width 900
```

## Qué hace cada archivo de Giza

Lo demás sale de `comun`.

| Archivo | Qué hace |
| --- | --- |
| `plan.py` | Las medidas: dónde va cada cosa, en metros desde la Gran Pirámide. También el sol de la tarde y la noche de luna |
| `relief.py` | Quita del relieve de hoy la ciudad y las pirámides, y le pone la llanura y el puerto de entonces |
| `textures.py` | Pinta el suelo visto desde arriba, las piedras que se repiten y el corte del borde |
| `ground.py` | El hueco de la cantera y sus paredes |
| `works.py` | Pirámide, rampas, puerto, templos, tumbas, ciudad y taller de «Lo medido» |
| `tale.py`, `sculpt.py` | Pirámides y ciudad de Alterwelt, y su Esfinge |
| `life.py` | Modelos que solo hay aquí: barcos del Nilo, trineos, bloques y dirigibles |
| `scatter.py` | Reparte las copias y traza los recorridos de lo que se mueve |
| `images.py` | Pasa a WebP la luz, el suelo y las piedras |
| `build.py` | Dice cómo se levanta cada versión y desde dónde se fotografía |

Los textos, los niveles y las marcas de cada pieza están en `content/escenas/giza.json`. El nombre de cada pieza en Blender tiene que ser el mismo que el de ese archivo: `npm test` lo comprueba.

## Para hacer otra maqueta

`blender/comun/plantilla/` es una maqueta mínima que funciona: una playa con agua, una casa, dos árboles y alguien que camina. Lo más rápido es copiarla y cambiarla paso a paso.

**1. Copiar la plantilla.** Sin su `fuentes.json`, que es de lo que baja ella.

```bash
mkdir blender/<lugar> && cp blender/comun/plantilla/*.py blender/comun/plantilla/escena.json blender/<lugar>/
```

**2. Escribir el plan.** `plan.py` lleva las medidas, y todo lo de `comun` las lee de ahí. Lo primero es cambiar `PLACE`. Las posiciones van en metros al este y al norte de un punto cero que eliges tú; las alturas, sobre el nivel del mar.

| Nombre | Qué es |
| --- | --- |
| `PLACE` | Id del lugar: su carpeta en `data/`, `data/raw/` y `public/scenes/` |
| `ORIGIN` | Latitud y longitud del punto cero. Sobra si el relieve es inventado |
| `CENTER`, `RADIUS`, `HALF` | Centro del disco, su radio y medio lado del cuadrado de las imágenes: el radio y un 1 o 2 % más |
| `FLOOR`, `EDGE_TOP` | Cara de abajo del disco, y una altura algo mayor que la del borde más alto |
| `VERSIONS` | `{versión: {…}}`. La clave es el `file` de la versión en los textos. Dentro va su `LIGHT` y cualquier otro nombre del plan que cambie en ella, hasta el centro y el radio |
| `LIGHT` | El sol: `azimuth`, `height`, `sun`, `power`, `disc`, `sky` y `glow`. Opcionales: `spark` (brillo en el agua), `water` (`shallow`, `deep`, `clear`, `rough`, `waves`, `foam`, `surf`) y `air` (el cielo que se ve al bajar: `zenith`, `horizon`, `haze`, `stars`; sin él sale de los demás). La página usa estos mismos números |
| `WATER` | Altura del agua, si hay |
| `TILES` | `{imagen: metros que cubre}` de las piedras que se repiten sobre las obras |
| `METALS` | Cuáles de esas piedras son metal y con qué aspereza, de 0,2 (casi un espejo) a 0,5 (mate): `{"bronze": 0.35}` |
| `STEP` | Metros entre una altura y la siguiente. Sin él, el lado del cuadrado entre 1216 |
| `ZONES` | Trozos de agua que son otra pieza: `{pieza: anillo}`, o varios anillos |
| `GREEN` | `{"piece": …, "bare": color}`: de qué pieza es el verde pintado en el suelo |
| `GRAIN` | Tamaño del grano del suelo, comparado con Giza. Sin él sale del radio |
| `PEAK` | Luz más fuerte que guardan las imágenes, 1,4 sin él. Con el sol muy bajo, lo que está de pie recibe mucha más luz que el suelo y hace falta subirlo |
| `PROBE_HALF` | Medio lado, en metros, del cuadradito que mide la luz de cada copia, 0,12 sin él. Para animales de milímetros, mucho menos |

**3. El terreno.** `relief.py` parte del relieve de hoy y lo cambia. Deja una vista previa en `data/<lugar>/relief-<versión>.png`: mírala antes de seguir.

```bash
.venv/bin/python -I blender/<lugar>/relief.py
```

**4. Los colores.** `textures.py` pinta el suelo visto desde arriba, las piedras y el corte del borde.

```bash
.venv/bin/python -I blender/<lugar>/textures.py
```

**5. Las obras y la vida.** `build.py` tiene una función por versión: terreno, agua, obras y, al final, las copias. `--view` hace fotos en segundos. Vale el nombre de un encuadre, los de siempre (`general`, `arriba`) o uno suelto: dirección, altura, distancia y a qué mira. `--proven` deja solo lo comprobado.

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/<lugar>/build.py -- <versión> --view general 150,12,60,0,20,6 --width 900
```

**6. Los textos.** Cada objeto y cada copia lleva el id de una pieza. Mientras no exista `content/escenas/<lugar>.json`, los niveles salen de `escena.json`, junto al plan. Cuando exista, ese borrador se borra. `build.py` avisa de las piezas que no tienen texto.

**7. La luz.** Con `--samples 48` para probar y `512` para la buena.

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/<lugar>/build.py -- <versión> --bake --samples 512
```

**8. A la página.** Imágenes, modelo de cada versión y aviso de que cambiaron:

```bash
.venv/bin/python -I blender/<lugar>/images.py
```

```bash
node scripts/pack-scene.mjs <lugar> <versión>
```

```bash
npm run content
```

Si después solo cambias humo, movimientos, zonas o colores del agua, `--keys` en vez de `--bake` reescribe esos datos sin calcular la luz otra vez.

### Lo que trae `comun`

En el Python del proyecto:

| Función | Para qué |
| --- | --- |
| `relief.use(versión)` | Pone la cuadrícula de esa versión. Va antes que nada |
| `relief.today()` | Alturas de hoy alrededor de `ORIGIN`. Sin nada usa Terrain Tiles; admite archivos de GEBCO, ETOPO, EMODnet o Copernicus (NetCDF, GeoTIFF en grados o `.asc`) |
| `relief.seabed()`, `relief.copernicus()` | Bajan el fondo de los mares de Europa y la tierra de cualquier lugar, y dan los archivos para `today` |
| `relief.area(lat, lon, medio_lado, paso)` | Lo mismo para cualquier otro cuadrado |
| `relief.blur`, `noise`, `at`, `to_local` | Alisar, añadir detalle fino, leer la altura de un punto y pasar de grados a metros |
| `relief.refill`, `flatten`, `dig`, `road` | Quitar algo y rellenar con lo de alrededor, hacer una explanada, excavar y trazar un camino. La zona es un polígono o una máscara (`disc`, `fill`) |
| `relief.pour(z, nivel)` | Pone el agua y da la distancia a la orilla |
| `relief.save(versión, z, …)` | Guarda alturas, malla y vista previa |
| `textures.Plane(versión)` | El suelo visto desde arriba, con su altura, pendiente y distancia a la orilla, para pintarlo. `mask` guarda manchas para repartir plantas |
| `textures.masonry`, `adobe`, `earth`, `rock`, `gravel`, `waves`, `edge` | Las imágenes que se repiten y el corte por capas |

En Blender:

| Función | Para qué |
| --- | --- |
| `ground.terrain`, `water`, `Relief` | Suelo con su corte (y trozos que son de otra pieza), láminas de agua, y altura en cualquier sitio |
| `shapes.Part` | Una pieza que se va armando: `box`, `prism`, `wall`, `tube`, `lathe`, `sheet`, `blob` |
| `shapes.to_object(part, nombre, imagen, pieza)` | La convierte en objeto |
| `houses.house`, `yard` | Casa de adobe con azotea, y patio |
| `light.bulb`, `light.veil` | Un foco, y un bulto que solo da sombra, para una nube |
| `life.person`, `life.folk` | Gente: 10 posturas (camina, carga, trabaja, se sienta, baila, rema…) y 6 ropas, con el tono de piel, la tela y el pelo que digas |
| `life.beast`, `bird`, `boat`, `hull` | Ganado, aves y barcos con remeros y vela, según medidas |
| `life.tree`, `conifer`, `palm`, `shrub`, `grass`, `canopy` | Plantas. `canopy` es una mata de selva vista desde arriba |
| `life.add(nombre, función)` | Da de alta un modelo propio |
| `scatter.Crowd` | `put` coloca una copia, `spread` y `grow` reparten muchas, `path` y `air` trazan recorridos, `move` y `walkers` ponen a alguien a andar, `emit` pone humo, fuego o agua |

Para ver modelos de cerca, en fila y con sus triángulos (`--place blender/<lugar>` incluye los de su `life.py`):

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/comun/muestrario.py -- man-walk tree-a conifer-a canopy-a
```

### Humo, fuego, niebla y agua que cae

`crowd.emit(kind, (este, norte, alto), pieza, …)` pone el sitio y la página lo dibuja. Lo que no digas toma un valor razonable.

| `kind` | Qué es | Medidas propias |
| --- | --- | --- |
| `smoke`, `steam` | Humo de hogueras y vapor | |
| `ash` | Columna de un volcán | `spread`: cuánto se abre arriba. `bolts`: rayos por minuto. `boltsPiece`: de qué pieza son |
| `surge` | Nube ardiente pegada al suelo, de `size` metros de alcance | `every`: segundos entre una y otra. `arc`: entre qué rumbos corre |
| `rain` | Lo que cae dentro de un cilindro: lluvia, nieve o piedra pómez | |
| `fire` | Llama | `light`: metros que alumbra |
| `mist` | Niebla baja o anillo de nubes | `hole`: radio sin niebla |
| `fall`, `spray` | Cascada y agua pulverizada | |

Todos admiten `size` (ancho), `height` (lo que sube o cae), `wind` (metros al este y al norte por metro de alto), `amount` y `color`.

### El turno

Calcular la luz ocupa todo el ordenador, así que entre todos los que estén trabajando va uno cada vez. `--bake` y las fotos de más de 64 muestras piden turno solas y dicen a quién esperan. La espera puede ser larga: conviene correrlas en segundo plano. Las fotos rápidas no esperan.

Para cualquier otro trabajo pesado, y para ver quién lo tiene:

```bash
python3 -I blender/comun/turno.py -- <orden>
```

```bash
python3 -I blender/comun/turno.py --quien
```

Si quien lo tenía muere, el turno queda libre solo.

### Descargas

Cada maqueta apunta lo que baja en su `fuentes.json`, con el mismo formato que `pipeline/sources.json`. Las funciones del relieve lo hacen solas. Lo demás se escribe a mano, sin tamaño ni md5, que se anotan al bajarlo:

```json
{
  "<lugar>-materiales": {
    "title": "Materiales de Poly Haven", "authors": "Poly Haven (…)", "covers": "Color del suelo",
    "license": "CC0", "page": "https://polyhaven.com/license",
    "files": [{ "to": "<lugar>/materiales/aerial_rocks_02_color.jpg",
                "url": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/aerial_rocks_02/aerial_rocks_02_diff_2k.jpg" }]
  }
}
```

```bash
.venv/bin/python -I pipeline/download.py <lugar>
```

`textures.load("aerial_rocks_02", 1024)` lo busca ahí y también entre los materiales de las otras maquetas. Las piedras de `comun` usan los de Giza: hay que haber bajado `giza-materiales`.

### Conviene saber

- **Lo que falte en `comun`** se hace en la carpeta de la maqueta. Sus archivos pueden llamarse igual: `import life` es el tuyo y `from comun import life`, el del taller.
- **El fondo del agua.** El terreno tiene que seguir por debajo del agua hasta el borde del disco: de ahí saca la página la profundidad y la orilla. Terrain Tiles pone el mar a 0, así que hace falta `seabed`, otra cuadrícula o un fondo inventado.
- **Relieve de hoy.** Los datos traen un punto cada 30 metros, con los edificios y las presas de ahora. Lo más fino se inventa, y hay que decirlo.
- **Las copias, al final.** `Crowd` se apoya en lo que ya está construido. Lo que quede fuera del disco no se pone.
- **Nombres de los modelos.** La página los mueve según cómo empiezan: `man`, `woman` y `child` caminan, `boat` flota, `tree` se mece. La lista está en `src/engine/motions.ts`. Para otros nombres, `life.add(…, motion={"SWAY": ""})`. Todos miran hacia +X.
- **Discos de kilómetros.** Cada objeto guarda sus puntos en 65.536 pasos por eje: uno de 6 kilómetros se mueve a saltos de 10 centímetros. Reparte las casas en un objeto por barrio.
- **Reparto de la luz.** Todas las obras comparten una imagen. Si hay casas junto a algo de cientos de metros, dales `density=3` en `to_object`, o sube `--works` a 4096.
- **Copias con imagen.** `life.SKINS["crown"] = ("follaje", 560.0)` le pone a todas las copias quietas que empiezan por `crown` una imagen que se repite cada 560 metros. Sirve para que miles de árboles se fundan con el bosque.
- **Formas llenas de bultos.** El taller corta las obras por ángulos, y una copa o una roca con mucho relieve sale en miles de trozos que desperdician la imagen de luz. Si el objeto ya trae una capa de coordenadas `Light`, se respeta su reparto.
- **El suelo.** Su imagen tiene 2048 puntos de lado: con 1 kilómetro de radio son 1 metro por punto, y con 15 kilómetros, 15 metros. Lo pequeño se modela.
- **Triángulos.** `build.py` los cuenta: hasta 1,2 millones por versión. El terreno se queda en 150.000 como mucho; con `error`, en `relief.save`, decides tú cuántos metros puede apartarse la malla.
- **Versiones con otro centro o radio.** En `relief.py` usa `R.E` y `R.Y` después de `R.use(versión)`, y dale a cada una su corte: `T.edge(versión, capas, "edge-<versión>")`.
- **Nubes de ceniza.** La página dibuja la columna, pero no su sombra. Esa se hace con `light.veil`.

## Cómo viaja la luz

glTF no tiene un sitio propio para la luz ya calculada, así que va en imágenes aparte y la página la multiplica por el color.

- **Suelo:** una imagen vista desde arriba. En Giza son 1,2 metros por punto.
- **Obras:** una imagen compartida, con las caras repartidas en la segunda capa de coordenadas (`TEXCOORD_1`).
- **Copias pequeñas:** un solo color de luz para cada una, medido en su sitio. Lo que se mueve toma la luz del punto del recorrido por el que pasa.
- **Rincones de las copias:** van pintados en el color de sus caras.

Cada luz se calcula dos veces: con la escena entera y solo con lo comprobado. Así, al separar lo supuesto, también se va su sombra.

La luz se guarda dividida entre un máximo, que viaja dentro del modelo, y con la curva sRGB para que las sombras no se partan en franjas.

## Qué es dato y qué es aproximación en Giza

| Qué se ve | De dónde sale |
| --- | --- |
| Forma de la meseta | Datos: radar del año 2000 (SRTM), un punto cada 30 metros |
| Altura de la llanura y del agua | Datos de excavación: Lehner, AERAGRAM 2014 |
| Tamaño y sitio de la Gran Pirámide, la cantera, el templo y los muros hallados | Datos publicados, con la fuente en cada pieza |
| Forma del puerto y del canal | Modelo de Lehner, dibujado a ojo sobre su mapa |
| Rampas, taller y ciudad | Suposición |
| Orillas, plantas, gente, barcos y animales | Elección nuestra: dónde están y cuántos son |
| Todo lo de Alterwelt, menos la meseta | Relato |

El radar ve la meseta con las pirámides y los barrios de hoy. Debajo de ellos el terreno está rellenado a partir de lo que hay alrededor.
