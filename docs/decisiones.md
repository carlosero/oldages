# Decisiones y siguiente paso

## Qué es este proyecto

Una página libre donde cualquiera puede ir a distintas épocas de la Tierra, acercarse y ver cómo pudieron ser, sabiendo siempre qué está comprobado y qué no. No es un juego.

## Lo decidido

| Tema | Decisión |
| --- | --- |
| Llegar a un lugar | Del globo se baja a una maqueta 3D que se gira y se toca |
| Estilo | Realista, con modelos hechos por el proyecto |
| Tiempo | Línea continua. Las eras con fecha son paradas; los tiempos míticos van aparte |
| Certeza | Cuatro niveles. Lo descartado por la evidencia no se usa como mundo |
| Certeza dentro de una escena | Un botón: lo comprobado queda sólido y lo supuesto se vuelve translúcido |
| Alterwelt | Es otra versión del lugar, siempre con su nivel y lo que tiene en contra |
| Qué es una pieza | Todo lo que se toca en una maqueta tiene nombre, nivel y fuente. Si lo hallado y lo completado van juntos, son dos piezas |
| Al cambiar de versión | La cámara se queda donde está, para comparar el mismo sitio |
| Marcas de una maqueta | De lejos salen las piezas principales. Las menores aparecen al acercarse, como en un mapa |
| Luz de las maquetas | Se calcula en Blender y viaja en imágenes aparte |
| Qué mundos tienen maqueta | Siete: Giza, las columnas gigantes, la costa del deshielo y la Atlántida, Göbekli Tepe, Santorini, el árbol del mundo y la torre de Babel. Entre todos hay evidencia, hipótesis y relatos |
| Entrar a una maqueta | Desde su ficha, con «Visitar en 3D» o acercándose del todo en el globo |
| Peso de una maqueta | Hasta 5 MB por versión, para que abra rápido en un teléfono |
| Compendio | Se publica entero, sin enlaces directos a la fuente de Alterwelt |
| Idiomas | Español en `/` e inglés en `/en/`. El español manda: los demás solo cambian los textos. El compendio largo queda en español |
| La primera visita | Una bienvenida corta dice qué es el sitio y cómo se usa. Va donde las fichas y no tapa el globo, para probarlo mientras se lee. Sale una sola vez; después está en «Cómo funciona» |
| A qué idioma se llega | La primera vez, quien no tiene español en su navegador pasa al inglés. Después manda lo que elija, y `/en/` se respeta siempre |

## Por qué Three.js y Blender, y no uno solo

Blender es el taller y Three.js es la vitrina. Blender no corre dentro de una página: sirve para modelar, poner materiales y calcular la luz, y exporta el resultado en glTF. Three.js muestra ese archivo en el navegador, sin instalar nada.

Se usa Blender 5.2 LTS, que se instala con `brew install --cask blender`. Ya se probó exportar un modelo y calcular la luz con la tarjeta gráfica, sin abrir la ventana.

El globo no pasa por Blender. Se dibuja directamente desde los datos, porque cambia con cada fecha.

## Cómo viaja la luz de Blender a la página

glTF no tiene un sitio propio para la luz ya calculada. Estas eran las opciones:

| Opción | Por qué sí o por qué no |
| --- | --- |
| Calcular la luz en la página | Las sombras de una obra entera cuestan demasiado en un teléfono |
| Pintar la luz sobre el color | La piedra que se repite dejaría de poder repetirse, y harían falta imágenes enormes |
| **Imágenes de luz aparte** | Es lo elegido. La página multiplica color por luz, que es lo más barato que hay |

La luz se calcula dos veces: con la escena entera y solo con lo comprobado. Al separar lo supuesto, la página pasa de una a otra. Así una rampa que se vuelve translúcida no deja su sombra en el suelo.

El detalle está en [blender/README.md](../blender/README.md).

## Qué se aprendió con Giza

- **Medidas reales.** La maqueta está a escala: 2,4 kilómetros de ancho. Eso ahorra discusiones sobre tamaños, pero la gente se ve diminuta. Por eso, al tocar, se busca también lo pequeño que hay alrededor del dedo.
- **Repetir es barato.** Cada persona, palmera o bloque se guarda una vez y se dibuja cientos de veces. Entrar a una versión baja entre 3 y 4 MB.
- **Hay que recorrerla de cerca.** Desde lejos todo parecía bien. Al bajar aparecieron una rampa que se hundía en la meseta y una tumba medio enterrada: el relieve de radar sube y baja más de lo que se nota a simple vista.
- **Los nombres no deben frenar la mano.** Se gira, se acerca y se pellizca igual si el gesto empieza sobre un nombre, en el globo y en la maqueta. Cada navegador falla a su manera: hay que probarlo en los tres.
- **Lo que no sale también se dice.** En «Lo medido» no están la Esfinge, Kefrén ni Micerino, y la ficha lo explica.
- **En el relato solo queda sólida la meseta.** El agua y las plantas están copiadas de la otra versión, porque el estudio del Nilo no llega a esa fecha.
- **A ras de suelo hace falta un cielo.** Vista desde arriba, la maqueta flota en negro como en un museo. Al bajar, ese negro parecía un error: ahora aparecen poco a poco el cielo y la bruma.

## Hasta dónde llega el realismo

- **Se puede hacer aquí:** edificios, terreno, agua, luz y herramientas, con programas de Blender y materiales de uso libre.
- **Es lo difícil:** personas y animales de cerca. En las primeras escenas se verán a distancia, como en una maqueta.

## Límites conocidos

- Entre hace 80.000 años y hace 5 millones no hay datos de hielo ni de mar.
- PaleoMIST calcula el mar 124 metros más abajo en lo peor del hielo. El estudio que cita la ficha de Sundalandia da 134. La ficha lo explica.
- En Holanda, los terrenos ganados al mar salen como agua, porque están bajo su nivel.
- En el pasado remoto, al arrastrar rápido se mezclan mapas lejanos hasta que llega el exacto.
- El relieve de Giza tiene un punto cada 30 metros. Debajo de las pirámides y los barrios de hoy está rellenado a partir de lo que hay alrededor.
- La maqueta se probó en tamaño de teléfono, no en un teléfono de verdad.
