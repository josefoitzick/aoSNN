#!/bin/bash
# Calibración v1 de --obs-norm, MISMA RECETA para los cuatro robots (2026-11-09; docs/metodologia-fenotipo.md §4).
# Entrada: las corridas del piloto (runs_cluster/G_<robot>_*), hechas con calibraciones provisionales v0 de origen desigual.
# Receta: los TOP campeones por examen (100 episodios) entre todas las celdas terminadas del robot -> --eval-genome --dump-obs
# (30 episodios nuevos, eval-seed 4242, cada campeón con su propia configuración y su normalización v0) -> suma -> data/obsnorm/<env>.txt.
# La v0 se conserva en data/obsnorm/<env>_v0.txt y los volcados en data/obsnorm/raw/. Sólo calibra: no mueve ni lanza nada.
#   ROBOT=walker ENV=mjwalker_h0 bash scripts_xi_recal.sh        (TOP=10, BIN=build/neat_snn_P0, PILOT=runs_cluster)
set -euo pipefail
ROOT=${ROOT:-$HOME/aoSNN/neat-snn}; cd "$ROOT"
ROBOT=${ROBOT:?idp|hopper|walker|ant}; ENV=${ENV:?entorno}; TOP=${TOP:-10}
BIN=${BIN:-build/neat_snn_P0}; PILOT=${PILOT:-runs_cluster}
CAL=data/obsnorm/$ENV.txt; V0=data/obsnorm/${ENV}_v0.txt
[ -f "$V0" ] || cp "$CAL" "$V0"
python3 - "$PILOT" "$ROBOT" "$TOP" > /tmp/recal_top_$ROBOT.txt <<'PY'
import glob, sys
rows = []
for g in glob.glob(f"{sys.argv[1]}/G_{sys.argv[2]}_*/*/static/s*/generalization.txt"):
    for line in open(g):
        if line.startswith("test_mean="): rows.append((float(line[10:]), g.rsplit("/", 1)[0]))
rows.sort(reverse=True)
for m, d in rows[:int(sys.argv[3])]: print(f"{m:.1f} {d}")
PY
echo "== $ROBOT: campeones elegidos (examen, unidades de fitness)"; cat /tmp/recal_top_$ROBOT.txt
mkdir -p data/obsnorm/raw; files=()
while read -r m d; do
  c=$d/config.txt; get() { { grep "^$1=" "$c" || true; } | cut -d= -f2; }
  enc=$(get encoder); enc=${enc:-current}; tau=$(get decode_tau); tau=${tau:-0}; on=$(get obs_norm)
  normflag=""; [ -n "$on" ] && [ "$on" != none ] && normflag="--obs-norm $([ "$on" = "$CAL" ] && echo "$V0" || echo "$on")"
  raw=data/obsnorm/raw/${ENV}_v1_$(echo "$d" | sed 's|.*/G_|G_|; s|/|_|g').txt
  # shellcheck disable=SC2086
  ./"$BIN" --env "$(get env)" --window "$(get window_ms)" --max-spikes "$(get max_spikes)" --i-max "$(get i_max)" --decode "$(get decode)" \
      --decode-tau "$tau" --encoder "$enc" --pop-n 5 $normflag --eval-genome "$d/best_genome.txt" --eval-episodes 30 --eval-seed 4242 \
      --dump-obs "$raw" --threads 4 --quiet | tail -1 | sed 's/.*episodios nuevos; /   /; s/; >=.*//'
  files+=("$raw")
done < /tmp/recal_top_$ROBOT.txt
[ ${#files[@]} -gt 0 ] || { echo "$ROBOT: sin campeones en $PILOT/G_${ROBOT}_*"; exit 1; }
awk '{n[FNR]+=$1; s[FNR]+=$2; q[FNR]+=$3; if (FNR>m) m=FNR} END{for(i=1;i<=m;i++) printf "%d %.17g %.17g\n", n[i], s[i], q[i]}' "${files[@]}" > "$CAL"
echo "== $CAL v1: $(wc -l < "$CAL") variables de ${#files[@]} campeones   (media sd)  |  v0 (media sd)"
paste <(awk '{m=$2/$1; v=$3/$1-m*m; printf "  v%-3d %8.4f %7.4f\n", NR, m, (v>0?sqrt(v):0)}' "$CAL") \
      <(awk '{m=$2/$1; v=$3/$1-m*m; printf "| %8.4f %7.4f\n", m, (v>0?sqrt(v):0)}' "$V0")
