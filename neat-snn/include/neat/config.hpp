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
    bool   recurrent           = true;   // la SNN tiene memoria de membrana; permitir ciclos
    int    max_hidden          = 64;

    // ---- Rango de parámetros de genes ----
    double w_max               = 20.0;   // magnitud máxima de conductancia por spike
    double w_init_max          = 10.0;   // magnitud inicial uniforme en [0, w_init_max]
    double w_sigma             = 2.0;    // desviación de la perturbación gaussiana
    double perturb_fraction    = 0.9;    // fracción de conexiones tocadas por PerturbWeights
    double fine_rate           = 0.0;    // >0: añade el operador perturb_w_fine (12.º) con esta tasa estática, restada a perturb_w
    double fine_sigma          = 0.5;    // σ del ajuste fino (1 o 2 pesos)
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
    int    threads             = 0;      // 0 = todos
    bool   verbose             = true;
};

} // namespace neat
