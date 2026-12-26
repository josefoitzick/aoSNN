# evoviz

App de escritorio de la tesis. Sirve para dos cosas: **escribir el informe** con todo a mano (figuras, tablas, textos, fórmulas y qué se puede afirmar) y
**mostrar los robots** corriendo con sus redes. Los datos y las simulaciones están en este equipo: no se conecta a los clusters.

```bash
cd neat-snn && ./build/evoviz/evoviz          # o desde su icono, después de correr evoviz/install_desktop.sh
```

| | |
|---|---|
| ![Inicio](docs/1_inicio.png) | ![Capítulo](docs/2_capitulo.png) |
| ![Ficha](docs/3_ficha.png) | ![Explicar](docs/4_explicar.png) |

## Las tres pestañas

| pestaña | para qué | qué tiene |
|---|---|---|
| **Tesis** | escribir el informe y preparar la defensa | los ocho capítulos del informe, los 11 operadores, 25 preguntas de defensa, el glosario y las referencias |
| **Explicar** | contar la tesis con los robots a la vista | 4 robots × 5 preguntas: la escena, un gráfico y la lectura en una frase |
| **Corridas** | revisar cualquier corrida | Tabla, Campañas, Estudio y Visor, con las 40 campañas que se corrieron |

`Esc` siempre vuelve un paso. `/` busca en toda la app: un operador, una figura, un término, una campaña. Arriba a la derecha se elige claro u oscuro, el tamaño de la
letra y la pantalla completa.

## Tesis

Cada **ficha** es algo que puede ir en el informe: una figura, una tabla, un diagrama, una fórmula, un texto o una pregunta de defensa. Trae:

- la figura en papel (fondo blanco) y en pantalla, el pie, qué muestra y cómo se hizo;
- los números con su intervalo, cuántas corridas hay detrás y de qué archivo salen;
- **qué se puede escribir, qué no se puede escribir y con qué hay que tener cuidado**;
- los archivos para pegar: PDF, SVG y PNG de la figura; la tabla para Word, LaTeX, Excel y Markdown;
- su número, contado como en un informe: las figuras por un lado y las tablas por otro.

El botón «Presentar» muestra la figura sola, a pantalla completa. «Explorar los datos», cuando está, abre el mismo gráfico con opciones.

Los archivos quedan en `../informe_tesis/`, al lado del repositorio, ordenados por capítulo. `../informe_tesis/todo.html` trae todo en una sola página, y es lo más cómodo para copiar
tablas a Word. Word acepta el SVG o el PNG; LaTeX, el PDF.

**Un capítulo entero.** En `../informe_tesis/word/` hay un documento de Word por capítulo y uno con todo, y `../informe_tesis/tesis_overleaf.zip` se sube a Overleaf tal cual. El texto
va limpio, y lo que no es para el informe está al margen, en comentarios. Copia el documento a otra carpeta y trabaja allá, porque el de aquí se rehace. Si de todos modos escribiste en
él, o lo tienes abierto, evoviz no lo toca y deja lo nuevo al lado, como «(nuevo)».

En cada ficha se puede marcar **mi avance** (sin usar, en borrador, escrito) y dejar una nota; Inicio suma el avance por capítulo. Eso queda en `tesis/mis_notas.json` y ningún programa
lo borra. La app también recuerda cómo era lo que ya te llevaste (`tesis/mis_usos.json`): si después **cambia**, lo avisa en la ficha y en Inicio, con el antes y el ahora, hasta que
le dices que ya lo pusiste al día.

**Lo que está vivo.** Los números no están escritos a mano: salen de los archivos de resultados. Cuando termina una corrida se copia su resultado a `neat-snn/results/` y se
pulsa «Actualizar» en Inicio (o se corre `python3 evoviz/tools/tesis/construye.py`). Cambian a la vez la figura, la tabla y los textos, y la app avisa qué cambió. Lo que todavía no
llega dice «pendiente» y para cuándo se espera.

| quiero | cómo |
|---|---|
| agregar una figura, una tabla o una pregunta | `evoviz/tesis/LEEME.md`, una página con un ejemplo |
| cambiar un texto | `evoviz/tesis/contenido/<capítulo>/<id>.md` y «Actualizar» |
| comprobar que todo calza | `python3 evoviz/tools/tesis/revisa.py`: dice LISTO, o qué falta con su archivo y su línea |
| ver un número y de dónde sale | `python3 evoviz/tools/tesis/banco.py p10.hopper` |
| escribir con coma decimal | `"decimal": ","` en `evoviz/tesis/ajustes.json` |

El diseño completo está en `docs/tesis.md`.

## Explicar

