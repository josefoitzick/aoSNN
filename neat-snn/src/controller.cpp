#include "neat/environment.hpp"
#include <algorithm>
#include <cmath>
#include <random>

namespace neat {

SnnController::SnnController(Network& n, const Config& c) : net(n), cfg(c) {
    currents.assign(net.getInputCount(), 0.0);
    spike_counts.assign(net.getNeuronCount(), 0);
    in_ids = net.getInputNeuronIds(); out_ids = net.getOutputNeuronIds();
    if (cfg.neuronas == "tasa") tasa.build(net, cfg.tasa_gan, cfg.window_ms / std::max(1L, std::lround(cfg.window_ms / 10.0)));
    else fast.build(net);
}

// Una decisión con neuronas de tasa. La entrada llega en `currents`, igual que siempre; el lector es el de siempre (traza con decode_tau, o promedio de la ventana).
std::vector<double> SnnController::actTasa() {
    const int pasos = static_cast<int>(std::max(1L, std::lround(cfg.window_ms / 10.0)));
    const bool traza = cfg.decode == "trace";
    const double tau = cfg.decode_tau > 0 ? cfg.decode_tau : cfg.window_ms, d = std::exp(-cfg.window_ms / pasos / tau);
    std::vector<double> suma(out_ids.size(), 0.0);
    if (traces.size() != out_ids.size()) traces.assign(out_ids.size(), 0.0);
    for (int s = 0; s < pasos; s++) {
        for (size_t k = 0; k < in_ids.size() && k < currents.size(); k++) tasa.input(in_ids[k], currents[k] / cfg.i_max);
        tasa.step();
        for (size_t o = 0; o < out_ids.size(); o++) { const double r = tasa.rate(out_ids[o]); suma[o] += r / pasos; traces[o] = traces[o] * d + r * (1.0 - d); }
    }
    stats.steps++;
    return porCanal(traza ? traces : suma);
}

// --motor-copias: la orden de cada canal es el promedio de sus copias. Se promedia la diferencia con la primera copia: si todas dan lo mismo sale
// exactamente ese número, sin error de redondeo.
std::vector<double> SnnController::porCanal(const std::vector<double>& r) const {
    const size_t k = static_cast<size_t>(cfg.motor_copias);
    if (k <= 1) return r;
    const size_t no = r.size() / k;
    std::vector<double> m(no);
    for (size_t c = 0; c < no; c++) {
        double d = 0.0;
        for (size_t j = 1; j < k; j++) d += r[j * no + c] - r[c];
        m[c] = r[c] + d / k;
    }
    return m;
}

void SnnController::reset() {
    if (cfg.neuronas == "tasa") tasa.reset();
    else { net.fastReset(); fast.reset(); }
    rng.seed(0x5EEDu);   // poisson: misma realización de ruido en cada episodio (reproducible entre corridas y brazos)
    std::fill(spike_counts.begin(), spike_counts.end(), 0);
    traces.assign(out_ids.size(), 0.0);
    stats = EvalStats{};
}

std::vector<double> SnnController::act(const std::vector<double>& obs) {
    // Observación -> corrientes
    if (g_obs_stats) {   // --dump-obs (sólo con --eval-genome, secuencial)
        if (g_obs_stats->size() < obs.size()) g_obs_stats->resize(obs.size(), {0.0, 0.0, 0.0});
        for (size_t i = 0; i < obs.size(); i++) { auto& a = (*g_obs_stats)[i]; a[0] += 1; a[1] += obs[i]; a[2] += obs[i] * obs[i]; }
    }
    auto norm = [&](size_t i) {
        if (i < cfg.obs_div.size()) return (obs[i] - cfg.obs_mean[i]) / cfg.obs_div[i];
        return obs[i];
    };
    const bool enc_poisson = cfg.encoder == "poisson", enc_pop = cfg.encoder == "population";
    if (enc_pop) {   // campos receptivos gaussianos: pop_n neuronas por variable, centros en [-1,1], sigma = separación
        const int N = std::max(2, cfg.pop_n);
        const double sep = 2.0 / (N - 1), inv2s2 = 1.0 / (2.0 * sep * sep);
        for (size_t i = 0; i < obs.size() && N * (i + 1) <= currents.size(); i++) {
            double v = std::max(-1.0, std::min(1.0, norm(i)));
            for (int k = 0; k < N; k++) { double c = -1.0 + sep * k; currents[N * i + k] = cfg.i_max * std::exp(-(v - c) * (v - c) * inv2s2); }
        }
    } else if (enc_poisson) {   // probabilidad de spike por ms = |z| · i_max/100 (i_max 20 -> 200 Hz), desdoblada por signo
        if (spike_prob.size() != currents.size()) spike_prob.assign(currents.size(), 0.0);
        std::fill(currents.begin(), currents.end(), 0.0);
        const double p_max = std::min(1.0, cfg.i_max / 100.0);
        for (size_t i = 0; i < obs.size() && 2 * i + 1 < spike_prob.size(); i++) {
            double v = std::max(-1.0, std::min(1.0, norm(i)));
            spike_prob[2 * i]     = std::max(v, 0.0) * p_max;
            spike_prob[2 * i + 1] = std::max(-v, 0.0) * p_max;
        }
    } else if (cfg.split_inputs) {
        for (size_t i = 0; i < obs.size() && 2 * i + 1 < currents.size(); i++) {
            double v = std::max(-1.0, std::min(1.0, norm(i)));
            currents[2 * i]     = std::max(v, 0.0) * cfg.i_max;
            currents[2 * i + 1] = std::max(-v, 0.0) * cfg.i_max;
        }
    } else {
        for (size_t i = 0; i < obs.size() && i < currents.size(); i++) {
            double v = std::max(-1.0, std::min(1.0, norm(i)));
            currents[i] = (v + 1.0) * 0.5 * cfg.i_max;
        }
    }

    if (cfg.neuronas == "tasa") return actTasa();

    // Simular la ventana, contando spikes de salida
    Telemetry* const tel = g_telemetry;   // sólo evoviz: registra sin alterar el cálculo
    std::vector<uint8_t> tel_counts;
    if (tel) {
        std::vector<float> o(obs.begin(), obs.end()), zz(obs.size());
        for (size_t i = 0; i < obs.size(); i++) zz[i] = static_cast<float>(norm(i));
        tel->obs.push_back(std::move(o)); tel->z.push_back(std::move(zz));
        if (enc_poisson) tel->cur.emplace_back(spike_prob.begin(), spike_prob.end());
        else             tel->cur.emplace_back(currents.begin(), currents.end());
        tel_counts.assign(net.getNeuronCount(), 0);
        tel->n_neurons = static_cast<int>(net.getNeuronCount()); tel->n_inputs = static_cast<int>(net.getInputCount());
    }
    std::vector<int> out_counts(out_ids.size(), 0);
    std::vector<int> first_spike(out_ids.size(), -1);
    std::vector<double> v_sum(out_ids.size(), 0.0);
    int n_steps = static_cast<int>(std::lround(cfg.window_ms / cfg.dt));
    const bool use_trace = cfg.decode == "trace", use_membrane = cfg.decode == "membrane", use_latency = cfg.decode == "latency";
    const double tau = cfg.decode_tau > 0 ? cfg.decode_tau : cfg.window_ms;       // --decode-tau (0 = ventana, histórico)
    const double decay = use_trace ? std::exp(-cfg.dt / tau) : 1.0;
    // escala de la traza: con tau explícito, actividad máxima 200 Hz sostenida -> traza ~ 0.2*tau; sin él, max_spikes (histórico)
    const double trace_full = cfg.decode_tau > 0 ? 0.2 * tau : static_cast<double>(cfg.max_spikes);
    if (traces.size() != out_ids.size()) traces.assign(out_ids.size(), 0.0);
    std::uniform_real_distribution<double> U01(0.0, 1.0);
    const bool slow = tel || enc_poisson;   // el camino de siempre: evoviz pide el estado de cada neurona y poisson fuerza disparos en el simulador
    const size_t n_cur = std::min(currents.size(), in_ids.size());
    if (!slow) for (int s = 0; s < n_steps; s++) {
        fast.addInput(in_ids.data(), currents.data(), n_cur);
        const int f = fast.step(); const int* id = fast.spikes();
        for (int k = 0; k < f; k++) spike_counts[id[k]]++;
        stats.total_spikes += f;
        for (size_t o = 0; o < out_ids.size(); o++) {
            const bool sp = fast.spiked(out_ids[o]);
            if (sp) { out_counts[o]++; if (first_spike[o] < 0) first_spike[o] = s; }
            if (use_trace) traces[o] = traces[o] * decay + (sp ? 1.0 : 0.0);
            if (use_membrane) v_sum[o] += fast.voltage(out_ids[o]);
        }
    }
    if (slow) for (int s = 0; s < n_steps; s++) {
        if (enc_poisson) {   // spike forzado: v al umbral justo antes de integrar -> dispara en este paso y se propaga en el siguiente
            for (size_t i = 0; i < in_ids.size() && i < spike_prob.size(); i++)
                if (spike_prob[i] > 0.0 && U01(rng) < spike_prob[i]) net.getNeuronMut(in_ids[i]).setVoltage(30.0);   // V_THRESHOLD de Izhikevich (privado en el simulador)
        } else {
            net.setInputCurrents(currents);
        }
        net.step();
        auto spikes = net.getSpikes();
        for (size_t i = 0; i < spikes.size(); i++)
            if (spikes[i]) { spike_counts[i]++; stats.total_spikes += 1.0; }
        if (tel) {
            const uint32_t t0 = static_cast<uint32_t>(stats.steps) * static_cast<uint32_t>(n_steps) + static_cast<uint32_t>(s);
            for (size_t i = 0; i < spikes.size(); i++)
                if (spikes[i]) { if (tel_counts[i] < 255) tel_counts[i]++; tel->events.emplace_back(t0, static_cast<uint16_t>(i)); }
        }
        for (size_t o = 0; o < out_ids.size(); o++) {
            bool sp = spikes[out_ids[o]];
            if (sp) { out_counts[o]++; if (first_spike[o] < 0) first_spike[o] = s; }
            if (use_trace) traces[o] = traces[o] * decay + (sp ? 1.0 : 0.0);
        }
        if (use_membrane) {
            auto v = net.getVoltages();
            for (size_t o = 0; o < out_ids.size(); o++) v_sum[o] += v[out_ids[o]];
        }
    }
    stats.steps++;

    std::vector<double> rates(out_ids.size());
    auto clip01 = [](double x) { return std::max(0.0, std::min(1.0, x)); };
    for (size_t o = 0; o < out_ids.size(); o++) {
        stats.output_spikes += out_counts[o];
        if (use_trace)         rates[o] = clip01(traces[o] / trace_full);
        else if (use_membrane) rates[o] = clip01((v_sum[o] / n_steps + 65.0) / 95.0);   // Izhikevich: reposo ~-65, pico 30
        else if (use_latency)  rates[o] = first_spike[o] < 0 ? 0.0 : 1.0 - static_cast<double>(first_spike[o]) / n_steps;
        else                   rates[o] = std::min(1.0, static_cast<double>(out_counts[o]) / cfg.max_spikes);
    }
    if (tel) {
        tel->n_outputs = static_cast<int>(out_ids.size()); tel->window_steps = n_steps;
        tel->rates.emplace_back(rates.begin(), rates.end());
        auto v = net.getVoltages();
        tel->vend.emplace_back(v.begin(), v.end());
        tel->counts.push_back(std::move(tel_counts));
    }
    if (cfg.motor_copias > 1) return porCanal(rates);   // la telemetría de arriba sigue siendo por neurona
    return rates;
}

void SnnController::finalizeStats() {
    size_t silent = 0;
    for (int c : spike_counts) if (c == 0) silent++;
    stats.silent_fraction = spike_counts.empty() ? 0.0 : static_cast<double>(silent) / spike_counts.size();
}

} // namespace neat
