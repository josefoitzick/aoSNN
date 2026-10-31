#include <CLI/CLI.hpp>
#include <iostream>
#include "neat/config.hpp"
#include "neat/environment.hpp"
#include "neat/population.hpp"

int main(int argc, char** argv) {
    neat::Config cfg;
    std::string env_name = "cartpole";
    bool all_types = false, feedforward = false, quiet = false, no_split = false, reseed = false, no_init_static = false;
    int max_steps = 1000;
    double pole2_half = 0.05;

    CLI::App app{"NEAT sobre SNN de Izhikevich con selección de operadores"};
    app.add_option("--env", env_name, "cartpole | cartpole_nv | dpole | dpole_nv | pendulum | acrobot | acrobot_nv | acrobot_bal | acrobot_bal_nv | cartpole_su | cartpole_su_nv | memory | memory_long | memory_sparse | popgym_rp4 | popgym_rp5 | popgym_rp6 | popgym_rp8 | popgym_pcp | popgym_npcp | popgym_npcp_med | popgym_npcp_hard | popgym_npcp<s10>_l<L> | bsuite_mem<L>[b<B>] | tmaze<N>")->capture_default_str();
    app.add_option("--gens", cfg.generations, "generaciones")->capture_default_str();
    app.add_option("--pop", cfg.pop_size, "tamaño de población")->capture_default_str();
    app.add_option("--seed", cfg.seed, "semilla")->capture_default_str();
    app.add_option("--selector", cfg.selector, "static | uniform | mw | pm | ap | ucb | mwctx")->capture_default_str();
    app.add_option("--ctx", cfg.ctx_edges, "cuantiles del rango del padre que separan los contextos del AOS con estado (p.ej. 0.5,0.9)")->delimiter(',');
    app.add_option("--probs", cfg.static_probs, "11 tasas estáticas separadas por coma (reemplazan las del portafolio)")->delimiter(',');
    app.add_option("--aos-window", cfg.aos_window, "ventana de recompensas por operador")->capture_default_str();
    app.add_option("--pmin", cfg.aos_pmin, "probabilidad mínima por operador (AOS)")->capture_default_str();
    app.add_option("--beta", cfg.aos_beta, "tasa de persecución (AP)")->capture_default_str();
    app.add_option("--ucb-c", cfg.aos_ucb_c, "exploración UCB")->capture_default_str();
    app.add_option("--lineage", cfg.lineage_depth, "profundidad del crédito por linaje (0 = off)")->capture_default_str();
    app.add_option("--gamma", cfg.lineage_gamma, "descuento del crédito por linaje")->capture_default_str();
    app.add_option("--eta", cfg.aos_eta, "sensibilidad del selector mw")->capture_default_str();
    app.add_option("--credit", cfg.credit, "raw | rank")->capture_default_str();
    app.add_option("--crossover", cfg.crossover_prob, "probabilidad de cruce")->capture_default_str();
    app.add_option("--out", cfg.out_dir, "directorio de salida")->capture_default_str();
    app.add_option("--threads", cfg.threads, "hilos OpenMP (0 = todos)")->capture_default_str();
    app.add_option("--episodes", cfg.episodes_per_eval, "episodios por evaluación")->capture_default_str();
    app.add_option("--max-steps", max_steps, "pasos máximos (familia cartpole)")->capture_default_str();
    app.add_option("--pole2", pole2_half, "media longitud del 2º poste (dpole; 0.05 clásico, 0.1 difícil)")->capture_default_str();
    app.add_option("--window", cfg.window_ms, "ms de SNN por paso del entorno")->capture_default_str();
    app.add_option("--max-spikes", cfg.max_spikes, "spikes por ventana = tasa 1.0")->capture_default_str();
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
    app.add_flag("--no-init-static", no_init_static, "AOS arranca uniforme en vez de en la distribución estática");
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

    std::unique_ptr<neat::Environment> env;
    if (env_name == "pendulum" || env_name.rfind("memory", 0) == 0 || env_name.rfind("popgym", 0) == 0 || env_name.rfind("bsuite", 0) == 0 || env_name.rfind("tmaze", 0) == 0) env = neat::makeEnvironment(env_name);
    else if (env_name.rfind("acrobot", 0) == 0) {
        neat::AcrobotSpec spec;
        spec.velocities = env_name.find("_nv") == std::string::npos;
        spec.balance    = env_name.find("_bal") != std::string::npos;
        spec.max_steps  = (max_steps == 1000 && !spec.balance) ? 500 : max_steps;
        env = neat::makeAcrobot(spec);
    }
    else {
        neat::CartPoleSpec spec;
        spec.double_pole = env_name.rfind("dpole", 0) == 0;
        spec.swingup     = env_name.find("_su") != std::string::npos;
        spec.velocities  = env_name.find("_nv") == std::string::npos;
        spec.max_steps   = max_steps;
        spec.pole2_half  = pole2_half;
        env = neat::makeCartPole(spec);
    }

    if (!quiet)
        std::cout << "env=" << env->name() << " selector=" << cfg.selector << " pop=" << cfg.pop_size
                  << " gens=" << cfg.generations << " seed=" << cfg.seed << " out=" << cfg.out_dir << "\n";

    neat::Population pop(cfg, std::move(env));
    pop.run();
    return 0;
}
