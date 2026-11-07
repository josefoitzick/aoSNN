# Fase 0/1 — protocolo para congelar el fenotipo y correr NEAT clásico en los 4 robots (2026-11-07)

Decisiones del autor (7 nov): cuatro entornos ordenados por complejidad del cuerpo (doble péndulo → Hopper → Walker2d → Ant),
**mismos recursos y misma ventana en los cuatro**; normalización en todos; la ganancia puede ser por robot (calibración del
sensor) y se afina sobre NEAT clásico, nunca sobre el AOS. Si los robots comparten ventana y el péndulo no, el péndulo se descarta
(o queda como apéndice). Primero cerrar NEAT clásico; AOS después.

## Las tres palancas, en una frase cada una
- **Normalización** (`--obs-norm F --obs-norm-k 2`): por sensor, z = (x − media)/(2·sd), recorte a ±1, antes de la ganancia. Medida con
  episodios reales y congelada (como Salimans et al. 2017; Isaac Gym usa estadísticas en marcha y las congela al desplegar). Importa
  más en SNN que en ANN: una entrada bajo el umbral de corriente (~4) es un sensor apagado.
- **Ganancia** (`--i-max`): corriente que inyecta una desviación típica. Baja = red sorda; alta = saturación (techo). Depende del número
  de entradas (Ant 13 tolera 20, Hopper 5 tolera 120), por eso es por robot.
- **Ventana** (`--window`, `--max-spikes` escalado a 200 Hz): tiempo interno de la SNN por decisión = costo y resolución de la acción.
  Con entradas normalizadas, ventanas cortas rinden igual o mejor (Hopper 25 ms > 100 ms).

## Orden de la fase 0 (sondas static, 10 semillas, 150 gens; péndulo 300)
1. **Ventana común** (`runs_cluster/W_*` en xi): la más corta que conserve ≥ 90 % de la curva reservada a g100 (g300 péndulo) en los cuatro.
   Lecturas 7 nov: Hopper 50 ms 120 %, 25 ms 131 %; Walker 50 ms 99 %, 25 ms 92 %; péndulo sin normalizar falla bajo 200 (76 % / 57 %),
   normalizado g60 a 100 ms = techo (40 s); Ant pendiente a g100. Candidata: **50 ms**.
2. **Ganancia a la ventana común**: confirmar la candidata (Hopper 120, Walker 60, Ant 20, péndulo 20/40 normalizado) con dos vecinos;
   medir de paso una ganancia común (20) en Hopper y Walker: si cuesta < ~15 %, uniforme.
3. **Normalización de punto fijo**: remedir con los 10 campeones del paso 2 (`--eval-genome --dump-obs`, 30 episodios c/u); si ninguna sd
   cambia > 25 % (ni media > 0.5 sd) se congela la actual; si no, adoptar la nueva y repetir el paso 2 sólo para ese robot. **Máximo una
   repetición.** Nunca calibrar con campeones del AOS. Variante "pura" (pendiente de decidir): v0 desde la población inicial aleatoria
   (requiere flag nuevo `--calib-obs`).
4. **Preregistro**: tabla por robot (ventana, ganancia, archivo de calibración e historial, presupuesto) y campaña static 40 semillas
   (600 gens robots, 1500 péndulo) con `--keep-checkpoints`; mismas semillas para los brazos AOS posteriores.

## Fase 1 (NEAT clásico, 40 semillas, 4 robots): tres brazos estáticos
`static` (tasas clásicas), `uniform` (1/11), `static_optuna` (tasas fijas optimizadas con Optuna sobre NEAT clásico en el péndulo, una
sola configuración para los cuatro). Son los dos casos del profesor + referencia. Fase 2: AOS partiendo de cada prior, comparado contra
el estático de su prior. Riesgo anotado: el MW multiplicativo se queda cerca del prior cuando el crédito no distingue operadores
(MuJoCo perturb_w fijo en 0.5; en dpole lo recorta a 0.12) → sonda barata `mw_rank_lin_uni` en el péndulo antes de la fase 2 (¿sale de 1/11?).

## Literatura para la sección de fenotipo
Engstrom et al. 2020 (Implementation Matters), Huang et al. 2022 (37 details of PPO), Salimans et al. 2017 (ES, normalización fija),
Such et al. 2017 (Deep GA), Tang/Kumar/Michmizos CoRL 2020 (PopSAN: SNN en Hopper/Walker/Ant/Cheetah, codificación por población =
trabajo futuro), Bohte et al. 2002, Izhikevich 2003; legged_gym (escalas fijas por magnitud).

## Giro 2026-11-07 18:00 — ventana = periodo de control de la librería (tiempo real); se elige el LECTOR, no la ventana
Decisión del autor: no buscar "la mejor ventana"; la red corre en tiempo real (1 ms de red por 1 ms de robot, mismo cómputo neuronal
por segundo de mundo en los 4) y el robot lee la salida cada periodo de control de Gymnasium: Hopper/Walker2d 8 ms, Ant/doble péndulo 50 ms.
Lo que debe ser único en los 4 es el lector (decodificador) y su tau. Criterio: UN lector = el de mejor suma normalizada en los 4 robots.
Flag nuevo `--decode-tau T` (traza con tau fijo, normalizada por 200 Hz·tau; 0 = histórico tau = ventana). Sonda en mullo (todo el
servidor, 180 corridas, `scripts_decode_probe.sh`, `runs_cluster/D_<robot>_<lector>/`): count / trace τ50 / membrane / latency × 4 robots
(+ trace τ20/τ100 en Hopper), static, 10 semillas, 150 gens (péndulo 300), normalizado, ganancias vigentes (idp 20, hopper 120, walker 60,
ant 20). Las sondas de ventana de xi (W_*) quedan como ablación "acelerada". Taxonomía de lectores para el paper: conteo (Adrian), latencia
(Thorpe), rank-order, vector de población (Georgopoulos), tren filtrado / integrador con fuga (Gerstner; SuperSpike, LSNN, Lava), membrana
no pulsante (PopSAN).
