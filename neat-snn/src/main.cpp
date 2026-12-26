#include <CLI/CLI.hpp>
#include <algorithm>
#include <fstream>
#include <cstdio>
#include <iostream>
#include <numeric>
#include <vector>
#include "neat/config.hpp"
#include "neat/environment.hpp"
#include "neat/population.hpp"

int main(int argc, char** argv) {
    neat::Config cfg;
    std::string env_name = "cartpole";
    bool all_types = false, feedforward = false, quiet = false, no_split = false, reseed = false, no_init_static = false;
    int max_steps = 1000;
    double pole2_half = 0.05;
    std::string eval_genome; int eval_episodes = 100; unsigned long eval_seed = 999; std::string trace_file; std::string dump_obs;

    CLI::App app{"NEAT sobre SNN de Izhikevich con selección de operadores"};
    app.add_option("--env", env_name, "cartpole | cartpole_nv | dpole | dpole_nv[_n<d>][_g<F>][_a<d>][_gruau] | pendulum | acrobot | acrobot_nv | acrobot_bal | acrobot_bal_nv | cartpole_su | cartpole_su_nv | cartpole_sb | cartpole_sb_nv | pendulum_sb | memory | memory_long | memory_sparse | popgym_rp4 | popgym_rp5 | popgym_rp6 | popgym_rp8 | popgym_pcp | popgym_vocp | popgym_vocp_l<L> | popgym_bandit | popgym_npcp | popgym_npcp_med | popgym_npcp_hard | popgym_npcp<s10>_l<L> | bsuite_mem<L>[b<B>] | tmaze<N> | lunar | lunar_p | lunar_v [_wind] | pendulum_p | pendulum_np | mjidp | mjidp_p [_fs<k>] | mjhopper | mjhopper_p [_h0] [_fs<k>] | mjwalker | mjwalker_p [_h0] [_fs<k>] [_rn<k>: ruido k/1000] | mjant | mjant_p | mjant_c [_h0] [_fs<k>] [_rn<k>: ruido k/100] | mjip | mjip_p | mjswimmer | mjswimmer_p | mjhalfcheetah | mjhalfcheetah_p | mjreacher | mjreacher_p [_fs<k>] [_rn<k>: ruido de reset k/100] | mjpusher | mjpusher_p [_fs<k>] | dmc_cartpole_{swingup,swingup_sparse,balance,balance_sparse} | dmc_pointmass_{easy,hard} | dmc_reacher_{easy,hard} | dmc_ballincup_catch [_p]")->capture_default_str();
    app.add_option("--gens", cfg.generations, "generaciones")->capture_default_str();
    app.add_option("--pop", cfg.pop_size, "tamaño de población")->capture_default_str();
    app.add_option("--max-hidden", cfg.max_hidden, "tope de neuronas ocultas por genoma (add_node deja de aplicarse al llegar; 64 muerde hacia la gen 1100-1300 en dpole_nv/npcp con AOS y en mjidp)")->capture_default_str();
    app.add_option("--seed", cfg.seed, "semilla")->capture_default_str();
    app.add_option("--selector", cfg.selector, "static | uniform | mw | pm | ap | ucb | frrmab | aucmab | faucmab | dyts | recpm | mwctx | qmix | freno | timon | mwg | sa | ppm | forma | q | sarsa (Q-learning y SARSA de libro, hijo por hijo; usan --rl-alpha, --rl-gamma y --rl-eps)")->capture_default_str();
    app.add_option("--ctx", cfg.ctx_edges, "cuantiles del rango del padre que separan los contextos del AOS con estado (p.ej. 0.5,0.9)")->delimiter(',');
    app.add_option("--probs", cfg.static_probs, "11 tasas estáticas separadas por coma (reemplazan las del portafolio)")->delimiter(',');
    app.add_option("--aos-window", cfg.aos_window, "ventana: recompensas por operador (pm, ap, mw, ucb) o últimas W aplicaciones en total (frrmab, faucmab)")->capture_default_str();
    app.add_option("--pmin", cfg.aos_pmin, "probabilidad mínima por operador (AOS)")->capture_default_str();
    app.add_option("--beta", cfg.aos_beta, "tasa de persecución (AP)")->capture_default_str();
    app.add_option("--ucb-c", cfg.aos_ucb_c, "exploración UCB")->capture_default_str();
    app.add_option("--lineage", cfg.lineage_depth, "profundidad del crédito por linaje (0 = off)")->capture_default_str();
    app.add_option("--gamma", cfg.lineage_gamma, "descuento del crédito por linaje")->capture_default_str();
    app.add_option("--decay", cfg.aos_decay, "D: decaimiento por rango (frrmab, aucmab, faucmab)")->capture_default_str();
    app.add_option("--recpm-gamma", cfg.aos_recpm_gamma, "descuento de la ecuación de Bellman (recpm)")->capture_default_str();
    app.add_option("--ppm-temp", cfg.ppm_temp, "ppm: 0 = reparto proporcional a la tasa de éxito; >0 = pesos exp((tasa/media - 1)/temp)")->capture_default_str();
    app.add_option("--ppm-k", cfg.ppm_k, "ppm: encogimiento de la tasa de éxito hacia la media (aplicaciones equivalentes)")->capture_default_str();
    app.add_option("--delay", cfg.credit_delay, "pardelay: generaciones hasta juzgar al hijo (¿algún descendiente en el cuartil superior?)")->capture_default_str();
    app.add_option("--max-evals", cfg.max_evals, "termina al llegar a N evaluaciones (0 = sólo --gens)")->capture_default_str();
    app.add_option("--ts-cap", cfg.aos_ts_cap, "C de dyts: tope de alfa + beta (memoria)")->capture_default_str();
    app.add_option("--eta", cfg.aos_eta, "sensibilidad del selector mw")->capture_default_str();
    app.add_option("--rl-period", cfg.rl_period, "qmix: generaciones por decisión (0 = automático, ~500 hijos)")->capture_default_str();
    app.add_option("--rl-alpha", cfg.rl_alpha, "qmix: tasa de aprendizaje de Q")->capture_default_str();
    app.add_option("--rl-gamma", cfg.rl_gamma, "qmix: descuento (0 = bandido contextual)")->capture_default_str();
    app.add_option("--rl-eps", cfg.rl_eps, "qmix: exploración epsilon-greedy")->capture_default_str();
    app.add_option("--rl-delta", cfg.rl_delta, "qmix: paso de la inclinación por grupo (log)")->capture_default_str();
    app.add_option("--rl-state", cfg.rl_state, "qmix: full | none")->capture_default_str();
    app.add_option("--brake-period", cfg.brake_period, "freno/timon: generaciones por ventana (0 = automático, ~1000 hijos)")->capture_default_str();
    app.add_option("--brake-grow", cfg.brake_grow, "freno/timon: crecimiento relativo del tamaño medio que dispara el freno")->capture_default_str();
    app.add_option("--brake-delta", cfg.brake_delta, "freno/timon: paso de la inclinación de add_* (log)")->capture_default_str();
    app.add_option("--brake-release", cfg.brake_release, "freno/timon: ventanas sin récord antes de soltar un paso")->capture_default_str();
    app.add_option("--sa-state", cfg.sa_state, "sa: none | full")->check(CLI::IsMember({"none", "full"}))->capture_default_str();
    app.add_option("--sa-rate", cfg.sa_rate, "sa: probabilidad de que un hijo cambie un parámetro de su política")->capture_default_str();
    app.add_option("--sa-sigma", cfg.sa_sigma, "sa: desviación del cambio")->capture_default_str();
    app.add_option("--lineage-mode", cfg.lineage_mode, "crédito por linaje: raw | centered")->check(CLI::IsMember({"raw", "centered"}))->capture_default_str();
    app.add_option("--critic", cfg.critic_file, "crítico entrenado fuera de línea (estado + mezcla -> progreso); la mezcla se corrige en cada punto de sonda");
    app.add_option("--critic-alpha", cfg.critic_alpha, "crítico: fracción del paso hacia la mezcla recomendada")->capture_default_str();
    app.add_option("--critic-margin", cfg.critic_margin, "crítico: ganancia predicha mínima para mover la mezcla")->capture_default_str();
    app.add_option("--critic-early", cfg.critic_early, "crítico: generación de una decisión temprana extra, antes de la primera sonda (0 = no)")->capture_default_str();
    app.add_option("--critic-early-alpha", cfg.critic_early_alpha, "crítico: fracción del paso en la decisión temprana")->capture_default_str();
    app.add_option("--policy", cfg.policy_file, "política con estado aprendida fuera (tabla o red chica): corrige la mezcla en cada punto de sonda y registra politica.csv");
    app.add_option("--policy-eps", cfg.policy_eps, "política: probabilidad de acción al azar (< 0 = la del archivo)")->capture_default_str();
    app.add_option("--islands", cfg.islands, "subpoblaciones aisladas, cada una con su mezcla (1 = sin islas)")->capture_default_str();
    app.add_option("--island-mode", cfg.island_mode, "none | free | lambda")->check(CLI::IsMember({"none", "free", "lambda"}))->capture_default_str();
    app.add_option("--island-window", cfg.island_window, "generaciones por comparación entre islas (0 = automático)")->capture_default_str();
    app.add_option("--island-t", cfg.island_t, "evidencia mínima (|t| de la pendiente) para cambiar la mezcla")->capture_default_str();
    app.add_option("--island-sigma", cfg.island_sigma, "islas free: desviación del cambio de los logits")->capture_default_str();
    app.add_option("--island-h", cfg.island_h, "islas lambda: media separación entre las dos islas")->capture_default_str();
    app.add_option("--island-step", cfg.island_step, "islas lambda: paso de lambda_c")->capture_default_str();
    app.add_option("--credit", cfg.credit, "raw | rank | champ (mejora sobre el campeón de la especie reevaluado) | par (hijo vs su padre reevaluado en los mismos episodios; neutros fuera; éxito 0/1) | pardelay (par, pero el éxito es tener un descendiente en el cuartil superior --delay generaciones después)")->capture_default_str();
    app.add_option("--crossover", cfg.crossover_prob, "probabilidad de cruce")->capture_default_str();
    app.add_option("--out", cfg.out_dir, "directorio de salida")->capture_default_str();
    app.add_option("--threads", cfg.threads, "hilos OpenMP (0 = todos)")->capture_default_str();
    app.add_option("--episodes", cfg.episodes_per_eval, "episodios por evaluación")->capture_default_str();
    app.add_option("--test-episodes", cfg.test_episodes, "al final, evaluar el mejor genoma en N episodios nuevos (generalization.txt)")->capture_default_str();
    app.add_option("--test-every", cfg.test_every, "cada K gens, evaluar al mejor de la gen y al mejor histórico en episodios reservados (test.csv)")->capture_default_str();
    app.add_option("--probe-episodes", cfg.probe_episodes, "episodios reservados de --test-every")->capture_default_str();
    app.add_option("--reeval-top", cfg.reeval_top, "al final, reevaluar a los K mejores (+ mejor histórico) en episodios nuevos y elegir campeón (generalization_reeval.txt)")->capture_default_str();
    app.add_option("--reeval-episodes", cfg.reeval_episodes, "episodios de la reevaluación de --reeval-top")->capture_default_str();
    app.add_option("--max-steps", max_steps, "pasos máximos (familia cartpole)")->capture_default_str();
    app.add_option("--pole2", pole2_half, "media longitud del 2º poste (dpole; 0.05 clásico, 0.1 difícil)")->capture_default_str();
    app.add_option("--window", cfg.window_ms, "ms de SNN por paso del entorno")->capture_default_str();
    app.add_option("--max-spikes", cfg.max_spikes, "spikes por ventana = tasa 1.0")->capture_default_str();
    app.add_option("--fine-rate", cfg.fine_rate, "añade el operador perturb_w_fine con esta tasa estática (restada a perturb_w); 0 = portafolio clásico de 11")->capture_default_str();
    app.add_option("--portfolio", cfg.portfolio, "clasico (11 operadores) | v2 (6: afinar, sacudir, recablear, crecer, podar, neuronas) | archivo con una línea por operador (formato en operators.hpp)")->capture_default_str();
    app.add_flag("--op-mask", cfg.op_mask, "sortea sólo entre los operadores que el hijo puede recibir; AP deja de perseguir uno que nadie puede recibir");
    app.add_option("--forma-modo", cfg.forma_modo, "forma: efectos (tabla operador -> neuronas y conexiones que pone) | q (Q-learning tabular de un paso) | mantiene (la mezcla más parecida a la de partida que lleva la red al tamaño pedido) | rivales publicados: sharpneat (la regla actual de SharpNEAT; el techo es --forma-c-obj veces las conexiones iniciales) e individuo (Kennedy y Giraud-Carrier, 1999)")->check(CLI::IsMember({"efectos", "q", "mantiene", "sharpneat", "individuo"}))->capture_default_str();
    app.add_option("--forma-n-obj", cfg.forma_n_obj, "forma, modo mantiene: neuronas pedidas, en veces las iniciales")->capture_default_str();
    app.add_option("--forma-c-obj", cfg.forma_c_obj, "forma, modo mantiene: conexiones pedidas, en veces las de la red inicial completa")->capture_default_str();
    app.add_option("--forma-paso", cfg.forma_paso, "forma, modo mantiene: fracción de lo que falta que se corrige por generación")->check(CLI::Range(0.0, 1.0))->capture_default_str();
    app.add_option("--forma-tabla", cfg.forma_tabla, "forma, modo mantiene: aprende | mano (ablación: lo que cada operador le hace al tamaño va escrito y no se aprende)")->check(CLI::IsMember({"aprende", "mano"}))->capture_default_str();
    app.add_option("--talla", cfg.talla, "cuida el tamaño en la selección: al elegir padres resta talla * desvío del fitness * duplicaciones de distancia al tamaño de --forma-n-obj y --forma-c-obj (0 = off)")->check(CLI::Range(0.0, 1000.0))->capture_default_str();
    app.add_option("--premio-talla", cfg.premio_talla, "cuida el tamaño en el premio del AOS: resta premio-talla * duplicaciones que el hijo se alejó del tamaño de --forma-n-obj y --forma-c-obj respecto de su padre; si se acercó, suma (0 = off)")->check(CLI::Range(0.0, 1000.0))->capture_default_str();
    app.add_option("--premio-sana", cfg.premio_sana, "la red sana en el premio del AOS (ap, pm, mw, q, sarsa): suma premio-sana * lo que el operador bajó el daño de la red del hijo; daño = sensores sueltos + neuronas que sobran (0 = off)")->check(CLI::Range(0.0, 1000.0))->capture_default_str();
    app.add_option("--premio", cfg.premio, "con --premio-sana: siempre = se suma al premio de siempre | solo-sana = el premio es sólo eso")->check(CLI::IsMember({"siempre", "solo-sana"}))->capture_default_str();
    app.add_option("--sana-sensor", cfg.sana_sensor, "sensor suelto: directo = sin ninguna conexión encendida y con peso a una neurona de salida | camino = sin ningún camino de ésas hasta una")->check(CLI::IsMember({"directo", "camino"}))->capture_default_str();
    app.add_option("--sana-cuota", cfg.sana_cuota, "sobran las neuronas que pasan de la parte entera de (1 + cuota) * las iniciales")->check(CLI::Range(0.0, 1000.0))->capture_default_str();
    app.add_option("--q-estado", cfg.q_estado, "q y sarsa, casillas de la tabla: tamano (9, lo de siempre) | sana (4: 2 * hay algún sensor suelto + sobran neuronas) | nada (una sola)")->check(CLI::IsMember({"tamano", "sana", "nada"}))->capture_default_str();
    app.add_option("--q-reparto", cfg.q_reparto, "q y sarsa: egreedy (lo de siempre, con --rl-eps) | softmax (proporcional a exp(Q / --q-temp) entre los operadores que el hijo puede recibir)")->check(CLI::IsMember({"egreedy", "softmax"}))->capture_default_str();
    app.add_option("--q-temp", cfg.q_temp, "q y sarsa: temperatura del reparto softmax, que la exige")->check(CLI::Range(0.0, 1000.0))->capture_default_str();
    app.add_option("--forma-n", cfg.forma_n_hi, "forma: la red está inflada sobre estas veces las neuronas iniciales")->capture_default_str();
    app.add_option("--forma-n-lo", cfg.forma_n_lo, "forma: además se le pide a la red un mínimo de neuronas, en veces las iniciales (tamaño a pedido); 0 = sin mínimo")->capture_default_str();
    app.add_flag("--forma-hijo", cfg.forma_hijo, "forma: elige el operador que más acerca entre los que ese hijo puede recibir (con --op-mask)");
    app.add_option("--forma-c-lo", cfg.forma_c_lo, "forma: la red está pelada bajo estas veces las conexiones de la red inicial completa")->capture_default_str();
    app.add_option("--forma-c-hi", cfg.forma_c_hi, "forma: la red está sobrecargada sobre estas veces las conexiones de la red inicial completa")->capture_default_str();
    app.add_option("--forma-eps", cfg.forma_eps, "forma: fuera de forma, fracción de los hijos que sigue la mezcla de partida (sin los operadores que alejan)")->check(CLI::Range(0.0, 1.0))->capture_default_str();
    app.add_option("--forma-explora", cfg.forma_explora, "forma, modo q: fuera de forma, fracción de los hijos que prueba un operador al azar")->check(CLI::Range(0.0, 1.0))->capture_default_str();
    app.add_option("--forma-alpha", cfg.forma_alpha, "forma: paso mínimo de los promedios de la tabla")->check(CLI::Range(0.0, 1.0))->capture_default_str();
    app.add_option("--init-conn", cfg.init_conn, "red inicial: 1 = completa (histórico); entre 0 y 1 = cada par entrada-salida con esa probabilidad; 0 = una entrada al azar conectada a todas las salidas")->check(CLI::Range(0.0, 1.0))->capture_default_str();
    app.add_flag("--init-exacta", cfg.init_exacta, "con --init-conn entre 0 y 1: cada red parte con exactamente esa parte de las conexiones, sorteadas, y no con un sorteo por par");
    app.add_option("--tie-rule", cfg.tie_rule, "cruce entre padres con el mismo fitness: suma = hereda la estructura de los dos (histórico) | chica = sólo la de la red con menos conexiones (código original de NEAT)")->check(CLI::IsMember({"suma", "chica"}))->capture_default_str();
    app.add_option("--motor-copias", cfg.motor_copias, "cada neurona de salida existe k veces y la orden de su canal es el promedio de las copias (1 = como siempre); con --eval-genome hay que dar el mismo k con que evolucionó la red")->check(CLI::Range(1, 64))->capture_default_str();
    app.add_flag("--sensor-atado", cfg.sensor_atado, "ningún operador ni cruce puede dejar a un sensor sin su última conexión directa encendida a una neurona de salida");
    app.add_option("--opprobe", cfg.opprobe_menu, "no evoluciona: aplica cada operador de este archivo a los padres de la población de --opprobe-ckpt y escribe cuánto cambia cada hijo");
    app.add_option("--opprobe-ckpt", cfg.opprobe_ckpt, "punto de control de la población para --opprobe");
    app.add_option("--opprobe-out", cfg.opprobe_out, "archivo CSV de salida de --opprobe");
    app.add_option("--opprobe-children", cfg.opprobe_children, "hijos por operador en --opprobe")->capture_default_str();
    app.add_option("--opprobe-episodes", cfg.opprobe_episodes, "episodios por individuo en --opprobe")->capture_default_str();
    app.add_option("--prune-fallback", cfg.prune_fallback, "v2, podar: 1 = sin peso muerto borra la conexión más débil (F4); 0 = no se aplica")->capture_default_str();
    app.add_option("--prune-frac", cfg.prune_frac, "v2, podar: umbral de magnitud como fracción de w_max")->capture_default_str();
    app.add_option("--fine-sigma", cfg.fine_sigma, "σ del operador perturb_w_fine")->capture_default_str();
    app.add_option("--i-max", cfg.i_max, "corriente inyectada por observación normalizada 1.0 (ganancia de entrada)")->capture_default_str();
    app.add_option("--encoder", cfg.encoder, "codificador de entrada: current (corriente constante, histórico) | poisson (spikes con prob. |z|·i_max/100 por ms) | population (pop_n neuronas por variable, campos gaussianos)")->check(CLI::IsMember({"current", "poisson", "population"}))->capture_default_str();
    app.add_option("--pop-n", cfg.pop_n, "encoder=population: neuronas por variable de entrada")->capture_default_str();
    app.add_option("--decode-tau", cfg.decode_tau, "trace: tau en ms (0 = ventana); con tau la traza se normaliza por 200 Hz * tau")->capture_default_str();
    app.add_option("--neuronas", cfg.neuronas, "pulsos (Izhikevich, lo de siempre) | tasa (la misma red con neuronas de tasa, sin pulsos)")->check(CLI::IsMember({"pulsos", "tasa"}))->capture_default_str();
    app.add_option("--tasa-gan", cfg.tasa_gan, "ganancia de las neuronas de tasa")->capture_default_str();
    app.add_option("--decode", cfg.decode, "decodificación de salida: count | trace | membrane | latency")->check(CLI::IsMember({"count", "trace", "membrane", "latency"}))->capture_default_str();
    app.add_option("--compat", cfg.compat_threshold, "umbral de compatibilidad")->capture_default_str();
    app.add_option("--target-species", cfg.target_species, "ajuste dinámico del umbral (0 = fijo)")->capture_default_str();
    app.add_option("--stagnation", cfg.stagnation_gens, "generaciones de estancamiento")->capture_default_str();
    app.add_flag("--all-types", all_types, "usar los 25 tipos de Izhikevich");
    app.add_flag("--feedforward", feedforward, "prohibir recurrencia");
    app.add_flag("--no-split", no_split, "una neurona de entrada por observación");
    app.add_flag("--quiet", quiet, "sin salida por consola");
    app.add_flag("--reseed", reseed, "condiciones iniciales nuevas cada generación");
    app.add_flag("--extreme", cfg.aos_extreme, "crédito por valor extremo (máximo de la ventana)");
    app.add_flag("--credit-nox", cfg.credit_nox, "sólo hijos sin cruce dan crédito");
    app.add_option("--size-penalty", cfg.size_penalty, "crédito consciente del tamaño: resta lambda * crecimiento relativo a los hijos que no mejoran el rango (0 = off)")->capture_default_str();
    app.add_flag("--no-init-static", no_init_static, "AOS arranca uniforme en vez de en la distribución estática");
    app.add_option("--prior", cfg.aos_prior, "prior del AOS: static (tasas del portafolio) | uniform (1/n, caso 1)")->check(CLI::IsMember({"static", "uniform"}))->capture_default_str();
    app.add_option("--checkpoint-every", cfg.checkpoint_every, "cada K gens guarda <out>/checkpoint.txt con todo el estado; relanzar con el mismo comando reanuda (0 = off)")->capture_default_str();
    app.add_flag("--keep-checkpoints", cfg.keep_checkpoints, "conserva una copia por punto de control en <out>/ckpt/gen_NNNNN.txt (evoviz)");
    app.add_flag("--adopt", cfg.adopt, "continúa el checkpoint.txt de otra corrida con otro método de selección: parte de cero con --probs y examina aparte al campeón posterior al cambio (*_post.txt)");
    app.add_option("--eval-genome", eval_genome, "no evoluciona: reevalúa un best_genome.txt en episodios nuevos y sale");
    app.add_option("--eval-episodes", eval_episodes, "episodios para --eval-genome")->capture_default_str();
    app.add_option("--eval-seed", eval_seed, "semilla base de los episodios de --eval-genome")->capture_default_str();
    app.add_option("--obs-norm", cfg.obs_norm_file, "normalización por variable: archivo de --dump-obs (líneas 'n suma suma2', sumables entre campeones); z = (x-media)/(k*sd)");
    app.add_option("--obs-norm-k", cfg.obs_norm_k, "k de --obs-norm: ±k sd llenan el rango de corriente")->capture_default_str();
    app.add_option("--dump-obs", dump_obs, "con --eval-genome: escribe por variable de entrada 'n suma suma2' (calibración de --obs-norm)");
    app.add_option("--trace", trace_file, "con --eval-genome: escribe el primer episodio paso a paso (JSON) para visualizar");
    CLI11_PARSE(app, argc, argv);

    cfg.recurrent = !feedforward;
    cfg.split_inputs = !no_split;
    cfg.verbose = !quiet;
    cfg.reseed_each_gen = reseed;
    cfg.aos_init_static = !no_init_static;
    if (all_types) {
        cfg.neuron_types.clear();
        for (int t = 0; t <= static_cast<int>(NeuronType::INHIBITION_INDUCED_BURSTING); t++)
            cfg.neuron_types.push_back(static_cast<NeuronType>(t));
    }

    std::unique_ptr<neat::Environment> env = neat::makeEnvironmentByName(env_name, max_steps, pole2_half);
    if (!quiet)
        std::cout << "env=" << env->name() << " selector=" << cfg.selector << " pop=" << cfg.pop_size
                  << " gens=" << cfg.generations << " seed=" << cfg.seed << " out=" << cfg.out_dir << "\n";

    neat::loadObsNorm(cfg);
    std::vector<std::array<double, 3>> obs_acc;
    if (!dump_obs.empty()) neat::g_obs_stats = &obs_acc;
    if (!eval_genome.empty()) {   // generalización: fitness del genoma guardado en episodios no vistos (semillas eval_seed+k)
        neat::Genome g = neat::readGenomeText(eval_genome);
        if (const int pide = neat::SnnController::outputNeuronsFor(env->numOutputs(), cfg); g.numOutputs() != pide)
            throw std::runtime_error(eval_genome + " tiene " + std::to_string(g.numOutputs()) + " neuronas de salida y se piden " + std::to_string(pide) + ": revisar --motor-copias");
        std::vector<double> r(eval_episodes);
        for (int k = 0; k < eval_episodes; k++) {
            Network net = neat::buildNetwork(g, cfg);   // Network es del simulador (namespace global)
            std::vector<std::vector<double>> tr;
            if (!trace_file.empty() && k == 0) neat::g_trace = &tr;
            r[k] = env->evaluate(net, cfg, 0x5EED0000ull + eval_seed * 1000003ull + k, nullptr);
            if (neat::g_trace) {
                neat::g_trace = nullptr;
                std::ofstream tf(trace_file);
                tf.precision(10); tf << "{\"env\":\"" << env->name() << "\",\"model\":\"" << neat::g_trace_meta.model << "\",\"dt\":" << neat::g_trace_meta.dt << ",\"genome\":\"" << eval_genome << "\",\"fitness\":" << r[k] << ",\"steps\":" << tr.size() << ",\"states\":[";
                for (size_t i = 0; i < tr.size(); i++) { tf << (i ? "," : "") << "["; for (size_t j = 0; j < tr[i].size(); j++) tf << (j ? "," : "") << tr[i][j]; tf << "]"; }
                tf << "]}\n";
            }
        }
        if (!dump_obs.empty()) {
            neat::g_obs_stats = nullptr;
            std::ofstream df(dump_obs); df.precision(17);
            for (auto& a : obs_acc) df << a[0] << " " << a[1] << " " << a[2] << "\n";
        }
        std::sort(r.begin(), r.end());
        double mean = std::accumulate(r.begin(), r.end(), 0.0) / eval_episodes;
        int above = static_cast<int>(std::count_if(r.begin(), r.end(), [&](double v) { return v >= env->solvedThreshold(); }));
        std::printf("eval %s en %s: %d episodios nuevos; media %.2f mediana %.2f min %.2f max %.2f; >= %.0f (umbral resuelto): %d/%d\n",
                    eval_genome.c_str(), env->name().c_str(), eval_episodes, mean, r[eval_episodes / 2], r.front(), r.back(),
                    env->solvedThreshold(), above, eval_episodes);
        return 0;
    }

    neat::Population pop(cfg, std::move(env));
    if (!cfg.opprobe_menu.empty()) { pop.probeOperators(); return 0; }
    pop.run();
    return 0;
}
