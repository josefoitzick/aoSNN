#include <cstdio>
#include <cstdlib>
#include <stdexcept>
#include <fstream>
#include "neat/population.hpp"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <iostream>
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
    : cfg(std::move(c)), rng(cfg.seed), ops(makeOperatorPortfolio(cfg.fine_rate)), env(std::move(e)) {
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
    AosParams prm;
    prm.window = cfg.aos_window; prm.p_min = cfg.aos_pmin; prm.beta = cfg.aos_beta;
    prm.ucb_c = cfg.aos_ucb_c; prm.extreme = cfg.aos_extreme; prm.init_static = cfg.aos_init_static;
    prm.decay = cfg.aos_decay; prm.ts_cap = cfg.aos_ts_cap;
    selector = makeSelector(cfg.selector, probs, prm, cfg.aos_eta, static_cast<int>(cfg.ctx_edges.size()) + 1, cfg.aos_recpm_gamma);
    if (cfg.selector == "mwctx" && cfg.ctx_edges.empty())
        throw std::runtime_error("--selector mwctx necesita --ctx con al menos un cuantil (p.ej. --ctx 0.5,0.9)");
    if (cfg.threads > 0) omp_set_num_threads(cfg.threads);

    int n_in  = SnnController::inputNeuronsFor(env->obsDim(), cfg);
    int n_out = env->numOutputs();
    for (int i = 0; i < cfg.pop_size; i++) {
        Genome g = makeMinimalGenome(n_in, n_out, tracker, rng, cfg);
        g.id = next_genome_id++;
        genomes.push_back(std::move(g));
    }

    std::filesystem::create_directories(cfg.out_dir);
    bool resumed = cfg.checkpoint_every > 0 && loadCheckpoint(cfg.out_dir + "/checkpoint.txt");
    openLogs(resumed);

    std::ofstream meta(cfg.out_dir + "/config.txt");
    meta << "env=" << env->name() << "\nselector=" << selector->name() << "\npop_size=" << cfg.pop_size
         << "\ngenerations=" << cfg.generations << "\nseed=" << cfg.seed
         << "\nmax_hidden=" << cfg.max_hidden << "\nepisodes_per_eval=" << cfg.episodes_per_eval << "\nreseed=" << cfg.reseed_each_gen << "\ntest_episodes=" << cfg.test_episodes << "\ntest_every=" << cfg.test_every << "\nprobe_episodes=" << cfg.probe_episodes
         << "\nfine_rate=" << cfg.fine_rate << "\nfine_sigma=" << cfg.fine_sigma << "\nreeval_top=" << cfg.reeval_top << "\nreeval_episodes=" << cfg.reeval_episodes << "\nrecurrent=" << cfg.recurrent
         << "\nwindow_ms=" << cfg.window_ms << "\ni_max=" << cfg.i_max << "\nmax_spikes=" << cfg.max_spikes << "\ndecode=" << cfg.decode << "\ndecode_tau=" << cfg.decode_tau << "\nsize_penalty=" << cfg.size_penalty << "\nobs_norm=" << (cfg.obs_norm_file.empty() ? "none" : cfg.obs_norm_file) << "\nobs_norm_k=" << cfg.obs_norm_k
         << "\nsplit_inputs=" << cfg.split_inputs << "\nencoder=" << cfg.encoder << "\npop_n=" << cfg.pop_n << "\nneuron_types=" << cfg.neuron_types.size()
         << "\naos_prior=" << cfg.aos_prior << "\ncheckpoint_every=" << cfg.checkpoint_every
         << "\ncredit=" << cfg.credit << "\ncredit_nox=" << cfg.credit_nox << "\nlineage_depth=" << cfg.lineage_depth << "\nlineage_gamma=" << cfg.lineage_gamma
         << "\naos_window=" << cfg.aos_window << "\naos_pmin=" << cfg.aos_pmin << "\naos_beta=" << cfg.aos_beta << "\naos_ucb_c=" << cfg.aos_ucb_c << "\naos_eta=" << cfg.aos_eta
         << "\naos_extreme=" << cfg.aos_extreme << "\naos_decay=" << cfg.aos_decay << "\naos_ts_cap=" << cfg.aos_ts_cap << "\naos_recpm_gamma=" << cfg.aos_recpm_gamma << "\ncrossover_prob=" << cfg.crossover_prob
         << "\nthreads=" << omp_get_max_threads() << "\n";
    meta << "operators=";
    for (size_t i = 0; i < ops.size(); i++) meta << ops[i].op->name() << ":" << ops[i].static_prob << (i + 1 < ops.size() ? "," : "\n");
}

