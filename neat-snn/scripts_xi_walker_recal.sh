#!/bin/bash
# Recalibración v1 de --obs-norm para Walker2d con observación completa (2026-11-09, xi).
# Motivo: la calibración v0 salió de campeones que NO caminaban (1.6 m) y en 4 de las 8 posiciones la sd quedó 2.2–2.7 veces más chica
# (y la media corrida 1.3–1.8 sd) que con campeones que caminan; con ella ninguna celda de la grilla pasa de 3.6 m (sin velocidades: 7–9 m).
# Receta (una iteración de punto fijo, adelantada para este robot): los TOP campeones por examen de las celdas v0 ya terminadas
# -> --eval-genome --dump-obs (30 episodios, eval-seed 4242, con su propia configuración y la normalización v0) -> suma -> archivo v1.
# Después aparta las corridas v0 (runs_cluster/_walker_v0/) y relanza Walker en la grilla G2.
#   bash scripts_xi_walker_recal.sh [array ids de Walker a cancelar ...]
#   NOLAUNCH=1 ROOT=... bash scripts_xi_walker_recal.sh       # sólo calibra (pruebas)
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
ENV=${ENV:-mjwalker_h0}; ROBOT=${ROBOT:-walker}; TOP=${TOP:-10}
BIN=${BIN:-build/neat_snn_G2}
CAL=data/obsnorm/$ENV.txt; V0=data/obsnorm/${ENV}_v0.txt
[ -f "$V0" ] || cp "$CAL" "$V0"
if [ $# -gt 0 ]; then scancel "$@"; sleep 10; fi
python3 - "$ROBOT" "$TOP" > /tmp/recal_top_$ROBOT.txt <<'PY'
import glob, sys
rows = []
for g in glob.glob(f"runs_cluster/G_{sys.argv[1]}_*/*/static/s*/generalization.txt"):
    for line in open(g):
        if line.startswith("test_mean="): rows.append((float(line[10:]) / 125, g.rsplit("/", 1)[0]))
rows.sort(reverse=True)
for m, d in rows[:int(sys.argv[2])]: print(f"{m:.2f} {d}")
PY
echo "== campeones elegidos (examen en m)"; cat /tmp/recal_top_$ROBOT.txt
mkdir -p data/obsnorm/raw; files=()
while read -r m d; do
  c=$d/config.txt; get() { { grep "^$1=" "$c" || true; } | cut -d= -f2; }
  enc=$(get encoder); enc=${enc:-current}; tau=$(get decode_tau); tau=${tau:-0}; on=$(get obs_norm)
  normflag=""; [ -n "$on" ] && [ "$on" != none ] && normflag="--obs-norm $([ "$on" = "$CAL" ] && echo "$V0" || echo "$on")"
  raw=data/obsnorm/raw/${ENV}_v1_$(echo "$d" | sed 's|runs_cluster/||; s|/|_|g').txt
  # shellcheck disable=SC2086
  ./"$BIN" --env "$(get env)" --window "$(get window_ms)" --max-spikes "$(get max_spikes)" --i-max "$(get i_max)" --decode "$(get decode)" \
      --decode-tau "$tau" --encoder "$enc" --pop-n 5 $normflag --eval-genome "$d/best_genome.txt" --eval-episodes 30 --eval-seed 4242 \
      --dump-obs "$raw" --threads 4 --quiet | tail -1
  files+=("$raw")
done < /tmp/recal_top_$ROBOT.txt
[ ${#files[@]} -gt 0 ] || { echo "sin campeones"; exit 1; }
awk '{n[FNR]+=$1; s[FNR]+=$2; q[FNR]+=$3; if (FNR>m) m=FNR} END{for(i=1;i<=m;i++) printf "%d %.17g %.17g\n", n[i], s[i], q[i]}' "${files[@]}" > "$CAL"
echo "== $CAL v1 ($(wc -l < "$CAL") variables de ${#files[@]} campeones)  |  v0 entre paréntesis"
paste <(awk '{m=$2/$1; v=$3/$1-m*m; printf "  v%-2d media %8.4f sd %7.4f", NR, m, (v>0?sqrt(v):0)}{print ""}' "$CAL") \
      <(awk '{m=$2/$1; v=$3/$1-m*m; printf "(%8.4f %7.4f)\n", m, (v>0?sqrt(v):0)}' "$V0")
[ "${NOLAUNCH:-0}" = 1 ] && exit 0
mkdir -p runs_cluster/_${ROBOT}_v0 && mv runs_cluster/G_${ROBOT}_* runs_cluster/_${ROBOT}_v0/
ROBOTS=$ROBOT MAXCONC_walker=${MAXCONC_walker:-6} bash scripts_xi_grid2.sh
