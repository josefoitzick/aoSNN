#!/bin/bash
# Pruebas antes de congelar un binario nuevo, en CADA máquina: (1) modos viejos bit a bit iguales, (2) reanudación idéntica tras matar el
# proceso, (3) --adopt y --policy. Corridas de 9 a 16 generaciones con población 20 y 2 hebras (~3 min por robot).
#   cd neat-snn && VIEJO=build/neat_snn_F1s NUEVO=build/neat_snn_R1 ROBOTS="hopper walker idp" OUT=/tmp/prueba_R1 bash scripts_probar_binario.sh
# VIEJO: el binario con que se corrió lo que se quiere continuar (los modos que VIEJO no tiene, p. ej. --critic en F1s, se saltan con aviso).
# SOLO_REANUDA=1 se salta (1).
# Termina con VALIDADO, o con las fallas y salida 1.
set -u; source fenotipo_congelado.sh
VIEJO=${VIEJO:?}; NUEVO=${NUEVO:?}; D=${OUT:?OUT=<carpeta de prueba>}; mkdir -p "$D"; mal=0; export OMP_NUM_THREADS=2
UNI=$(printf '0.090909,%.0s' 1 2 3 4 5 6 7 8 9 10)0.090909; M1=$(tr -d ' \n' < data/rates/aleatoria_1.txt); ST="--selector static --probs $M1"
AP="--selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank --lineage 3"
dice() { if [ -z "$2" ]; then echo "  ok     $1"; else echo "  FALLA  $1: $2"; mal=1; fi; }
# dif <a> <b> <archivos>: los que difieren (gen.csv sin elapsed_s; checkpoint.txt sin el bloque adoptado)
ck() { awk '/^adoptado /{s=1} /^selector/{s=0} !s' "$1" | sort; }      # mismas líneas en cualquier orden (ancestry es un mapa sin orden)
dif() { local a=$1 b=$2 f r=""; shift 2; for f in "$@"; do [ -f $a/$f ] || [ -f $b/$f ] || continue
  case $f in gen.csv) cmp -s <(cut -d, -f1-14 $a/$f) <(cut -d, -f1-14 $b/$f) || r="$r $f";; checkpoint.txt) cmp -s <(ck $a/$f) <(ck $b/$f) || r="$r $f";; *) cmp -s $a/$f $b/$f || r="$r $f";; esac; done; echo $r; }
LOGS="gen.csv ops.csv lineage.csv test.csv critico.csv politica.csv best_genome.txt generalization.txt checkpoint.txt"; POST="best_genome_post.txt generalization_post.txt"
corta() { local d=$1 g=$2 p i; shift 2; "$@" --out $d > $d.log 2>&1 & p=$!                      # mata con -9 al llegar el punto de control a g y relanza igual
  for i in $(seq 1 6000); do [ "$(sed -n '2s/ .*//p' $d/checkpoint.txt 2>/dev/null)" = $g ] && break; sleep 0.02; done; sleep 0.2; kill -9 $p 2>/dev/null; wait $p 2>/dev/null
  [ -f $d/generalization.txt ] && echo "  AVISO  $d terminó antes del corte: la prueba de reanudación no vale"; "$@" --out $d >> $d.log 2>&1; }
