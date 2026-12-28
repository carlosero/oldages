# Eras posibles de la Tierra

**Entra en [carlosero.github.io/oldages](https://carlosero.github.io/oldages/).** Corre en el navegador, sin instalar nada. También está [en inglés](https://carlosero.github.io/oldages/en/).

[![El globo y las siete maquetas](public/compartir.jpg)](https://carlosero.github.io/oldages/)

Un globo para viajar a otras épocas de la Tierra. Arrastras el tiempo y ves moverse los continentes, crecer el hielo y bajar el mar. En el camino hay 25 mundos que puedes abrir: desde los primeros troncos gigantes hasta la Biblioteca de Alejandría, pasando por la Atlántida o la torre de Babel.

Cada mundo dice qué tan seguro es lo que cuenta:

| Nivel | Qué significa |
| --- | --- |
| **Comprobado** | Hay restos físicos con fecha o documentos confiables |
| **Posible** | Encaja con lo que se conoce, pero falta la prueba directa |
| **Especulativo** | No hay rastro, y tampoco es imposible en principio |
| **Relato** | Viene de un mito, un texto o una visión. Vale como historia, no como dato |

## Bajar a verlos

Algunos mundos tienen una maqueta 3D hecha para este proyecto. Se gira, se acerca y, al tocar una pieza, dice qué es, qué tan seguro es y de dónde sale. Un botón deja sólido lo comprobado y vuelve translúcido lo supuesto.

| Maqueta | Qué se ve |
| --- | --- |
| [Las columnas gigantes](https://carlosero.github.io/oldages/#/E01/maqueta) | Un valle de Escocia hace 407 millones de años, desde los troncos de ocho metros hasta bichos de un milímetro |
| [Göbekli Tepe](https://carlosero.github.io/oldages/#/E08/maqueta) | Hacia 9000 a.C.: recintos con pilares tallados, de los más antiguos que se conocen, y la aldea, las hogueras y la gente alrededor |
| [Giza en plena construcción](https://carlosero.github.io/oldages/#/E10/maqueta) | La Gran Pirámide a medio subir, según lo medido y según el relato de Alterwelt |
| [La torre de Babel](https://carlosero.github.io/oldages/#/M04/maqueta) | La obra que cuenta el Génesis, la torre de 2.430 metros del libro de los Jubileos y la torre real, con toda Babilonia alrededor |
| [La Atlántida](https://carlosero.github.io/oldages/#/E07/maqueta) | Una isla real del Estrecho mientras sube el mar, la gente que pudo vivir en ella y la ciudad de anillos que describe Platón |
| [Santorini](https://carlosero.github.io/oldages/#/E15/maqueta) | Akrotiri, la ciudad de los frescos, y la isla entera unas horas después de empezar la gran erupción |
| [El árbol del mundo](https://carlosero.github.io/oldages/#/M01/maqueta) | El monte Roraima como lo cuentan los pueblos que viven alrededor: el tocón de un árbol que daba todos los frutos. Y el Yggdrasil de los nórdicos, sobre la granja islandesa de Snorri |

Cuando hay varias versiones de un lugar se cambia de una a otra sin moverse del sitio. Las que son un relato siempre muestran lo que tienen en contra.

## Ponerlo en marcha

Hace falta Node 22.12 o 24.

```bash
npm install
```

```bash
npm run dev
```

Los mapas y las maquetas ya vienen en `public/`, así que no hay que descargar nada más.

## Cómo está hecho

| Carpeta | Qué hay |
| --- | --- |
| `content/compendio.md` | Los textos de los 25 mundos, con sus fuentes |
| `content/mundos.json` | Dónde y cuándo va cada mundo, y qué versiones tiene |
| `content/escenas/` | Las piezas de cada maqueta: su texto, su nivel, su fuente y su sitio |
| `content/en/` | Los textos de los mundos y las maquetas en inglés |
| `src/i18n/` | Los textos de los botones y los menús, en cada idioma |
| `src/engine/` | El globo y las maquetas, dibujados con Three.js |
| `src/ui/` | La línea de tiempo, las fichas y los menús, en React |
| `pipeline/` | Los programas de Python que convierten los datos científicos en mapas ligeros |
| `blender/` | Los programas que levantan las maquetas en Blender y calculan su luz |
| `docs/decisiones.md` | Qué se decidió, por qué y qué sigue |

Para corregir un texto basta con editar `content/compendio.md`, y `content/en/fichas.md` en inglés. Si una ficha y su ubicación dejan de coincidir, `npm run content` se detiene y dice cuál es.

El español manda: de ahí salen las fechas, los niveles y los sitios. `content/en/` solo tiene textos, con los mismos enlaces; lo que falte se ve en español y no pasa las pruebas.
Para añadir otro idioma, copia `content/en/`, `src/i18n/en.ts`, `src/i18n/packs/en.ts` y `en/index.html`, tradúcelos y apunta el idioma en `src/i18n/index.ts` y `vite.config.ts`.

## De dónde sale el mapa

- **Hace 5 a 540 millones de años:** relieve de [PaleoDEM](https://zenodo.org/records/5460860), de Christopher Scotese y Nicky Wright.
- **Últimos 80.000 años:** hielo y nivel del mar de [PaleoMIST 1.0](https://doi.pangaea.de/10.1594/PANGAEA.905800), de Evan Gowan y colegas.
- **Relieve de hoy:** [ETOPO 2022](https://www.ncei.noaa.gov/products/etopo-global-relief-model), de NOAA.

Los datos de cada maqueta están en [CREDITS.md](CREDITS.md).

Los colores son aproximados. El proyecto calcula dónde habría selva, desierto o mar congelado a partir del relieve y la latitud. Entre hace 80.000 años y hace 5 millones no hay datos de hielo ni de mar en estas fuentes: el globo muestra la costa de hoy y lo avisa.

Para rehacer los mapas desde los datos originales, mira [pipeline/README.md](pipeline/README.md). Para las maquetas, [blender/README.md](blender/README.md); y para añadir una nueva, [docs/maquetas.md](docs/maquetas.md).

## Colaborar

Se agradecen correcciones, sobre todo si traen una fuente. Antes de enviar cambios:

```bash
npm test
```

El repositorio es público, así que `npm install` activa una revisión que detiene el commit si encuentra correos, claves, carpetas personales o enlaces a archivos compartidos. Se puede correr aparte con `npm run privacy`.

## Licencia

El código es libre bajo la licencia [MIT](LICENSE). Los textos, mapas y maquetas de este proyecto usan [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es): puedes reutilizarlos si citas la fuente. El detalle está en [CREDITS.md](CREDITS.md).

---

**In English.** Visit it in English at [carlosero.github.io/oldages/en](https://carlosero.github.io/oldages/en/). An interactive globe to travel to other ages of the Earth: moving continents, ice sheets and sea level from published data, plus 25 worlds, each labeled as proven, possible, speculative or a story, and 3D models you can walk around, starting with Giza under construction. The English texts live in `content/en/` and `src/i18n/en.ts`; the long compendium with all the sources, `content/compendio.md`, is in Spanish only. Code is MIT; content, maps and models are CC BY 4.0.
