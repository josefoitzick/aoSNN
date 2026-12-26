#pragma once
#include <string>
#include <vector>
#include "core/neuron.hpp"

namespace neat {

// Toda la configuración de NEAT-SNN en un solo lugar. Los valores por defecto
// son deliberadamente "no afinados": el punto de la tesis es que no existen
// tasas canónicas para operadores sobre SNN.
struct Config {
    // ---- Población / evolución ----
    int    pop_size            = 150;
    int    generations         = 100;
    unsigned long seed         = 1;
    double crossover_prob      = 0.75;   // prob. de que el hijo nazca de dos padres
    double survival_fraction   = 0.3;    // fracción de cada especie que puede reproducirse
    int    elitism_min_size    = 5;      // especies >= este tamaño conservan su campeón intacto
    int    stagnation_gens     = 15;     // especies sin mejora durante N gens se eliminan
    double interspecies_prob   = 0.01;   // prob. de cruce entre especies

    // ---- Especiación ----
    double compat_excess       = 1.0;    // c1
    double compat_disjoint     = 1.0;    // c2
    double compat_weight       = 0.4;    // c3 (sobre peso con signo)
    double compat_neuron       = 0.5;    // c4: fracción de neuronas comunes con tipo distinto
    double compat_threshold    = 3.0;
    int    target_species      = 10;     // 0 = umbral fijo; >0 ajusta el umbral dinámicamente (NEAT original)
    double compat_adjust_step  = 0.1;

    // ---- Topología ----
    double init_conn           = 1.0;    // red inicial: 1 = entradas x salidas completa; (0,1) = cada par con esa probabilidad; 0 = una entrada a todas las salidas
    bool   init_exacta         = false;  // con init_conn entre 0 y 1: exactamente esa parte de los pares, sorteados sin repetir (en cada red, otro sorteo)
    std::string tie_rule       = "suma"; // cruce entre padres con el mismo fitness: suma = genes disjuntos y excedentes de los dos (histórico); chica = sólo los de la red con menos conexiones (código original de NEAT)
    int    motor_copias        = 1;      // cada neurona de salida existe esta cantidad de veces y la orden de su canal es el promedio de las copias (metodología, sección 61); 1 = como siempre
    bool   sensor_atado        = false;  // ningún operador ni cruce puede dejar a un sensor sin su última conexión directa encendida a una neurona de salida (metodología, sección 61)
    bool   recurrent           = true;   // la SNN tiene memoria de membrana; permitir ciclos
    int    max_hidden          = 64;

