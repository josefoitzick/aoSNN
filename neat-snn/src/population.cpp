#include <cstdio>
#include <cstdlib>
#include <stdexcept>
#include <fstream>
#include "neat/population.hpp"
#include <algorithm>
#include <functional>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <iostream>
#include <limits>
#include <numeric>
#include <omp.h>
#include <unordered_set>

namespace neat {

thread_local std::vector<std::vector<double>>* g_trace = nullptr;
thread_local TraceMeta g_trace_meta;
thread_local Telemetry* g_telemetry = nullptr;
std::vector<std::array<double, 3>>* g_obs_stats = nullptr;

void loadObsNorm(Config& cfg) {
    cfg.obs_mean.clear(); cfg.obs_div.clear();
    if (cfg.obs_norm_file.empty()) return;
    std::ifstream f(cfg.obs_norm_file);
    if (!f) throw std::runtime_error("no se pudo abrir --obs-norm " + cfg.obs_norm_file);
    double n, s1, s2;
    while (f >> n >> s1 >> s2) {
        double m = n > 0 ? s1 / n : 0.0, var = n > 1 ? std::max(0.0, s2 / n - m * m) : 0.0, sd = std::sqrt(var);
        if (sd < 1e-6) { cfg.obs_mean.push_back(0.0); cfg.obs_div.push_back(1.0); }   // variable constante: sin tocar
        else { cfg.obs_mean.push_back(m); cfg.obs_div.push_back(cfg.obs_norm_k * sd); }
    }
    if (cfg.obs_mean.empty()) throw std::runtime_error("--obs-norm vacío: " + cfg.obs_norm_file);
}

namespace {

uint64_t mixSeed(uint64_t a, uint64_t b, uint64_t c) {
    uint64_t h = a * 0x9E3779B97F4A7C15ull ^ (b + 0x7F4A7C15ull) * 0xBF58476D1CE4E5B9ull ^ (c + 1) * 0x94D049BB133111EBull;
    h ^= h >> 31; h *= 0xBF58476D1CE4E5B9ull; h ^= h >> 29;
    return h;
}

} // namespace

// Nombres cortos de los tipos de Izhikevich (best_genome.txt); el inverso está en genome_io.cpp.
const char* typeName(NeuronType t) {
    static const char* names[] = {
        "RS","FS","IB","CH","LTS","RZ","TONIC_SPIKING","PHASIC_SPIKING","TONIC_BURSTING",
        "PHASIC_BURSTING","MIXED_MODE","SFA","CLASS1","CLASS2","SPIKE_LATENCY","SUBTHR_OSC",
        "INTEGRATOR","REBOUND_SPIKE","REBOUND_BURST","THRESH_VAR","BISTABILITY","DAP",
        "ACCOMMODATION","IIS","IIB" };
    return names[static_cast<int>(t)];
}

// ---------------------------------------------------------------- ctor

Population::Population(Config c, std::unique_ptr<Environment> e)
    : cfg(std::move(c)), rng(cfg.seed), ops(!cfg.opprobe_menu.empty() ? makeOperatorPortfolioFile(cfg.opprobe_menu) : cfg.portfolio == "v2" ? makeOperatorPortfolioV2()
          : cfg.portfolio == "clasico" ? makeOperatorPortfolio(cfg.fine_rate) : makeOperatorPortfolioFile(cfg.portfolio)), env(std::move(e)) {
    if (!cfg.opprobe_menu.empty()) {               // sonda: sólo hace falta la población guardada
        if (cfg.threads > 0) omp_set_num_threads(cfg.threads);
        selector = std::make_unique<UniformSelector>(static_cast<int>(ops.size()));
        cfg.adopt = true;                          // el resto del archivo es el estado del método con que corrió
        if (!loadCheckpoint(cfg.opprobe_ckpt)) throw std::runtime_error("--opprobe: no se pudo abrir " + cfg.opprobe_ckpt);
        return;
    }
    static const std::unordered_set<std::string> maskable = {"static", "uniform", "pm", "ap", "mw", "ppm", "forma", "q", "sarsa"};
    if (cfg.op_mask && (!maskable.count(cfg.selector) || !cfg.critic_file.empty() || cfg.islands > 1))
        throw std::runtime_error("--op-mask sólo va con static, uniform, pm, ap, mw, ppm o forma (y con --policy)");
    std::vector<double> probs;
    for (const auto& o : ops) probs.push_back(o.static_prob);
    if (!cfg.static_probs.empty()) {
        if (cfg.static_probs.size() != ops.size())
            throw std::runtime_error("--probs necesita exactamente " + std::to_string(ops.size()) + " valores");
        double sum = 0; for (double v : cfg.static_probs) sum += v;
        for (size_t i = 0; i < ops.size(); i++) probs[i] = cfg.static_probs[i] / sum;
    }
    if (cfg.aos_prior == "uniform" && cfg.selector != "static") probs.assign(ops.size(), 1.0 / ops.size());
    else if (cfg.aos_prior != "static" && cfg.aos_prior != "uniform") throw std::runtime_error("--prior debe ser static | uniform");
    // Los bandidos publicados (frrmab, aucmab, faucmab, dyts) no tienen distribución inicial: si el caso fija tasas (--probs),
    // su primera generación se sortea con ellas y desde la segunda decide el método (docs/metodologia-aos.md).
    if (!cfg.static_probs.empty() && (cfg.selector == "frrmab" || cfg.selector == "aucmab" || cfg.selector == "faucmab" || cfg.selector == "dyts"))
        case_probs = probs;
    // La red sana como señal y las tablas nuevas de q y sarsa (metodología, sección 62). Con todo apagado no cambia ningún número.
    const bool es_q = cfg.selector == "q" || cfg.selector == "sarsa";
    const bool q_nuevo = es_q && (cfg.premio_sana > 0 || cfg.q_estado != "tamano" || cfg.q_reparto != "egreedy");
    sana_on = cfg.premio_sana > 0 || (es_q && cfg.q_estado == "sana");
    if (cfg.premio_sana > 0 && cfg.credit != "raw" && cfg.credit != "rank") throw std::runtime_error("--premio-sana no va con --credit " + cfg.credit + ": usar raw o rank");
    if (cfg.premio_sana > 0 && !es_q && cfg.selector != "ap" && cfg.selector != "pm" && cfg.selector != "mw") throw std::runtime_error("--premio-sana sólo va con --selector ap, pm, mw, q o sarsa");
    if (cfg.premio == "solo-sana" && !(cfg.premio_sana > 0)) throw std::runtime_error("--premio solo-sana pide --premio-sana mayor que 0");
    if (!es_q && (cfg.q_estado != "tamano" || cfg.q_reparto != "egreedy" || cfg.q_temp != 0)) throw std::runtime_error("--q-estado, --q-reparto y --q-temp sólo van con --selector q o sarsa");
    if ((cfg.q_reparto == "softmax") != (cfg.q_temp > 0)) throw std::runtime_error("--q-reparto softmax y --q-temp mayor que 0 van siempre juntos");
    if (!sana_on && (cfg.sana_sensor != "directo" || cfg.sana_cuota != 0.25)) throw std::runtime_error("--sana-sensor y --sana-cuota sólo van con --premio-sana mayor que 0 o con --q-estado sana");
    if ((sana_on || q_nuevo) && (cfg.islands > 1 || !cfg.critic_file.empty() || !cfg.policy_file.empty())) throw std::runtime_error("--premio-sana y las opciones nuevas de q y sarsa no van con --islands, --critic ni --policy");
    if (q_nuevo && !cfg.static_probs.empty()) { case_probs = probs; caso_rama = true; }   // como los demás AOS: la primera generación (o la primera de una rama) se sortea con --probs
    AosParams prm;
    prm.window = cfg.aos_window; prm.p_min = cfg.aos_pmin; prm.beta = cfg.aos_beta;
    prm.ucb_c = cfg.aos_ucb_c; prm.extreme = cfg.aos_extreme; prm.init_static = cfg.aos_init_static;
    prm.decay = cfg.aos_decay; prm.ts_cap = cfg.aos_ts_cap; prm.ppm_k = cfg.ppm_k; prm.ppm_temp = cfg.ppm_temp;
    if ((cfg.credit == "par" || cfg.credit == "pardelay") && cfg.lineage_depth > 0) throw std::runtime_error("--credit par/pardelay va sin linaje (--lineage 0)");
    if (cfg.credit == "pardelay" && cfg.credit_delay < 1) throw std::runtime_error("--delay debe ser >= 1");
    if (cfg.selector == "qmix") {                  // fase 2: grupos por nombre del operador (add_* crecimiento, del_* poda, resto parámetros)
        std::vector<int> groups;
        for (const auto& o : ops) {
            std::string nm = o.op->name();
            groups.push_back(nm.rfind("add_", 0) == 0 ? 1 : (nm.rfind("del_", 0) == 0 ? 2 : 0));
        }
        QMixParams qp;
        qp.period = cfg.rl_period > 0 ? cfg.rl_period : std::max(1, static_cast<int>(std::lround(500.0 / cfg.pop_size)));
        qp.alpha = cfg.rl_alpha; qp.gamma = cfg.rl_gamma; qp.eps = cfg.rl_eps; qp.delta = cfg.rl_delta;
        if (cfg.rl_state != "full" && cfg.rl_state != "none") throw std::runtime_error("--rl-state debe ser full | none");
        qp.use_state = cfg.rl_state == "full"; qp.p_min = cfg.aos_pmin; qp.seed = cfg.seed;
        selector = std::make_unique<QMixSelector>(probs, groups, qp);
    } else if (cfg.selector == "freno" || cfg.selector == "timon") {   // fase 2, segunda vuelta: controlador por reglas (crecimiento add_*)
        std::vector<int> groups;
        for (const auto& o : ops) {
            std::string nm = o.op->name();
            groups.push_back(nm.rfind("add_", 0) == 0 ? 1 : (nm.rfind("del_", 0) == 0 ? 2 : 0));
        }
        BrakeParams bp;
        bp.period = cfg.brake_period > 0 ? cfg.brake_period : std::max(1, static_cast<int>(std::lround(1000.0 / cfg.pop_size)));
        bp.grow = cfg.brake_grow; bp.delta = cfg.brake_delta; bp.release = std::max(1, cfg.brake_release);
        bp.two_way = cfg.selector == "timon"; bp.floor = cfg.aos_pmin / 2.0;
        selector = std::make_unique<BrakeSelector>(probs, groups, bp);
    } else if (cfg.selector == "q" || cfg.selector == "sarsa") {   // Q-learning y SARSA de libro, hijo por hijo (metodología, sección 56)
        QParams qp;
        const int ni = SnnController::inputNeuronsFor(env->obsDim(), cfg), no = SnnController::outputNeuronsFor(env->numOutputs(), cfg);
        qp.n0 = ni + no; qp.c0 = static_cast<double>(ni) * no; qp.alpha = cfg.rl_alpha; qp.gamma = cfg.rl_gamma; qp.eps = cfg.rl_eps; qp.sarsa = cfg.selector == "sarsa";
        qp.estado = cfg.q_estado; qp.temp = cfg.q_temp;
        if (!cfg.op_mask) throw std::runtime_error("--selector q y sarsa piden --op-mask");
        selector = std::make_unique<QSelector>(static_cast<int>(probs.size()), qp);
    } else if (cfg.selector == "forma") {          // AOS con estado sobre la forma de la red (cuaderno, 23 dic 2026)
        FormaParams fp;
        const int ni = SnnController::inputNeuronsFor(env->obsDim(), cfg), no = SnnController::outputNeuronsFor(env->numOutputs(), cfg);
        fp.n0 = ni + no; fp.c0 = static_cast<double>(ni) * no;
        fp.n_hi = cfg.forma_n_hi; fp.n_lo = cfg.forma_n_lo; fp.c_lo = cfg.forma_c_lo; fp.c_hi = cfg.forma_c_hi; fp.eps = cfg.forma_eps; fp.alpha = cfg.forma_alpha; fp.explore = cfg.forma_explora; fp.per_child = cfg.forma_hijo;
        if (cfg.forma_modo != "efectos" && cfg.forma_modo != "q" && cfg.forma_modo != "mantiene" && cfg.forma_modo != "sharpneat" && cfg.forma_modo != "individuo") throw std::runtime_error("--forma-modo debe ser efectos | q | mantiene | sharpneat | individuo");
        fp.q_mode = cfg.forma_modo == "q"; fp.hold = cfg.forma_modo == "mantiene"; fp.n_obj = cfg.forma_n_obj; fp.c_obj = cfg.forma_c_obj; fp.gain = cfg.forma_paso;
        if (fp.hold && !cfg.op_mask) throw std::runtime_error("--forma-modo mantiene pide --op-mask");
        fp.sharp = cfg.forma_modo == "sharpneat"; fp.single = cfg.forma_modo == "individuo";   // rivales publicados
        fp.hand = cfg.forma_tabla == "mano";
        for (const auto& o : ops) {                // la tabla escrita a mano
            const std::string nm = o.op->name();
            fp.en.push_back(nm == "add_node" ? 1 : nm == "del_node" ? -1 : 0); fp.ec.push_back(nm == "add_node" ? 2 : nm == "del_node" ? -2 : nm == "add_conn" ? 1 : nm == "del_conn" ? -1 : 0);
        }
        if ((fp.sharp || fp.single || fp.hand) && !cfg.op_mask) throw std::runtime_error("--forma-modo sharpneat o individuo y --forma-tabla mano piden --op-mask");
        if (fp.hand && !fp.hold) throw std::runtime_error("--forma-tabla mano sólo va con --forma-modo mantiene");
        selector = std::make_unique<FormaSelector>(probs, fp);
    } else if (cfg.selector == "mwg") {            // fase 2, segunda vuelta: mw con compuerta por estancamiento
        int per = cfg.brake_period > 0 ? cfg.brake_period : std::max(1, static_cast<int>(std::lround(1000.0 / cfg.pop_size)));
        selector = std::make_unique<GatedMWSelector>(static_cast<int>(probs.size()), prm, probs, cfg.aos_eta, per, 0.25);
    } else if (cfg.selector == "sa") {             // fase 2, segunda vuelta: política de mutación heredada en el genoma
        sa_base = probs;
        sa_feats = cfg.sa_state == "full" ? 4 : 0;
        sa_rs = cfg.seed * 0x9E3779B97F4A7C15ULL + 0x5A5A5A5ULL;
        // Tasa automática: ~16 cambios por parámetro en toda la corrida (deriva pura de ±2 en un logit con sigma 0.5), para que
        // la política no se pierda por deriva en corridas largas con población chica.
        if (cfg.sa_rate <= 0) cfg.sa_rate = std::min(1.0, 16.0 * probs.size() * (1 + sa_feats) / std::max(1, cfg.generations));
        selector = std::make_unique<LoggedSelector>(std::string("sa_") + (sa_feats ? "s" : "n"), probs);
    } else
    selector = makeSelector(cfg.selector, probs, prm, cfg.aos_eta, static_cast<int>(cfg.ctx_edges.size()) + 1, cfg.aos_recpm_gamma);
    if (cfg.selector == "mwctx" && cfg.ctx_edges.empty())
        throw std::runtime_error("--selector mwctx necesita --ctx con al menos un cuantil (p.ej. --ctx 0.5,0.9)");
    if (cfg.threads > 0) omp_set_num_threads(cfg.threads);

    int n_in  = SnnController::inputNeuronsFor(env->obsDim(), cfg);
    int n_out = SnnController::outputNeuronsFor(env->numOutputs(), cfg);
    sana_tope = static_cast<int>(std::floor((1.0 + cfg.sana_cuota) * (n_in + n_out) + 1e-9));
    for (int i = 0; i < cfg.pop_size; i++) {
        Genome g = makeMinimalGenome(n_in, n_out, tracker, rng, cfg);
        g.id = next_genome_id++;
        if (!sa_base.empty()) g.sa.assign(sa_base.size() * (1 + sa_feats), 0.0);
        genomes.push_back(std::move(g));
    }
    if (cfg.islands > 1) {
        if (cfg.islands != 2) throw std::runtime_error("--islands: sólo 1 o 2");
        if (cfg.island_mode == "lambda" && cfg.selector != "mw") throw std::runtime_error("--island-mode lambda necesita --selector mw");
        isl_base = probs;
        isl_theta.assign(2, std::vector<double>(probs.size(), 0.0));
        isl_rs = cfg.seed * 0x9E3779B97F4A7C15ULL + 0x151A5ULL;
        isl_window = cfg.island_window > 0 ? cfg.island_window : std::max(40, static_cast<int>(std::lround(2000.0 / cfg.pop_size)));
        isl_lambda_c = cfg.island_h;                       // partida conservadora: una isla en la mezcla base
        for (size_t i = 0; i < genomes.size(); i++) genomes[i].island = static_cast<int>(i % 2);
        if (cfg.island_mode == "free")                     // la isla 1 parte con una variante de la mezcla base
            for (auto& x : isl_theta[1]) {
                double u1 = std::max(1e-300, islUrand()), u2 = islUrand();
                x = cfg.island_sigma * std::sqrt(-2.0 * std::log(u1)) * std::cos(6.283185307179586 * u2);
            }
    }

    if (!cfg.critic_file.empty() || !cfg.policy_file.empty()) {
        if (cfg.islands > 1 || !sa_base.empty()) throw std::runtime_error("--critic y --policy no se combinan con islas ni con sa");
        if (cfg.test_every <= 0) throw std::runtime_error("--critic y --policy necesitan --test-every");
        if (!cfg.critic_file.empty() && !cfg.policy_file.empty()) throw std::runtime_error("--critic o --policy, no los dos");
        if (!cfg.critic_file.empty()) loadCritic(cfg.critic_file); else loadPolicy(cfg.policy_file);
        crit_probs = probs;
    }

    std::filesystem::create_directories(cfg.out_dir);
    bool resumed = cfg.checkpoint_every > 0 && loadCheckpoint(cfg.out_dir + "/checkpoint.txt");
    if (cfg.adopt && !resumed) throw std::runtime_error("--adopt: falta " + cfg.out_dir + "/checkpoint.txt (y --checkpoint-every > 0)");
    openLogs(resumed);
    if (adopt_now && !crit_probs.empty()) rebuildCriticHistory();

    std::ofstream meta(cfg.out_dir + "/config.txt");
    meta << "env=" << env->name() << "\nselector=" << selector->name() << "\npop_size=" << cfg.pop_size
         << "\ngenerations=" << cfg.generations << "\nseed=" << cfg.seed
         << "\nmax_hidden=" << cfg.max_hidden << "\nepisodes_per_eval=" << cfg.episodes_per_eval << "\nreseed=" << cfg.reseed_each_gen << "\ntest_episodes=" << cfg.test_episodes << "\ntest_every=" << cfg.test_every << "\nprobe_episodes=" << cfg.probe_episodes
         << "\nportfolio=" << cfg.portfolio << "\nprune_frac=" << cfg.prune_frac << (cfg.prune_fallback ? "" : "\nprune_fallback=0") << "\nfine_rate=" << cfg.fine_rate << "\nfine_sigma=" << cfg.fine_sigma << "\nreeval_top=" << cfg.reeval_top << "\nreeval_episodes=" << cfg.reeval_episodes << "\nrecurrent=" << cfg.recurrent
         << "\nwindow_ms=" << cfg.window_ms << "\ni_max=" << cfg.i_max << "\nmax_spikes=" << cfg.max_spikes << "\ndecode=" << cfg.decode << "\ndecode_tau=" << cfg.decode_tau << "\nsize_penalty=" << cfg.size_penalty << "\nobs_norm=" << (cfg.obs_norm_file.empty() ? "none" : cfg.obs_norm_file) << "\nobs_norm_k=" << cfg.obs_norm_k
         << "\nsplit_inputs=" << cfg.split_inputs << "\nencoder=" << cfg.encoder << "\npop_n=" << cfg.pop_n << "\nneuron_types=" << cfg.neuron_types.size()
         << "\naos_prior=" << cfg.aos_prior << "\ncheckpoint_every=" << cfg.checkpoint_every
         << "\ncredit=" << cfg.credit << "\ncredit_nox=" << cfg.credit_nox << "\nlineage_depth=" << cfg.lineage_depth << "\nlineage_gamma=" << cfg.lineage_gamma
         << "\naos_window=" << cfg.aos_window << "\naos_pmin=" << cfg.aos_pmin << "\naos_beta=" << cfg.aos_beta << "\naos_ucb_c=" << cfg.aos_ucb_c << "\naos_eta=" << cfg.aos_eta
         << "\nrl_period=" << cfg.rl_period << "\nrl_alpha=" << cfg.rl_alpha << "\nrl_gamma=" << cfg.rl_gamma << "\nrl_eps=" << cfg.rl_eps << "\nrl_delta=" << cfg.rl_delta << "\nrl_state=" << cfg.rl_state
         << "\nbrake_period=" << cfg.brake_period << "\nbrake_grow=" << cfg.brake_grow << "\nbrake_delta=" << cfg.brake_delta << "\nbrake_release=" << cfg.brake_release
         << "\nsa_state=" << cfg.sa_state << "\nsa_rate=" << cfg.sa_rate << "\nsa_sigma=" << cfg.sa_sigma << "\nlineage_mode=" << cfg.lineage_mode
         << "\nislands=" << cfg.islands << "\nisland_mode=" << cfg.island_mode << "\nisland_window=" << isl_window << "\nisland_t=" << cfg.island_t
         << "\nisland_sigma=" << cfg.island_sigma << "\nisland_h=" << cfg.island_h << "\nisland_step=" << cfg.island_step
         << "\ncritic=" << (cfg.critic_file.empty() ? "none" : cfg.critic_file) << "\ncritic_alpha=" << cfg.critic_alpha << "\ncritic_margin=" << cfg.critic_margin << "\ncritic_early=" << cfg.critic_early << "\ncritic_early_alpha=" << cfg.critic_early_alpha
         << "\naos_extreme=" << cfg.aos_extreme << "\naos_decay=" << cfg.aos_decay << "\naos_ts_cap=" << cfg.aos_ts_cap << "\naos_recpm_gamma=" << cfg.aos_recpm_gamma << "\ncrossover_prob=" << cfg.crossover_prob
         << "\nthreads=" << omp_get_max_threads() << "\n";
    if (cfg.selector == "ppm") meta << "ppm_k=" << cfg.ppm_k << "\nppm_temp=" << cfg.ppm_temp << "\n";
    if (cfg.max_evals > 0) meta << "max_evals=" << cfg.max_evals << "\n";
    if (cfg.op_mask) meta << "op_mask=1\n";
    if (cfg.init_conn < 1.0) meta << "init_conn=" << cfg.init_conn << (cfg.init_exacta ? " exacta" : "") << "\n";
    if (cfg.tie_rule != "suma") meta << "tie_rule=" << cfg.tie_rule << "\n";
    if (cfg.motor_copias > 1) meta << "motor_copias=" << cfg.motor_copias << "\n";
    if (cfg.sensor_atado) meta << "sensor_atado=1\n";
    if (cfg.neuronas != "pulsos") meta << "neuronas=" << cfg.neuronas << "\ntasa_gan=" << cfg.tasa_gan << "\n";
    if (cfg.premio_talla > 0) meta << "premio_talla=" << cfg.premio_talla << "\npremio_talla_objetivo=" << cfg.forma_n_obj << "," << cfg.forma_c_obj << "\n";
    if (sana_on) meta << "premio_sana=" << cfg.premio_sana << "\npremio=" << cfg.premio << "\nsana_sensor=" << cfg.sana_sensor << "\nsana_cuota=" << cfg.sana_cuota << "\nsana_tope=" << sana_tope << "\n";
    if (q_nuevo) meta << "q_estado=" << cfg.q_estado << "\nq_reparto=" << cfg.q_reparto << "\n";
    if (cfg.q_temp > 0) meta << "q_temp=" << cfg.q_temp << "\n";
    if (cfg.talla > 0) meta << "talla=" << cfg.talla << "\ntalla_objetivo=" << cfg.forma_n_obj << "," << cfg.forma_c_obj << "\n";
    if (cfg.selector == "forma") meta << "forma_modo=" << cfg.forma_modo << "\nforma_zona=" << cfg.forma_n_hi << "," << cfg.forma_c_lo << "," << cfg.forma_c_hi << (cfg.forma_n_lo > 0 ? "\nforma_n_lo=" + std::to_string(cfg.forma_n_lo) : std::string()) << (cfg.forma_hijo ? "\nforma_hijo=1" : "") << "\nforma_eps=" << cfg.forma_eps << "\nforma_alpha=" << cfg.forma_alpha << (cfg.forma_modo == "q" ? "\nforma_explora=" + std::to_string(cfg.forma_explora) : std::string())
         << (cfg.forma_modo == "mantiene" ? "\nforma_objetivo=" + std::to_string(cfg.forma_n_obj) + "," + std::to_string(cfg.forma_c_obj) + "\nforma_paso=" + std::to_string(cfg.forma_paso) : std::string())
         << (cfg.forma_modo == "sharpneat" ? "\nforma_techo_conexiones=" + std::to_string(cfg.forma_c_obj) : std::string()) << (cfg.forma_tabla == "mano" ? "\nforma_tabla=mano" : "") << "\n";
    if (cfg.portfolio != "clasico" && cfg.portfolio != "v2")   // copia del portafolio usado, junto a la corrida
        std::filesystem::copy_file(cfg.portfolio, cfg.out_dir + "/portafolio.txt", std::filesystem::copy_options::overwrite_existing);
    if (!cfg.policy_file.empty()) meta << "policy=" << cfg.policy_file << "\npolicy_eps=" << pol.eps << "\n";
    if (adopt_gen >= 0) meta << "adopt_gen=" << adopt_gen << "\n";
    if ((adopt_gen >= 0 || !cfg.policy_file.empty() || sana_on || q_nuevo) && !cfg.static_probs.empty())
        for (size_t i = 0; i < probs.size(); i++) meta << (i ? "," : "probs=") << probs[i] << (i + 1 < probs.size() ? "" : "\n");
    if (cfg.credit == "pardelay") meta << "credit_delay=" << cfg.credit_delay << "\n";
    meta << "operators=";
    for (size_t i = 0; i < ops.size(); i++) meta << ops[i].op->name() << ":" << ops[i].static_prob << (i + 1 < ops.size() ? "," : "\n");
}

// ---------------------------------------------------------------- run

GenStats Population::genStats() const {
    GenStats s;
    s.gen = generation; s.total_gens = cfg.generations; s.best_ever = best_ever.fitness; s.n_species = static_cast<int>(species.size());
    std::vector<double> f; double nn = 0;
    for (const auto& g : genomes) { f.push_back(g.fitness); nn += g.neurons.size(); }
    std::sort(f.begin(), f.end(), std::greater<double>());
    size_t k = std::max<size_t>(1, f.size() / 4);
    s.best_fit = f.front();
    s.mean_fit = std::accumulate(f.begin(), f.end(), 0.0) / f.size();
    s.top_mean = std::accumulate(f.begin(), f.begin() + k, 0.0) / k;
    s.mean_neurons = nn / genomes.size();
    return s;
}

void Population::run() {
    int first = 1;
    if (generation > 0 || evaluations > 0) {       // reanudada desde checkpoint.txt (constructor)
        first = generation + 1;
        if (cfg.verbose) std::cout << "reanudando desde la generación " << generation << " (checkpoint)\n";
    } else {
        auto t0 = std::chrono::steady_clock::now();
        evaluate();
        selector->observeGeneration(genStats());
        speciate();
        logGeneration(std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count());
        if (cfg.checkpoint_every > 0) saveCheckpoint();
    }
    for (generation = first; generation <= cfg.generations; generation++) {
        auto tg = std::chrono::steady_clock::now();
        reproduce();
        evaluate();
        assignCredit();
        selector->observeGeneration(genStats());
        if (cfg.op_mask) selector->observeApplicable(mask_seen);
        selector->endGeneration();
        islandStep();
        speciate();
        logGeneration(std::chrono::duration<double>(std::chrono::steady_clock::now() - tg).count());
        // --max-evals: la generación que alcanza el presupuesto es la última (sonda, punto de control y examen como al final)
        const bool last = generation == cfg.generations || (cfg.max_evals > 0 && evaluations >= cfg.max_evals);
        if (cfg.test_every > 0 && (generation % cfg.test_every == 0 || last)) { probeGeneration(); criticStep(); }
        else if (cfg.critic_early > 0 && generation == cfg.critic_early) criticStep(true);
        if (cfg.checkpoint_every > 0 && (generation % cfg.checkpoint_every == 0 || last)) saveCheckpoint();
        if (last) { cfg.generations = generation; break; }
    }
    generation = cfg.generations;
    writeBestGenome();
    if (cfg.test_episodes > 0) testGeneralization(best_ever, "");
    if (cfg.test_episodes > 0 && best_post.id >= 0) testGeneralization(best_post, "_post");
    if (cfg.reeval_top > 0) reevalChampion();
    if (cfg.verbose)
        std::cout << "Fin. Mejor: " << best_ever.summary() << "  (evaluaciones: " << evaluations
                  << ", resuelto en gen " << solved_gen << ")\n";
}

// ---------------------------------------------------------------- evaluate

void Population::evaluate() {
    const int n = static_cast<int>(genomes.size());
    #pragma omp parallel for schedule(dynamic)
    for (int i = 0; i < n; i++) {
        Genome& g = genomes[i];
        Network net = buildNetwork(g, cfg);
        double sum = 0.0, spikes = 0.0, silent = 0.0;
        for (int e = 0; e < cfg.episodes_per_eval; e++) {
            EvalStats st;
            // Misma semilla para todos los genomas de la generación: comparación justa.
            sum += env->evaluate(net, cfg, mixSeed(cfg.seed, cfg.reseed_each_gen ? generation : 0, e), &st);
            spikes += st.total_spikes; silent += st.silent_fraction;
        }
        g.fitness = sum / cfg.episodes_per_eval;
        g.total_spikes = spikes / cfg.episodes_per_eval;
        g.silent_fraction = silent / cfg.episodes_per_eval;
    }
    evaluations += n;
    if (!pair_parents.empty()) {                       // crédito pareado: padres en los MISMOS episodios que sus hijos
        const int m = static_cast<int>(pair_parents.size());
        #pragma omp parallel for schedule(dynamic)
        for (int i = 0; i < m; i++) {
            Genome& g = pair_parents[i];
            Network net = buildNetwork(g, cfg);
            double sum = 0.0;
            for (int e = 0; e < cfg.episodes_per_eval; e++)
                sum += env->evaluate(net, cfg, mixSeed(cfg.seed, cfg.reseed_each_gen ? generation : 0, e), nullptr);
            g.fitness = sum / cfg.episodes_per_eval;
        }
        evaluations += m;
    }

    for (const auto& g : genomes) {
        if (best_ever.id < 0 || g.fitness > best_ever.fitness) best_ever = g;
        if (adopt_gen >= 0 && (best_post.id < 0 || g.fitness > best_post.fitness)) best_post = g;
        if (!solved && g.fitness >= env->solvedThreshold()) { solved = true; solved_gen = generation; }
    }
}

// ---------------------------------------------------------------- credit

void Population::assignCredit() {
    if (cfg.credit == "par" || cfg.credit == "pardelay") {   // §26: hijo vs su padre en los mismos episodios; neutro (sin cambio) no cuenta
        std::unordered_map<long, double> pf;
        for (const auto& g : genomes) if (g.op < 0 && !g.from_crossover) pf[g.parent_a] = g.fitness;
        for (const auto& p : pair_parents) pf[p.id] = p.fitness;
        std::vector<std::array<int, 4>> cnt(ops.size(), {0, 0, 0, 0});   // sin cruce, neutros, mejoran, empeoran
        for (auto& g : genomes) {
            if (g.op < 0 || g.from_crossover) continue;
            auto it = pf.find(g.parent_a);
            if (it == pf.end()) continue;
            g.parent_fitness = it->second;             // lineage.csv y ops.csv registran al padre en los mismos episodios
            const double d = g.fitness - it->second;
            auto& c = cnt[g.op]; c[0]++;
            if (d == 0.0) { c[1]++; continue; }
            if (d > 0.0) c[2]++; else c[3]++;
            if (cfg.credit == "pardelay") { pending[g.id] = Pending{g.op, generation, g.ctx}; continue; }
            selector->reward(g.op, d > 0.0 ? 1.0 : 0.0, g.ctx);
            selector->observe(g.op, g.fitness, it->second);
        }
        if (par_log.is_open())
            for (size_t k = 0; k < ops.size(); k++)
                par_log << generation << "," << k << "," << ops[k].op->name() << "," << pair_parents.size() << "," << cnt[k][0] << ","
                        << cnt[k][1] << "," << cnt[k][2] << "," << cnt[k][3] << "\n";
        if (par_log.is_open()) par_log.flush();          // un corte deja el registro completo hasta la última generación
        if (cfg.credit == "par") { ancestry.clear(); return; }
        // pardelay: el hijo no neutro de la generación g - K cobra 1 si algún genoma del cuartil superior de esta generación
        // desciende de él (por parent_a, un paso por generación), y 0 si no.
        const int K = cfg.credit_delay;
        for (const auto& g : genomes) ancestry[g.id] = AncestorRecord{g.op, g.parent_a, generation, g.ctx};
        if (generation - K >= 1) {
            std::vector<double> f; for (const auto& g : genomes) f.push_back(g.fitness);
            std::sort(f.begin(), f.end());
            const double q3 = f[static_cast<size_t>(0.75 * (f.size() - 1))];
            std::unordered_map<long, int> marked;
            for (const auto& g : genomes) {
                if (g.fitness < q3) continue;
                long a = g.id;
                for (int k = 0; k < K && a >= 0; k++) { auto it = ancestry.find(a); a = it == ancestry.end() ? -1 : it->second.parent_a; }
                if (a >= 0) marked[a] = 1;
            }
            std::vector<long> due;
            for (const auto& [id, p] : pending) if (p.gen <= generation - K) due.push_back(id);
            std::sort(due.begin(), due.end());            // orden fijo: la ventana del selector no depende del orden del mapa
            for (long id : due) {
                const Pending& p = pending[id];
                if (p.gen == generation - K) selector->reward(p.op, marked.count(id) ? 1.0 : 0.0, p.ctx);
                pending.erase(id);
            }
        }
        for (auto it = ancestry.begin(); it != ancestry.end();)
            it = (it->second.gen <= generation - K) ? ancestry.erase(it) : std::next(it);
        return;
    }
    // Crédito por genoma: "raw" = hijo - padre; "rank" = rango normalizado en [0,1]
    // de (hijo - padre) entre los hijos que dan crédito en esta generación.
    std::vector<double> credit(genomes.size(), 0.0);
    std::vector<size_t> eligible;
    for (size_t i = 0; i < genomes.size(); i++) {
        const Genome& g = genomes[i];
        if (g.op < 0) continue;
        if (cfg.credit_nox && g.from_crossover) continue;
        credit[i] = g.fitness - g.parent_fitness;
        eligible.push_back(i);
    }
    // Crédito "champ" (fase 2, §19.1): mejora sobre el campeón de la especie del hijo REEVALUADO en los mismos episodios (la copia
    // sin cambio que deja el elitismo). Mide progreso y no «daño menor»: una copia sin cambio vale 0, y no hay sesgo por haber
    // elegido a un padre con suerte, porque el campeón se vuelve a medir junto con los hijos.
    if (cfg.credit == "champ") {
        std::unordered_map<int, double> ref; double gref = -1e300;
        for (const auto& g : genomes) if (g.op < 0 && !g.from_crossover) {
            auto it = ref.find(g.species);
            if (it == ref.end() || g.fitness > it->second) ref[g.species] = g.fitness;
            gref = std::max(gref, g.fitness);
        }
        for (size_t i : eligible) {
            const Genome& g = genomes[i];
            auto it = ref.find(g.species);
            double r = it != ref.end() ? it->second : (gref > -1e299 ? gref : g.parent_fitness);
            credit[i] = std::max(0.0, g.fitness - r);
        }
    }
    if (cfg.credit == "rank" && eligible.size() > 1) {
        std::sort(eligible.begin(), eligible.end(), [&](size_t a, size_t b) { return credit[a] < credit[b]; });
        std::vector<double> r(genomes.size(), 0.0);
        for (size_t k = 0; k < eligible.size();) {       // rangos con empates promediados
            size_t j = k;
            while (j + 1 < eligible.size() && credit[eligible[j + 1]] == credit[eligible[k]]) j++;
            double avg = (k + j) / 2.0 / (eligible.size() - 1);
            for (size_t m = k; m <= j; m++) r[eligible[m]] = avg;
            k = j + 1;
        }
        credit = r;
    }
    // Crédito consciente del tamaño (--size-penalty): crecer sin subir en el ranking se penaliza.
    if (cfg.size_penalty > 0.0) {
        const double neutral = cfg.credit == "rank" ? 0.5 : 0.0;
        for (size_t i : eligible) {
            const Genome& g = genomes[i];
            if (credit[i] >= neutral) continue;
            double growth = std::max(0.0, (g.numHidden() - g.parent_hidden) / std::max(1.0, (double)g.parent_hidden))
                          + std::max(0.0, ((double)g.connections.size() - g.parent_conns) / std::max(1.0, (double)g.parent_conns));
            credit[i] -= cfg.size_penalty * growth;
        }
    }
    // Tamaño en el premio (--premio-talla): pierde el operador cuyo hijo se aleja del tamaño pedido y gana el que lo acerca.
    if (cfg.premio_talla > 0.0) {
        const int ni = SnnController::inputNeuronsFor(env->obsDim(), cfg), no = SnnController::outputNeuronsFor(env->numOutputs(), cfg);
        auto lejos = [&](double n, double c) { return std::fabs(std::log2(n / (cfg.forma_n_obj * (ni + no)))) + std::fabs(std::log2(std::max(1.0, c) / (cfg.forma_c_obj * ni * no))); };
        for (size_t i : eligible) {
            const Genome& g = genomes[i];
            credit[i] -= cfg.premio_talla * (lejos(static_cast<double>(g.neurons.size()), static_cast<double>(g.connections.size())) - lejos(ni + no + g.parent_hidden, g.parent_conns));
        }
    }

    // La red sana en el premio (--premio-sana, sección 62): se le suma al del propio operador lo que bajó el daño de la red; con solo-sana el premio es sólo eso y los ancestros no cobran.
    const bool con_sana = cfg.premio_sana > 0.0, solo_sana = cfg.premio == "solo-sana";
    for (size_t i = 0; i < genomes.size(); i++) {
        const Genome& g = genomes[i];
        if (g.op < 0 || (cfg.credit_nox && g.from_crossover)) continue;
        double delta = credit[i];
        auto mas_sana = [&](double x) { return !con_sana ? x : solo_sana ? cfg.premio_sana * g.sana_r : x + cfg.premio_sana * g.sana_r; };
        selector->reward(g.op, mas_sana(delta), g.ctx);
        selector->observe(g.op, g.fitness, g.parent_fitness);
        selector->transition(g.ctx, g.op, mas_sana(cfg.credit == "rank" ? delta - 0.5 : delta), static_cast<double>(g.neurons.size()), static_cast<double>(g.connections.size()), g.sana_sig);

        // Crédito diferido: la mejora también acredita (descontada) a los
        // operadores que crearon a los ancestros directos (vía parent_a).
        if (cfg.lineage_depth > 0 && !solo_sana && delta > (cfg.credit == "rank" ? 0.5 : 0.0)) {
            long anc = g.parent_a;
            double w = cfg.lineage_gamma;
            for (int k = 1; k <= cfg.lineage_depth && anc >= 0; k++, w *= cfg.lineage_gamma) {
                auto it = ancestry.find(anc);
                if (it == ancestry.end()) break;
                if (it->second.op >= 0) {
                    const double neutral = cfg.credit == "rank" ? 0.5 : 0.0;
                    selector->reward(it->second.op, cfg.lineage_mode == "centered" ? neutral + w * (delta - neutral) : w * delta, it->second.ctx);
                }
                anc = it->second.parent_a;
            }
        }
    }
    // Registrar esta generación y olvidar las que ya no pueden recibir crédito
    for (const auto& g : genomes) ancestry[g.id] = AncestorRecord{g.op, g.parent_a, generation, g.ctx};
    if (cfg.lineage_depth > 0) {
        for (auto it = ancestry.begin(); it != ancestry.end();)
            it = (generation - it->second.gen > cfg.lineage_depth) ? ancestry.erase(it) : std::next(it);
    } else {
        ancestry.clear();
    }
}

// ---------------------------------------------------------------- speciate

void Population::speciate() {
    for (auto& sp : species) sp.members.clear();

    for (size_t i = 0; i < genomes.size(); i++) {
        bool placed = false;
        for (auto& sp : species) {
            if (sp.island != genomes[i].island) continue;        // islas: una especie no cruza de isla (sin islas, siempre 0 == 0)
            if (compatibility(genomes[i], sp.representative, cfg) < cfg.compat_threshold) {
                sp.members.push_back(i); genomes[i].species = sp.id; placed = true; break;
            }
        }
        if (!placed) {
            Species sp; sp.id = next_species_id++; sp.representative = genomes[i];
            sp.last_improved = generation; sp.members.push_back(i); sp.island = genomes[i].island;
            genomes[i].species = sp.id;
            species.push_back(std::move(sp));
        }
    }
    species.erase(std::remove_if(species.begin(), species.end(),
                  [](const Species& s) { return s.members.empty(); }), species.end());

    for (auto& sp : species) {
        std::uniform_int_distribution<size_t> d(0, sp.members.size() - 1);
        sp.representative = genomes[sp.members[d(rng)]];
        double best = -1e300;
        for (size_t m : sp.members) best = std::max(best, genomes[m].fitness);
        if (best > sp.best_fitness) { sp.best_fitness = best; sp.last_improved = generation; }
        sp.age++;
    }

    if (cfg.target_species > 0) {
        if (static_cast<int>(species.size()) < cfg.target_species) cfg.compat_threshold = std::max(0.1, cfg.compat_threshold - cfg.compat_adjust_step);
        else if (static_cast<int>(species.size()) > cfg.target_species) cfg.compat_threshold += cfg.compat_adjust_step;
    }
}

// ---------------------------------------------------------------- log

void Population::logGeneration(double elapsed_s) {
    double best = -1e300, mean = 0, mean_n = 0, mean_c = 0, mean_sp = 0, mean_sil = 0;
    const Genome* bg = nullptr;
    for (const auto& g : genomes) {
        if (g.fitness > best) { best = g.fitness; bg = &g; }
        mean += g.fitness; mean_n += g.neurons.size(); mean_c += g.connections.size();
        mean_sp += g.total_spikes; mean_sil += g.silent_fraction;
    }
    double n = genomes.size();
    gen_log << generation << "," << evaluations << "," << best << "," << mean / n << "," << best_ever.fitness
            << "," << species.size() << "," << cfg.compat_threshold << "," << bg->neurons.size() << ","
            << bg->connections.size() << "," << mean_n / n << "," << mean_c / n << "," << mean_sp / n << ","
            << mean_sil / n << "," << (solved ? 1 : 0) << "," << elapsed_s << "\n";
    gen_log.flush();
    if (!crit_probs.empty()) {
        if (generation == 0) { crit_n0 = mean_n / n; crit_c0 = std::max(1.0, mean_c / n); }
        if (crit_ring.size() >= 50) crit_ring.erase(crit_ring.begin());
        crit_ring.push_back({best, mean / n, static_cast<double>(bg->neurons.size()), mean_n / n, mean_c / n, static_cast<double>(species.size()), mean_sil / n});
    }

    // Utilidad por operador (Experimento 0)
    auto probs = selector->probabilities();
    if (!isl_logged.empty()) probs = isl_logged;
    if (!crit_probs.empty()) probs = crit_probs;
    struct Agg { int applied = 0, improved = 0; double sum = 0, mx = -1e300; };
    std::vector<Agg> all(ops.size()), nox(ops.size());
    for (const auto& g : genomes) {
        if (g.op < 0) continue;
        double d = g.fitness - g.parent_fitness;
        auto upd = [&](Agg& a) { a.applied++; if (d > 0) a.improved++; a.sum += d; a.mx = std::max(a.mx, d); };
        upd(all[g.op]);
        if (!g.from_crossover) upd(nox[g.op]);
    }
    for (size_t k = 0; k < ops.size(); k++) {
        auto& a = all[k]; auto& b = nox[k];
        op_log << generation << "," << k << "," << ops[k].op->name() << "," << probs[k] << ","
               << a.applied << "," << a.improved << "," << (a.applied ? a.sum / a.applied : 0.0) << ","
               << (a.applied ? a.mx : 0.0) << "," << b.applied << "," << b.improved << ","
               << (b.applied ? b.sum / b.applied : 0.0) << "," << (b.applied ? b.mx : 0.0) << "\n";
    }
    op_log.flush();
    if (ctx_log.is_open()) {
        for (int c = 0; c < selector->numContexts(); c++) {
            auto pc = selector->probabilities(c);
            for (size_t k = 0; k < ops.size(); k++)
                ctx_log << generation << "," << c << "," << k << "," << ops[k].op->name() << "," << pc[k] << "\n";
        }
        ctx_log.flush();
    }

    for (const auto& g : genomes)
        lineage_log << generation << "," << g.id << "," << g.species << "," << g.parent_a << "," << g.parent_b
                    << "," << (g.from_crossover ? 1 : 0) << "," << g.op << "," << g.parent_fitness << ","
                    << g.fitness << "," << g.neurons.size() << "," << g.connections.size() << ","
                    << g.numEnabled() << "," << g.total_spikes << "," << g.silent_fraction << "," << g.ctx << "\n";
    lineage_log.flush();
    if (sana_log.is_open() && generation % 25 == 0) logSana();

    if (cfg.verbose)
        std::cout << "gen " << generation << "  best " << best << "  mean " << mean / n
                  << "  best_ever " << best_ever.fitness << "  species " << species.size()
                  << "  size " << bg->neurons.size() << "/" << bg->connections.size()
                  << "  spikes " << mean_sp / n << "  " << elapsed_s << "s" << std::endl;
}

// ---------------------------------------------------------------- la red sana como señal (metodología, sección 62)

std::array<int, 2> Population::danoDe(const Genome& g) const {
    return {g.sensoresSueltos(cfg.sana_sensor == "camino"), std::max(0, static_cast<int>(g.neurons.size()) - sana_tope)};
}

// sana.csv: promedio en la población de sensores sueltos y de neuronas que sobran, parte de las redes sin daño y, con q y sarsa, la parte de los hijos que le tocaría a cada operador
// en cada casilla con la tabla de este momento, que es la que decide la generación siguiente (sin máscara; la primera generación se sortea con --probs).
void Population::logSana() {
    double su = 0, so = 0, sanas = 0; const double n = static_cast<double>(genomes.size());
    for (const auto& g : genomes) { const auto d = danoDe(g); su += d[0]; so += d[1]; sanas += d[0] + d[1] == 0; }
    sana_log << generation << "," << su / n << "," << so / n << "," << sanas / n;
    for (const auto& fila : selector->policyTable()) for (double x : fila) sana_log << "," << x;
    sana_log << "\n"; sana_log.flush();
}

// ---------------------------------------------------------------- reproduce

int Population::contextOf(double parent_fitness) const {
    int c = 0;
    for (double e : fitness_edges) if (parent_fitness > e) c++;
    return c;
}

void Population::reproduce() {
    // Umbrales de fitness para el contexto del padre (cuantiles de la población evaluada)
    fitness_edges.clear();
    if (!cfg.ctx_edges.empty()) {
        std::vector<double> f; f.reserve(genomes.size());
        for (const auto& g : genomes) f.push_back(g.fitness);
        std::sort(f.begin(), f.end());
        for (double q : cfg.ctx_edges) {
            size_t idx = static_cast<size_t>(std::min(1.0, std::max(0.0, q)) * (f.size() - 1));
            fitness_edges.push_back(f[idx]);
        }
    }
    // Fitness ajustado (fitness sharing) con desplazamiento para admitir fitness negativo
    // Con --talla, el fitness con que se eligen los padres lleva un castigo por alejarse del tamaño pedido
    std::vector<double> sel; sel.reserve(genomes.size());
    for (const auto& g : genomes) sel.push_back(g.fitness);
    if (cfg.talla > 0) {
        double m = 0, v = 0;
        for (double x : sel) m += x / sel.size();
        for (double x : sel) v += (x - m) * (x - m) / sel.size();
        const int ni = SnnController::inputNeuronsFor(env->obsDim(), cfg), no = SnnController::outputNeuronsFor(env->numOutputs(), cfg);
        for (size_t i = 0; i < genomes.size(); i++)
            sel[i] -= cfg.talla * std::sqrt(v) * (std::fabs(std::log2(genomes[i].neurons.size() / (cfg.forma_n_obj * (ni + no))))
                                                  + std::fabs(std::log2(std::max<size_t>(1, genomes[i].connections.size()) / (cfg.forma_c_obj * ni * no))));
    }
    const double fmin = *std::min_element(sel.begin(), sel.end());
    for (size_t i = 0; i < genomes.size(); i++) genomes[i].adjusted_fitness = (sel[i] - fmin + 1e-6);

    // Especies estancadas (la que contiene al mejor global siempre sobrevive)
    double gbest = -1e300; int gbest_species = -1;
    for (const auto& g : genomes) if (g.fitness > gbest) { gbest = g.fitness; gbest_species = g.species; }
    std::vector<Species*> alive;
    for (auto& sp : species) {
        bool stagnant = (generation - sp.last_improved) > cfg.stagnation_gens;
        if (!stagnant || sp.id == gbest_species) alive.push_back(&sp);
    }
    if (alive.empty()) for (auto& sp : species) alive.push_back(&sp);

    if (cfg.islands > 1) {
        // Islas: cuota fija de hijos por isla; el reparto entre las especies de la isla es el de siempre. Si ninguna especie de
        // una isla sigue viva (todas estancadas), entran todas las suyas.
        islandMixes();
        std::vector<Species*> all_alive;
        for (int isl = 0; isl < cfg.islands; isl++) {
            std::vector<Species*> a;
            for (Species* sp : alive) if (sp->island == isl) a.push_back(sp);
            if (a.empty()) for (auto& sp : species) if (sp.island == isl) a.push_back(&sp);
            if (a.empty()) throw std::runtime_error("isla sin especies");
            const int quota = cfg.pop_size / cfg.islands + (isl < cfg.pop_size % cfg.islands ? 1 : 0);
            double tot = 0.0;
            for (Species* sp : a) {
                sp->adj_sum = 0.0;
                for (size_t m : sp->members) sp->adj_sum += genomes[m].adjusted_fitness / sp->members.size();
                tot += sp->adj_sum;
            }
            int asg = 0;
            std::vector<std::pair<double, Species*>> fr;
            for (Species* sp : a) {
                double share = tot > 0 ? sp->adj_sum / tot * quota : static_cast<double>(quota) / a.size();
                sp->offspring = static_cast<int>(std::floor(share));
                asg += sp->offspring;
                fr.emplace_back(share - sp->offspring, sp);
            }
            std::stable_sort(fr.begin(), fr.end(), [](auto& x, auto& y) { return x.first > y.first; });
            for (size_t k = 0; asg < quota; k = (k + 1) % fr.size()) { fr[k].second->offspring++; asg++; }
            all_alive.insert(all_alive.end(), a.begin(), a.end());
        }
        alive = all_alive;
    } else {
        double total = 0.0;
        for (Species* sp : alive) {
            sp->adj_sum = 0.0;
            for (size_t m : sp->members) sp->adj_sum += genomes[m].adjusted_fitness / sp->members.size();
            total += sp->adj_sum;
        }
        // Reparto de descendencia (método de los restos mayores)
        int assigned = 0;
        std::vector<std::pair<double, Species*>> frac;
        for (Species* sp : alive) {
            double share = total > 0 ? sp->adj_sum / total * cfg.pop_size : static_cast<double>(cfg.pop_size) / alive.size();
            sp->offspring = static_cast<int>(std::floor(share));
            assigned += sp->offspring;
            frac.emplace_back(share - sp->offspring, sp);
        }
        std::sort(frac.begin(), frac.end(), [](auto& a, auto& b) { return a.first > b.first; });
        for (size_t k = 0; assigned < cfg.pop_size; k = (k + 1) % frac.size()) { frac[k].second->offspring++; assigned++; }
    }

    if (!sa_base.empty()) {
        sa_mean_neurons = 0; for (const auto& g : genomes) sa_mean_neurons += g.neurons.size();
        sa_mean_neurons /= genomes.size();
        sa_sum.assign(sa_base.size(), 0.0); sa_cnt = 0;
    }
    if (cfg.op_mask) mask_seen.assign(ops.size(), 0);
    {
        double nn = 0, cc = 0; for (const auto& g : genomes) { nn += g.neurons.size(); cc += g.connections.size(); }
        selector->observeShape(nn / genomes.size(), cc / genomes.size());
    }
    std::vector<Genome> next;
    next.reserve(cfg.pop_size);
    for (Species* sp : alive) {
        if (sp->offspring == 0) continue;
        std::vector<size_t> sorted = sp->members;
        std::sort(sorted.begin(), sorted.end(), [&](size_t a, size_t b) { return sel[a] > sel[b]; });
        int n_off = sp->offspring;

        if (static_cast<int>(sorted.size()) >= cfg.elitism_min_size) {
            Genome elite = genomes[sorted[0]];
            elite.parent_a = elite.id; elite.parent_b = -1; elite.op = -1;
            elite.from_crossover = false; elite.parent_fitness = elite.fitness;
            elite.id = next_genome_id++;
            next.push_back(std::move(elite));
            n_off--;
        }
        size_t n_pool = std::max<size_t>(1, static_cast<size_t>(std::ceil(cfg.survival_fraction * sorted.size())));
        std::vector<size_t> pool(sorted.begin(), sorted.begin() + n_pool);
        for (int k = 0; k < n_off; k++) next.push_back(makeChild(*sp, pool));
    }
    pair_parents.clear();
    if (cfg.credit == "par" || cfg.credit == "pardelay") {   // §26: padres de los hijos sin cruce que no siguen como élite
        std::unordered_map<long, size_t> old_idx;
        for (size_t i = 0; i < genomes.size(); i++) old_idx[genomes[i].id] = i;
        std::unordered_map<long, int> have;            // padres ya presentes: la copia élite se evalúa en estos episodios
        for (const auto& g : next) if (g.op < 0 && !g.from_crossover) have[g.parent_a] = 1;
        for (const auto& g : next) {
            if (g.op < 0 || g.from_crossover || have.count(g.parent_a)) continue;
            auto it = old_idx.find(g.parent_a);
            if (it == old_idx.end()) continue;
            have[g.parent_a] = 1;
            pair_parents.push_back(genomes[it->second]);
        }
    }
    genomes = std::move(next);
    if (!sa_base.empty() && sa_cnt > 0) {
        for (auto& x : sa_sum) x /= sa_cnt;
        selector->setLoggedProbs(sa_sum);
    }
}

// ---- islas: mezclas en competencia (§20) ----
double Population::islUrand() {
    unsigned long long z = (isl_rs += 0x9E3779B97F4A7C15ULL);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    z ^= z >> 31;
    return (z >> 11) * (1.0 / 9007199254740992.0);
}

std::vector<double> Population::islandLambda() const {
    return { std::max(0.0, std::min(1.0, isl_lambda_c - cfg.island_h)), std::max(0.0, std::min(1.0, isl_lambda_c + cfg.island_h)) };
}

void Population::islandMixes() {
    const size_t n = isl_base.size();
    isl_probs.assign(2, std::vector<double>(n, 0.0));
    std::vector<double> z, lam;
    if (cfg.island_mode == "lambda") { z = selector->zscores(); if (z.size() != n) z.assign(n, 0.0); lam = islandLambda(); }
    const double floor = cfg.aos_pmin / 2.0;
    for (int k = 0; k < 2; k++) {
        double s = 0;
        for (size_t i = 0; i < n; i++) {
            double l = cfg.island_mode == "free" ? isl_theta[k][i] : (cfg.island_mode == "lambda" ? cfg.aos_eta * lam[k] * z[i] : 0.0);
            isl_probs[k][i] = isl_base[i] * std::exp(l); s += isl_probs[k][i];
        }
        for (auto& x : isl_probs[k]) x = std::max(floor, x / s);
        s = std::accumulate(isl_probs[k].begin(), isl_probs[k].end(), 0.0);
        for (auto& x : isl_probs[k]) x /= s;
    }
    isl_logged.assign(n, 0.0);
    for (size_t i = 0; i < n; i++) isl_logged[i] = 0.5 * (isl_probs[0][i] + isl_probs[1][i]);
}

void Population::islandStep() {
    if (cfg.islands < 2) return;
    // Puntaje de cada isla en esta generación: media de su cuartil superior (las dos islas se evalúan en los mismos episodios).
    std::vector<double> f[2]; double m = 0, v = 0;
    for (const auto& g : genomes) { f[g.island].push_back(g.fitness); m += g.fitness; }
    m /= genomes.size();
    for (const auto& g : genomes) v += (g.fitness - m) * (g.fitness - m);
    const double sd = std::sqrt(v / genomes.size());
    double sc[2];
    for (int k = 0; k < 2; k++) {
        if (f[k].empty()) { sc[k] = m; continue; }
        std::sort(f[k].begin(), f[k].end(), std::greater<double>());
        size_t kk = std::max<size_t>(1, f[k].size() / 4);
        sc[k] = std::accumulate(f[k].begin(), f[k].begin() + kk, 0.0) / kk;
    }
    isl_d.push_back((sc[0] - sc[1]) / (sd + 1e-9));
    if (static_cast<int>(isl_d.size()) < isl_window) return;
    // Evidencia: pendiente de la diferencia a lo largo de la ventana (¿qué isla progresa más?) y su estadístico t.
    const int n = static_cast<int>(isl_d.size());
    double xb = (n - 1) / 2.0, yb = std::accumulate(isl_d.begin(), isl_d.end(), 0.0) / n, sxx = 0, sxy = 0;
    for (int i = 0; i < n; i++) { sxx += (i - xb) * (i - xb); sxy += (i - xb) * (isl_d[i] - yb); }
    const double b = sxy / sxx; double ss = 0;
    for (int i = 0; i < n; i++) { double r = isl_d[i] - yb - b * (i - xb); ss += r * r; }
    const double se = std::sqrt(ss / std::max(1, n - 2) / sxx), t = se > 0 ? b / se : 0.0;
    const int win = t > cfg.island_t ? 0 : (t < -cfg.island_t ? 1 : -1);
    if (win >= 0 && cfg.island_mode == "free") {
        const int lose = 1 - win;
        for (size_t i = 0; i < isl_theta[lose].size(); i++) {
            double u1 = std::max(1e-300, islUrand()), u2 = islUrand();
            isl_theta[lose][i] = std::max(-3.0, std::min(3.0, isl_theta[win][i] + cfg.island_sigma * std::sqrt(-2.0 * std::log(u1)) * std::cos(6.283185307179586 * u2)));
        }
    }
    if (win >= 0 && cfg.island_mode == "lambda")      // la isla 1 es la de lambda mayor
        isl_lambda_c = std::max(cfg.island_h, std::min(1.0 - cfg.island_h, isl_lambda_c + (win == 1 ? cfg.island_step : -cfg.island_step)));
    // Migración: el campeón de la isla más avanzada reemplaza al peor de la otra (las dos parten parejas la ventana siguiente).
    const int lead = sc[0] >= sc[1] ? 0 : 1, other = 1 - lead;
    int bi = -1, wi = -1;
    for (size_t i = 0; i < genomes.size(); i++) {
        if (genomes[i].island == lead  && (bi < 0 || genomes[i].fitness > genomes[bi].fitness)) bi = static_cast<int>(i);
        if (genomes[i].island == other && (wi < 0 || genomes[i].fitness < genomes[wi].fitness)) wi = static_cast<int>(i);
    }
    if (bi >= 0 && wi >= 0) {
        Genome c = genomes[bi];
        c.parent_a = c.id; c.parent_b = -1; c.op = -1; c.from_crossover = false; c.parent_fitness = c.fitness;
        c.id = next_genome_id++; c.island = other;
        genomes[wi] = std::move(c);
    }
    isl_decisions++;
    if (isl_log.is_open()) {
        isl_log << generation << "," << t << "," << win << "," << sc[0] << "," << sc[1] << "," << isl_lambda_c;
        islandMixes();
        for (int k = 0; k < 2; k++) for (double x : isl_probs[k]) isl_log << "," << x;
        isl_log << "\n"; isl_log.flush();
    }
    isl_d.clear();
}

// ---- sa: política de mutación heredada ----
double Population::saUrand() {                        // splitmix64 → [0, 1)
    unsigned long long z = (sa_rs += 0x9E3779B97F4A7C15ULL);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    z ^= z >> 31;
    return (z >> 11) * (1.0 / 9007199254740992.0);
}

std::vector<double> Population::saProbs(const Genome& g) const {
    const size_t n = sa_base.size();
    std::vector<double> p(n);
    double s = 0;
    for (size_t i = 0; i < n; i++) {
        double l = g.sa[i];
        for (int f = 0; f < sa_feats; f++) l += g.sa[n * (1 + f) + i] * sa_x[f];
        p[i] = sa_base[i] * std::exp(std::max(-6.0, std::min(6.0, l))); s += p[i];
    }
    const double floor = cfg.aos_pmin / 2.0;
    for (auto& x : p) x = std::max(floor, x / s);
    s = std::accumulate(p.begin(), p.end(), 0.0);
    for (auto& x : p) x /= s;
    return p;
}

Genome Population::makeChild(const Species& sp, const std::vector<size_t>& pool) {
    std::uniform_int_distribution<size_t> pick(0, pool.size() - 1);
    std::bernoulli_distribution do_cross(selector->crossoverAllowed() ? cfg.crossover_prob : 0.0), inter(cfg.interspecies_prob);
    const Genome& pa = genomes[pool[pick(rng)]];
    Genome child;

    const Genome* pb = nullptr;
    if (do_cross(rng)) {
        if (inter(rng) && genomes.size() > 1) {
            if (cfg.islands > 1) {                      // el cruce entre especies no sale de la isla
                std::vector<size_t> idx;
                for (size_t i = 0; i < genomes.size(); i++) if (genomes[i].island == pa.island) idx.push_back(i);
                std::uniform_int_distribution<size_t> any(0, idx.size() - 1);
                pb = &genomes[idx[any(rng)]];
            } else {
            std::uniform_int_distribution<size_t> any(0, genomes.size() - 1);
            pb = &genomes[any(rng)];
            }
        } else if (pool.size() > 1) {
            pb = &genomes[pool[pick(rng)]];
        }
        if (pb == &pa) pb = nullptr;
    }
    if (pb) {
        bool equal = std::fabs(pa.fitness - pb->fitness) < 1e-12;
        bool primero = pa.fitness >= pb->fitness;
        if (equal && cfg.tie_rule == "chica") { primero = pa.connections.size() <= pb->connections.size(); equal = false; }
        const Genome& fit = primero ? pa : *pb;
        const Genome& oth = primero ? *pb : pa;
        child = crossover(fit, oth, equal, rng, cfg);
        child.sa = fit.sa;
        child.island = fit.island;
        if (!cfg.recurrent) removeCycles(child);
        child.parent_a = fit.id; child.parent_b = oth.id;
        child.from_crossover = true;
        child.parent_fitness = std::max(pa.fitness, pb->fitness);
        child.parent_hidden = fit.numHidden(); child.parent_conns = static_cast<int>(fit.connections.size());
    } else {
        child = pa;
        child.parent_a = pa.id; child.parent_b = -1;
        child.from_crossover = false;
        child.parent_fitness = pa.fitness;
        child.parent_hidden = pa.numHidden(); child.parent_conns = static_cast<int>(pa.connections.size());
    }
    child.id = next_genome_id++;
    child.species = sp.id;
    child.fitness = 0; child.adjusted_fitness = 0; child.op = -1;
    child.sana_r = 0; child.sana_sig = 0;
    child.ctx = contextOf(child.parent_fitness);
    if (!sa_base.empty()) {
        // La política cambia antes de usarse (como los parámetros de estrategia en las estrategias evolutivas).
        if (saUrand() < cfg.sa_rate) {
            size_t k = static_cast<size_t>(saUrand() * child.sa.size()) % child.sa.size();
            double u1 = std::max(1e-300, saUrand()), u2 = saUrand();
            child.sa[k] += cfg.sa_sigma * std::sqrt(-2.0 * std::log(u1)) * std::cos(6.283185307179586 * u2);
        }
        sa_x[0] = std::max(-1.0, std::min(1.0, std::log2(child.neurons.size() / std::max(1.0, sa_mean_neurons))));
        sa_x[1] = static_cast<double>(generation) / std::max(1, cfg.generations) - 0.5;
        sa_x[2] = pa.fitness > pa.parent_fitness ? 0.5 : -0.5;
        sa_x[3] = std::min(1.0, static_cast<double>(generation - sp.last_improved) / std::max(1, cfg.stagnation_gens)) - 0.5;
    }
    applyOperator(child);
    (void)sp;
    return child;
}

void Population::applyOperator(Genome& child) {
    MutationContext ctx{child, rng, tracker, cfg};
    const double n_b = static_cast<double>(child.neurons.size()), c_b = static_cast<double>(child.connections.size());   // tamaño antes del operador
    const auto antes = sana_on ? danoDe(child) : std::array<int, 2>{0, 0};                                                 // y su daño, ya hecho el cruce
    const bool primera = !case_probs.empty() && (generation <= 1 || (caso_rama && generation == adopt_gen + 1));          // la primera generación se sortea con la mezcla de partida
    auto done = [&](int k) {
        if (selector->dropsOrphans())                  // sólo en el modo sharpneat
            child.neurons.erase(std::remove_if(child.neurons.begin(), child.neurons.end(), [&](const NeuronGene& u) {
                return u.role == Role::Hidden && std::none_of(child.connections.begin(), child.connections.end(), [&](const ConnectionGene& c) { return c.pre == u.id || c.post == u.id; }); }), child.neurons.end());
        child.op = k; selector->applied(k, n_b, c_b, static_cast<double>(child.neurons.size()), static_cast<double>(child.connections.size()));
        if (sana_on) { const auto d = danoDe(child); child.sana_r = antes[0] + antes[1] - d[0] - d[1]; child.sana_sig = casillaSana(d[0], d[1]); }
    };
    std::vector<double> sp;
    if (!sa_base.empty()) {
        sp = saProbs(child);
        for (size_t i = 0; i < sp.size(); i++) sa_sum[i] += sp[i];
        sa_cnt++;
    }
    selector->observeChild(n_b, c_b);
    if (sana_on) selector->observeHealth(antes[0], antes[1]);
    if (const int c = selector->stateOfChild(); c >= 0) child.ctx = c;
    if (cfg.op_mask) {                                 // sólo entre los operadores que este hijo puede recibir
        std::vector<double> p = !crit_probs.empty() ? crit_probs : primera ? case_probs : selector->probabilities(child.ctx);
        std::vector<char> can(p.size(), 0);
        for (size_t i = 0; i < p.size(); i++) if (ops[i].op->applicable(child, cfg)) { mask_seen[i]++; can[i] = 1; }
        if (auto q = selector->probabilitiesFor(can); !q.empty() && crit_probs.empty() && !primera) p = q;
        for (size_t i = 0; i < p.size(); i++) if (!can[i]) p[i] = 0.0;
        while (std::accumulate(p.begin(), p.end(), 0.0) > 0.0) {
            const int k = std::discrete_distribution<int>(p.begin(), p.end())(rng);
            if (ops[k].op->apply(ctx)) { done(k); return; }
            p[k] = 0.0;
        }
        child.op = -1;
        return;
    }
    for (int t = 0; t < cfg.max_operator_tries; t++) {
        int k;
        if (!sp.empty()) {
            std::discrete_distribution<int> d(sp.begin(), sp.end());
            k = d(rng);
        } else if (!crit_probs.empty()) {
            std::discrete_distribution<int> d(crit_probs.begin(), crit_probs.end());
            k = d(rng);
        } else if (!isl_probs.empty()) {
            const auto& ip = isl_probs[child.island];
            std::discrete_distribution<int> d(ip.begin(), ip.end());
            k = d(rng);
        } else if (primera) {
            std::discrete_distribution<int> d(case_probs.begin(), case_probs.end());
            k = d(rng);
            selector->forced(k);
        } else {
            k = selector->select(rng, child.ctx);
        }
        if (ops[k].op->apply(ctx)) { done(k); return; }
        selector->failed(k);
    }
    child.op = -1;
}

// ---------------------------------------------------------------- sonda de operadores (--opprobe)

// Qué le hace cada operador del menú a los padres de una población guardada. Los padres se sortean como en reproduce() (especies por su
// reparto de descendencia, padre al azar entre el tercio superior de la especie) y son LOS MISMOS para todos los operadores; cada hijo
// recibe un solo operador, sin cruce previo (salvo el tipo `cruce`). Padres e hijos se evalúan en los mismos episodios, que no se usan en
// ninguna otra parte. Escribe una fila por individuo: op = -1 para los padres. No evoluciona ni modifica la corrida.
void Population::probeOperators() {
    const int N = cfg.opprobe_children, E = cfg.opprobe_episodes;
    double fmin = 1e300, gbest = -1e300; int gsp = -1;
    for (const auto& g : genomes) { fmin = std::min(fmin, g.fitness); if (g.fitness > gbest) { gbest = g.fitness; gsp = g.species; } }
    std::vector<const Species*> alive; std::vector<double> share; std::vector<std::vector<size_t>> pools;
    for (int pass = 0; pass < 2 && alive.empty(); pass++)
        for (const auto& sp : species) if (!sp.members.empty() && (pass || generation + 1 - sp.last_improved <= cfg.stagnation_gens || sp.id == gsp)) alive.push_back(&sp);
    for (const Species* sp : alive) {
        double s = 0; for (size_t m : sp->members) s += (genomes[m].fitness - fmin + 1e-6) / sp->members.size();
        share.push_back(s);
        std::vector<size_t> v = sp->members;
        std::sort(v.begin(), v.end(), [&](size_t a, size_t b) { return genomes[a].fitness > genomes[b].fitness; });
        v.resize(std::max<size_t>(1, static_cast<size_t>(std::ceil(cfg.survival_fraction * v.size()))));
        pools.push_back(v);
    }
    Rng pr(mixSeed(cfg.seed, 888888u, generation));
    std::vector<size_t> pa(N), pb(N);
    for (int c = 0; c < N; c++) {
        const size_t s = std::discrete_distribution<size_t>(share.begin(), share.end())(pr);
        std::uniform_int_distribution<size_t> pick(0, pools[s].size() - 1);
        pa[c] = pools[s][pick(pr)]; pb[c] = pools[s][pick(pr)];
    }
    struct Row { int op, rep, parent, ok; Genome g; std::vector<double> f; };
    std::vector<Row> rows;
    for (size_t i = 0; i < genomes.size(); i++) if (std::count(pa.begin(), pa.end(), i) > 0) rows.push_back({-1, -1, static_cast<int>(i), 1, genomes[i], {}});
    for (size_t k = 0; k < ops.size(); k++)
        for (int c = 0; c < N; c++) {
            Rng cr(mixSeed(cfg.seed + 1000003ull * (k + 1), generation, c));
            Row r{static_cast<int>(k), c, static_cast<int>(pa[c]), 1, genomes[pa[c]], {}};
            if (ops[k].op->wantsMate() && pa[c] != pb[c]) {
                const Genome &x = genomes[pa[c]], &y = genomes[pb[c]]; const bool xf = x.fitness >= y.fitness;
                r.g = crossover(xf ? x : y, xf ? y : x, std::fabs(x.fitness - y.fitness) < 1e-12, cr, cfg);
            }
            MutationContext ctx{r.g, cr, tracker, cfg};
            r.ok = ops[k].op->apply(ctx) ? 1 : 0;
            rows.push_back(std::move(r));
        }
    #pragma omp parallel for schedule(dynamic)
    for (size_t i = 0; i < rows.size(); i++) {
        if (!rows[i].ok) continue;
        Network net = buildNetwork(rows[i].g, cfg);
        for (int e = 0; e < E; e++) rows[i].f.push_back(env->evaluate(net, cfg, mixSeed(cfg.seed, 666666u + generation, e), nullptr));
    }
    std::ofstream f(cfg.opprobe_out);
    f << "gen,op,nombre,rep,padre,fit_guardado,aplicado,neuronas,conex";
    for (int e = 0; e < E; e++) f << ",f" << e;
    f << "\n";
    for (const auto& r : rows) {
        f << generation << "," << r.op << "," << (r.op < 0 ? "padre" : ops[r.op].op->name()) << "," << r.rep << "," << r.parent << "," << genomes[r.parent].fitness << "," << r.ok
          << "," << r.g.neurons.size() << "," << r.g.connections.size();
        for (int e = 0; e < E; e++) { f << ","; if (r.ok) f << r.f[e]; }
        f << "\n";
    }
    if (!f) throw std::runtime_error("--opprobe: no se pudo escribir " + cfg.opprobe_out);
}

// Elimina (deshabilitando) conexiones que cierren ciclos; sólo en modo feed-forward.
void Population::removeCycles(Genome& g) const {
    Genome acc; acc.neurons = g.neurons;
    for (auto& c : g.connections) {
        if (c.enabled && acc.createsCycle(c.pre, c.post)) c.enabled = false;
        acc.connections.push_back(c);
    }
}

// ---------------------------------------------------------------- checkpoints

// Al reanudar, los logs conservan sólo las filas con gen <= generación del punto de control y siguen en append.
static void truncateLog(const std::string& path, int gen) {
    std::ifstream in(path);
    if (!in) return;
    std::vector<std::string> keep; std::string line;
    if (std::getline(in, line)) keep.push_back(line);            // cabecera
    while (std::getline(in, line)) {
        if (line.empty()) continue;
        int g = std::atoi(line.c_str());
        if (g <= gen) keep.push_back(line);
    }
    in.close();
    std::ofstream out(path, std::ios::trunc);
    for (const auto& l : keep) out << l << "\n";
}

void Population::openLogs(bool resume) {
    const std::string gen_p = cfg.out_dir + "/gen.csv", op_p = cfg.out_dir + "/ops.csv", lin_p = cfg.out_dir + "/lineage.csv",
                      ctx_p = cfg.out_dir + "/ctx_probs.csv", test_p = cfg.out_dir + "/test.csv";
    const std::string crit_p = cfg.out_dir + "/critico.csv";
    if (!cfg.policy_file.empty()) {
        const std::string pol_p = cfg.out_dir + "/politica.csv";
        const bool has = resume && !adopt_now;
        if (has) truncateLog(pol_p, generation);
        pol_log.open(pol_p, has ? std::ios::app : std::ios::trunc);
        if (!has) {
            pol_log << "gen,frac,L,trend,neur,grow,conns,best_neur,species,silent,Tb,Tm,celda,accion,prob,premio";
            if (!pol.direct) for (size_t a = 0; a < pol.act.size(); a++) pol_log << ",pi_" << a;
            for (const auto& o : ops) pol_log << ",p_" << o.op->name();
            pol_log << "\n";
        }
        pol_log.precision(17);
    } else if (!crit_probs.empty()) {
        if (resume && !adopt_now) { truncateLog(crit_p, generation); crit_log.open(crit_p, std::ios::app); }
        else {
            crit_log.open(crit_p);
            crit_log << "gen,frac,L,trend,neur,grow,conns,best_neur,species,silent,Tb,Tm,q_cur,q_tgt,moved";
            for (const auto& o : ops) crit_log << ",t_" << o.op->name();
            for (const auto& o : ops) crit_log << ",p_" << o.op->name();
            crit_log << "\n";
        }
        crit_log.precision(17);
    }
    const std::string isl_p = cfg.out_dir + "/islas.csv";
    if (cfg.islands > 1) {
        if (resume) { truncateLog(isl_p, generation); isl_log.open(isl_p, std::ios::app); }
        else {
            isl_log.open(isl_p);
            isl_log << "gen,t,gana,puntaje0,puntaje1,lambda_c";
            for (int k = 0; k < 2; k++) for (const auto& o : ops) isl_log << ",p" << k << "_" << o.op->name();
            isl_log << "\n";
        }
    }
    const std::string par_p = cfg.out_dir + "/par.csv";
    if (cfg.credit == "par" || cfg.credit == "pardelay") {
        if (resume) { truncateLog(par_p, generation); par_log.open(par_p, std::ios::app); }
        else { par_log.open(par_p); par_log << "gen,op_id,op_name,padres_extra,sin_cruce,neutros,mejoran,empeoran\n"; }
    }
    if (sana_on) {
        const std::string sana_p = cfg.out_dir + "/sana.csv";
        const bool has = resume && !adopt_now && std::filesystem::exists(sana_p);
        if (has) truncateLog(sana_p, generation);
        sana_log.open(sana_p, has ? std::ios::app : std::ios::trunc);
        if (!has) {
            sana_log << "gen,sueltos,sobran,sanas";
            for (size_t c = 0; c < selector->policyTable().size(); c++) for (const auto& o : ops) sana_log << ",p" << c << "_" << o.op->name();
            sana_log << "\n";
            if (adopt_now && generation % 25 == 0) logSana();   // la población de la que parte la rama
        }
    }
    if (resume) {
        for (const auto& p : {gen_p, op_p, lin_p, ctx_p, test_p}) truncateLog(p, generation);
        gen_log.open(gen_p, std::ios::app); op_log.open(op_p, std::ios::app); lineage_log.open(lin_p, std::ios::app);
        if (selector->numContexts() > 1) ctx_log.open(ctx_p, std::ios::app);
        if (cfg.test_every > 0 && std::filesystem::exists(test_p)) test_log.open(test_p, std::ios::app);
        return;
    }
    gen_log.open(gen_p);
    op_log.open(op_p);
    lineage_log.open(lin_p);
    gen_log << "gen,evals,best_fit,mean_fit,best_ever,n_species,compat_threshold,"
               "best_neurons,best_conns,mean_neurons,mean_conns,mean_spikes,mean_silent,solved,elapsed_s\n";
    op_log << "gen,op_id,op_name,prob,applied,improved,mean_delta,max_delta,"
              "applied_nox,improved_nox,mean_delta_nox,max_delta_nox\n";
    lineage_log << "gen,id,species,parent_a,parent_b,crossover,op,parent_fitness,fitness,"
                   "neurons,conns,enabled,total_spikes,silent_fraction,ctx\n";
    if (selector->numContexts() > 1) {
        ctx_log.open(ctx_p);
        ctx_log << "gen,ctx,op_id,op_name,prob\n";
    }
}

void Population::saveCheckpoint() const {
    const std::string tmp = cfg.out_dir + "/checkpoint.tmp", final = cfg.out_dir + "/checkpoint.txt";
    {
        std::ofstream f(tmp);
        f.precision(17);
        f << "neat_ckpt 1\n" << generation << " " << evaluations << " " << next_species_id << " " << next_genome_id << " "
          << (solved ? 1 : 0) << " " << solved_gen << " " << cfg.compat_threshold << "\n";
        f << "rng " << rng << "\n";
        f << "tracker " << tracker.next_innov << " " << tracker.next_node << " " << tracker.conn_innov.size() << " "
          << tracker.split_node.size() << "\n";
        for (const auto& [k, v] : tracker.conn_innov) f << k.first << " " << k.second << " " << v << "\n";
        for (const auto& [k, v] : tracker.split_node) f << k << " " << v << "\n";
        f << "genomes " << genomes.size() << "\n";
        for (const auto& g : genomes) writeGenomeRaw(f, g);
        f << "species " << species.size() << "\n";
        for (const auto& sp : species) {
            f << sp.id << " " << sp.best_fitness << " " << sp.last_improved << " " << sp.age << " " << sp.members.size();
            for (size_t m : sp.members) f << " " << m;
            f << "\n";
            writeGenomeRaw(f, sp.representative);
        }
        f << "best_ever\n"; writeGenomeRaw(f, best_ever);
        f << "ancestry " << ancestry.size() << "\n";
        for (const auto& [id, a] : ancestry) f << id << " " << a.op << " " << a.parent_a << " " << a.gen << " " << a.ctx << "\n";
        if (cfg.credit == "pardelay") {
            f << "pending " << pending.size() << "\n";
            for (const auto& [id, p] : pending) f << id << " " << p.op << " " << p.gen << " " << p.ctx << "\n";
        }
        if (adopt_gen >= 0) { f << "adoptado " << adopt_gen << "\n"; writeGenomeRaw(f, best_post); }
        f << "selector\n"; selector->save(f);
        if (!sa_base.empty()) {
            f << "sa " << genomes.size() << " " << sa_base.size() * (1 + sa_feats) << " " << sa_rs << "\n";
            for (const auto& g : genomes) { for (size_t i = 0; i < g.sa.size(); i++) f << g.sa[i] << (i + 1 < g.sa.size() ? " " : "\n"); }
        }
        if (cfg.islands > 1) {
            f << "islas " << genomes.size() << " " << isl_base.size() << " " << isl_rs << " " << isl_lambda_c << " " << isl_decisions << " " << isl_d.size() << "\n";
            for (size_t i = 0; i < genomes.size(); i++) f << genomes[i].island << (i + 1 < genomes.size() ? " " : "\n");
            for (int k = 0; k < 2; k++) for (size_t i = 0; i < isl_theta[k].size(); i++) f << isl_theta[k][i] << (i + 1 < isl_theta[k].size() ? " " : "\n");
            for (double x : isl_d) f << x << " ";
            f << "\n";
        }
        if (!crit_probs.empty()) {
            f << "critico " << crit_probs.size() << " " << crit_L.size() << " " << crit_ring.size() << " " << crit_n0 << " " << crit_c0 << "\n";
            for (double x : crit_probs) f << x << " ";
            f << "\n";
            for (size_t i = 0; i < crit_L.size(); i++) f << crit_L[i] << " " << crit_neur[i] << " ";
            f << "\n";
            for (const auto& r : crit_ring) for (double x : r) f << x << " ";
            f << "\n";
        }
        f << "end\n";
        if (!f) throw std::runtime_error("no se pudo escribir " + tmp);
    }
    std::filesystem::rename(tmp, final);
    if (cfg.keep_checkpoints) {
        std::filesystem::create_directories(cfg.out_dir + "/ckpt");
        char name[32]; std::snprintf(name, sizeof name, "/ckpt/gen_%05d.txt", generation);
        std::filesystem::copy_file(final, cfg.out_dir + name, std::filesystem::copy_options::overwrite_existing);
    }
}

bool Population::loadCheckpoint(const std::string& path) {
    std::ifstream f(path);
    if (!f) return false;
    std::string tag; int ver;
    f >> tag >> ver;
    if (tag != "neat_ckpt" || ver != 1) throw std::runtime_error("formato de checkpoint desconocido en " + path);
    int sv;
    f >> generation >> evaluations >> next_species_id >> next_genome_id >> sv >> solved_gen >> cfg.compat_threshold;
    solved = sv != 0;
    f >> tag >> rng;
    size_t nconn, nsplit;
    f >> tag >> tracker.next_innov >> tracker.next_node >> nconn >> nsplit;
    tracker.conn_innov.clear(); tracker.split_node.clear();
    for (size_t i = 0; i < nconn; i++) { int a, b, v; f >> a >> b >> v; tracker.conn_innov[{a, b}] = v; }
    for (size_t i = 0; i < nsplit; i++) { int a, v; f >> a >> v; tracker.split_node[a] = v; }
    size_t n;
    f >> tag >> n; genomes.clear(); genomes.reserve(n);
    for (size_t i = 0; i < n; i++) genomes.push_back(readGenomeRaw(f));
    if (const int pide = SnnController::outputNeuronsFor(env->numOutputs(), cfg); n > 0 && genomes[0].numOutputs() != pide)
        throw std::runtime_error("la población guardada tiene " + std::to_string(genomes[0].numOutputs()) + " neuronas de salida y se piden " + std::to_string(pide) + ": revisar --motor-copias");
    f >> tag >> n; species.clear();
    for (size_t i = 0; i < n; i++) {
        Species sp; size_t nm;
        f >> sp.id >> sp.best_fitness >> sp.last_improved >> sp.age >> nm;
        sp.members.resize(nm); for (auto& m : sp.members) f >> m;
        sp.representative = readGenomeRaw(f);
        species.push_back(std::move(sp));
    }
    f >> tag; best_ever = readGenomeRaw(f);
    f >> tag >> n; ancestry.clear();
    for (size_t i = 0; i < n; i++) { long id; AncestorRecord a; f >> id >> a.op >> a.parent_a >> a.gen >> a.ctx; ancestry[id] = a; }
    f >> tag;
    pending.clear();
    if (tag == "pending") {
        f >> n;
        for (size_t i = 0; i < n; i++) { long id; Pending p; f >> id >> p.op >> p.gen >> p.ctx; pending[id] = p; }
        f >> tag;
    }
    if (tag == "adoptado") { f >> adopt_gen; best_post = readGenomeRaw(f); f >> tag; }
    if (cfg.adopt && adopt_gen < 0) {            // primera vez: lo que queda del archivo es el estado de otro método de selección
        while (tag != "end" && f >> tag) {}
        if (tag != "end") throw std::runtime_error("checkpoint incompleto o corrupto: " + path);
        ancestry.clear(); pending.clear();
        adopt_gen = generation; adopt_now = true;
        return true;
    }
    selector->load(f);
    f >> tag;
    if (tag == "sa") {
        size_t ng, dim; f >> ng >> dim >> sa_rs;
        if (ng != genomes.size() || dim != sa_base.size() * (1 + sa_feats)) throw std::runtime_error("checkpoint: política sa incompatible");
        for (auto& g : genomes) { g.sa.assign(dim, 0.0); for (auto& x : g.sa) f >> x; }
        f >> tag;
    }
    if (tag == "islas") {
        size_t ng, dim, nd; f >> ng >> dim >> isl_rs >> isl_lambda_c >> isl_decisions >> nd;
        if (cfg.islands < 2 || ng != genomes.size() || dim != isl_base.size()) throw std::runtime_error("checkpoint: islas incompatibles");
        for (auto& g : genomes) f >> g.island;
        for (int k = 0; k < 2; k++) for (auto& x : isl_theta[k]) f >> x;
        isl_d.assign(nd, 0.0); for (auto& x : isl_d) f >> x;
        for (auto& sp : species) if (!sp.members.empty()) sp.island = genomes[sp.members[0]].island;
        f >> tag;
    }
    if (tag == "critico") {
        size_t dim, nl, nr; f >> dim >> nl >> nr >> crit_n0 >> crit_c0;
        if (crit_probs.empty() || dim != crit_probs.size()) throw std::runtime_error("checkpoint: crítico incompatible");
        for (auto& x : crit_probs) f >> x;
        crit_L.assign(nl, 0.0); crit_neur.assign(nl, 0.0);
        for (size_t i = 0; i < nl; i++) {                      // el nivel puede ser nan (se escribe como texto)
            std::string a, b; f >> a >> b; crit_L[i] = std::strtod(a.c_str(), nullptr); crit_neur[i] = std::strtod(b.c_str(), nullptr);
        }
        crit_ring.assign(nr, {});
        for (auto& r : crit_ring) for (auto& x : r) { std::string a; f >> a; x = std::strtod(a.c_str(), nullptr); }
        f >> tag;
    } else if (!crit_probs.empty()) throw std::runtime_error("checkpoint: no trae el estado del crítico o de la política (para continuar otra corrida: --adopt)");
    if (!f || tag != "end") throw std::runtime_error("checkpoint incompleto o corrupto: " + path);
    return true;
}

// ---------------------------------------------------------------- dump

static void dumpGenome(const Genome& g, const std::string& path);
void Population::writeBestGenome() const {
    if (best_post.id >= 0) dumpGenome(best_post, cfg.out_dir + "/best_genome_post.txt");
    dumpGenome(best_ever, cfg.out_dir + "/best_genome.txt");
}
static void dumpGenome(const Genome& best_ever, const std::string& path) {
    std::ofstream f(path);
    f << best_ever.summary() << "\nneurons (id role type i_offset tau_exc tau_inh):\n";
    for (const auto& n : best_ever.neurons)
        f << "  " << n.id << " " << (n.role == Role::Input ? "in" : n.role == Role::Output ? "out" : "hid")
          << " " << typeName(n.type) << " " << n.i_offset << " " << n.tau_exc << " " << n.tau_inh << "\n";
    f << "connections (innov pre->post magnitude polarity enabled):\n";
    for (const auto& c : best_ever.connections)
        f << "  " << c.innov << " " << c.pre << "->" << c.post << " " << c.magnitude
          << (c.excitatory ? " exc " : " inh ") << (c.enabled ? "on" : "off") << "\n";
}

// Generalización: el mejor genoma de la corrida sobre cfg.test_episodes episodios con semillas nunca usadas en el
// entrenamiento (mixSeed con un marcador fijo). Útil cuando las condiciones del episodio son aleatorias (lunar, npcp):
// el fitness de entrenamiento con pocos episodios fijos puede ser memorización.
void Population::testGeneralization(const Genome& champ, const std::string& suffix) {
    const int n = cfg.test_episodes;
    std::vector<double> r(n);
    #pragma omp parallel for schedule(dynamic)
    for (int e = 0; e < n; e++) {
        Network net = buildNetwork(champ, cfg);
        r[e] = env->evaluate(net, cfg, mixSeed(cfg.seed, 777777u, 1000u + e), nullptr);
    }
    std::vector<double> sorted(r); std::sort(sorted.begin(), sorted.end());
    double mean = 0; for (double v : r) mean += v; mean /= n;
    int above = 0; for (double v : r) if (v >= env->solvedThreshold()) above++;
    std::ofstream f(cfg.out_dir + "/generalization" + suffix + ".txt");
    f << "train_fitness=" << champ.fitness << "\ntest_episodes=" << n << "\ntest_mean=" << mean
      << "\ntest_median=" << sorted[n / 2] << "\ntest_min=" << sorted.front() << "\ntest_max=" << sorted.back()
      << "\ntest_solved_fraction=" << static_cast<double>(above) / n << "\n";
    if (cfg.verbose)
        std::cout << "Generalización del mejor (" << n << " episodios nuevos): media " << mean << " mediana " << sorted[n / 2]
                  << " min " << sorted.front() << " max " << sorted.back() << " (entrenamiento " << champ.fitness << ")\n";
}

// Media de n episodios reservados (semillas marker + e, nunca usadas en el entrenamiento ni en el test final).
double Population::heldOut(const Genome& g, unsigned marker, int n) {
    std::vector<double> r(n);
    #pragma omp parallel for schedule(dynamic)
    for (int e = 0; e < n; e++) {
        Network net = buildNetwork(g, cfg);
        r[e] = env->evaluate(net, cfg, mixSeed(cfg.seed, marker, 1000u + e), nullptr);
    }
    double m = 0; for (double v : r) m += v; return m / n;
}

// --test-every K: curva de aprendizaje honesta. Cada K generaciones, el mejor de la generación (por su fitness de
// entrenamiento) y el mejor histórico se evalúan en probe_episodes episodios reservados (siempre los mismos).
void Population::probeGeneration() {
    if (!test_log.is_open()) {
        test_log.open(cfg.out_dir + "/test.csv");
        test_log << "gen,best_fit,probe_gen_best,best_ever_fit,probe_best_ever\n";
    }
    const Genome* bg = &genomes[0];
    for (const auto& g : genomes) if (g.fitness > bg->fitness) bg = &g;
    double pg = heldOut(*bg, 555555u, cfg.probe_episodes);
    double pe = heldOut(best_ever, 555555u, cfg.probe_episodes);
    test_log << generation << "," << bg->fitness << "," << pg << "," << best_ever.fitness << "," << pe << "\n";
    test_log.flush();
    crit_pg = pg; crit_pe = pe;
}

// ---------------------------------------------------------------- crítico (fase 2, §23)

void Population::loadCritic(const std::string& path) {
    std::ifstream f(path);
    if (!f) throw std::runtime_error("no se pudo abrir el crítico " + path);
    std::string tag; int ver = 0, nt = 0, nc = 0, dim = 0;
    f >> tag >> ver;
    if (tag != "critico" || ver != 1) throw std::runtime_error("crítico: formato desconocido en " + path);
    f >> tag >> crit_scale >> tag >> crit_H >> tag >> crit_kmax >> tag >> crit_top >> tag >> nt >> crit_base;
    crit_trees.assign(nt, {});
    for (auto& t : crit_trees) {
        int n; f >> n; t.assign(n, {});
        for (auto& nd : t) { std::string th; f >> nd.leaf >> nd.feat >> th >> nd.miss_left >> nd.left >> nd.right >> nd.val; nd.thr = std::strtod(th.c_str(), nullptr); }   // el umbral puede ser inf (corte sólo por dato faltante)
    }
    f >> tag >> nc >> dim;
    if (!f || tag != "cands" || dim != static_cast<int>(ops.size())) throw std::runtime_error("crítico: archivo incompleto o con otro portafolio: " + path);
    crit_cands.assign(nc, std::vector<double>(dim, 0.0));
    for (auto& c : crit_cands) for (auto& x : c) f >> x;
    if (!f) throw std::runtime_error("crítico: candidatas incompletas en " + path);
}

double Population::critQ(const std::vector<double>& x) const {
    double s = crit_base;
    for (const auto& t : crit_trees) {
        int i = 0;
        while (!t[i].leaf) {
            double v = x[t[i].feat];
            bool left = std::isnan(v) ? t[i].miss_left != 0 : v <= t[i].thr;
            i = left ? t[i].left : t[i].right;
        }
        s += t[i].val;
    }
    return s;
}

// Tras cada sonda: estado de la búsqueda (las mismas variables y el mismo cálculo que analysis/f2_estado_extraer.py), mezcla
// recomendada = promedio de las crit_top candidatas con mayor progreso predicho, y paso acotado hacia ella si la ganancia
// predicha frente a la mezcla vigente supera el margen. Pasado crit_kmax (sin datos de entrenamiento) la mezcla queda fija.
// early: decisión extra antes de la primera sonda (--critic-early G0). Mide el nivel en los mismos episodios reservados sin
// escribir en test.csv, usa el estado como en el primer punto (sin tendencia) y no cuenta como punto de sonda.
void Population::criticStep(bool early) {
    if (crit_probs.empty()) return;
    const double nan = std::numeric_limits<double>::quiet_NaN();
    const int k = early ? 0 : static_cast<int>(crit_L.size()), no = static_cast<int>(crit_probs.size());
    const double alpha = early ? cfg.critic_early_alpha : cfg.critic_alpha;
    if (early) {
        const Genome* bg = &genomes[0];
        for (const auto& g : genomes) if (g.fitness > bg->fitness) bg = &g;
        crit_pg = heldOut(*bg, 555555u, cfg.probe_episodes); crit_pe = heldOut(best_ever, 555555u, cfg.probe_episodes);
    }
    std::array<double, 7> w{}; for (const auto& r : crit_ring) for (int i = 0; i < 7; i++) w[i] += r[i];
    for (auto& x : w) x /= std::max<size_t>(1, crit_ring.size());
    const double L = 0.5 * (crit_pg + crit_pe) / crit_scale, neur = w[3] / crit_n0;
    std::vector<double> x = { static_cast<double>(generation) / cfg.generations, L, k >= crit_H ? L - crit_L[k - crit_H] : nan, neur,
                              k >= crit_H ? neur / crit_neur[k - crit_H] : nan, w[4] / crit_c0, w[2] / crit_n0, w[5], w[6],
                              w[0] / crit_scale, w[0] != 0.0 ? w[1] / w[0] : nan };
    const size_t ns = x.size();
    if (!early) { crit_L.push_back(L); crit_neur.push_back(neur); }
    if (!pol.act.empty() || pol.direct) { x.push_back(std::log2(x[3])); x.push_back(std::log2(x[5])); policyStep(x); return; }   // 11 y 12: tamaño en duplicaciones
    double q_cur = nan, q_tgt = nan; int moved = 0;
    std::vector<double> tgt(no, 0.0);
    if (k <= crit_kmax) {
        x.resize(ns + no);
        std::vector<std::pair<double, int>> sc(crit_cands.size());
        for (size_t c = 0; c < crit_cands.size(); c++) {
            for (int i = 0; i < no; i++) x[ns + i] = crit_cands[c][i];
            sc[c] = { -critQ(x), static_cast<int>(c) };
        }
        const int top = std::min<int>(crit_top, static_cast<int>(sc.size()));
        std::partial_sort(sc.begin(), sc.begin() + top, sc.end());
        for (int j = 0; j < top; j++) for (int i = 0; i < no; i++) tgt[i] += crit_cands[sc[j].second][i];
        double s = std::accumulate(tgt.begin(), tgt.end(), 0.0);
        for (auto& v : tgt) v /= s;
        for (int i = 0; i < no; i++) x[ns + i] = tgt[i];
        q_tgt = critQ(x);
        for (int i = 0; i < no; i++) x[ns + i] = crit_probs[i];
        q_cur = critQ(x);
        if (q_tgt - q_cur > cfg.critic_margin) {
            moved = 1;
            for (int i = 0; i < no; i++) crit_probs[i] = (1.0 - alpha) * crit_probs[i] + alpha * tgt[i];
            s = std::accumulate(crit_probs.begin(), crit_probs.end(), 0.0);
            for (auto& v : crit_probs) v /= s;
        }
    }
    if (crit_log.is_open()) {
        crit_log << generation;
        for (size_t i = 0; i < ns; i++) crit_log << "," << x[i];
        crit_log << "," << q_cur << "," << q_tgt << "," << moved;
        for (double v : tgt) crit_log << "," << v;
        for (double v : crit_probs) crit_log << "," << v;
        crit_log << "\n"; crit_log.flush();
    }
}

// ---------------------------------------------------------------- política con estado (--policy) y ramas (--adopt)

// Formato (texto, separado por espacios):
//   politica 1
//   escala S H 4 piso 0.005 paso 1 temp 0 eps 0 directa 0
//   vars n i1..in                    índices del estado en el orden de critico.csv (0 = frac, 1 = L, ..., 5 = conns, ..., 10 = Tm; 11 y 12 = log2 de neuronas y conexiones)
//   acciones nA                      una línea por acción: m p1..p11 | x f1..f11 | k   (con directa 1 van 0 líneas y hay 11 valores)
//   tabla  nc c1..cnc (por variable)  y una fila de valores por celda       |  red h  media  desvio  W1 b1 W2 b2   (h = 0: lineal)
//   end
void Population::loadPolicy(const std::string& path) {
    std::ifstream f(path);
    std::string tag, kind; int ver = 0, direct = 0, nv = 0, na = 0;
    if (!f || !(f >> tag >> ver) || tag != "politica" || ver != 1) throw std::runtime_error("política: no se pudo leer " + path);
    const int no = static_cast<int>(ops.size());
    f >> tag >> crit_scale >> tag >> crit_H >> tag >> pol.floor >> tag >> pol.step >> tag >> pol.temp >> tag >> pol.eps >> tag >> direct;
    pol.direct = direct != 0;
    if (cfg.policy_eps >= 0) pol.eps = cfg.policy_eps;
    f >> tag >> nv; pol.vars.resize(nv); for (int& v : pol.vars) { f >> v; if (v < 0 || v > 12) throw std::runtime_error("política: variable de estado fuera de 0..12"); }
    f >> tag >> na;
    for (int a = 0; a < na; a++) {
        Policy::Action ac; f >> ac.kind;
        if (ac.kind != 'k') { ac.v.resize(no); for (double& x : ac.v) f >> x; }
        pol.act.push_back(ac);
    }
    const int nout = pol.direct ? no : na;
    auto read = [&](std::vector<double>& v, size_t n) { v.resize(n); for (double& x : v) f >> x; };
    f >> kind;
    if (kind == "tabla") {
        size_t cells = 1;
        pol.cuts.resize(nv);
        for (auto& c : pol.cuts) { int nc; f >> nc; read(c, nc); cells *= nc + 1; }
        pol.q.resize(cells); for (auto& r : pol.q) read(r, nout);
    } else if (kind == "red") {
        f >> pol.h; read(pol.mean, nv); read(pol.sd, nv);
        const int in2 = pol.h > 0 ? pol.h : nv;
        if (pol.h > 0) { read(pol.w1, static_cast<size_t>(pol.h) * nv); read(pol.b1, pol.h); }
        read(pol.w2, static_cast<size_t>(nout) * in2); read(pol.b2, nout);
    }
    if (!(f >> tag) || tag != "end" || nout < 1) throw std::runtime_error("política: archivo incompleto " + path);
}

// Valor de cada acción (o de cada operador, con directa 1) en el estado x. Dato faltante: primera cubeta en la tabla, 0 en la red.
std::vector<double> Population::policyScores(const std::vector<double>& x, int& cell) const {
    cell = -1;
    if (!pol.q.empty()) {
        cell = 0;
        for (size_t i = 0; i < pol.vars.size(); i++) {
            int b = 0; while (b < static_cast<int>(pol.cuts[i].size()) && x[pol.vars[i]] > pol.cuts[i][b]) b++;
            cell = cell * static_cast<int>(pol.cuts[i].size() + 1) + b;
        }
        return pol.q[cell];
    }
    std::vector<double> z(pol.vars.size());
    for (size_t i = 0; i < z.size(); i++) { const double v = x[pol.vars[i]]; z[i] = std::isnan(v) ? 0.0 : (v - pol.mean[i]) / pol.sd[i]; }
    auto layer = [](const std::vector<double>& w, const std::vector<double>& b, const std::vector<double>& in) {
        std::vector<double> o(b);
        for (size_t j = 0; j < o.size(); j++) for (size_t i = 0; i < in.size(); i++) o[j] += w[j * in.size() + i] * in[i];
        return o;
    };
    if (pol.h > 0) { z = layer(pol.w1, pol.b1, z); for (double& v : z) v = std::tanh(v); }
    return layer(pol.w2, pol.b2, z);
}

void Population::policyStep(const std::vector<double>& x) {
    int cell; std::vector<double> pi = policyScores(x, cell);
    const int na = static_cast<int>(pi.size()), k = static_cast<int>(crit_L.size()) - 1;
    const double mx = *std::max_element(pi.begin(), pi.end());
    if (pol.temp > 0) { for (double& v : pi) v = std::exp((v - mx) / pol.temp); }
    else { const int g = static_cast<int>(std::max_element(pi.begin(), pi.end()) - pi.begin()); for (int a = 0; a < na; a++) pi[a] = a == g ? 1.0 : 0.0; }
    const double z = std::accumulate(pi.begin(), pi.end(), 0.0);
    for (double& v : pi) v = (1.0 - pol.eps) * v / z + pol.eps / na;
    // Sorteo con un número que sólo depende de la semilla y la generación: no toca el RNG de la búsqueda ni hay estado que guardar.
    const double u = (mixSeed(cfg.seed, 444444u, generation) >> 11) * (1.0 / 9007199254740992.0);
    int a = -1;
    std::vector<double> t = crit_probs;
    if (pol.direct) t = pi;                                                      // la distribución sobre operadores ES la mezcla
    else {
        double c = 0; for (a = 0; a < na - 1; a++) { c += pi[a]; if (u < c) break; }
        const auto& ac = pol.act[a];
        for (size_t i = 0; i < t.size(); i++) if (ac.kind == 'm') t[i] = (1.0 - pol.step) * t[i] + pol.step * ac.v[i]; else if (ac.kind == 'x') t[i] *= ac.v[i];
    }
    if (pol.direct || pol.act[a].kind != 'k') {
        for (int r = 0; r < 2; r++) {                                            // normaliza, aplica el piso y vuelve a normalizar
            const double s = std::accumulate(t.begin(), t.end(), 0.0);
            for (double& v : t) v = r == 0 ? std::max(pol.floor, v / s) : v / s;
        }
        crit_probs = t;
    }
    pol_log << generation;
    for (size_t i = 0; i < 11; i++) pol_log << "," << x[i];          // 11 y 12 salen de 3 y 5
    pol_log << "," << cell << "," << a << "," << (a >= 0 ? pi[a] : 1.0) << "," << (k > 0 ? crit_L[k] - crit_L[k - 1] : std::numeric_limits<double>::quiet_NaN());
    if (!pol.direct) for (double v : pi) pol_log << "," << v;
    for (double v : crit_probs) pol_log << "," << v;
    pol_log << "\n"; pol_log.flush();
}

// Al adoptar una corrida que no llevaba crítico ni política: rehace desde gen.csv y test.csv (ya recortados a esa generación) lo que
// habrían acumulado y toma la primera decisión en ese mismo punto si hubo sonda.
void Population::rebuildCriticHistory() {
    auto row = [](const std::string& l) {
        std::vector<double> v; const char* p = l.c_str();
        while (*p) { char* e; v.push_back(std::strtod(p, &e)); p = e; while (*p && *p != ',') p++; if (*p) p++; }
        return v;
    };
    std::ifstream g(cfg.out_dir + "/gen.csv"), t(cfg.out_dir + "/test.csv"); std::string l;
    std::unordered_map<int, std::pair<double, double>> probe;
    std::getline(t, l); while (std::getline(t, l)) { const auto v = row(l); if (v.size() >= 5) probe[static_cast<int>(v[0])] = {v[2], v[4]}; }
    int last = -1;
    std::getline(g, l);
    while (last < generation && std::getline(g, l)) {
        const auto v = row(l);
        if (v.size() < 13) continue;
        last = static_cast<int>(v[0]);
        if (last == 0) { crit_n0 = v[9]; crit_c0 = std::max(1.0, v[10]); }
        if (crit_ring.size() >= 50) crit_ring.erase(crit_ring.begin());
        crit_ring.push_back({v[2], v[3], v[7], v[9], v[10], v[5], v[12]});
        const auto it = probe.find(last);
        if (it == probe.end()) continue;
        crit_pg = it->second.first; crit_pe = it->second.second;
        if (last == generation) break;                          // este punto lo procesa criticStep()
        double m = 0; for (const auto& r : crit_ring) m += r[3];
        crit_L.push_back(0.5 * (crit_pg + crit_pe) / crit_scale); crit_neur.push_back(m / crit_ring.size() / crit_n0);
    }
    if (crit_n0 <= 0 || last != generation) throw std::runtime_error("--adopt con --critic o --policy necesita el gen.csv completo de la corrida adoptada");
    if (probe.count(generation)) criticStep();
}

// --reeval-top K: campeón elegido por reevaluación (Such et al. 2017). Los K mejores de la última población más el
// mejor histórico se reevalúan en reeval_episodes episodios nuevos; el de mejor media es el campeón reevaluado, que se
// examina en los mismos test_episodes del test estándar (comparable con generalization.txt).
void Population::reevalChampion() {
    std::vector<const Genome*> cand;
    std::vector<size_t> idx(genomes.size());
    for (size_t i = 0; i < idx.size(); i++) idx[i] = i;
    std::sort(idx.begin(), idx.end(), [&](size_t a, size_t b) { return genomes[a].fitness > genomes[b].fitness; });
    for (size_t i = 0; i < idx.size() && static_cast<int>(i) < cfg.reeval_top; i++) cand.push_back(&genomes[idx[i]]);
    cand.push_back(&best_ever);
    const Genome* champ = nullptr; double champ_mean = -1e300;
    const std::string out = cfg.out_dir + "/generalization_reeval.txt";      // se arma aparte y aparece ya completo: quien espera el examen nunca lo ve a medias
    std::ofstream f(out + ".tmp");
    f << "reeval_episodes=" << cfg.reeval_episodes << "\ncandidates=" << cand.size() << "\n";
    for (size_t i = 0; i < cand.size(); i++) {
        double m = heldOut(*cand[i], 888888u, cfg.reeval_episodes);
        f << "cand_" << i << "_train=" << cand[i]->fitness << " reeval=" << m << (cand[i] == &best_ever ? " (best_ever)" : "") << "\n";
        if (m > champ_mean) { champ_mean = m; champ = cand[i]; }
    }
    dumpGenome(*champ, cfg.out_dir + "/best_genome_reeval.txt");
    f << "champion_train=" << champ->fitness << "\nchampion_reeval=" << champ_mean
      << "\nchampion_is_best_ever=" << (champ == &best_ever ? 1 : 0) << "\n";
    if (cfg.test_episodes > 0) {
        const int n = cfg.test_episodes;
        std::vector<double> r(n);
        #pragma omp parallel for schedule(dynamic)
        for (int e = 0; e < n; e++) {
            Network net = buildNetwork(*champ, cfg);
            r[e] = env->evaluate(net, cfg, mixSeed(cfg.seed, 777777u, 1000u + e), nullptr);
        }
        std::vector<double> sorted(r); std::sort(sorted.begin(), sorted.end());
        double mean = 0; for (double v : r) mean += v; mean /= n;
        f << "test_episodes=" << n << "\ntest_mean=" << mean << "\ntest_median=" << sorted[n / 2]
          << "\ntest_min=" << sorted.front() << "\ntest_max=" << sorted.back() << "\n";
        if (cfg.verbose) std::cout << "Campeón reevaluado: reeval " << champ_mean << "  test " << mean << "\n";
    }
    f.close();
    std::filesystem::rename(out + ".tmp", out);
}

} // namespace neat
