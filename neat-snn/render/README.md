# render/ — videos de campeones en MuJoCo

Repite episodios de campeones con la SNN real (binario `build/neat_snn`, `--eval-genome --trace`) y los dibuja con MuJoCo
fuera de pantalla. En mullo funciona sin pantalla con EGL de Mesa por software (`MUJOCO_GL=egl`, ~35 ms por cuadro).

1. **Trazas** (`trace_runs.py`): por carpeta de corrida lee `config.txt` (env, ganancia, ventana, max_spikes, decodificación,
   normalización), juega el campeón en `--candidates` episodios nuevos (por defecto 9, semillas desde 7000, distintas del examen)
   y guarda el episodio `--pick median` (honesto; también `best`, `first`) en `traces/<grupo>/<cond>_s<semilla>.json`
   con qpos por paso, modelo y dt.
   `~/neat-venv/bin/python render/trace_runs.py --out render/traces/walker ../runs_cluster/N_walker_p_h0_g60/mjwalker_p_h0/static/s{1..20}`
2. **Videos** (`render_mj.py`): `--layout lanes` = todos en la misma escena, una pista por robot (color por grupo: NEAT clásico
   azul, AOS naranja; gris = el episodio terminó antes); `--layout split` = paneles con cámara propia. `--speed 0.5` cámara lenta,
   `--max-seconds` corta, `--poster` guarda un cuadro PNG.
3. **Galería**: `make_videos.sh` genera los 8 videos de `galeria.html` (publicada en https://claude.ai/artifact/Dr5kpNYnQeL94DY25iSKpi).

Entornos con traza de qpos: `mjant*`, `mjhopper*`, `mjwalker*`, `mjhalfcheetah*`, `mjswimmer*`, `mjip*`; `mjidp*` guarda
x, θ1, θ2 y la acción (formato de `viz/neat_viz`). Requiere `pip install imageio-ffmpeg` en el venv. `traces/` y `videos/` no se
versionan (se regeneran en ~2 min).

## Las 10 peores mezclas, solas y con un AOS encima

`dos_paneles.py` busca solo las corridas de la sección 35 de la metodología, elige de cada mezcla la de examen mediano y muestra su episodio mediano de 9 nuevos. En el péndulo son dos paneles; en Hopper y Walker2d, una carrera con una pista por mezcla y a escala.

```bash
MUJOCO_GL=egl LP_NUM_THREADS=6 ~/neat-venv/bin/python render/dos_paneles.py idp mantiene render/videos/peores10_idp.mp4 --speed 2 --segundos 50      # en mullo
MUJOCO_GL=egl LP_NUM_THREADS=6 ~/neat-venv/bin/python render/dos_paneles.py hopper mantiene render/videos/peores10_hopper.mp4
```

Brazos: `mantiene` y `simple` (segunda y primera versión del AOS con estado simple), `ap` (AOS sin estado), `critico` (AOS con estado de árboles), `uniforme`. El `.json` de al lado dice qué corridas se muestran.