    // ---- Rango de parámetros de genes ----
    double w_max               = 20.0;   // magnitud máxima de conductancia por spike
    double w_init_max          = 10.0;   // magnitud inicial uniforme en [0, w_init_max]
    double w_sigma             = 2.0;    // desviación de la perturbación gaussiana
    double perturb_fraction    = 0.9;    // fracción de conexiones tocadas por PerturbWeights
    double fine_rate           = 0.0;    // >0: añade el operador perturb_w_fine (12.º) con esta tasa estática, restada a perturb_w
    double fine_sigma          = 0.5;    // σ del ajuste fino (1 o 2 pesos)
    std::string portfolio      = "clasico"; // clasico (11 operadores) | v2 (6 operadores-estrategia) | ruta a un archivo (makeOperatorPortfolioFile)
    bool   op_mask             = false;  // sortear sólo entre los operadores que el hijo puede recibir (static, uniform, pm, ap, mw, ppm, forma)
    // forma (AOS con estado sobre la forma de la red): modo de la tabla, zona buena en veces la red inicial completa, fracción de hijos que fuera de forma sigue la
    // mezcla de partida, paso mínimo de los promedios y, en el modo q, fracción de hijos que prueba un operador al azar
    std::string forma_modo     = "efectos";
    double forma_n_hi          = 1.1, forma_c_lo = 0.8, forma_c_hi = 1.5, forma_n_lo = 0.0;
    bool   forma_hijo          = false;  // elegir el operador que más acerca entre los que ese hijo puede recibir
    double forma_eps           = 0.5, forma_alpha = 0.05, forma_explora = 0.01;
    double forma_n_obj         = 1.1, forma_c_obj = 1.0, forma_paso = 0.2;   // modo mantiene: tamaño pedido (veces la inicial) y fracción de lo que falta que se corrige por generación
    std::string forma_tabla    = "aprende";   // modo mantiene: aprende lo que cada operador le hace al tamaño, o «mano»: escrito de antemano (ablación)
    // Cuidar el tamaño en la selección y no en los operadores (rival del AOS con estado, metodología, sección 45): al elegir padres, el fitness lleva un castigo de
    // talla * desvío del fitness de la población * duplicaciones de distancia al tamaño pedido (forma_n_obj, forma_c_obj). Los campeones y los registros usan el fitness de siempre.
    double talla               = 0.0;    // 0 = sin castigo (histórico)
    // Cuidar el tamaño en el premio del AOS sin estado (rival del AOS con estado, metodología, sección 52): al premio de cada hijo se le resta premio_talla * las
    // duplicaciones que se alejó del tamaño pedido respecto de su padre más apto, sumando neuronas y conexiones (si se acercó, se le suma). El AOS sigue eligiendo sin mirar el
    // estado: sólo cambia lo que se premia. AP corta el premio en 0, como siempre.
    double premio_talla        = 0.0;    // 0 = premio de siempre (histórico)
    // La red sana como señal del AOS (metodología, sección 62). Daño de una red = sensores sueltos + neuronas que pasan de la parte entera de (1 + sana_cuota) * las iniciales.
    // Señal de un hijo = su daño justo antes del operador (después del cruce) menos el de justo después: positiva si el operador arregló la red. El premio lleva además premio_sana * la
    // señal, o sólo eso con premio = solo-sana; los ancestros (lineage_depth) cobran sólo del premio de siempre. Sensor suelto: con «directo», el que no tiene ninguna conexión encendida
    // y con peso distinto de cero a una neurona de salida; con «camino», el que no llega a ninguna por conexiones así, pasando por donde sea.
    double premio_sana         = 0.0;    // 0 = premio de siempre (histórico)
    std::string premio         = "siempre", sana_sensor = "directo";
    double sana_cuota          = 0.25;
    // q y sarsa: casillas de la tabla (tamano = las 9 de siempre; sana = 2 * (hay algún sensor suelto) + (sobran neuronas); nada = una sola) y reparto de los hijos (egreedy = lo de
    // siempre; softmax = proporcional a exp(Q / q_temp) entre los que el hijo puede recibir). Con algo de esto cambiado, o con premio_sana > 0, la primera generación se sortea con
    // --probs, como en los demás AOS; sin eso q y sarsa ignoran --probs, como en R14 y R15.
    std::string q_estado       = "tamano", q_reparto = "egreedy";
    double q_temp              = 0.0;    // 0 = sin dar; softmax lo exige
    // Sonda de operadores (--opprobe): no evoluciona; aplica cada operador del archivo a los padres de la población de un punto de control
    std::string opprobe_menu, opprobe_ckpt, opprobe_out;
    int    opprobe_children    = 60;
    int    opprobe_episodes    = 8;
    bool   prune_fallback      = true;   // v2, podar: si no hay nada que podar borra la conexión más débil (false: el operador no se aplica)
    double prune_frac          = 0.05;   // v2, podar: borra conexiones con magnitud < prune_frac · w_max
    double p_excitatory        = 0.7;    // prob. de que una conexión nueva sea excitatoria
    double add_node_in_weight  = 10.0;   // peso pre->nuevo al dividir una conexión
    double i_offset_min        = -5.0;
    double i_offset_max        = 10.0;
    double i_offset_sigma      = 1.0;
    double tau_min             = 1.0;
    double tau_max             = 50.0;
    double tau_log_sigma       = 0.3;    // tau *= exp(N(0, sigma))
    bool   new_node_random_type = true;  // false = todas las neuronas nuevas son default_type
    NeuronType default_type    = NeuronType::REGULAR_SPIKING;
    // Tipos de Izhikevich permitidos para ChangeNeuronType / nodos nuevos.
    // Por defecto los 6 clásicos; los 25 son opción (--all-types).
    std::vector<NeuronType> neuron_types = {
        NeuronType::REGULAR_SPIKING, NeuronType::FAST_SPIKING,
        NeuronType::INTRINSICALLY_BURSTING, NeuronType::CHATTERING,
        NeuronType::LOW_THRESHOLD_SPIKING, NeuronType::RESONATOR };

