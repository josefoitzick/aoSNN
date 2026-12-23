# evoviz

App de escritorio para **entender y mostrar los resultados de la tesis**: qué pasa cuando la mezcla de operadores de NEAT se deja fija, la
ajusta un AOS sin estado o la ajusta un AOS con estado, en cuatro robots de MuJoCo controlados por redes de neuronas de Izhikevich.
Los datos y las simulaciones están en este equipo: no se conecta a los clusters.

```bash
cd neat-snn && ./build/evoviz/evoviz          # o desde su icono, después de correr evoviz/install_desktop.sh
```

| | |
|---|---|
| ![Explicar](docs/1_explicar.png) | ![Gráficos](docs/2_graficos.png) |
| ![Biblioteca](docs/3_biblioteca.png) | ![Estudio](docs/4_estudio.png) |

## Las cinco pestañas

| pestaña | para qué | qué tiene |
|---|---|---|
| **Explicar** | contar la tesis con los robots a la vista | 4 robots × 5 preguntas: la escena, un gráfico y la lectura en una frase |
| **Gráficos** | ver la evidencia | 18 gráficos, uno por pregunta y ordenados por fase; los 9 esenciales aparecen primero |
| **Biblioteca** | encontrar un resultado | la tabla de la tesis (camino × caso × fase × robot) y, al lado, las 40 campañas por sección: qué probó cada una y qué mostró |
| **Estudio** | entender una casilla de la tabla | sus robots corriendo, el examen de cada corrida, cómo aprendió, qué operadores usó y la red por dentro |
| **Visor** | revisar cualquier corrida | robots con su red en vivo: sensores, motores, disparos y alertas |

El camino normal es Biblioteca → un clic en una casilla → Estudio → «Abrir en el Visor». La letra crece sola con el tamaño de la ventana; en
«Ajustes» (arriba a la derecha) se cambian el tamaño de la letra y la calidad de la imagen.

### Cómo se leen los números

- **Camino**: recursos amplios (150 redes × 1000 generaciones) o limitados (20 redes × 7500). Son las mismas 150 000 evaluaciones.
- **Caso**: la mezcla de partida. *Uniforme* = 1/11 para cada operador; *afinada* = la que encontró Optuna para ese robot y ese camino;
  *aleatorias* = cinco mezclas sorteadas al azar.
- **Fase**: *mezcla fija*, *AOS sin estado* (AP) o *AOS con estado* (un crítico entrenado antes, con cientos de corridas del mismo robot).
  La app nunca dice «AOS» a secas. El AOS sin estado anterior, MW, sólo aparece donde se cuenta por qué se cambió.
- **Examen**: 100 episodios que las redes no vieron al evolucionar. Doble péndulo en segundos (máximo 50); Hopper y Walker2d en metros en 8 s;
  Ant en metros en 50 s, que son puntaje / 20: descuentan el gasto de los motores, así que quedan 6 a 9 m bajo la distancia recorrida.
- **Razón** (×0.72): media dividida por la media de la mezcla afinada *de la misma tanda*, pareada por semilla, con su intervalo de 95 %
  (4000 remuestreos). «No claro» quiere decir que el intervalo incluye el 1: con esas corridas no se distinguen, que no es lo mismo que ser
  iguales. La misma semilla en xi y en mullo son dos corridas distintas; por eso cada una se compara con las de su cluster. Hay una excepción,
  avisada en su Estudio: las semillas 107 a 110 de las mezclas aleatorias con recursos amplios corrieron en mullo y su afinada es de xi.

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

**Antes de una presentación**, con el mismo equipo y el mismo proyector: `./build/evoviz/evoviz --probar`. Tarda medio minuto: recorre
todas las escenas y las cinco pestañas, la pantalla completa, un ejemplo en el Visor, y guarda un video corto y una imagen (que después
borra). Dice si algo falla y cuánto tarda cada cuadro, y se cierra sola.

Reglas, iguales para todas las escenas y sin elegir nada a mano: la corrida que se ve es la de examen más cercano a la media de su barra (en
«Así aprende», la más cercana a la curva media); el episodio, el más parecido al promedio de los 100 de su examen, y en el péndulo el del
medio, porque casi ninguno se parece al promedio: o aguanta los 50 s o cae mucho antes.

## Gráficos

| fase | gráfico (● esencial) |
|---|---|
| Fase 0, mezcla fija | el controlador · de dónde sale la mezcla afinada · ● ¿basta cualquier mezcla fija? · ¿cuándo empieza a importar? · las redes se inflan · el operador culpable en el péndulo |
| Fase 1, AOS sin estado | los 37 que se probaron · por qué AP y no MW · ● ¿llega a la mezcla afinada? · ¿rescata una mala partida? · ● ¿qué aprende? |
| Fase 2, AOS con estado | ideas que aprenden durante la corrida · ● ¿llega a la mezcla afinada? · ● ¿el estado agrega algo? · ● ¿conviene cambiar la mezcla? |
| Cierre | ● ¿algún AOS supera a la mezcla afinada? · ● el peor caso de cada método · ● cuánto cuesta cada método |

