#!/bin/bash
# Puesta en marcha en una máquina nueva (cluster SLURM o servidor): dependencias externas no versionadas, compilación,
# validación de la física de LunarLander contra las trazas de Gymnasium y humo de 5 generaciones.
#   git clone https://github.com/josefoitzick/aoSNN ~/aoSNN && cd ~/aoSNN/neat-snn && bash scripts_cluster_setup.sh
# Variables: MODULES ("gcc/13 cmake" si el cluster usa módulos), CLI11_PREFIX (si CLI11 no está instalado en el sistema:
# se clona y se instala en ~/.local), JOBS (hilos de compilación, def. 8). Correr en el nodo de login está bien: compilar es barato.
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}
cd "$ROOT"
if [ -n "${MODULES:-}" ]; then module load $MODULES; fi
echo "== compilador: $(g++ --version | head -1) ; cmake $(cmake --version | head -1)"

# 1. Dependencias header-only / fuente (no se versionan, ver .gitignore)
[ -d ../snn-simulator/external/rl-tools/include ] || git clone --depth 1 https://github.com/rl-tools/rl-tools ../snn-simulator/external/rl-tools
[ -f external/pybox2d/Box2D/Box2D.h ] || git clone --depth 1 https://github.com/pybox2d/pybox2d external/pybox2d
# MuJoCo 3.17.0 precompilado (InvertedDoublePendulum-v5): sólo include/ y lib/, sin sudo
if [ ! -f external/mujoco/include/mujoco/mujoco.h ]; then
  mkdir -p external && curl -sSL https://github.com/google-deepmind/mujoco/releases/download/3.17.0/mujoco-3.17.0-linux-x86_64.tar.gz | tar xz -C external
  mv external/mujoco-3.17.0 external/mujoco
fi
PREFIX_OPT=""
if ! (echo '#include <CLI/CLI.hpp>' | g++ -std=c++17 -x c++ -fsyntax-only - 2>/dev/null); then
  CLI11_PREFIX=${CLI11_PREFIX:-$HOME/.local}
  if [ ! -f "$CLI11_PREFIX/include/CLI/CLI.hpp" ]; then
    echo "== CLI11 no está en el sistema: instalando en $CLI11_PREFIX"
    tmp=$(mktemp -d); git clone --depth 1 https://github.com/CLIUtils/CLI11 "$tmp/CLI11"
    cmake -S "$tmp/CLI11" -B "$tmp/build" -DCLI11_BUILD_TESTS=OFF -DCLI11_BUILD_EXAMPLES=OFF -DCMAKE_INSTALL_PREFIX="$CLI11_PREFIX" >/dev/null
    cmake --install "$tmp/build" >/dev/null; rm -rf "$tmp"
  fi
  PREFIX_OPT="-DCMAKE_PREFIX_PATH=$CLI11_PREFIX"
fi

# 2. Compilar
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release $PREFIX_OPT
cmake --build build -j"${JOBS:-8}" 2>&1 | grep -E "error|Built target neat_snn" || true
[ -x build/neat_snn ] || { echo "ERROR: no se generó build/neat_snn"; exit 1; }

# 3. Validación de LunarLander contra Gymnasium (trazas versionadas) y humo
# lunar: se espera "20 episodios, 1 con diferencias" (el episodio 14 con viento diverge al final por un parpadeo de contacto,
# docs/notes/lunar-port.md); su código de salida 1 no debe abortar el script. mjidp: "12 episodios, 0 con diferencias" (bit a bit).
./build/validate_lunar tests/data/lunar_traces.txt | tail -1 || true
./build/validate_lunar --heuristic 100 || true
./build/validate_mjidp tests/data/mjidp_traces.txt | tail -1 || { echo "ERROR: el puerto MuJoCo difiere de Gymnasium"; exit 1; }
mkdir -p runs_cluster/smoke
for env in lunar dpole_nv popgym_npcp2_l1000 mjidp_p; do
  rm -rf runs_cluster/smoke/$env
  ./build/neat_snn --env $env --episodes 4 --pop 150 --gens 5 --seed 1 --selector mw --credit rank --lineage 3 --threads 4 --out runs_cluster/smoke/$env --quiet \
    && echo "humo $env OK: $(tail -1 runs_cluster/smoke/$env/gen.csv | cut -d, -f1,5)"
done
echo "== listo. Lanzar: bash scripts_slurm_campaign.sh (DRY=1 para listar)"
