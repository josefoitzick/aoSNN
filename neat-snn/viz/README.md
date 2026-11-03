# neat_viz: NEAT clásico vs NEAT + AOS, mismo episodio, lado a lado

Visualizador minimalista con raylib (como el repositorio `neurofest-game` del grupo). Carga dos `best_genome.txt` (el campeón
estático y el campeón con AOS de la misma semilla), corre con ellos **un episodio nuevo** usando el entorno y el controlador SNN
reales del proyecto (la misma física validada de las campañas) y anima los dos carros a la vez: paso, fitness y acción.

## Compilar (PC con pantalla; mullo no tiene X11)
```bash
sudo apt install libgl1-mesa-dev libx11-dev libxrandr-dev libxi-dev libxcursor-dev libxinerama-dev   # dependencias de raylib
git clone --depth 1 --branch 5.5 https://github.com/raysan5/raylib neat-snn/external/raylib             # no se versiona
cd neat-snn && cmake -S . -B build -DNEAT_BUILD_VIZ=ON && cmake --build build -j8 --target neat_viz
```
En WSL2 (Windows 11, WSLg) la ventana se abre sola. Si cmake no encuentra las dependencias de X11, falta algún `-dev` de arriba.

## Correr
```bash
# entorno 1: doble péndulo sin velocidades, campeones de la Campaña H (protocolo resembrado), semilla 37 (par "mediano")
./build/neat_viz --env dpole_nv --static viz/champions/dpole_nv_s37_static.txt \
                 --aos viz/champions/dpole_nv_s37_mw_rank_lin.txt --seed 777
# entorno 3: doble péndulo MuJoCo sólo posiciones (ventana 100 ms), campeones de la persistencia a 5000 gens, semilla 25
./build/neat_viz --env mjidp_p --window 100 --max-spikes 20 \
                 --static viz/champions/mjidp_p_s25_static.txt \
                 --aos viz/champions/mjidp_p_s25_mw_rank_lin.txt --seed 777
```
Teclas: `espacio` pausa, `R` otro episodio (semilla + 1), `+`/`-` velocidad, `Esc` salir. `--speed 2` arranca a doble velocidad.
Los pares con mayor brecha en el examen: dpole_nv `s3` (122 vs 469 pasos), mjidp_p `s29` (236 vs 502).

Los ocho genomas campeones (s37 y s3 de dpole_nv; s25 y s29 de mjidp_p; static y AOS) están versionados en `viz/champions/`.
El mismo recorrido paso a paso se puede volcar sin ventana con `neat_snn --eval-genome ... --eval-episodes 1 --trace salida.json`.
