# evoviz — centro de mando de las campañas

App de escritorio (C++17, MuJoCo + GLFW + Dear ImGui + ImPlot) para seguir las campañas de `neat_snn` sin usar la terminal:

- **qué hay y cómo va** en cada máquina (mullo, xi): corridas hechas, en curso y detenidas, fin estimado, Optuna;
- **qué resultó**: puntaje de cada brazo contra la referencia con IC, curvas reservadas, dispersión por semilla;
- **por qué falla o funciona un robot**: lo simula con su red real (SNN de Izhikevich) en MuJoCo real y muestra sensores,
  motores, red, disparos y alertas.

Vive en su propia carpeta en la raíz del repositorio (`evoviz/`) y se compila desde `neat-snn/` (usa su biblioteca `neat`: la
misma red y los mismos entornos que el binario de las campañas); los ejecutables quedan en `neat-snn/build/evoviz/`.

La app se conecta sola a las máquinas por SSH, arma allá un paquete liviano de la campaña que elijas y lo descarga.
Capturas (sacadas sin pantalla en mullo): `evoviz/docs/`.

| | |
|---|---|
| ![Biblioteca](docs/01_biblioteca.png) | ![Estudio](docs/02_estudio.png) |
| ![Visor](docs/05_visor_robot.png) | ![Carrera de generaciones en Ant](docs/08_visor_ant_carrera.png) |

## Puesta en marcha en el notebook (una vez)

```bash
cd aoSNN && git pull
bash evoviz/setup_ubuntu.sh                    # instala lo que falte y compila (la primera vez tarda unos minutos)
cd neat-snn && ./build/evoviz/evoviz
```

Si ya estaba compilado de antes: `cmake --build build -j8 --target evoviz` y abrir.

Dentro de la app:

1. **Máquinas** (arriba): elegir `mullo`, escribir su nombre de red (o el alias de `~/.ssh/config`) y tu usuario; **Guardar**.
2. **Probar conexión**. Si dice que este equipo no está autorizado, copiar los dos comandos de "Configurar acceso" en una
   terminal (el segundo pide la contraseña de la máquina, por última vez) y volver a probar. Repetir con `xi`.
3. **Actualizar** (arriba a la derecha). Aparecen las campañas en la **Biblioteca**.

La app nunca pide ni guarda contraseñas: usa el `ssh` del notebook, así que sirve la misma llave, VPN o máquina de salto
(ProxyJump en `~/.ssh/config`) con la que ya entras por terminal.

## Uso diario

| quiero… | dónde |
|---|---|
| ver qué está corriendo y cuánto falta | **Biblioteca** → "Corriendo ahora", o **Estado** (carga, sesiones tmux / cola SLURM, detenidas) |
| ver el resultado de un estudio | **Biblioteca** → **Resumen** en la tarjeta del estudio |
| ver robots | **Ver robots** (si la campaña no está en el notebook la descarga y la abre sola) |
| traer datos nuevos | **Actualizar** (o esperar: la app relee las máquinas cada 10 min y avisa si algo termina o se detiene) |
| liberar disco | icono del basurero en la fila de la campaña (sólo borra la copia del notebook) |

## Las pantallas

- **Biblioteca**: una tarjeta por estudio, agrupadas por fase. La miniatura son sus curvas de aprendizaje reales (una línea
  por brazo; en Optuna, las pruebas y el mejor valor), con el estado ("En curso", "Completa", "Incompleta") y el avance.
  Un clic abre debajo las carpetas del estudio (avance, peso, Descargar / Ver robots); doble clic va al resumen. A la
  Arriba, un anillo de avance por cada cosa que corre ahora (con su fin estimado); a la izquierda, búsqueda y filtros.
- **Estudio** (no necesita descargar nada): puntaje por brazo = media entre robots de (examen del brazo / examen de la
  referencia) con IC 95 % por remuestreo de semillas, igual que `analysis/f1_metodos.py`; curva reservada por robot;
  un punto por semilla (dispersión, A12, p de Mann-Whitney); "Lectura" con lo que hay que mirar (brazos bajo la referencia,
  corridas detenidas, entrenamiento que sobrestima al examen); tabla de todas las corridas (ordenable; doble clic abre el visor).
  Estudios de una sola condición (grillas de fenotipo): compara las carpetas por robot. Estudios de Optuna: avance, valor de
  cada prueba, mejor hasta ahora y las tasas encontradas contra las de por defecto (marca las que quedaron en el piso).
- **Visor**: escena con los robots de una generación (una pista por corrida; color = brazo), selección a la izquierda,
  inspector a la derecha, línea de tiempo abajo (episodio y generaciones con su curva reservada).
