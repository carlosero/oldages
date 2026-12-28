# Créditos y licencias

## Lo que hace este proyecto

| Parte | Licencia |
| --- | --- |
| Código (`src/`, `scripts/`, `pipeline/`, `blender/`, `tests/`) | [MIT](LICENSE) |
| Textos (`content/`, `docs/`) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es) |
| Mapas procesados (`public/maps/`) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es), citando también las fuentes de abajo |
| Maquetas (`public/scenes/`) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es), citando también las fuentes de abajo |

Los textos enlazan a artículos, museos y traducciones. Esas obras son de sus autores y no están cubiertas por estas licencias.

## Datos

### PaleoDEM

Scotese, C. R. y Wright, N. M. (2018). *PALEOMAP Paleodigital Elevation Models (PaleoDEMS) for the Phanerozoic*. [Zenodo](https://zenodo.org/records/5460860). Licencia CC BY 4.0.

**Cambios:** se redujo la resolución a 1024 × 512, se reemplazaron las dos primeras y las dos últimas filas, que traían valores dañados en los polos, y se comprimió.

### PaleoMIST 1.0

Gowan, E. J. (2019). *Global ice sheet reconstruction for the past 80000 years*. [PANGAEA](https://doi.pangaea.de/10.1594/PANGAEA.905800). Licencia CC BY 4.0.

Acompaña al artículo de Gowan, E. J. y colegas (2021), *A new global ice sheet reconstruction for the past 80 000 years*, [Nature Communications 12, 1199](https://doi.org/10.1038/s41467-021-21469-w).

**Cambios:** se redujo la resolución, se pasó de nodos a celdas, se extendió la altura del hielo unos grados más allá de su borde y se comprimió.

### ETOPO 2022

NOAA National Centers for Environmental Information (2022). *ETOPO 2022 15 Arc-Second Global Relief Model*. [NCEI](https://www.ncei.noaa.gov/products/etopo-global-relief-model). NOAA permite usarlo y redistribuirlo libremente. No sirve para navegar.

**Cambios:** se redujo la resolución a 4096 × 2048 y se subió a tierra firme lo que está bajo el nivel del mar sin ser mar, como el Mar Muerto.

### Relieve de Giza

[Terrain Tiles](https://registry.opendata.aws/terrain-tiles/), de Mapzen. En Giza el dato viene del radar SRTM, que es de dominio público: *SRTM terrain data courtesy of the U.S. Geological Survey*.

**Cambios:** se quitaron la ciudad y las pirámides de hoy, y se puso la llanura a la altura que tenía hace 4.500 años.

### Planos de Babilonia

Pedersén, O. (2021). *Babylon Maps*. [Zenodo](https://doi.org/10.5281/zenodo.13380011). Licencia CC BY 4.0.

**Cambios:** se calcaron y se simplificaron. De ahí salen la torre y su recinto, los templos, las casas excavadas, el Palacio Sur, las murallas y el cauce del Éufrates.

### Relieve de Santorini

- **Tierra:** [Copernicus DEM GLO-30](https://registry.opendata.aws/copernicus-dem/). *Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved*. Las organizaciones encargadas del programa Copernicus, por ley o por delegación, no asumen ninguna responsabilidad por el uso del Copernicus WorldDEM-30.
- **Fondo del mar:** [EMODnet Digital Bathymetry](https://doi.org/10.12770/cf51df64-56f9-4a99-b1aa-36b8d7b743a1), del EMODnet Bathymetry Consortium. Licencia CC BY 4.0.
- **La isla antes de la erupción:** Karátson, D. y otros (2018). [*Scientific Reports*](https://doi.org/10.1038/s41598-018-25301-2). Licencia CC BY 4.0.

**Cambios:** se quitaron el aeropuerto y las islas que salieron después, se puso la costa antigua junto a Akrotiri, se suavizó una ladera de Therasia y se rehízo la tierra que se hundió.

### Fondo del estrecho de Gibraltar

[EMODnet Digital Bathymetry](https://doi.org/10.12770/cf51df64-56f9-4a99-b1aa-36b8d7b743a1), del EMODnet Bathymetry Consortium (2024). Licencia CC BY 4.0. De ahí sale la isla de la Atlántida que se hunde, el banco Majuán.

**Cambios:** se recortó, se amplió y se añadieron playas, dunas y escalones de roca que el dato no distingue.

### Monte Roraima

- **Relieve:** Copernicus DEM GLO-30, con el mismo aviso que el de Santorini.
- **Altura de las cimas:** ICESat-2, de la NASA, producto ATL08, consultado en [OpenAltimetry](https://openaltimetry.earthdatacloud.nasa.gov/). Dominio público.
- **Selva, sabana y color:** [ESA WorldCover](https://esa-worldcover.org/en/data-access). © ESA WorldCover project 2020 y 2021 / Contains modified Copernicus Sentinel data (2020, 2021) processed by ESA WorldCover consortium. Licencia CC BY 4.0.

**Cambios:** se subieron dos cimas y se rehízo otra que en el relieve no sale. Se combinaron las fotos de los dos años y se repintó lo que tapaban las nubes.

### Valle de Reykholt

- **Relieve:** Copernicus DEM GLO-30, con el mismo aviso que el de Santorini.

**Cambios:** se recortó, se suavizó y se le añadió grano fino inventado. Se encajó el río y se allanaron la granja y la poza.

### Göbekli Tepe

- **Planta de los recintos:** plano de Moritz Kinzel, del Instituto Arqueológico Alemán, publicado en [Marc Verhoeven (2025)](https://doi.org/10.1017/S0959774325000113). Licencia CC BY 4.0. Se volvió a dibujar y se simplificó.
- **Relieve:** EU-DEM, producido con datos e información de Copernicus que financia la Unión Europea, a través de [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/).

**Cambios:** se quitó la loma de escombros que hoy lo cubre, se bajó el suelo hasta la roca y se tallaron los recintos, el pozo y la cantera.

### Plano de Akrotiri

El trazado de la ciudad de Santorini sigue los planos de la excavación, de Clairy Palyvou, que publica Christos Doumas en *Prehistoric Thera* (2016). Se midieron y se simplificaron.

Para ponerlos a escala se usó el contorno del techo que hoy cubre las ruinas, en [OpenStreetMap](https://www.openstreetmap.org/copyright), © sus colaboradores, con licencia ODbL. Ese contorno no sale en la maqueta.

## Materiales

El suelo, la piedra y el barro de las maquetas salen de fotos de [Poly Haven](https://polyhaven.com/license), de uso libre (CC0), y algunas de [ambientCG](https://ambientcg.com), de Lennart Demes, también CC0:

| Maqueta | Fotos |
| --- | --- |
| Giza | Coast Sand 01, Gravelly Sand, Dirt Aerial 03, Marble Cliff 04, Rock Boulder Dry y Sandstone Cracks |
| La torre de Babel | Clay Plaster, Clay Floor 001, Mud Cracked Dry 03, Dry Mud Field 001, Rough Plaster Broken, White Rough Plaster, Yellow Brick y Reed Roof 03 |
| Santorini | Castle Wall Slates, Stacked Stone Wall, Broken Wall, Medieval Blocks 03, Clay Plaster, Mixed Rock Tiles, Pebble Cemented Floor, Seaside Rock, Terrain Red 01, Coast Sand 04, Dry Ground Rocks, Moon Dusted 02, Cliff Side y Aerial Grass Rock |
| Columnas gigantes | Damp Beach Sand, Brown Mud 02 y Low Tide Rocks. De ambientCG: Rock 021, Ground 061 y Ground 083 |
| El árbol del mundo | Bark Willow 02 y Lichen Rock. De ambientCG: Moss 002 y Rock 023 |
| Göbekli Tepe | Rock Boulder Dry, Stadium Limestone Gravel Floor, Worn Rock Natural 01, Rock Surface, Sandstone Cracks, Clay Floor 001, Patterned Clay Plaster, Dry Ground Rocks, Coast Sand 01 y Rocks Ground 05 |
| La Atlántida, ciudad | White Sandstone Blocks 02, Red Sandstone Wall, Stone Brick Wall 001, Large Sandstone Blocks 01, Marble 01, Roof 09, Clay Roof Tiles 02, Plastered Stone Wall, Quarry Wall, Marble Cliff 02, Cliff Side, Stadium Limestone Gravel Floor, Forrest Ground 01, Cobblestone Floor 04, Wood Planks, Old Planks 02, Dark Rock, Red Sandstone Tiles y Withered Grass |
| La Atlántida, isla | Aerial Beach 01, Coast Sand 01, Coast Sand 05, Damp Sand, Coast Sand Rocks 02, Aerial Rocks 02, Coast Land Rocks 01, Aerial Grass Rock, Forrest Sand 01, Sparse Grass, Low Tide Rocks, Shell Floor 01, Seaside Rock, Rock Face 03, Pine Bark, Brown Leather y Reed Roof 03 |

Son de Rob Tuytel, Dario Barresi, Amal Kumar, Dimitrios Savva, Rico Cilliers, Greg Zaal, Jenelle van Heerden, James Ray Cock, Charlotte Baglioni y eye-candy.xyz.

**Cambios:** se mezclaron, se cambiaron de color y se les pintaron encima juntas y bloques.

Los edificios, barcos, plantas, animales y personas son modelos propios. No se usó ninguno de otra parte. Los frescos de Santorini se volvieron a dibujar, simplificados.

## Letras

[Alegreya y Alegreya Sans](https://github.com/huertatipografica/Alegreya), de Juan Pablo del Peral para Huerta Tipográfica. Licencia SIL Open Font 1.1.

## Programas

En la página: [Three.js](https://threejs.org) y [React](https://react.dev), con licencia MIT. Three.js incluye el descompresor de [meshoptimizer](https://github.com/zeux/meshoptimizer), también MIT. Los textos de las licencias de lo que viaja con la página están en [licencias.md](https://carlosero.github.io/oldages/licencias.md).

Para hacerla: [Vite](https://vite.dev), [glTF Transform](https://gltf-transform.dev), meshoptimizer y [pydelatin](https://github.com/kylebarron/pydelatin), con licencia MIT, y [Blender](https://www.blender.org), con licencia GPL. La licencia de Blender no afecta a los modelos que se hacen con él.