    // ---- Controlador SNN (fenotipo en el entorno) ----
    double dt                  = 1.0;    // ms
    double window_ms           = 50.0;   // ms de simulación por paso del entorno
    double i_max               = 20.0;   // corriente máxima inyectada (obs normalizada 1.0)
    int    max_spikes          = 10;     // spikes en la ventana que equivalen a tasa 1.0
    double decode_tau          = 0.0;    // trace: constante de tiempo (ms); 0 = window_ms (histórico). Normaliza por max_rate*tau
    bool   split_inputs        = true;   // 2 neuronas por observación (parte + y parte -)
    // Codificador de entrada (--encoder): current = corriente constante proporcional al valor normalizado, retenida en la ventana
    // (2 neuronas por variable con split_inputs: lo histórico); poisson = cada ms la neurona de entrada dispara con probabilidad
    // |z| · i_max/100 (i_max 20 -> 200 Hz; realización congelada por episodio, semilla fija); population = pop_n neuronas por
    // variable con campos receptivos gaussianos en [-1,1] (centros equiespaciados, sigma = separación), corriente i_max·exp(-(z-c)²/2σ²)
    std::string encoder        = "current";
    int    pop_n               = 5;
    // Normalización por variable (--obs-norm): z = (x - media) / (k · sd) sobre la observación ya escalada a mano,
    // antes del recorte a [-1,1] y de la ganancia. Vacío = apagado (lo histórico).
    std::string obs_norm_file;
    double obs_norm_k          = 2.0;
    std::vector<double> obs_mean, obs_div;   // llenados al cargar obs_norm_file
    std::string decode         = "count"; // decodificación de salida: count (spikes/max_spikes), trace (conteo con traza
                                          // exponencial tau = window_ms, persiste entre decisiones), membrane (potencial medio
                                          // de la salida en la ventana, (v+65)/95), latency (1 - t_primer_spike/window)
    // Modelo de neurona (--neuronas): pulsos = Izhikevich, lo de siempre; tasa = la misma red con neuronas de tasa (include/neat/rate_net.hpp), con ganancia --tasa-gan
    std::string neuronas       = "pulsos";
    double tasa_gan            = 1.0;
    int    episodes_per_eval   = 1;      // episodios (semillas distintas) promediados por genoma
    bool   reseed_each_gen     = false;  // false: mismas condiciones iniciales toda la corrida (crédito limpio)
    int    test_episodes       = 0;      // >0: al final, evaluar el mejor genoma en N episodios nuevos (generalization.txt)
    int    test_every          = 0;      // >0: cada K gens, evaluar al mejor de la generación y al mejor histórico en
                                         // probe_episodes episodios reservados (test.csv): curva de aprendizaje honesta
    int    probe_episodes      = 20;
    int    reeval_top          = 0;      // >0: al final, reevaluar a los K mejores de la última población (+ el mejor
                                         // histórico) en reeval_episodes episodios nuevos y elegir campeón por esa media
                                         // (best_genome_reeval.txt, generalization_reeval.txt); Such et al. 2017
    int    reeval_episodes     = 30;