- **Estado**: por máquina, carga, hebras nuestras, disco, trabajos, campañas en curso con fin estimado, detenidas y terminadas.
- **Máquinas**: conexiones, prueba, ayuda para la llave, tamaño de la interfaz, lectura automática.

### Inspector del Visor

- **Curvas**: reservada (honesta), entrenamiento y percentiles de la población del robot elegido; tamaño del mejor genoma.
- **Operadores**: mapa de la probabilidad de cada operador por generación, y para la ventana actual su uso y cuántos hijos
  mejoran al padre. Dice si el selector adapta, reparte parejo o apuesta todo a uno.
- **Robot**: lo que entra y sale de la red en el instante que se ve. Por sensor: valor, `z` normalizado, barra en [−1, 1]
  (roja si `|z| ≥ 1`: saturado) y disparos; clic = su curva. Por motor: acción y salidas + / −.
- **Red**: el genoma con actividad en vivo y el ráster de disparos.
- **Diagnóstico**: alertas del episodio y tabla de todos los robots en escena con su alerta más grave.
- **Exportar**: mp4 de la escena (con rótulos, sin paneles) o png. Necesita `ffmpeg`.

**Carrera de generaciones** (casilla a la izquierda): por cada corrida corre en la misma pista el mejor de varias
generaciones (violeta = antigua, amarillo = la última). En Ant conviene la vista cenital (`T`). Necesita corridas lanzadas
con `--checkpoint-every 50 --keep-checkpoints`.

Alertas del diagnóstico:

| alerta | qué significa |
|---|---|
| sensores saturados | la variable pasa ≥ 30 % del episodio recortada en ±1: ganancia o normalización mal puestas |
| sensores que no llegan a la red | la variable cambia pero sus neuronas de entrada nunca disparan |
| motores sin camino / sin señal / pegados / constantes | salida desconectada, torque siempre 0, siempre en un extremo, o que no reacciona |
| las dos salidas al máximo | salida + y salida − saturadas a la vez: se anulan |
| causa de término | qué condición de la librería cortó el episodio y cuándo |
| sobrevive sin avanzar, retrocede, se desvía, termina volcado | comportamientos que el fitness no deja ver |
| inconsistente entre episodios | coeficiente de variación > 0.5 entre los episodios nuevos probados |
| entrenamiento vs examen | el mejor fitness de entrenamiento supera 1.5× al examen |
| ocultas mudas o sin camino útil | más de la mitad de las ocultas no disparan o no conectan entradas con salidas |

Teclas (Visor): `espacio` pausa, `R` reinicia, `←`/`→` generación, `+`/`−` velocidad, `C` carrusel, `[`/`]` robot,
`T` cenital, `F` seguir al elegido; `F5` actualiza las máquinas. Ratón en la escena: arrastrar orbita, rueda acerca,
clic elige un robot, doble clic vuelve a la cámara automática.

## Cómo funciona por dentro

```
 mullo / xi                                             notebook
 runs_cluster/<carpeta>/<env>/<brazo>/s<semilla>/        ~/.local/share/evoviz/
        │  evoviz_pack.py scan                              settings.json            (máquinas, ajustes)
        ▼                                                   library/<máquina>/
 evoviz_data/catalog.json            ── rsync ──►              catalog.json
        │  evoviz_pack.py pack <carpeta>                       campaigns/<carpeta>/   (paquetes descargados)
        ▼
 evoviz_data/campaigns/<carpeta>/    ── rsync ──►
```

- **Empaquetador** `evoviz/tools/evoviz_pack.py` (Python 3.6+, sólo biblioteca estándar). La app lo sube a
  `<proyecto>/evoviz_data/.tool/` cada vez, así no depende de qué versión del repositorio haya en la máquina.
  - `scan`: lee archivos chicos de cada corrida y escribe `catalog.json` (carpetas, estudios, Optuna desde `study.db`,
    estado de la máquina). Incremental: en mullo, 337 carpetas y 6849 corridas en 4 s la primera vez y 1 s después.
  - `pack <carpeta>`: paquete liviano = config, curvas, operadores, examen, campeón, los 5 mejores genomas de cada punto de
    control (en vez de la población entera), percentiles de la población (`pop.csv`, desde `lineage.csv`) y la calibración de
    observaciones que usó la corrida (`_assets/`). Prueba de métodos de Walker: 2.3 GB → 96 MB.
- **Reglas del catálogo** `evoviz/tools/catalog_rules.json`: la primera expresión regular que coincide con el nombre de la
  carpeta decide el estudio (título, fase, brazo de referencia, corridas esperadas). **Para una campaña nueva basta agregar
  una entrada**; lo que no coincide cae en "Archivo". `final` lista las carpetas con la configuración consolidada del estudio:
  la app las pone primero y las marca "CONSOLIDADO" (hoy, las cuatro del fenotipo congelado de la fase 0).