| tecla | hace |
|---|---|
| `1` a `5`, `←` `→` (también `RePág` y `AvPág` de un control de presentación) | cambia de pregunta |
| `↑` `↓` | cambia de robot |
| `espacio` / `R` | pausa / desde el principio |
| `+` `−` | velocidad |
| `F11` (`Esc` para salir) | pantalla completa en el monitor donde está la ventana |

Arrastrar gira la cámara, la rueda acerca y el doble clic la devuelve a su lugar. El botón de la cámara guarda la escena como video en
`~/evoviz_videos/`, con los rótulos y sin pisar los anteriores. La escena usa los colores originales de MuJoCo; lo único agregado es la regla
del piso y el rótulo de cada robot con los metros que lleva (en el péndulo, los segundos en equilibrio).

La pregunta 5 es «Las 10 peores mezclas»: la mezcla mala, el AOS sin estado, el AOS con estado y la mezcla de Optuna, en la misma pista.

**Antes de una presentación**, con el mismo equipo y el mismo proyector: `./build/evoviz/evoviz --probar`. Tarda un minuto: recorre
todas las escenas y las tres pestañas, la pantalla completa, un ejemplo en el Visor, y guarda un video corto y una imagen (que después
borra). Dice si algo falla y cuánto tarda cada cuadro, y se cierra sola.

Reglas, iguales para todas las escenas y sin elegir nada a mano: la corrida que se ve es la de examen más cercano a la media de su barra (en
«Así aprende», la más cercana a la curva media); el episodio, el más parecido al promedio de los 100 de su examen, y en el péndulo el del
medio, porque casi ninguno se parece al promedio: o aguanta los 50 s o cae mucho antes.

## Corridas

Cuatro vistas: **Tabla** (camino × caso × fase × robot), **Campañas**, **Estudio** (una casilla de la tabla: sus robots, el examen de cada corrida, cómo
aprendió, qué operadores usó y la red por dentro) y **Visor**. El camino normal es Tabla → un clic en una casilla → Estudio → «Abrir en el Visor».

En Campañas están las 40 de la tesis, también las que no resultaron, en nueve secciones. Cada una dice qué se probó, qué mostró (la frase del recuadro
azul) y ordena sus brazos del mejor al peor examen; un clic en un brazo abre sus robots en el Visor. Las frases las escribe
`tools/evoviz_resultados.py` con las cuentas hechas en el momento sobre las corridas; si un dato nuevo contradice lo que una frase afirma, el
programa avisa «REVISAR» y dice cuál.

### Cómo se leen los números

- **Camino**: recursos amplios (150 redes × 1000 generaciones) o limitados (20 redes × 7500). Son las mismas 150 000 evaluaciones.
- **Caso**: la mezcla de partida. *Uniforme* = 1/11 para cada operador; *afinada* = la que encontró Optuna para ese robot y ese camino;
  *aleatorias* = cinco mezclas sorteadas al azar.
- **Fase**: *mezcla fija*, *AOS sin estado* (AP) o *AOS con estado (versión anterior)*, un modelo de árboles que se dejó el 23 de diciembre. El AOS con
  estado de la tesis, Q-learning tabular, no está en la Tabla: está en Tesis y en la pregunta 5 de Explicar. La app nunca dice «AOS» a secas. El AOS sin
  estado anterior, MW, sólo aparece donde se cuenta por qué se cambió.
- **Examen**: 100 episodios que las redes no vieron al evolucionar. Doble péndulo en segundos (máximo 50); Hopper y Walker2d en metros en 8 s;
  Ant en metros en 50 s, que son puntaje / 20: descuentan el gasto de los motores, así que quedan 6 a 9 m bajo la distancia recorrida.
- **Razón** (×0.72): media dividida por la media de la mezcla afinada *de la misma tanda*, pareada por semilla, con su intervalo de 95 %
  (4000 remuestreos). «No claro» quiere decir que el intervalo incluye el 1: con esas corridas no se distinguen, que no es lo mismo que ser
  iguales. La misma semilla en xi y en mullo son dos corridas distintas; por eso cada una se compara con las de su cluster. Hay una excepción,
  avisada en su Estudio: las semillas 107 a 110 de las mezclas aleatorias con recursos amplios corrieron en mullo y su afinada es de xi.

### Visor

Sin nada abierto ofrece un ejemplo por robot. A la izquierda se eligen brazos y semillas; abajo está la línea de tiempo; a la derecha, el
inspector:

- **Curvas**: el mejor de cada generación medido en episodios que no vio, el entrenamiento y los percentiles de la población.
- **Operadores**: qué probabilidad tuvo cada operador en cada generación, cuánto se usó y cuántos hijos mejoraron a su padre.
- **Robot**: lo que entra y sale de la red en el instante que se ve. Un sensor en rojo está saturado (`|z| ≥ 1`); un clic muestra su curva.
- **Red**: las neuronas y conexiones con su actividad, y los disparos de todo el episodio.
- **Diagnóstico**: alertas del episodio y la tabla de los robots en escena con la más grave de cada uno.
- **Exportar**: video (mp4) o imagen (png) de la escena.

| alerta | qué significa |
|---|---|
| sensores saturados | la variable pasa al menos 30 % del episodio recortada en ±1: ganancia o normalización mal puestas |
| sensores que no llegan a la red | la variable cambia pero sus neuronas de entrada nunca disparan |
| motores sin camino, sin señal, pegados o constantes | salida desconectada, torque siempre 0, siempre en un extremo, o que no reacciona |
| las dos salidas al máximo | salida + y salida − saturadas a la vez: se anulan |
| causa de término | qué condición de la librería cortó el episodio y cuándo |
| sobrevive sin avanzar, retrocede, se desvía, termina volcado | comportamientos que el puntaje no deja ver |
| inconsistente entre episodios | coeficiente de variación sobre 0.5 entre los episodios probados |
| entrenamiento contra examen | el mejor puntaje de entrenamiento supera 1.5 veces al del examen |
| ocultas mudas o sin camino útil | más de la mitad de las ocultas no disparan o no conectan entradas con salidas |

Teclas: `espacio`, `R`, `+` `−`, `←` `→` generación, `[` `]` robot, `C` carrusel, `T` vista desde arriba, `F` seguir al elegido. Un clic en la
escena elige un robot. «Carrera de generaciones» pone en la misma pista al mejor de varias generaciones; necesita corridas lanzadas con
`--checkpoint-every 50 --keep-checkpoints`. También se puede abrir una carpeta cualquiera: `./build/evoviz/evoviz runs_cluster/<campaña>`.

## Los datos

```
aoSNN/
├── aoSNN/evoviz/tesis/         Tesis: los textos (contenido/), las figuras, tus notas y tesis.json, que lo junta todo   (en el repositorio, 22 MB)
├── aoSNN/evoviz/historia/      Explicar: textos, números, redes y episodios de sus escenas   (en el repositorio, 5 MB)
├── aoSNN/evoviz/numeros/       tabla.json, corridas.json, graficos.json: lo que muestran Corridas y los gráficos con opciones   (en el repositorio)
├── informe_tesis/              lo que se pega en el informe; lo arma la app y se rehace solo   (fuera del repositorio)
└── datos_tesis/                las 32 600 corridas terminadas de xi y mullo, ordenadas      (fuera del repositorio, 2 GB)
    ├── LEEME.md, indice.csv    qué se probó en cada campaña; una fila por corrida
    ├── tabla/                  camino → fase → caso → robot → semilla (enlaces)
    └── corridas/               las corridas con la misma ruta que en su cluster
```

Con sólo el repositorio funcionan Tesis, Explicar y los números de Corridas; los robots de Estudio y del Visor necesitan
`datos_tesis/` (otra ubicación: `EVOVIZ_DATOS=<carpeta>`). Para poner todo al día cuando terminen corridas nuevas, desde la raíz del repositorio:

```bash
python3 evoviz/tools/tesis/construye.py         # la pestaña Tesis y la carpeta del informe (lo mismo que el botón «Actualizar»)
python3 evoviz/tools/evoviz_datos.py            # trae lo que falte de xi y mullo (sólo lee, y mullo sólo con permiso) y rehace tabla, corridas y gráficos
neat-snn/build/evoviz/evoviz_tabla              # simula los exámenes nuevos de la tabla (unos 6 s por corrida; se puede cortar y seguir)
python3 evoviz/tools/evoviz_historia.py         # rehace los números y textos de Explicar
neat-snn/build/evoviz/evoviz_historia           # simula los episodios de Explicar que hayan cambiado
```

Los exámenes se repiten aquí con la red completa (`campeon.txt`, 17 decimales; `best_genome.txt` está redondeado y no reproduce el examen). Las
corridas de mullo salen idénticas. Algunas de xi, sobre todo del péndulo y de Ant, difieren un poco por el procesador: la app muestra siempre el
número del cluster y, si la repetición se aparta, lo avisa en la pestaña Red del Estudio.

Una campaña nueva se agrega en `tools/evoviz_corridas.py` (en qué sección va, qué se probó y cómo se llama cada brazo) y su frase de resultado en
`tools/evoviz_resultados.py`.

## Instalar y probar

```bash
bash evoviz/setup_ubuntu.sh                                   # una vez: dependencias, compilación e icono
cd neat-snn && cmake --build build -j7 --target evoviz        # después de un cambio
```

