# evoviz — ver evolucionar a los robots

App de escritorio (C++17, MuJoCo + GLFW + Dear ImGui + ImPlot) que carga una campaña de `neat_snn` y muestra a los robots
de una generación corriendo **con la red real** (SNN de Izhikevich) en **MuJoCo real**: no reproduce videos, simula.
Pistas paralelas estilo Isaac Gym (una por semilla), azul = NEAT clásico, naranja = AOS, gris = se cayó.

```
./build/evoviz/evoviz runs_cluster/N_walker_p_h0_g60                 # una campaña
./build/evoviz/evoviz runs_cluster/O_hopper_p_on_g80 runs_cluster/K_imax60_w200 --env mjidp
```

## Qué muestra

| zona | contenido |
|---|---|
| izquierda | campaña, entorno, condiciones (con su color), semillas, qué robot mostrar (mejor de la generación / mejor histórico / los k mejores de la población), episodio mediano u óptimo entre N nuevos, **carrera de generaciones**, opciones de vista |
| centro | la escena: todos los robots elegidos a la vez; cámara que sigue al grupo; etiqueta por robot (semilla o generación y metros recorridos); marcas de distancia en el piso; estela del recorrido; HUD con generación y tiempo |
| abajo | línea de tiempo de generaciones (puntos de control), play/pausa, carrusel (avanza solo de generación), velocidad |
| derecha | pestañas **Fitness**, **Operadores**, **Robot**, **Red**, **Diagnóstico**, **Exportar** (abajo) |

Pestañas de la derecha (Robot, Red y Diagnóstico se refieren al robot elegido en el desplegable; lleva una esfera amarilla encima):

- **Fitness**: curva reservada (o de entrenamiento) por condición con banda mín–máx y la generación actual; tabla con examen final.
- **Operadores**: probabilidades del AOS por operador en el tiempo y barras de la generación actual.
- **Robot**: lo que entra y lo que sale de la red en el instante que se ve. Por sensor: valor, valor normalizado `z`, barra en
  [−1, 1] (roja si `|z| ≥ 1`: saturado, la red ya no distingue) y disparos de sus neuronas de entrada en esa decisión; clic en una
  fila = curva de ese sensor en todo el episodio. Por motor: acción (salida + menos salida −) y curva de todas las acciones.
  Arriba: avance, desvío lateral, altura, velocidad y por qué terminó el episodio.
- **Red**: el genoma dibujado con actividad en vivo (anillo blanco = la neurona disparó en esta decisión; las conexiones que
  salen de una neurona que disparó se iluminan) y el ráster de disparos (entradas, salidas, ocultas) con ventana ajustable.
- **Diagnóstico**: alertas calculadas del episodio (ver abajo), resumen por sensor y por motor, y una tabla con todos los
  robots cargados y su alerta más grave (clic = elegirlo).
- **Exportar**: mp4 de la escena (sin paneles) o png.

**Carrera de generaciones** (casilla "fantasmas de generaciones anteriores"): por cada corrida elegida corre en la MISMA pista
el mejor de varias generaciones (2 a 8, repartidas entre la primera y la última con punto de control); violeta = antigua,
amarillo = la última; las antiguas van semitransparentes. Con dos condiciones (clásico y AOS) cada una va en su pista.
En Ant conviene la **vista cenital** (`T`): se ve la estela de cada generación desde el origen y cuánto se desvía de lado
(la librería sólo premia el avance en x). Necesita corridas con `--keep-checkpoints`.

Alertas del diagnóstico (GRAVE / AVISO / nota):

| alerta | qué significa |
|---|---|
| sensores saturados | la variable pasa ≥ 30 % del episodio recortada en ±1: ganancia o normalización mal puestas |
| sensores que no llegan a la red | la variable cambia pero sus neuronas de entrada nunca disparan (corriente bajo el umbral) |
| motores sin camino / sin señal / pegados / constantes | salida desconectada de las entradas, torque siempre 0, siempre en un extremo, o que no reacciona |
| las dos salidas al máximo | salida + y salida − saturadas a la vez: se anulan |
| causa de término | qué condición de la librería cortó el episodio y cuándo (altura, inclinación, punta del péndulo) |
| sobrevive sin avanzar, retrocede, se desvía, termina volcado | comportamientos que el fitness no deja ver |
| inconsistente entre episodios | coeficiente de variación > 0.5 entre los episodios nuevos probados |
| entrenamiento vs examen | el mejor fitness de entrenamiento supera 1.5× al examen |
| ocultas mudas o sin camino útil | más de la mitad de las ocultas no disparan o no conectan entradas con salidas |

Teclas: `espacio` pausa, `R` reinicia, `←`/`→` generación anterior/siguiente, `+`/`−` velocidad, `C` carrusel, `[`/`]` robot
anterior/siguiente, `T` vista cenital, `F` seguir al robot elegido.
Ratón sobre la escena: arrastrar orbita, rueda acerca, doble clic vuelve a la cámara automática.

## Diagnóstico en texto, sin pantalla (`evoviz_diag`)

Las mismas alertas en la terminal: sirve en el cluster, sin copiar nada al notebook.

