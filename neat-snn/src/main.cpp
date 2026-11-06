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
    std::string eval_genome; int eval_episodes = 100; unsigned long eval_seed = 999; std::string trace_file;

    CLI::App app{"NEAT sobre SNN de Izhikevich con selección de operadores"};
    app.add_option("--env", env_name, "cartpole | cartpole_nv | dpole | dpole_nv[_n<d>][_g<F>][_a<d>][_gruau] | pendulum | acrobot | acrobot_nv | acrobot_bal | acrobot_bal_nv | cartpole_su | cartpole_su_nv | cartpole_sb | cartpole_sb_nv | pendulum_sb | memory | memory_long | memory_sparse | popgym_rp4 | popgym_rp5 | popgym_rp6 | popgym_rp8 | popgym_pcp | popgym_vocp | popgym_vocp_l<L> | popgym_bandit | popgym_npcp | popgym_npcp_med | popgym_npcp_hard | popgym_npcp<s10>_l<L> | bsuite_mem<L>[b<B>] | tmaze<N> | lunar | lunar_p | lunar_v [_wind] | pendulum_p | pendulum_np | mjidp | mjidp_p [_fs<k>] | mjhopper | mjhopper_p [_h0] [_fs<k>] | mjwalker | mjwalker_p [_h0] [_fs<k>] [_rn<k>: ruido k/1000] | mjant | mjant_p | mjant_c [_h0] [_fs<k>] [_rn<k>: ruido k/100] | mjip | mjip_p | mjswimmer | mjswimmer_p | mjhalfcheetah | mjhalfcheetah_p | mjreacher | mjreacher_p [_fs<k>] [_rn<k>: ruido de reset k/100] | mjpusher | mjpusher_p [_fs<k>] | dmc_cartpole_{swingup,swingup_sparse,balance,balance_sparse} | dmc_pointmass_{easy,hard} | dmc_reacher_{easy,hard} | dmc_ballincup_catch [_p]")->capture_default_str();
    app.add_option("--gens", cfg.generations, "generaciones")->capture_default_str();
    app.add_option("--pop", cfg.pop_size, "tamaño de población")->capture_default_str();
    app.add_option("--max-hidden", cfg.max_hidden, "tope de neuronas ocultas por genoma (add_node deja de aplicarse al llegar; 64 muerde hacia la gen 1100-1300 en dpole_nv/npcp con AOS y en mjidp)")->capture_default_str();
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
    app.add_option("--fine-sigma", cfg.fine_sigma, "σ del operador perturb_w_fine")->capture_default_str();
    app.add_option("--i-max", cfg.i_max, "corriente inyectada por observación normalizada 1.0 (ganancia de entrada)")->capture_default_str();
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
    app.add_option("--eval-genome", eval_genome, "no evoluciona: reevalúa un best_genome.txt en episodios nuevos y sale");
    app.add_option("--eval-episodes", eval_episodes, "episodios para --eval-genome")->capture_default_str();
    app.add_option("--eval-seed", eval_seed, "semilla base de los episodios de --eval-genome")->capture_default_str();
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

    std::unique_ptr<neat::Environment> env;
    if (env_name == "pendulum_sb") env = neat::makePendulumBalance(max_steps);
    else if (env_name.rfind("mjip", 0) == 0 || env_name.rfind("mjswimmer", 0) == 0 || env_name.rfind("mjhalfcheetah", 0) == 0 || env_name.rfind("mjreacher", 0) == 0) {   // InvertedPendulum | Swimmer | HalfCheetah | Reacher (v5), [_p], [_fs<k>]
        neat::MjGymSpec spec; bool ipenv = env_name.rfind("mjip", 0) == 0, hcenv = env_name.rfind("mjhalfcheetah", 0) == 0, reenv = env_name.rfind("mjreacher", 0) == 0;
        spec.pos_only = env_name.find("_p") != std::string::npos;
        auto fs = env_name.find("_fs"); int lib_fs = (ipenv || reenv) ? 2 : hcenv ? 5 : 4;
        spec.frame_skip = fs != std::string::npos ? std::stoi(env_name.substr(fs + 3)) : lib_fs;
        auto rn = env_name.find("_rn"); if (rn != std::string::npos) spec.reset_noise = std::stoi(env_name.substr(rn + 3)) / 100.0;   // _rn10 = 0.10
        spec.max_steps = max_steps > 0 && max_steps != 1000 ? max_steps : (reenv ? 50 : 1000 * lib_fs / spec.frame_skip);   // Reacher: 50 pasos (Gymnasium)
        env = ipenv ? neat::makeMjIp(spec) : hcenv ? neat::makeMjHalfCheetah(spec) : reenv ? neat::makeMjReacher(spec) : neat::makeMjSwimmer(spec);
    }
    else if (env_name.rfind("mjpusher", 0) == 0) {   // Pusher-v5 [_p] [_fs<k>]
        neat::MjGymSpec spec; spec.pos_only = env_name.find("_p") != std::string::npos;
        auto fs = env_name.find("_fs"); spec.frame_skip = fs != std::string::npos ? std::stoi(env_name.substr(fs + 3)) : 5;
        spec.max_steps = max_steps > 0 && max_steps != 1000 ? max_steps : 100 * 5 / spec.frame_skip;   // 100 pasos (Gymnasium)
        env = neat::makeMjPusher(spec);
    }
    else if (env_name.rfind("dmc_", 0) == 0) {   // dm_control: dmc_<tarea>[_p]
        neat::DmcSpec spec; std::string t = env_name.substr(4);
        if (t.size() > 2 && t.compare(t.size() - 2, 2, "_p") == 0) { spec.pos_only = true; t = t.substr(0, t.size() - 2); }
        spec.task = t; if (max_steps > 0 && max_steps != 1000) spec.max_steps = max_steps;
        env = neat::makeDmc(spec);
    }
    else if (env_name.rfind("mjant", 0) == 0) {   // mjant | mjant_p | mjant_c (Ant-v5), sufijos _h0 _fs<k> _rn<k>
        neat::MjAntSpec spec;
        spec.obs = env_name.rfind("mjant_p", 0) == 0 ? 0 : env_name.rfind("mjant_c", 0) == 0 ? 2 : 1;
        if (env_name.find("_h0") != std::string::npos) spec.healthy_reward = 0.0;
        auto fs = env_name.find("_fs"); if (fs != std::string::npos) spec.frame_skip = std::stoi(env_name.substr(fs + 3));
        auto rn = env_name.find("_rn"); if (rn != std::string::npos) spec.reset_noise = std::stoi(env_name.substr(rn + 3)) / 100.0;
        spec.max_steps = max_steps > 0 && max_steps != 1000 ? max_steps : 1000;
        env = neat::makeMjAnt(spec);
    }
    else if (env_name.rfind("mjwalker", 0) == 0) {   // mjwalker | mjwalker_p (Walker2d-v5), sufijos _h0 _fs<k> _rn<k>
        neat::MjWalkerSpec spec;
        spec.pos_only = env_name.rfind("mjwalker_p", 0) == 0;
        if (env_name.find("_h0") != std::string::npos) spec.healthy_reward = 0.0;
        auto fs = env_name.find("_fs"); if (fs != std::string::npos) spec.frame_skip = std::stoi(env_name.substr(fs + 3));
        auto rn = env_name.find("_rn"); if (rn != std::string::npos) spec.reset_noise = std::stoi(env_name.substr(rn + 3)) / 1000.0;
        spec.max_steps = max_steps > 0 && max_steps != 1000 ? max_steps : 1000;
        env = neat::makeMjWalker(spec);
    }
    else if (env_name.rfind("mjhopper", 0) == 0) {   // mjhopper | mjhopper_p (Hopper-v5), sufijo opcional _fs<k>
        neat::MjHopperSpec spec;
        spec.pos_only = env_name.rfind("mjhopper_p", 0) == 0;
        if (env_name.find("_h0") != std::string::npos) spec.healthy_reward = 0.0;
        auto fs = env_name.find("_fs");
        if (fs != std::string::npos) spec.frame_skip = std::stoi(env_name.substr(fs + 3));
        spec.max_steps = max_steps > 0 && max_steps != 1000 ? max_steps : 1000 * 4 / spec.frame_skip;
        env = neat::makeMjHopper(spec);
    }
    else if (env_name.rfind("mjidp", 0) == 0) {   // mjidp | mjidp_p (MuJoCo InvertedDoublePendulum-v5), sufijo opcional _fs<k> (ablación frame_skip)
        neat::MjIdpSpec spec;
        spec.pos_only = env_name.rfind("mjidp_p", 0) == 0;
        auto fs = env_name.find("_fs");
        if (fs != std::string::npos) spec.frame_skip = std::stoi(env_name.substr(fs + 3));
        spec.max_steps = max_steps > 0 && max_steps != 1000 ? max_steps : 1000 * 5 / spec.frame_skip;   // mismo horizonte (50 s)
        env = neat::makeMjIdp(spec);
    }
    else if (env_name.rfind("lunar", 0) == 0) {   // lunar | lunar_p | lunar_v, con sufijo opcional _wind
        neat::LunarSpec spec; spec.max_steps = max_steps;
        spec.wind = env_name.find("_wind") != std::string::npos;
        spec.mask = env_name.rfind("lunar_p", 0) == 0 ? 1 : env_name.rfind("lunar_v", 0) == 0 ? 2 : 0;
        env = neat::makeLunarLander(spec);
    }
    else if (env_name.rfind("pendulum", 0) == 0 || env_name.rfind("memory", 0) == 0 || env_name.rfind("popgym", 0) == 0 || env_name.rfind("bsuite", 0) == 0 || env_name.rfind("tmaze", 0) == 0) env = neat::makeEnvironment(env_name);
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
        spec.swingup     = env_name.find("_su") != std::string::npos || env_name.find("_sb") != std::string::npos;
        spec.balance     = env_name.find("_sb") != std::string::npos;
        spec.velocities  = env_name.find("_nv") == std::string::npos;
        spec.max_steps   = max_steps;
        spec.pole2_half  = pole2_half;
        {   // sufijos ronda 4b: _n<d> ruido obs d/10, _g<F> ráfagas ±F N, _a<d> ruido acción d/10 (p.ej. dpole_nv_n1_g5)
            int d;
            for (size_t p = env_name.find('_'); p != std::string::npos; p = env_name.find('_', p + 1)) {
                if (std::sscanf(env_name.c_str() + p, "_n%d", &d) == 1 && env_name.compare(p, 3, "_nv") != 0) spec.obs_noise = d / 10.0;
                else if (std::sscanf(env_name.c_str() + p, "_g%d", &d) == 1) spec.gust_force = d;
                else if (std::sscanf(env_name.c_str() + p, "_a%d", &d) == 1) spec.act_noise = d / 10.0;
                else if (env_name.compare(p, 6, "_gruau") == 0) spec.gruau = true;   // fitness de Gruau/Stanley (sólo dpole)
            }
        }
        env = neat::makeCartPole(spec);
    }

    if (!quiet)
        std::cout << "env=" << env->name() << " selector=" << cfg.selector << " pop=" << cfg.pop_size
                  << " gens=" << cfg.generations << " seed=" << cfg.seed << " out=" << cfg.out_dir << "\n";

    if (!eval_genome.empty()) {   // generalización: fitness del genoma guardado en episodios no vistos (semillas eval_seed+k)
        neat::Genome g = neat::readGenomeText(eval_genome);
        std::vector<double> r(eval_episodes);
        for (int k = 0; k < eval_episodes; k++) {
            Network net = neat::buildNetwork(g, cfg);   // Network es del simulador (namespace global)
            std::vector<std::vector<double>> tr;
            if (!trace_file.empty() && k == 0) neat::g_trace = &tr;
            r[k] = env->evaluate(net, cfg, 0x5EED0000ull + eval_seed * 1000003ull + k, nullptr);
            if (neat::g_trace) {
                neat::g_trace = nullptr;
                std::ofstream tf(trace_file);
                tf << "{\"env\":\"" << env->name() << "\",\"genome\":\"" << eval_genome << "\",\"fitness\":" << r[k] << ",\"steps\":" << tr.size() << ",\"states\":[";
                for (size_t i = 0; i < tr.size(); i++) { tf << (i ? "," : "") << "["; for (size_t j = 0; j < tr[i].size(); j++) tf << (j ? "," : "") << tr[i][j]; tf << "]"; }
                tf << "]}\n";
            }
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
    pop.run();
    return 0;
}
