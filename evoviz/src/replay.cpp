#include "replay.hpp"
#include <algorithm>
#include <filesystem>
#include <stdexcept>
#include "neat/environment.hpp"

namespace evoviz {

static std::string get(const Run& r, const char* k, const char* def) {
    auto it = r.config.find(k); return it == r.config.end() ? def : it->second;
}

neat::Config configFromRun(const Run& r, const std::string& root) {
    neat::Config cfg;
    cfg.window_ms   = std::atof(get(r, "window_ms", "50").c_str());
    cfg.i_max       = std::atof(get(r, "i_max", "20").c_str());
    cfg.max_spikes  = std::atoi(get(r, "max_spikes", "10").c_str());
    cfg.decode      = get(r, "decode", "count");
    cfg.decode_tau  = std::atof(get(r, "decode_tau", "0").c_str());
    cfg.encoder     = get(r, "encoder", "current");
    cfg.pop_n       = std::atoi(get(r, "pop_n", "5").c_str());
    cfg.split_inputs = get(r, "split_inputs", "1") != "0";
    cfg.recurrent   = get(r, "recurrent", "1") != "0";
    cfg.obs_norm_k  = std::atof(get(r, "obs_norm_k", "2").c_str());
    if (std::atoi(get(r, "neuron_types", "6").c_str()) > 6) {
        cfg.neuron_types.clear();
        for (int t = 0; t <= static_cast<int>(NeuronType::INHIBITION_INDUCED_BURSTING); t++) cfg.neuron_types.push_back(static_cast<NeuronType>(t));
    }
    std::string on = get(r, "obs_norm", "none");
    if (!on.empty() && on != "none") {
        std::filesystem::path p(on);
        if (!p.is_absolute()) {
            if (!r.assets.empty() && std::filesystem::exists(r.assets / p)) p = r.assets / p;      // la calibración que viajó con el paquete
            else if (!std::filesystem::exists(p)) p = std::filesystem::path(root) / p;
        }
        cfg.obs_norm_file = p.string();
        neat::loadObsNorm(cfg);
    }
    cfg.verbose = false;
    return cfg;
}

uint64_t episodeSeed(unsigned long base, int k) { return 0x5EED0000ull + base * 1000003ull + k; }

Trajectory replay(const Run& r, const neat::Genome& g, const std::string& root, uint64_t seed) {
    Trajectory tr; tr.cond = r.cond; tr.seed = r.seed;
    { const ArmStyle st = armStyle(r.cond); tr.group = st.order; for (int k = 0; k < 3; k++) tr.rgb[k] = st.rgb[k]; tr.label = "s" + std::to_string(r.seed) + " · " + armShort(st.label); }
    tr.run = &r; tr.ep_seed = seed;
    tr.neurons = static_cast<int>(g.neurons.size()); tr.conns = static_cast<int>(g.connections.size()); tr.genome = g;
    try {
        neat::Config cfg = configFromRun(r, root);
        auto env = neat::makeEnvironmentByName(r.env);
        Network net = neat::buildNetwork(g, cfg);
        std::vector<std::vector<double>> rows;
        neat::g_trace = &rows;
        tr.fitness = env->evaluate(net, cfg, seed, nullptr);
        neat::g_trace = nullptr;
        tr.model = neat::g_trace_meta.model; tr.dt = neat::g_trace_meta.dt;
        if (tr.model.empty()) throw std::runtime_error(r.env + ": el entorno no escribe traza de qpos");
        tr.qpos = std::move(rows); tr.steps = static_cast<int>(tr.qpos.size()) - 1;
        tr.ok = true;
    } catch (const std::exception& e) {
        neat::g_trace = nullptr;
        tr.ok = false; tr.error = e.what();
    }
    return tr;
}

neat::Telemetry telemetry(const Run& r, const neat::Genome& g, const std::string& root, uint64_t seed) {
    neat::Telemetry tel;
    neat::Config cfg = configFromRun(r, root);
    auto env = neat::makeEnvironmentByName(r.env);
    Network net = neat::buildNetwork(g, cfg);
    neat::g_telemetry = &tel;
    try { env->evaluate(net, cfg, seed, nullptr); } catch (...) { neat::g_telemetry = nullptr; throw; }
    neat::g_telemetry = nullptr;
    return tel;
}

Trajectory replayPick(const Run& r, const neat::Genome& g, const std::string& root, unsigned long base, int candidates, bool best, bool with_diag, const std::atomic<bool>* stop) {
    std::vector<Trajectory> c;
    for (int k = 0; k < std::max(1, candidates); k++) { if (stop && *stop) return {}; c.push_back(replay(r, g, root, episodeSeed(base, k))); }
    std::vector<double> fits; for (auto& t : c) if (t.ok) fits.push_back(t.fitness);
    std::sort(c.begin(), c.end(), [](const Trajectory& a, const Trajectory& b) { return a.fitness < b.fitness; });
    Trajectory tr = best ? std::move(c.back()) : std::move(c[c.size() / 2]);
    tr.cand = std::move(fits);
    if (with_diag && tr.ok) {
        try { tr.diag = diagnose(r, tr, telemetry(r, tr.genome, root, tr.ep_seed), configFromRun(r, root)); }
        catch (const std::exception& e) { tr.diag.alerts.push_back({1, std::string("diagnóstico no disponible: ") + e.what()}); }
    }
    return tr;
}

} // namespace evoviz
