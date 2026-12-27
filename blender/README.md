# De los datos a la maqueta de Giza

No hace falta correr nada de esto para usar el sitio: los modelos ya están en `public/scenes/giza/`. Sirve para cambiarlos o para hacer otra maqueta.

Todo lo que se ve está hecho con estos programas. Hace falta Blender 5.2 LTS, Python 3.12 y Node. Los comandos se corren desde la carpeta del proyecto.

## Rehacer la maqueta

Preparar Python. Si ya hiciste los mapas, la primera línea sobra.

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r blender/requirements.txt
```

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

## Qué hace cada archivo

| Archivo | Qué hace |
| --- | --- |
| `plan.py` | Las medidas: dónde va cada cosa, en metros desde la Gran Pirámide |
| `relief.py` | Quita del relieve de hoy la ciudad y las pirámides, y le pone la llanura y el puerto de entonces |
| `textures.py` | Pinta el suelo visto desde arriba, las piedras que se repiten y el corte del borde |
| `ground.py` | Terreno, agua y cantera |
| `works.py` | Pirámide, rampas, puerto, templos, tumbas, ciudad y taller de «Lo medido» |
| `tale.py`, `sculpt.py` | Pirámides y ciudad de Alterwelt, y su Esfinge |
| `life.py` | Modelos que se repiten: gente, animales, barcos, plantas, bloques y dirigibles |
| `scatter.py` | Reparte las copias y traza los recorridos de lo que se mueve |
| `light.py` | Sol de la tarde y noche de luna |
| `bake.py` | Calcula la luz y exporta |
| `images.py` | Pasa a WebP la luz, el suelo y las piedras |
| `shapes.py` | Formas básicas: cajas, muros, tubos y telas |
| `build.py` | Junta todo lo anterior |

Los textos, los niveles y las marcas de cada pieza están en `content/escenas/giza.json`. El nombre de cada pieza en Blender tiene que ser el mismo que el de ese archivo: `npm test` lo comprueba.

## Para hacer otra maqueta

Lo más rápido es copiar `blender/giza/`, cambiar las medidas de `plan.py` y las obras, y escribir sus piezas en un archivo nuevo de `content/escenas/`. En el código de la página todavía hay tres cosas pensadas solo para Giza:

- El radio del disco: `RADIUS` en `src/engine/stage.ts` y `HALF` en `src/engine/maquette.ts`.
- Los números de la luz, que son los mismos de `light.py`: `MOODS` en `src/engine/maquette.ts`.
- Cómo se mueve cada modelo según su nombre: `motionOf`, en el mismo archivo.

## Cómo viaja la luz

glTF no tiene un sitio propio para la luz ya calculada, así que va en imágenes aparte y la página la multiplica por el color.

- **Suelo:** una imagen vista desde arriba, de unos 1,2 metros por punto.
- **Obras:** una imagen compartida, con las caras repartidas en la segunda capa de coordenadas (`TEXCOORD_1`).
- **Copias pequeñas:** un solo color de luz para cada una, medido en su sitio. Lo que se mueve toma la luz del punto del recorrido por el que pasa.
- **Rincones de las copias:** van pintados en el color de sus caras.

Cada luz se calcula dos veces: con la escena entera y solo con lo comprobado. Así, al separar lo supuesto, también se va su sombra.

La luz se guarda dividida entre un máximo, que viaja dentro del modelo, y con la curva sRGB para que las sombras no se partan en franjas.

## Qué es dato y qué es aproximación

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
