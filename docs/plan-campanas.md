# Plan de campañas en cluster (acordado 2026-10-31)

Punto de partida: un entorno con mejora grande (`dpole_nv`, +58 %), dos con mejora pequeña pero consistente
(`popgym_npcp`, `popgym_rp4`) y el AOS con estado por rango del padre (`mwctx`) probado sin mejora (Exp. 4).
Todas las campañas: población 150, semillas pareadas 1–40, `static` vs `mw_rank_lin` (y las variantes nuevas), `--threads` =
CPUs de la tarea. Al terminar cada una: `python analysis/export_results.py runs_cluster results` + nota en `docs/notes/` + commit.

## Campaña A (prioritaria): NoisyPositionOnlyCartPole con horizonte largo

- **Hipótesis**: el tope de 200 pasos aplasta la cola de las mejores semillas, que es donde vive la ganancia del AOS en
  dpole_nv (la brecha crece tarde: +5 → +114 pasos entre gens 50 y 600). Con tope 1000 y n = 10 se vio +21 (no concluyente).
- **Entornos**: `popgym_npcp1_l1000`, `popgym_npcp1_l2000` (σ 0.1), `popgym_npcp2_l1000` (σ 0.2).
- **Condiciones**: `static`, `mw_rank_lin` (`--selector mw --credit rank --lineage 3`), `--episodes 4`, **1500 gens**.
- **Tamaño**: 3 entornos × 2 condiciones × 40 semillas = 240 tareas de 4 CPUs; reservar 6 h por tarea hasta medir.
- **Éxito**: brecha de decenas de pasos sobre cientos (orden del 20 % o más), p < 0.01, A12 ≥ 0.65, y brecha creciente con las
  generaciones. Si queda en ~+20 pasos a 1500 gens, se acepta como efecto pequeño y se cierra.
- **Si gana**: terna = dpole_nv (grande) + npcp largo (grande) + rp4 (contraste pequeño).

## Campaña B: AOS con estado, segunda vuelta (código nuevo, se escribe en el PC y se sube al repo)

Corrige las dos causas probables del fallo de `mwctx`: fragmentar la evidencia en 3 bandidos y usar un estado que describe al
individuo cuando la ganancia demostrada (Exp. 3b) es temporal.
- **B1, bandido jerárquico** (`--selector mwhier`): un MW global idéntico a `mw_rank_lin` más un ajuste pequeño por contexto
  (log-odds compartidos + desplazamiento por cubeta con eta reducido). Contexto = rango del padre como en Exp. 4.
- **B2, estado por fase** (`--ctx-feature phase`): contexto = cubetas de "generaciones desde la última mejora del mejor global"
  (p.ej. 0–10 / 11–50 / >50) o de diversidad (nº de especies), en vez de rango del padre.
- **Entornos**: dpole_nv (baselines en runs/exp3 del PC: static 197.4, mw 311.1), popgym_rp4, popgym_npcp (600 gens, como Exp. 4),
  40 semillas. **La comparación que importa es contra `mw_rank_lin`**, no contra `static`.
- **Éxito**: superar a `mw_rank_lin` en dpole_nv con p < 0.05 y A12 ≥ 0.6 sin perder en los otros dos. Si no, el AOS con estado
  queda como resultado negativo documentado (ya escrito en README/Exp. 4) y no se insiste más.

## Campaña C (refuerzo, barata): corridas largas de los entornos ya establecidos

- `dpole_nv` y `popgym_rp4`, `static` vs `mw_rank_lin`, 1500 gens, 40 semillas. Objetivo: figuras de la tesis que muestren si la
  brecha sigue abriéndose o se satura. 160 tareas.

## Reparto y orden

- Cluster 1: Campaña A (primero) y luego C. Cluster 2: Campaña B cuando el código esté en el repo; mientras tanto C.
- PC: implementación de B (`selector.cpp`), análisis de resultados (`analysis/exp4_analysis.py` como plantilla) y redacción.
- Ninguna campaña se lanza sin aprobación del autor; siempre un smoke test de 5 gens del binario del cluster antes del array.

## Escenarios de cierre

| A | B | terna y relato de la tesis |
|---|---|---|
| gana | cualquiera | dpole_nv + npcp largo (grandes) + rp4 (contraste); AOS con estado según B |
| no gana | gana | dpole_nv grande, npcp y rp4 pequeños; AOS con estado como segunda contribución |
| no gana | no gana | dpole_nv grande, npcp y rp4 pequeños; contribución = método `mw_rank_lin` + diagnóstico que predice dónde paga el AOS + resultado negativo del AOS con estado |