Cada uno trae su pregunta, la respuesta, una explicación corta y el detalle al pasar el ratón. Los arma `tools/evoviz_graficos.py` a partir de las
corridas, con las mismas cuentas que los programas de `neat-snn/analysis/`; las frases con números también salen de los datos.
`↑` `↓` cambian de gráfico y `←` `→` cambian su opción.

## Todas las corridas

Las 40 campañas de la tesis, también las que no resultaron, en nueve secciones. Cada una dice qué se probó, qué mostró (la frase del recuadro
azul) y ordena sus brazos del mejor al peor examen; un clic en un brazo abre sus robots en el Visor. Las frases las escribe
`tools/evoviz_resultados.py` con las cuentas hechas en el momento sobre las corridas; si un dato nuevo contradice lo que una frase afirma, el
programa avisa «REVISAR» y dice cuál.

## Visor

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
├── aoSNN/evoviz/historia/      Explicar: textos, números, redes y episodios de sus escenas   (en el repositorio, 5 MB)
├── aoSNN/evoviz/numeros/       tabla.json, corridas.json, graficos.json: lo que muestran la Biblioteca y los Gráficos   (en el repositorio)
└── datos_tesis/                las 32 600 corridas terminadas de xi y mullo, ordenadas      (fuera del repositorio, 2 GB)
    ├── LEEME.md, indice.csv    qué se probó en cada campaña; una fila por corrida
    ├── tabla/                  camino → fase → caso → robot → semilla (enlaces)
    └── corridas/               las corridas con la misma ruta que en su cluster
```

Con sólo el repositorio funcionan Explicar, Gráficos y los números de la Biblioteca; los robots de Estudio y del Visor necesitan
`datos_tesis/` (otra ubicación: `EVOVIZ_DATOS=<carpeta>`). Para poner todo al día cuando terminen corridas nuevas, desde la raíz del repositorio:

```bash
python3 evoviz/tools/evoviz_datos.py            # trae lo que falte de xi y mullo (sólo lee) y rehace tabla, corridas y gráficos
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
./build/evoviz/evoviz_shot <salida> --shots story,graphs                 # todas las escenas de Explicar o todos los gráficos, en imágenes
./build/evoviz/evoviz_shot <salida> --shots cell:2:1:1:walker:0 --size 1366x768 --clic 40,390         # un estudio (camino:fase:caso:robot:pestaña); clics simulados
HOME=/tmp/x EVOVIZ_HOME=/tmp/x ./build/evoviz/evoviz_shot /tmp/x --mono 2000:1                     # 2000 clics y teclas al azar
./build/evoviz/evoviz_diag <carpeta de campaña> --seed 201 --full        # el diagnóstico en texto (sirve en el cluster)
```

**Icono**: el Ant de MuJoCo en metal líquido, a la manera de la portada de *Discovery* de Daft Punk (`assets/icon/`, con el programa que lo
dibuja). `bash evoviz/install_desktop.sh` lo pone en el menú de aplicaciones.

**Colores**: gris = mezcla fija, azul = mezcla afinada, naranjo = AOS sin estado, verde = AOS con estado, en toda la app. Paletas comprobadas para
daltonismo sobre el fondo oscuro. Tipografía Barlow. Si el equipo no llega a unos 30 cuadros por segundo, la app quita sola los reflejos y
después las sombras.

## Avanzado: seguir campañas en curso

`./build/evoviz/evoviz --avanzado` agrega el catálogo de las campañas que están en los clusters (Catálogo, Campaña, Estado y Máquinas). Es lo único
que usa la red: entra con el `ssh` de este equipo, nunca pide ni guarda contraseñas, y arma allá un paquete liviano con
`tools/evoviz_pack.py`. Los nombres y fases de las campañas salen de `tools/catalog_rules.json`. Sirve para vigilar; para mirar los
resultados no hace falta.

## El código

```
src/app.cpp          ventana, barra de pestañas, bucle principal     src/story.*     datos de Explicar        src/view_story.hpp     Explicar
src/ui_theme.hpp     colores, tipografía, botones                    src/graficos.*  datos de los gráficos    src/view_graficos.hpp  Gráficos
src/charts.hpp       los tipos de gráfico                            src/tabla.*     la tabla y las corridas  src/view_tabla.hpp     Biblioteca y Estudio
src/scene.*          escena de MuJoCo con varios robots              src/campaign.*  una carpeta de campaña   src/view_corridas.hpp  Todas las corridas
src/replay.*         episodios con la red real                       src/diag.*      alertas                  src/view_viewer.hpp    Visor
src/exam.hpp         repetir el examen de una corrida                src/library.*   catálogo por ssh         src/view_{home,study,status}.hpp   Avanzado
tools/evoviz_datos.py → evoviz_corridas.py, evoviz_tabla.py, evoviz_tabla_numeros.py, evoviz_graficos.py, evoviz_resultados.py
tools/evoviz_historia.py → los textos y números de Explicar
```

La telemetría sale del propio controlador (`neat::g_telemetry`, apagada durante la evolución: verificado bit a bit).
Ideas pendientes: `docs/notes/evoviz-roadmap.md`.
