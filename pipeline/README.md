# De los datos científicos a los mapas del sitio

No hace falta correr nada de esto para usar el sitio: los mapas ya están en `public/maps/`. Sirve para rehacerlos o cambiarlos.

Hace falta Python 3.12.

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r pipeline/requirements.txt
```

Bajar los datos. Son unos 900 MB en vez de 4,4 GB, porque solo se pide la parte de cada archivo que se usa. Si se corta, al repetirlo sigue donde iba.

```bash
python3 -I pipeline/download.py paleodem etopo paleomist
```

Los datos de la maqueta de Giza se bajan aparte, como explica [blender/README.md](../blender/README.md).

Hacer los mapas. Tarda unos 20 segundos en un M2 Max.

```bash
.venv/bin/python -I pipeline/build_maps.py
```

## Qué hace cada archivo

- `sources.json`: de dónde sale cada dato, quién lo hizo y con qué licencia.
- `download.py`: baja y comprueba los datos. Quedan en `data/raw/`, fuera del repositorio.
- `build_maps.py`: reduce, corrige y empaqueta los mapas.
- `climate.py`: calcula la humedad aproximada que decide dónde pintar selva o desierto. **No es un dato medido.**
- `pack.py`: el formato de los mapas. Lo lee `src/engine/pack.ts`.

## Qué es dato y qué es aproximación

| Qué se ve | De dónde sale |
| --- | --- |
| Forma de los continentes, montañas y fondo del mar | Datos: PaleoDEM y ETOPO 2022 |
| Costa y hielo de los últimos 80.000 años | Datos: PaleoMIST, un mapa cada 2.500 años |
| Costa entre hace 80.000 años y hace 5 millones | Es la de hoy. No hay datos en estas fuentes |
| Casquetes de hielo de hace más de 5 millones de años | Aproximación, por temperatura estimada |
| Selvas, desiertos, nieve y mar congelado | Aproximación, por relieve, latitud y unos 230 lugares estimados a mano |
| Posición entre dos mapas | Mezcla de los dos más cercanos |
