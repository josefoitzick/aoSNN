#!/bin/bash
# Deja evoviz en el menú de aplicaciones de Ubuntu con su icono (sin sudo): crea ~/.local/share/applications/evoviz.desktop.
# Después se abre desde Actividades escribiendo "evoviz" y se puede anclar al dock.   bash evoviz/install_desktop.sh
set -e
here="$(cd "$(dirname "$0")" && pwd)"
bin="$here/../neat-snn/build/evoviz/evoviz"
[ -x "$bin" ] || { echo "falta compilar la app: bash evoviz/setup_ubuntu.sh"; exit 1; }
bin="$(cd "$(dirname "$bin")" && pwd)/evoviz"
icons="$HOME/.local/share/icons/hicolor/512x512/apps"; apps="$HOME/.local/share/applications"
mkdir -p "$icons" "$apps"
cp "$here/assets/icon/evoviz_lanzador.png" "$icons/evoviz-ant.png"      # nombre nuevo: el escritorio guarda en memoria el dibujo anterior de evoviz.png
cat > "$apps/evoviz.desktop" <<EOD
[Desktop Entry]
Type=Application
Name=evoviz
Comment=Los resultados de la tesis con los robots a la vista
Exec=$bin
Icon=$icons/evoviz-ant.png
Terminal=false
Categories=Science;Education;
StartupWMClass=evoviz
EOD
chmod +x "$apps/evoviz.desktop"
update-desktop-database "$apps" 2>/dev/null || true
gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
echo "listo: busca \"evoviz\" en Actividades (clic derecho sobre su icono en el dock: Anclar al dock)"