cat > $D/pol.txt <<'P'
politica 1
escala 2500 H 4 piso 0.005 paso 0.5 temp 0.5 eps 0.1 directa 0
vars 2 1 5
acciones 3
k
m 0.05 0.05 0.05 0.03 0.03 0.03 0.03 0.05 0.03 0.55 0.10
x 1 1 3 1 1 1 1 1 1 0.33 1
tabla 1 0.02 1 0.99
1 0 0
0 1 0
0 0 1
0.2 0.5 0.3
end
P
for r in ${ROBOTS:-hopper}; do F=$(fenotipo $r); X="${F/--pop 150/--pop 20} --target-species 2 --crossover 0.75 --test-every 4 --checkpoint-every 4 --seed 903 --threads 2 --quiet"; C=data/critic/${r}_c2_s4.txt; Q=$D/$r; rm -rf $Q; mkdir -p $Q
  [ -n "${SOLO_REANUDA:-}" ] || { echo "== $r: modos viejos, VIEJO contra NUEVO"; while IFS='|' read -r n a; do for b in VIEJO NUEVO; do ( ${!b} $X $a --gens 9 --out $Q/${b}_$n; exit $? ) > $Q/${b}_$n.log 2>&1; eval "s$b=$?"; done
    if [ $sVIEJO != 0 ]; then echo "  --     $n: VIEJO no tiene este modo"; continue; fi; dice "$n" "$(dif $Q/VIEJO_$n $Q/NUEVO_$n ${LOGS% *})"
    x=$(dif $Q/VIEJO_$n $Q/NUEVO_$n checkpoint.txt config.txt); [ -z "$x" ] || echo "         aviso: cambia el formato de $x (revisar a mano)"
  done <<M
static|$ST
uniform|--selector uniform
ap|$AP --probs $UNI
mw|--selector mw --credit rank --lineage 3 --eta 2 --probs $UNI
pm|--selector pm --credit rank
frrmab|--selector frrmab --aos-window 150 --probs $UNI
mwctx|--selector mwctx --ctx 0.5,0.9 --credit rank --lineage 3
qmix|--selector qmix --rl-period 2 --probs $UNI
islas|--selector mw --credit rank --islands 2 --island-mode lambda --island-window 3 --island-t 0.1
crit4|$ST --critic $C
crit11|$ST --critic data/critic/${r}_c2.txt
mantiene|--selector forma --forma-modo mantiene --op-mask --probs $UNI
talla|$ST --talla 10
M
  }
  echo "== $r: reanudación y ramas (NUEVO)"
  $VIEJO $X $ST --gens 8 --out $Q/base > $Q/base.log 2>&1; dup() { rm -rf $Q/$1; cp -r $Q/base $Q/$1; rm -f $Q/$1/best_genome.txt $Q/$1/generalization.txt; }
  dup normal; $VIEJO $X $ST --gens 16 --out $Q/normal > $Q/normal.log 2>&1; dup fija; $NUEVO $X $ST --adopt --gens 16 --out $Q/fija > $Q/fija.log 2>&1; dice "fija con --adopt = continuación normal de VIEJO" "$(dif $Q/normal $Q/fija $LOGS)"
  while IFS='|' read -r n a; do [ -n "$n" ] || continue; $NUEVO $X $a --gens 16 --out $Q/d_$n > $Q/d_$n.log 2>&1; mkdir -p $Q/dc_$n; corta $Q/dc_$n 8 $NUEVO $X $a --gens 16; dice "$n entera = cortada en g8" "$(dif $Q/d_$n $Q/dc_$n $LOGS)"
    dup a_$n; $NUEVO $X $a --adopt --gens 16 --out $Q/a_$n > $Q/a_$n.log 2>&1; dup c_$n; corta $Q/c_$n 12 $NUEVO $X $a --adopt --gens 16; dice "rama $n entera = cortada en g12" "$(dif $Q/a_$n $Q/c_$n $LOGS $POST)"
  done <<M
ap|$AP --probs $M1
crit4|$ST --critic $C
politica|$ST --policy $D/pol.txt
$(! $NUEVO --help | grep -q forma-modo || echo "forma|--selector forma --op-mask --probs $M1")
$(! $NUEVO --help | grep -q mantiene || echo "mantiene|--selector forma --forma-modo mantiene --op-mask --probs $M1")
$(! $NUEVO --help | grep -q forma-tabla || printf "%s\n" "individuo|--selector forma --forma-modo individuo --op-mask --probs $M1" "mano|--selector forma --forma-modo mantiene --forma-tabla mano --op-mask --probs $M1")
$(! $NUEVO --help | grep -q premio-talla || echo "premio|$AP --premio-talla 10 --op-mask --probs $M1")
$(! $NUEVO --help | grep -q sharpneat || echo "sharpneat|--selector forma --forma-modo sharpneat --op-mask --forma-c-obj 0.98 --probs $M1")
M
  dup e; ( $NUEVO $X $AP --probs $M1 --gens 16 --out $Q/e; exit $? ) > $Q/e.log 2>&1 && x="debía fallar" || x=""; dice "static -> ap sin --adopt se niega" "$x"
  dup e2; ( $NUEVO $X $ST --critic $C --gens 16 --out $Q/e2; exit $? ) > $Q/e2.log 2>&1 && x="debía fallar" || x=""; dice "static -> crítico sin --adopt se niega" "$x"
done
[ $mal = 0 ] && echo VALIDADO || { echo "CON FALLAS"; exit 1; }
