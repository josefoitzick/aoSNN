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
- **RESULTADO (2026-10-31, 40 semillas, 1500 gens; `docs/notes/campaign-a-npcp-long.md`)**: σ 0.1 tope 1000: 289 → 360 pasos
  (+70, +24 %), A12 0.72, p = 0.0009, 30/40, brecha +17 → +70 creciendo linealmente; σ 0.2: +27 (+15 %), A12 0.73, p = 0.0004.
  **Criterio cumplido: npcp es el entorno 2.** Tope 2000 idéntico a 1000 (nadie pasa de 1000 pasos).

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
- **RESULTADO (2026-10-31; `docs/notes/campaign-c-long.md`)**: dpole_nv 272 → 437 pasos (+61 %), A12 0.72, p = 0.0009, brecha
  creciente hasta 1500 gens. rp4: empate final (A12 0.55) pero 2.5× más rápido en llegar a −0.1 (300 vs 744 gens, p = 0.001):
  rp4 pasa a ser el entorno de **análisis de convergencia**, no de ganancia final.

## Búsqueda de entornos (rondas 4–5, añadido 2026-10-31 en mullo)

Criterio del autor: los entornos de la terna salen de **librerías** (POPGym, rl-tools, bsuite) o del benchmark canónico de NEAT;
variantes propias de un entorno que ya funciona sólo valen como ablación del mecanismo, nunca como entorno nuevo.
Hipótesis guía (`docs/notes/round4-survival.md`): el AOS sin estado paga con fitness de supervivencia sin techo (cola pesada) **y**
relevo de ranking; cola pesada sola no basta (`pendulum_sb`: predicho empate, confirmado con 40 semillas).
Protocolo barato en mullo: sólo `static` 20 semillas × 600 gens → varianza entre semillas + `analysis/rankdiag.py` → comparación
a 40 semillas sólo si hay cola pesada y relevo (o como prueba explícita de la predicción). Candidatos en curso: POPGym
`VelocityOnlyCartPole` tope largo (`popgym_vocp_l2000`) y `MultiarmedBandit` (`popgym_bandit`). Descartados con motivo: laberintos
POPGym (la propia librería avisa que se resuelven sin memoria), Battleship/MineSweeper (acciones 64-way), rl-tools (agotado), bsuite/T-maze (triviales).

## Campaña D (cluster SLURM, 128 hebras): LunarLander, el candidato a tercer entorno de efecto grande

- **Por qué** (2026-10-31, tras releer el mecanismo en `docs/notes/round4-survival.md`): el AOS gana donde recorta el operador
  destructivo `perturb_w` (0.5 → 0.12–0.24 de media) y lo vuelve a subir a ráfagas; eso exige progreso lento con cola pesada
  entre semillas. Lista revisada de candidatos de librería: **LunarLander** (Gymnasium Box2D; el episodio termina al chocar,
  recompensa con saltos discretos aterrizar +100 / chocar −100 → dos habilidades en serie; cola pesada conocida con NEAT) es
  el único con posibilidad real de efecto grande; **BipedalWalker** segundo, sólo si Box2D ya está y lunar muestra cola pesada;
  acrobot con recompensa dispersa = sondeo barato de expectativa baja (techo físico ~65 pasos); MountainCar descartado
  (política reactiva trivial con velocidad observada); bsuite cartpole_swingup descartado (misma fuerza ±10 N que nunca
  levantó el polo en `cartpole_su`); HigherLower = pequeño como rp4; rp5/rp6 sólo como robustez de rp4.
- **Entorno**: `lunar` (`src/env_lunar.cpp`, física `src/lunar_sim.cpp` sobre la misma fuente Box2D 2.3 de pybox2d), validado
  paso a paso contra Gymnasium (`docs/notes/lunar-port.md`: 12/12 episodios idénticos hasta redondeo float32). Fitness =
  retorno de la librería, `--episodes 4`, tope 1000 pasos.
- **Protocolo de fitness (decidido tras las sondas, `docs/notes/lunar-protocol.md`)**: con 4 episodios fijos la tarea se satura
  en 40 gens y las redes memorizan los terrenos (1–40 % de aterrizajes en episodios nuevos). Principal: `--episodes 8 --reseed
  --test-episodes 100` (8 episodios nuevos por generación + examen final de 100 episodios no vistos). Secundaria, crédito
  limpio: `--episodes 16 --test-episodes 100` (`OUT=runs_cluster/lunar_e16`). `lunar_wind` queda de reserva (static se estanca < 100).
- **Condiciones**: `static` vs `mw_rank_lin`, 40 semillas pareadas, 1000 gens, 4 CPUs por corrida = 80 tareas en un job array
  (`scripts_slurm_campaign.sh`, static primero para poder correr `analysis/rankdiag.py` y mirar la varianza entre semillas antes
  de que termine el array). Costo medido en mullo: 0.6–0.8 s/gen con episodios cortos; crece con la duración de los episodios.