- **Estados de una corrida**: terminada (`best_genome.txt`), corriendo (escribió hace menos de 45 min), detenida (el resto).
- **Colores**: por familia de método (referencias azul, MW naranja, FRRMAB aqua, PM amarillo, RecPM magenta, AP verde,
  AUC-MAB violeta, DYTS rojo); las variantes de una familia cambian claridad y marcador (`armStyle` en `campaign.cpp`).

Código:

```
src/library.*      catálogo, biblioteca local, trabajos por SSH     src/app.cpp         marco, barra superior, bucle principal
src/proc.*         ejecutar ssh / rsync / python con avance         src/app_state.hpp   estado y cargas en segundo plano
src/json.hpp       JSON mínimo           src/stats.hpp  estadística src/ui_theme.hpp    colores, tipografía, componentes
src/campaign.*     modelo de una campaña                            src/view_home.hpp   Biblioteca
src/replay.*       episodios con la red real                        src/view_study.hpp  Estudio y Optuna
src/diag.*         telemetría → alertas                             src/view_status.hpp Estado y Máquinas
src/scene.*        escena MuJoCo multi-robot                        src/view_viewer.hpp Visor
assets/fonts/      Barlow, Inter, JetBrains Mono, Font Awesome      tools/              empaquetador y reglas
```

## Aspecto

Estilo de cabina (referencia del autor: la interfaz de la Crew Dragon): fondo casi negro, paneles delimitados por una línea
fina, anillos de avance. Dos colores de marca, azul y verde (`ui_theme.hpp`: `ACCENT`, `MINT`, y el degradado `gradRect` /
`drawRing`); tipografía Barlow; rótulos en texto normal (no en mayúsculas). Los colores de los brazos no cambian.
En el Visor, cada articulación que mueve la red lleva una rótula clara con su eje en verde (las pasivas, como los ejes del
péndulo, van chicas y grises); se apagan con la casilla "articulaciones".

**Icono**: `assets/icon/` (diseño del autor, con el verde y el azul de la app). Está en la barra superior, en la ventana y en
el lanzador de Ubuntu: `bash evoviz/install_desktop.sh` (sin sudo; lo corre también `setup_ubuntu.sh`) crea
`~/.local/share/applications/evoviz.desktop`, y desde entonces la app se abre desde Actividades y se puede anclar al dock.

## Herramientas sin pantalla (desde `neat-snn/`)

```bash
cmake -S . -B build -DNEAT_BUILD_EVOVIZ=ON -DEVOVIZ_GUI=OFF -DEVOVIZ_SHOT=ON && cmake --build build -j8 --target evoviz_diag evoviz_lib evoviz_shot
./build/evoviz/evoviz_diag runs_cluster/F1_metodos_walker --seed 201 --full      # diagnóstico en texto (sirve en xi)
./build/evoviz/evoviz_lib status | refresh <máquina> | download <máquina> <carpeta>...   # la biblioteca por consola
./build/evoviz/evoviz_shot <salida> --shots home,study:mullo/f1_metodos,status,viewer:robot --open mullo/F1_metodos_walker
python3 ../evoviz/tools/evoviz_pack.py scan --runs runs_cluster --out evoviz_data   # el catálogo a mano (desde neat-snn/)
```

`evoviz_shot` dibuja la app completa con EGL sobre pbuffer y guarda PPM: así se revisa la interfaz en un servidor.
`EVOVIZ_HOME` cambia la carpeta de datos de la app; `EVOVIZ_SSH` el programa ssh (pruebas); `EVOVIZ_THREADS` las hebras
de simulación.

## Problemas frecuentes

| síntoma | qué hacer |
|---|---|
| "este equipo no está autorizado" | falta la llave: Máquinas → Configurar acceso |
| "no se encuentra la máquina" / "no responde" | nombre mal escrito, sin red o sin VPN; probar `ssh <máquina>` en una terminal |
| "no se encontró la carpeta del proyecto" | revisar la ruta `neat-snn` de esa máquina en Máquinas |
| una campaña sale INCOMPLETA y no está corriendo | se cortó o espera reanudación: relanzar su script (salta lo terminado) |
| la carrera muestra una sola generación | esa campaña no guardó puntos de control (`--keep-checkpoints`) |
| letras muy chicas o muy grandes | Máquinas → Tamaño de la interfaz |
| no graba video | instalar `ffmpeg` |

Unidades: Hopper y Walker2d m = fitness/125; Ant m = fitness/20; doble péndulo s = fitness/187.

La telemetría sale del propio controlador (`neat::g_telemetry`, `nullptr` durante la evolución: verificado bit a bit).
Pendiente e ideas: `docs/notes/evoviz-roadmap.md`.
