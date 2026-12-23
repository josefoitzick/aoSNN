#!/bin/bash
# Prepara un notebook Ubuntu (22.04/24.04) para compilar neat-snn + evoviz:  bash evoviz/setup_ubuntu.sh  (desde la raíz del repo).
# evoviz vive en la raíz del repositorio (evoviz/) y se compila desde neat-snn/, porque usa su biblioteca `neat`.
set -e
cd "$(dirname "$0")/../neat-snn"
sudo apt-get install -y build-essential cmake git curl libglfw3-dev libgl1-mesa-dev ffmpeg libcli11-dev rsync openssh-client python3
[ -d ../snn-simulator/external/rl-tools ] || git clone --depth 1 https://github.com/rl-tools/rl-tools ../snn-simulator/external/rl-tools
[ -d external/pybox2d ] || git clone --depth 1 https://github.com/pybox2d/pybox2d external/pybox2d
if [ ! -d external/mujoco ]; then
  curl -sSL https://github.com/google-deepmind/mujoco/releases/download/3.17.0/mujoco-3.17.0-linux-x86_64.tar.gz | tar xz -C external
  mv external/mujoco-3.17.0 external/mujoco
fi
# evoviz estaba antes en neat-snn/evoviz: si quedaron allí los clones de imgui e implot, se mueven a su lugar nuevo
if [ -d evoviz/external ] && [ ! -d ../evoviz/external ]; then mv evoviz/external ../evoviz/external; rmdir evoviz 2>/dev/null || true; fi
[ -d ../evoviz/external/imgui ]  || git clone --depth 1 --branch v1.89.9 https://github.com/ocornut/imgui ../evoviz/external/imgui
[ -d ../evoviz/external/implot ] || git clone --depth 1 --branch v0.16 https://github.com/epezent/implot ../evoviz/external/implot
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DNEAT_BUILD_EVOVIZ=ON
cmake --build build -j"$(nproc)" --target neat_snn evoviz evoviz_historia evoviz_tabla evoviz_replay evoviz_diag evoviz_lib
bash ../evoviz/install_desktop.sh     # icono y entrada en el menú de aplicaciones
echo "listo (desde neat-snn/): ./build/evoviz/evoviz            (abre Explicar; los robots de Estudio y del Visor necesitan los datos: python3 evoviz/tools/evoviz_datos.py desde la raíz)"
echo "       ./build/evoviz/evoviz <carpeta>  (abre una carpeta de campaña local directo en el Visor)"
