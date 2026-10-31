#include "neat/environment.hpp"
#include <algorithm>
#include <cmath>

namespace neat {

SnnController::SnnController(Network& n, const Config& c) : net(n), cfg(c) {
    currents.assign(net.getInputCount(), 0.0);
    spike_counts.assign(net.getNeuronCount(), 0);
}

void SnnController::reset() {
    net.fastReset();
    std::fill(spike_counts.begin(), spike_counts.end(), 0);
    stats = EvalStats{};
}

std::vector<double> SnnController::act(const std::vector<double>& obs) {
    // Observación -> corrientes
    if (cfg.split_inputs) {
        for (size_t i = 0; i < obs.size() && 2 * i + 1 < currents.size(); i++) {
            double v = std::max(-1.0, std::min(1.0, obs[i]));
            currents[2 * i]     = std::max(v, 0.0) * cfg.i_max;
            currents[2 * i + 1] = std::max(-v, 0.0) * cfg.i_max;
        }
    } else {
        for (size_t i = 0; i < obs.size() && i < currents.size(); i++) {
            double v = std::max(-1.0, std::min(1.0, obs[i]));
            currents[i] = (v + 1.0) * 0.5 * cfg.i_max;
        }
    }

    // Simular la ventana, contando spikes de salida
    const auto& out_ids = net.getOutputNeuronIds();
    std::vector<int> out_counts(out_ids.size(), 0);
    int n_steps = static_cast<int>(std::lround(cfg.window_ms / cfg.dt));
    for (int s = 0; s < n_steps; s++) {
        net.setInputCurrents(currents);
        net.step();
        auto spikes = net.getSpikes();
        for (size_t i = 0; i < spikes.size(); i++)
            if (spikes[i]) { spike_counts[i]++; stats.total_spikes += 1.0; }
        for (size_t o = 0; o < out_ids.size(); o++)
            if (spikes[out_ids[o]]) out_counts[o]++;
    }
    stats.steps++;

    std::vector<double> rates(out_ids.size());
    for (size_t o = 0; o < out_ids.size(); o++) {
        stats.output_spikes += out_counts[o];
        rates[o] = std::min(1.0, static_cast<double>(out_counts[o]) / cfg.max_spikes);
    }
    return rates;
}

void SnnController::finalizeStats() {
    size_t silent = 0;
    for (int c : spike_counts) if (c == 0) silent++;
    stats.silent_fraction = spike_counts.empty() ? 0.0 : static_cast<double>(silent) / spike_counts.size();
}

} // namespace neat
