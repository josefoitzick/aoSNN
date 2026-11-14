#!/bin/bash
# Prepara un notebook Ubuntu (22.04/24.04) para compilar neat-snn + evoviz. Correr desde la raíz del repo (aoSNN/).
set -e
cd "$(dirname "$0")/.."            # neat-snn/
sudo apt-get install -y build-essential cmake git curl libglfw3-dev libgl1-mesa-dev ffmpeg libcli11-dev rsync openssh-client python3
[ -d ../snn-simulator/external/rl-tools ] || git clone --depth 1 https://github.com/rl-tools/rl-tools ../snn-simulator/external/rl-tools
[ -d external/pybox2d ] || git clone --depth 1 https://github.com/pybox2d/pybox2d external/pybox2d
if [ ! -d external/mujoco ]; then
  curl -sSL https://github.com/google-deepmind/mujoco/releases/download/3.17.0/mujoco-3.17.0-linux-x86_64.tar.gz | tar xz -C external
  mv external/mujoco-3.17.0 external/mujoco
fi
[ -d evoviz/external/imgui ]  || git clone --depth 1 --branch v1.89.9 https://github.com/ocornut/imgui evoviz/external/imgui
[ -d evoviz/external/implot ] || git clone --depth 1 --branch v0.16 https://github.com/epezent/implot evoviz/external/implot
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DNEAT_BUILD_EVOVIZ=ON
cmake --build build -j"$(nproc)" --target neat_snn evoviz evoviz_replay evoviz_diag evoviz_lib
echo "listo: ./build/evoviz/evoviz            (abre la Biblioteca; las máquinas se configuran dentro de la app)"
echo "       ./build/evoviz/evoviz <carpeta>  (abre una carpeta de campaña local directo en el Visor)"