```bash
cmake -S . -B build -DNEAT_BUILD_EVOVIZ=ON -DEVOVIZ_GUI=OFF && cmake --build build -j8 --target evoviz_diag
./build/evoviz/evoviz_diag runs_cluster/P0_walker_current_count_g14 runs_cluster/P0_walker_current_trace20_g40 --seed 1 --full
./build/evoviz/evoviz_diag runs_cluster/P0_walker_current_*_g28 --brief      # una línea por corrida
```

Por corrida: repite 9 episodios nuevos con la red real, elige el mediano, lo repite con telemetría y lista las alertas;
`--full` añade las tablas por sensor y por motor. Opciones: `--env`, `--cond`, `--seed` (repetible), `--gen`, `--episodes`, `--threads`.

## De dónde salen los datos

- **Puntos de control**: las campañas lanzadas con `--checkpoint-every K --keep-checkpoints` dejan `ckpt/gen_NNNNN.txt` con toda
  la población; evoviz reconstruye cualquiera de esas generaciones. (Los lanzadores ponen `--checkpoint-every 50` por defecto;
  añadir `--keep-checkpoints` en `MJIDP_FLAGS`/`EXTRA` para conservar las copias. Un `ckpt` de Walker pesa ~1 MB.)
- **Campañas antiguas** (sin `ckpt/`): sólo la última generación, con `best_genome.txt`. Sirve como galería de campeones.
- `config.txt` de cada corrida fija la configuración del controlador (ventana, ganancia, normalización…), igual que `render/trace_runs.py`.
- Curvas: `test.csv` (reservada, columna `probe_gen_best`), `gen.csv` (entrenamiento), `ops.csv` (probabilidades del AOS),
  `generalization.txt` (examen).

Unidades: Hopper y Walker2d m = fitness/125; Ant y HalfCheetah m = fitness/20; doble péndulo s = fitness/187.

## Compilar en el notebook (Ubuntu)

```bash
git clone <repo> aoSNN && cd aoSNN/neat-snn
bash evoviz/setup_ubuntu.sh      # apt (glfw, GL, ffmpeg, CLI11), clones (rl-tools, pybox2d, MuJoCo 3.17, ImGui 1.89.9, ImPlot 0.16), cmake, build
./build/evoviz/evoviz runs_cluster/<campaña>
```

Las campañas viven en `runs_cluster/` del servidor: copiar al notebook sólo lo que se quiera ver, por ejemplo
`rsync -av --include='*/' --include='config.txt' --include='*.csv' --include='best_genome*.txt' --include='generalization*.txt' --include='ckpt/*' --exclude='*' mullo:aoSNN/neat-snn/runs_cluster/N_walker_p_h0_g60 runs_cluster/`.

Sin pantalla (mullo) se compila sólo el núcleo y sus pruebas: `cmake -S . -B build -DNEAT_BUILD_EVOVIZ=ON -DEVOVIZ_GUI=OFF`,
`./build/evoviz/evoviz_replay runs_cluster/K_imax60_w200 mjidp 7` (carga, repite y compone la escena sin dibujar).

## Estructura

```
evoviz/src/campaign.*   modelo de datos de la campaña (sin GL)       evoviz/src/video.*      mp4/png por tubería a ffmpeg
evoviz/src/replay.*     episodios con la red real -> qpos por paso   evoviz/src/app.cpp      ventana, paneles, teclado, grabación
evoviz/src/diag.*       telemetría -> estadísticas y alertas         evoviz/src/diag_main.cpp evoviz_diag (texto)
evoviz/src/scene.*      escena MuJoCo multi-robot, cámara, estelas   evoviz/tests/           pruebas sin pantalla
```

La telemetría sale del propio controlador: `neat::g_telemetry` (`include/neat/environment.hpp`) es un puntero que durante la
evolución vale `nullptr` (verificado: `gen.csv` y campeón idénticos antes y después del cambio); evoviz lo activa para repetir
un episodio y `SnnController::act` anota por decisión la observación, el valor normalizado antes del recorte, la entrada a cada
neurona de entrada, los disparos de cada neurona, el potencial al final de la ventana y la salida del lector.

`app.cpp` separa la lógica de un cuadro (`tick`, `drawScene`, `drawUI`, `handleInput`) de GLFW. `tests/shot.cpp` la reutiliza
con un contexto EGL sobre pbuffer para sacar **capturas de la ventana completa sin pantalla** (`-DEVOVIZ_SHOT=ON`, necesita los
clones de imgui e implot y Mesa): `./build/evoviz/evoviz_shot <salida> <campaña>... [--race] [--top] [--seeds 1,2] [--frac 0.5]
[--robot k]` escribe un PPM por pestaña. Así se revisó la interfaz en mullo.

Estado (2026-11-09): interfaz completa ejecutada sin pantalla en mullo (Walker2d, Hopper, Ant, doble péndulo; carrera de
generaciones con una campaña de prueba con puntos de control). La ventana con GLFW pasa la comprobación de sintaxis pero aún
no se ha abierto en un monitor: la primera compilación en el notebook puede pedir ajustes menores (teclado, ratón, HiDPI).

Pendiente: caja de arena (empujar al robot, cambiar piso o gravedad, apagar una pata: requiere simular en vivo en vez de
repetir trayectorias); población entera en grilla; presets de cámara por entorno para la defensa.