Vive en la raíz del repositorio y se compila desde `neat-snn/`, porque usa la misma red y los mismos entornos que el programa de las campañas.
Para revisar la interfaz sin pantalla (`-DEVOVIZ_SHOT=ON`, desde `neat-snn/`):

```bash
./build/evoviz/evoviz_shot <salida> --shots tesis:inicio,tesis:cap:mezcla,tesis:peores10,presentar:peores10 --size 1366x768 --tema claro      # la pestaña Tesis
./build/evoviz/evoviz_shot <salida> --shots story,graphs                 # todas las escenas de Explicar o todos los gráficos, en imágenes
./build/evoviz/evoviz_shot <salida> --shots cell:2:1:1:walker:0 --size 1366x768 --clic 40,390         # un estudio (camino:fase:caso:robot:pestaña); clics simulados
HOME=/tmp/x EVOVIZ_HOME=/tmp/x ./build/evoviz/evoviz_shot /tmp/x --mono 2000:1                     # 2000 clics y teclas al azar
./build/evoviz/evoviz_diag <carpeta de campaña> --seed 201 --full        # el diagnóstico en texto (sirve en el cluster)
```

Para probar la ventana de verdad sin ocupar la pantalla sirve una virtual (`Xvfb :77 -screen 0 1366x768x24` y después `DISPLAY=:77`, sin `WAYLAND_DISPLAY`), con
`HOME`, `EVOVIZ_HOME` y `EVOVIZ_TESIS` en carpetas aparte: sin `EVOVIZ_TESIS`, lo que se escriba en «Mis notas» queda en las del autor.

Con una página quieta la app dibuja 4 veces por segundo y no 60, y despierta en el acto con el ratón o el teclado: puede quedar abierta todo el día al lado del
procesador de texto.

**Icono**: el Ant de MuJoCo en metal líquido, a la manera de la portada de *Discovery* de Daft Punk (`assets/icon/`, con el programa que lo
dibuja). `bash evoviz/install_desktop.sh` lo pone en el menú de aplicaciones.

**Colores**, los mismos en toda la app y en las figuras: grises = mezclas fijas (mala, estándar, uniforme), azul = mezcla de Optuna, naranjo = AOS sin estado,
verde = AOS con estado. Paletas comprobadas para daltonismo, sobre fondo claro y oscuro. Tipografía Barlow. Si el equipo no llega a unos 30 cuadros por segundo, la app quita sola los reflejos y
después las sombras.

## Avanzado: seguir campañas en curso

`./build/evoviz/evoviz --avanzado` agrega el catálogo de las campañas que están en los clusters (Catálogo, Campaña, Estado y Máquinas). Es lo único
que usa la red: entra con el `ssh` de este equipo, nunca pide ni guarda contraseñas, y arma allá un paquete liviano con
`tools/evoviz_pack.py`. Los nombres y fases de las campañas salen de `tools/catalog_rules.json`. Sirve para vigilar; para mirar los
resultados no hace falta.

## El código

```
src/app.cpp          ventana, pestañas, bucle principal              src/tesis.*     datos de Tesis y mis notas    src/view_{tesis,inicio,capitulo,ficha,presentar,buscar}.hpp
src/ui_theme.hpp     colores, tipografía, botones                    src/story.*     datos de Explicar             src/view_story.hpp     Explicar
src/texto.hpp        párrafos, listas y tablas para leer             src/tabla.*     la tabla y las campañas       src/view_{tabla,corridas}.hpp      Tabla, Campañas y Estudio
src/charts.hpp       los tipos de gráfico                            src/graficos.*  gráficos con opciones         src/view_graficos.hpp  «Explorar los datos»
src/scene.*          escena de MuJoCo con varios robots              src/campaign.*  una carpeta de campaña        src/view_viewer.hpp    Visor
src/replay.*         episodios con la red real                       src/diag.*      alertas                       src/view_{home,study,status}.hpp   Avanzado
src/exam.hpp         repetir el examen de una corrida                src/library.*   catálogo por ssh              src/nombres.hpp        nombres viejos → los de la tesis
tools/tesis/         construye.py (arma todo), banco.py y numeros_*.py (los números), fig_*.py (las figuras), informe.py (los archivos para pegar), word.py y overleaf.py (los documentos para escribir), revisa.py
tools/evoviz_datos.py → evoviz_corridas.py, evoviz_tabla.py, evoviz_tabla_numeros.py, evoviz_graficos.py, evoviz_resultados.py
tools/evoviz_historia.py → los textos y números de Explicar
```

La telemetría sale del propio controlador (`neat::g_telemetry`, apagada durante la evolución: verificado bit a bit).
Ideas pendientes: `docs/notes/evoviz-roadmap.md`.