    // ---- Selección de operadores ----
    std::string selector       = "static"; // static | uniform | pm | ap | ucb | mw | mwctx
    // Contexto del AOS con estado: cuantiles del rango del padre que separan las cubetas
    // (p.ej. {0.5, 0.9} -> 3 contextos: padre bajo la mediana, p50-p90, top 10 %). Vacío = sin contexto.
    std::vector<double> ctx_edges;
    std::vector<double> static_probs;      // si no está vacío, reemplaza las tasas estáticas del portafolio (--probs)
    int    max_operator_tries  = 3;      // reintentos si el operador elegido no es aplicable
    // Parámetros AOS (ver selector.hpp)
    int    aos_window          = 300;    // ~2 generaciones de hijos (150/gen)
    double aos_pmin            = 0.05;
    double aos_beta            = 0.3;
    double aos_ucb_c           = 1.0;
    double aos_eta             = 1.0;    // sensibilidad del selector multiplicativo (mw)
    double aos_decay           = 1.0;    // D: decaimiento por rango (frrmab, faucmab)
    double aos_ts_cap          = 100.0;  // C de dyts: tope de alfa + beta
    double aos_recpm_gamma     = 0.46;   // descuento de la ecuación de Bellman (recpm)
    double ppm_temp            = 0.0;    // ppm: 0 = proporcional a la tasa de éxito; >0 = exp((tasa/media - 1)/temp)
    double ppm_k               = 10.0;   // ppm (fase 1 rehecha, §26): encogimiento de la tasa de éxito de cada operador hacia la media (aplicaciones equivalentes)
    int    credit_delay        = 25;     // pardelay (§26): generaciones hasta juzgar al hijo por sus descendientes
    long   max_evals           = 0;      // >0: termina al llegar a este número de evaluaciones (presupuesto igualado con crédito pareado)
    // qmix (fase 2, AOS con estado): período en generaciones (0 = automático, ~500 hijos por decisión), aprendizaje, descuento,
    // exploración, paso de la inclinación por grupo y uso del estado (full | none).
    int    rl_period           = 0;
    double rl_alpha            = 0.2;
    double rl_gamma            = 0.5;
    double rl_eps              = 0.1;
    double rl_delta            = 0.405;
    std::string rl_state       = "full";
    // freno / timon (fase 2, segunda vuelta): ventana en generaciones (0 = automático, ~1000 hijos), umbral de crecimiento, paso,
    // ventanas sin récord antes de soltar.
    int    brake_period        = 0;
    double brake_grow          = 0.10;
    double brake_delta         = 0.693;
    int    brake_release       = 5;
    // sa (fase 2, segunda vuelta): política de mutación heredada en el genoma. sa_state none = 11 logits; full = además un peso
    // por operador para cada rasgo del individuo. Cada hijo cambia un parámetro al azar con probabilidad sa_rate, N(0, sa_sigma).
    // mwg usa brake_period como ventana de su compuerta.
    std::string sa_state       = "none";
    double sa_rate             = 0.0;    // 0 = automática (16 · parámetros / generaciones)
    double sa_sigma            = 0.5;
    // Crédito por linaje: raw = el ancestro recibe gamma^k · crédito (histórico); centered = neutro + gamma^k · (crédito − neutro),
    // que nunca baja la calidad del operador del ancestro.
    std::string lineage_mode   = "raw";
    // Islas (arreglo de la fase 1, §20): la población se divide en `islands` subpoblaciones aisladas de igual tamaño, cada una con su
    // propia mezcla de operadores. Cada `island_window` generaciones (0 = automático) se compara el PROGRESO de las islas (pendiente
    // de la diferencia de su cuartil superior, mismas semillas de episodio) y sólo si la evidencia supera `island_t` cambia la mezcla:
    //   none   = sin adaptación (control: sólo el efecto de dividir la población)
    //   free   = la isla que progresa menos copia la mezcla de la otra con un cambio gaussiano (island_sigma) en los logits
    //   lambda = mezcla = base · exp(eta · lambda · z) con z del selector mw; las islas usan lambda_c − h y lambda_c + h y lambda_c
    //            se mueve island_step hacia la isla que progresa más (cuánto confiar en el crédito lo decide la tarea)
    // Al cierre de cada ventana el campeón de la isla más avanzada se copia a la otra (reemplaza a su peor individuo).
    int    islands             = 1;
    std::string island_mode    = "none";
    int    island_window       = 0;
    double island_t            = 2.0;
    double island_sigma        = 0.4;
    double island_h            = 0.25;
    double island_step         = 0.125;
    // Crítico (fase 2, §23): modelo «estado + mezcla -> progreso» entrenado fuera de línea con corridas previas del mismo entorno
    // (analysis/f2_critico_entrenar.py). En cada punto de sonda (--test-every) se calcula el estado de la búsqueda, se busca entre
    // las mezclas candidatas del archivo la que el modelo predice mejor y, si la ganancia predicha frente a la mezcla vigente
    // supera critic_margin, la mezcla se mueve una fracción critic_alpha hacia ella. Vacío = apagado.
    std::string critic_file;
    double critic_alpha        = 0.5;
    double critic_margin       = 0.01;
    int    critic_early        = 0;      // generación de una decisión temprana extra (0 = no hay)
    double critic_early_alpha  = 1.0;
    // Política con estado aprendida fuera de la corrida (--policy; tabla o red chica en un archivo de texto): en cada punto de sonda
    // toma el mismo estado que el crítico, elige una acción, corrige la mezcla y registra estado, acción, probabilidad y premio en
    // politica.csv. Vacío = apagado.
    std::string policy_file;
    double policy_eps          = -1.0;   // probabilidad de acción al azar; < 0 = la del archivo
    bool   aos_extreme         = false;  // crédito por valor extremo en vez de media
    bool   aos_init_static     = true;   // PM/AP arrancan en la distribución estática
    std::string aos_prior      = "static"; // prior del AOS (mw/mwctx/pm/ap/ucb): static = tasas del portafolio (histórico);
                                           // uniform = 1/n para todos los operadores (caso 1 del diseño del profesor)
    // Crédito: "raw" = parte positiva de (hijo - padre); "rank" = rango normalizado
    // de (hijo - padre) entre todos los hijos de la generación (libre de escala).
    std::string credit         = "raw";
    bool   credit_nox          = false;  // sólo hijos sin cruce dan crédito (atribución limpia)
    double size_penalty        = 0.0;    // crédito consciente del tamaño: a un hijo que NO mejora el rango (crédito < 0.5) se le
                                         // resta size_penalty * crecimiento relativo (ocultas y conexiones) respecto del padre; 0 = off
    // Crédito diferido por linaje: una mejora del hijo también acredita, con
    // descuento gamma^k, al operador que creó a su ancestro k generaciones atrás.
    int    lineage_depth       = 0;      // 0 = sólo crédito inmediato
    double lineage_gamma       = 0.5;

    // ---- Salida ----
    std::string out_dir        = "runs/default";
    // Puntos de control (--checkpoint-every K): cada K gens se escribe <out>/checkpoint.txt con TODO el estado (población,
    // especies, innovaciones, RNG, selector AOS, linaje) y la corrida se reanuda sola desde ahí si se relanza con el mismo
    // comando. Con keep_checkpoints se conserva además una copia por generación en <out>/ckpt/gen_NNNNN.txt (evoviz).
    int    checkpoint_every    = 0;
    bool   keep_checkpoints    = false;
    // --adopt: el checkpoint.txt de la carpeta es de OTRA corrida (p. ej. tasas fijas). Se toman su población, especies, innovaciones,
    // RNG y contadores; el método de selección parte de cero con la mezcla de --probs y el campeón posterior al cambio se lleva aparte.
    bool   adopt               = false;
    int    threads             = 0;      // 0 = todos
    bool   verbose             = true;
};

} // namespace neat