// ---------------------------------------------------------------- run

void Population::run() {
    int first = 1;
    if (generation > 0 || evaluations > 0) {       // reanudada desde checkpoint.txt (constructor)
        first = generation + 1;
        if (cfg.verbose) std::cout << "reanudando desde la generación " << generation << " (checkpoint)\n";
    } else {
        auto t0 = std::chrono::steady_clock::now();
        evaluate();
        speciate();
        logGeneration(std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count());
        if (cfg.checkpoint_every > 0) saveCheckpoint();
    }
    for (generation = first; generation <= cfg.generations; generation++) {
        auto tg = std::chrono::steady_clock::now();
        reproduce();
        evaluate();
        assignCredit();
        selector->endGeneration();
        speciate();
        logGeneration(std::chrono::duration<double>(std::chrono::steady_clock::now() - tg).count());
        if (cfg.test_every > 0 && (generation % cfg.test_every == 0 || generation == cfg.generations)) probeGeneration();
        if (cfg.checkpoint_every > 0 && (generation % cfg.checkpoint_every == 0 || generation == cfg.generations)) saveCheckpoint();
    }
    generation = cfg.generations;
    writeBestGenome();
    if (cfg.test_episodes > 0) testGeneralization();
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

    for (const auto& g : genomes) {
        if (best_ever.id < 0 || g.fitness > best_ever.fitness) best_ever = g;
        if (!solved && g.fitness >= env->solvedThreshold()) { solved = true; solved_gen = generation; }
    }
}

// ---------------------------------------------------------------- credit

