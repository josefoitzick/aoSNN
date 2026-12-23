#!/bin/bash
# Dibuja el icono de evoviz y deja los archivos en la carpeta de arriba (o en la que se diga): bash hacer.sh [carpeta]
# Necesita g++ (C++17) y python3 con numpy y Pillow. Tarda 1 a 2 minutos. Borrador rápido: M=512 SS=1 bash hacer.sh /tmp/prueba
set -e
aqui="$(cd "$(dirname "$0")" && pwd)"; sal="$(cd "${1:-$aqui/..}" && pwd)"; M=${M:-2048}; SS=${SS:-3}; H=${HEBRAS:-4}
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT; cd "$tmp"
g++ -std=c++17 -O3 -march=native -ffast-math -pthread "$aqui/metal.cpp" -o metal
python3 -B "$aqui/escena.py"
nice -n 10 ./metal escena_grande.txt g.f32 $M $SS 0 $M $H
nice -n 10 ./metal escena_chica.txt c.f32 1024 $SS 0 1024 $H
nice -n 10 python3 -B "$aqui/terminar.py" g.f32 $M c.f32 1024 "$sal"
echo "listo: $sal"