- **Éxito preregistrado**: n = 40, p < 0.01, A12 ≥ 0.65, brecha media ≥ 40 puntos de retorno **tanto en la fitness de
  entrenamiento como en el examen de generalización** (`generalization.txt`), y fracción de semillas que aterrizan (≥ 200). Si `static` ya aterriza en casi todas las semillas a 300 gens (fácil) o en ninguna a 1000 (muy
  difícil), decirlo antes de interpretar la comparación.
- **Control** (si lunar gana): `static_tuned` con la política media del MW (`--probs`, condición ya prevista en el script).

## Campaña E (cluster SLURM, 128 hebras): MuJoCo InvertedDoublePendulum sin velocidades (añadido 2026-11-01)

Motivo: `lunar` y `lunar_wind` empatan (observación completa). El perfil donde el AOS paga (estado oculto difícil de inferir +
supervivencia sin tope cercano + progreso estático lento) lo cumple el gemelo de librería de `dpole_nv`: Gymnasium
`InvertedDoublePendulum-v5` con la máscara de posiciones de Ni et al. 2022 (`mjidp_p`). Puerto validado bit a bit
(`docs/notes/mjidp-port.md`). Diseño: `mjidp_p` y `mjidp` (control con observación completa), static vs mw_rank_lin, 40 semillas
pareadas, 5000 gens (0.1–0.5 s/gen, ~20 min por corrida: campaña barata; la estática sigue subiendo a 3000), protocolo dpole_nv (1 episodio fijo por semilla) + examen de 100 condiciones
iniciales nuevas. Éxito preregistrado: en `mjidp_p` p < 0.01, A12 ≥ 0.65, brecha creciente con las generaciones y cola sólo en el AOS;
en `mjidp` empate. Reportar la brecha a varios presupuestos (600, 1500, 3000, 5000 gens) como en rp4. Lanzada el 2026-11-01 16:43 **en mullo** (tmux `mjidp_e`, `OUT=runs_cluster/mjidp`, 160 corridas, 24 simultáneas × 4 hebras):
xi quedó instalado y validado pero sus nodos `batch` están drenados (Prolog error); el array allá se canceló.
**Relanzada 19:37 con `--max-hidden 512`** (`runs_cluster/mjidp_h512/`) al descubrir que el tope de 64 ocultas muerde (`docs/notes/hidden-cap.md`).

## Campaña F (xi, nodos GPU usados como CPU): ¿hasta dónde llega la brecha? (añadido 2026-11-01)

Pregunta del autor: en dpole_nv (272 → 437 pasos) y npcp1_l1000 (289 → 360) nadie resuelve la tarea y la brecha sigue creciendo
linealmente a 1500 gens; en dpole_nv 2 semillas AOS ya tocan el tope 1000. Diseño: mismos entornos, **5000 gens y tope 10 000**
(`dpole_nv --max-steps 10000`; `popgym_npcp1_l10000`), static vs mw_rank_lin, 40 semillas pareadas, 4 hebras por corrida.
Costo estimado: dpole_nv 2–4 h por corrida, npcp 6–12 h (el tiempo por generación crece con los pasos sobrevividos); con 96
núcleos (24 simultáneas) dpole_nv en una tarde, npcp en 1–2 días. Qué responde: asíntota o crecimiento sostenido de la brecha,
fracción de semillas que "resuelven" (≥ 10 000 pasos) por método, y si el tope 1000 estaba aplastando la cola del AOS como el
tope 200 aplastó npcp. Reportar la brecha a 600 / 1500 / 3000 / 5000 gens. Comandos en la cabecera de `scripts_slurm_campaign.sh`. **Relanzada 19:45 en xi con `--max-hidden 512`** tras descubrir el tope
de 64 ocultas (`docs/notes/hidden-cap.md`); la primera versión (con techo, ~3 h de cómputo) se canceló y borró.

## Reparto y orden

- mullo (sin colas): Campañas A y C, los sondeos (round 5) y **la Campaña D principal (lunar, lanzada 2026-10-31 20:22 en tmux
  `lunar`)**. Cluster 2 (SLURM, 128 hebras, sólo ejecución): segunda tanda de lunar (16 episodios fijos), control `static_tuned`
  de npcp σ 0.2 y Campaña B cuando exista.
- PC: implementación de B (`selector.cpp`), análisis de resultados (`analysis/exp4_analysis.py` como plantilla) y redacción.
- Ninguna campaña se lanza sin aprobación del autor; siempre un smoke test de 5 gens del binario del cluster antes del array.

## Escenarios de cierre

| A | B | terna y relato de la tesis |
|---|---|---|
| gana | cualquiera | dpole_nv + npcp largo (grandes) + rp4 (contraste); AOS con estado según B |
| no gana | gana | dpole_nv grande, npcp y rp4 pequeños; AOS con estado como segunda contribución |
| no gana | no gana | dpole_nv grande, npcp y rp4 pequeños; contribución = método `mw_rank_lin` + diagnóstico que predice dónde paga el AOS + resultado negativo del AOS con estado |