void Population::assignCredit() {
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

    for (size_t i = 0; i < genomes.size(); i++) {
        const Genome& g = genomes[i];
        if (g.op < 0 || (cfg.credit_nox && g.from_crossover)) continue;
        double delta = credit[i];
        selector->reward(g.op, delta, g.ctx);
        selector->observe(g.op, g.fitness, g.parent_fitness);

        // Crédito diferido: la mejora también acredita (descontada) a los
        // operadores que crearon a los ancestros directos (vía parent_a).
        if (cfg.lineage_depth > 0 && delta > (cfg.credit == "rank" ? 0.5 : 0.0)) {
            long anc = g.parent_a;
            double w = cfg.lineage_gamma;
            for (int k = 1; k <= cfg.lineage_depth && anc >= 0; k++, w *= cfg.lineage_gamma) {
                auto it = ancestry.find(anc);
                if (it == ancestry.end()) break;
                if (it->second.op >= 0) selector->reward(it->second.op, w * delta, it->second.ctx);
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
            if (compatibility(genomes[i], sp.representative, cfg) < cfg.compat_threshold) {
                sp.members.push_back(i); genomes[i].species = sp.id; placed = true; break;
            }
        }
        if (!placed) {
            Species sp; sp.id = next_species_id++; sp.representative = genomes[i];
            sp.last_improved = generation; sp.members.push_back(i);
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

    // Utilidad por operador (Experimento 0)
    auto probs = selector->probabilities();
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

    if (cfg.verbose)
        std::cout << "gen " << generation << "  best " << best << "  mean " << mean / n
                  << "  best_ever " << best_ever.fitness << "  species " << species.size()
                  << "  size " << bg->neurons.size() << "/" << bg->connections.size()
                  << "  spikes " << mean_sp / n << "  " << elapsed_s << "s" << std::endl;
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
    double fmin = 1e300;
    for (const auto& g : genomes) fmin = std::min(fmin, g.fitness);
    for (auto& g : genomes) g.adjusted_fitness = (g.fitness - fmin + 1e-6);

    // Especies estancadas (la que contiene al mejor global siempre sobrevive)
    double gbest = -1e300; int gbest_species = -1;
    for (const auto& g : genomes) if (g.fitness > gbest) { gbest = g.fitness; gbest_species = g.species; }
    std::vector<Species*> alive;
    for (auto& sp : species) {
        bool stagnant = (generation - sp.last_improved) > cfg.stagnation_gens;
        if (!stagnant || sp.id == gbest_species) alive.push_back(&sp);
    }
    if (alive.empty()) for (auto& sp : species) alive.push_back(&sp);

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

    std::vector<Genome> next;
    next.reserve(cfg.pop_size);
    for (Species* sp : alive) {
        if (sp->offspring == 0) continue;
        std::vector<size_t> sorted = sp->members;
        std::sort(sorted.begin(), sorted.end(), [&](size_t a, size_t b) { return genomes[a].fitness > genomes[b].fitness; });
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
    genomes = std::move(next);
}

Genome Population::makeChild(const Species& sp, const std::vector<size_t>& pool) {
    std::uniform_int_distribution<size_t> pick(0, pool.size() - 1);
    std::bernoulli_distribution do_cross(cfg.crossover_prob), inter(cfg.interspecies_prob);
    const Genome& pa = genomes[pool[pick(rng)]];
    Genome child;

    const Genome* pb = nullptr;
    if (do_cross(rng)) {
        if (inter(rng) && genomes.size() > 1) {
            std::uniform_int_distribution<size_t> any(0, genomes.size() - 1);
            pb = &genomes[any(rng)];
        } else if (pool.size() > 1) {
            pb = &genomes[pool[pick(rng)]];
        }
        if (pb == &pa) pb = nullptr;
    }
    if (pb) {
        bool equal = std::fabs(pa.fitness - pb->fitness) < 1e-12;
        const Genome& fit = pa.fitness >= pb->fitness ? pa : *pb;
        const Genome& oth = pa.fitness >= pb->fitness ? *pb : pa;
        child = crossover(fit, oth, equal, rng, cfg);
        if (!cfg.recurrent) removeCycles(child);
        child.parent_a = fit.id; child.parent_b = oth.id;
        child.from_crossover = true;
        child.parent_fitness = std::max(pa.fitness, pb->fitness);
        { const Genome& best = pa.fitness >= pb->fitness ? pa : *pb; child.parent_hidden = best.numHidden(); child.parent_conns = static_cast<int>(best.connections.size()); }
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
    child.ctx = contextOf(child.parent_fitness);
    applyOperator(child);
    (void)sp;
    return child;
}

void Population::applyOperator(Genome& child) {
    MutationContext ctx{child, rng, tracker, cfg};
    for (int t = 0; t < cfg.max_operator_tries; t++) {
        int k;
        if (generation <= 1 && !case_probs.empty()) {
            std::discrete_distribution<int> d(case_probs.begin(), case_probs.end());
            k = d(rng);
            selector->forced(k);
        } else {
            k = selector->select(rng, child.ctx);
        }
        if (ops[k].op->apply(ctx)) { child.op = k; return; }
        selector->failed(k);
    }
    child.op = -1;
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
        f << "selector\n"; selector->save(f);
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
    f >> tag; selector->load(f);
    f >> tag;
    if (!f || tag != "end") throw std::runtime_error("checkpoint incompleto o corrupto: " + path);
    return true;
}

// ---------------------------------------------------------------- dump

static void dumpGenome(const Genome& g, const std::string& path);
void Population::writeBestGenome() const { dumpGenome(best_ever, cfg.out_dir + "/best_genome.txt"); }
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
void Population::testGeneralization() {
    const int n = cfg.test_episodes;
    std::vector<double> r(n);
    #pragma omp parallel for schedule(dynamic)
    for (int e = 0; e < n; e++) {
        Network net = buildNetwork(best_ever, cfg);
        r[e] = env->evaluate(net, cfg, mixSeed(cfg.seed, 777777u, 1000u + e), nullptr);
    }
    std::vector<double> sorted(r); std::sort(sorted.begin(), sorted.end());
    double mean = 0; for (double v : r) mean += v; mean /= n;
    int above = 0; for (double v : r) if (v >= env->solvedThreshold()) above++;
    std::ofstream f(cfg.out_dir + "/generalization.txt");
    f << "train_fitness=" << best_ever.fitness << "\ntest_episodes=" << n << "\ntest_mean=" << mean
      << "\ntest_median=" << sorted[n / 2] << "\ntest_min=" << sorted.front() << "\ntest_max=" << sorted.back()
      << "\ntest_solved_fraction=" << static_cast<double>(above) / n << "\n";
    if (cfg.verbose)
        std::cout << "Generalización del mejor (" << n << " episodios nuevos): media " << mean << " mediana " << sorted[n / 2]
                  << " min " << sorted.front() << " max " << sorted.back() << " (entrenamiento " << best_ever.fitness << ")\n";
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
    std::ofstream f(cfg.out_dir + "/generalization_reeval.txt");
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
}

} // namespace neat
