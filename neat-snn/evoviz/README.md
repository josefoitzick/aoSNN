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
| izquierda | campaña, entorno, condiciones (con su color), semillas, qué robot mostrar (mejor de la generación / mejor histórico / los k mejores de la población), episodio mediano u óptimo entre N nuevos, tinte, etiquetas |
| centro | la escena: todos los robots elegidos a la vez; cámara que sigue al grupo; etiqueta por robot (semilla y metros recorridos); HUD con generación y tiempo |
| abajo | línea de tiempo de generaciones (puntos de control), play/pausa, carrusel (avanza solo de generación), velocidad |
| derecha | **Fitness**: curva reservada (o de entrenamiento) por condición con banda mín–máx y la generación actual; tabla con examen final. **Operadores**: probabilidades del AOS por operador en el tiempo y barras de la generación actual. **Red**: genoma del robot elegido dibujado (entradas, ocultas, salidas; azul excitatoria, roja inhibitoria). **Exportar**: mp4 de la escena (sin paneles) o png |

Teclas: `espacio` pausa, `R` reinicia, `←`/`→` generación anterior/siguiente, `+`/`−` velocidad, `C` carrusel.
Ratón sobre la escena: arrastrar orbita, rueda acerca, doble clic vuelve a la cámara automática.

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
evoviz/src/campaign.*   modelo de datos de la campaña (sin GL)       evoviz/src/video.*  mp4/png por tubería a ffmpeg
evoviz/src/replay.*     episodios con la red real -> qpos por paso   evoviz/src/app.cpp  ventana, paneles, teclado, grabación
evoviz/src/scene.*      escena MuJoCo multi-robot, cámara, etiquetas evoviz/tests/       pruebas sin pantalla
```

Estado (2026-11-06): núcleo probado en mullo con campañas reales (N Walker2d, K doble péndulo); la ventana (`app.cpp`) pasa
la comprobación de sintaxis contra ImGui 1.89.9 / ImPlot 0.16 / GLFW 3.4 pero aún no se ha ejecutado con pantalla: la primera
compilación en el notebook puede pedir ajustes menores.

Pendiente: ráster de disparos en vivo del robot elegido; población entera en grilla; presets de cámara por entorno para la defensa.
