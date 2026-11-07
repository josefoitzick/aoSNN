#include "neat/selector.hpp"
#include <algorithm>
#include <cmath>
#include <numeric>
#include <iostream>
#include <stdexcept>

namespace neat {

// ---------------------------------------------------------------- baselines

StaticSelector::StaticSelector(std::vector<double> p) : probs(std::move(p)) {
    double s = std::accumulate(probs.begin(), probs.end(), 0.0);
    for (auto& x : probs) x /= s;
}

int StaticSelector::select(Rng& rng) {
    std::discrete_distribution<int> d(probs.begin(), probs.end());
    return d(rng);
}

int UniformSelector::select(Rng& rng) {
    std::uniform_int_distribution<int> d(0, n - 1);
    return d(rng);
}

// ---------------------------------------------------------------- windowed base

WindowedSelector::WindowedSelector(int n_ops, AosParams p, const std::vector<double>& init)
    : n(n_ops), prm(p), rewards(n_ops) {
    if (prm.init_static) {
        probs = init;
        double s = std::accumulate(probs.begin(), probs.end(), 0.0);
        for (auto& x : probs) x = std::max(prm.p_min, x / s);
        s = std::accumulate(probs.begin(), probs.end(), 0.0);
        for (auto& x : probs) x /= s;
    } else {
        probs.assign(n, 1.0 / n);
    }
}

// Crédito = parte positiva de la mejora hijo - padre (Fialho et al.): las
// pérdidas no se castigan explícitamente, sólo no suman.
void WindowedSelector::reward(int op, double credit) {
    auto& q = rewards[op];
    q.push_back(std::max(0.0, credit));
    while (static_cast<int>(q.size()) > prm.window) q.pop_front();
}

std::vector<double> WindowedSelector::quality() const {
    std::vector<double> q(n, 0.0);
    for (int i = 0; i < n; i++) {
        if (rewards[i].empty()) continue;
        if (prm.extreme) q[i] = *std::max_element(rewards[i].begin(), rewards[i].end());
        else q[i] = std::accumulate(rewards[i].begin(), rewards[i].end(), 0.0) / rewards[i].size();
    }
    return q;
}

int WindowedSelector::select(Rng& rng) {
    std::discrete_distribution<int> d(probs.begin(), probs.end());
    return d(rng);
}

// ---------------------------------------------------------------- PM

void PMSelector::endGeneration() {
    auto q = quality();
    double s = std::accumulate(q.begin(), q.end(), 0.0);
    if (s <= 0.0) return;                         // sin información: conservar la distribución actual
    for (int i = 0; i < n; i++) probs[i] = prm.p_min + (1.0 - n * prm.p_min) * q[i] / s;
}

// ---------------------------------------------------------------- AP

void APSelector::endGeneration() {
    auto q = quality();
    double s = std::accumulate(q.begin(), q.end(), 0.0);
    if (s <= 0.0) return;
    int best = static_cast<int>(std::max_element(q.begin(), q.end()) - q.begin());
    double p_max = 1.0 - (n - 1) * prm.p_min;
    for (int i = 0; i < n; i++) {
        double target = (i == best) ? p_max : prm.p_min;
        probs[i] += prm.beta * (target - probs[i]);
    }
}

// ---------------------------------------------------------------- MW

MWSelector::MWSelector(int n_ops, AosParams p, const std::vector<double>& init, double eta_)
    : WindowedSelector(n_ops, p, init), prior(init), eta(eta_) {
    double s = std::accumulate(prior.begin(), prior.end(), 0.0);
    for (auto& x : prior) x /= s;
}

void MWSelector::endGeneration() {
    auto q = quality();
    double mean = std::accumulate(q.begin(), q.end(), 0.0) / n;
    double var = 0; for (double v : q) var += (v - mean) * (v - mean);
    double sd = std::sqrt(var / n);
    if (sd <= 1e-12) { probs = prior; return; }
    double s = 0;
    for (int i = 0; i < n; i++) {
        double z = std::max(-2.0, std::min(2.0, (q[i] - mean) / sd));
        probs[i] = prior[i] * std::exp(eta * z);
        s += probs[i];
    }
    for (auto& x : probs) x = std::max(prm.p_min / 2.0, x / s);   // piso suave para no apagar brazos
    s = std::accumulate(probs.begin(), probs.end(), 0.0);
    for (auto& x : probs) x /= s;
}

// ---------------------------------------------------------------- UCB

UCBSelector::UCBSelector(int n_ops, AosParams p, const std::vector<double>& init)
    : WindowedSelector(n_ops, p, init), pulls(n_ops, 0) {}

int UCBSelector::select(Rng& rng) {
    // Cada brazo se prueba al menos una vez; después UCB sobre la ventana.
    for (int i = 0; i < n; i++)
        if (rewards[i].empty()) { pulls[i]++; return i; }
    auto q = quality();
    double qmax = *std::max_element(q.begin(), q.end());
    if (qmax <= 0.0) { std::uniform_int_distribution<int> d(0, n - 1); int k = d(rng); pulls[k]++; return k; }
    // Las recompensas llegan al final de la generación: las selecciones ya
    // hechas en esta generación (pulls) cuentan en el término de exploración
    // para que los 150 hijos no reciban todos el mismo operador.
    double total = 0; for (const auto& r : rewards) total += r.size();
    for (int p : pulls) total += p;
    int best = 0; double best_v = -1e300;
    for (int i = 0; i < n; i++) {
        double n_i = rewards[i].size() + pulls[i];
        double v = q[i] / qmax + prm.ucb_c * std::sqrt(2.0 * std::log(total) / n_i);
        if (v > best_v) { best_v = v; best = i; }
    }
    pulls[best]++;
    return best;
}

void UCBSelector::endGeneration() {
    // Las "probabilidades" reportadas son la frecuencia empírica de selección de la generación
    int tot = std::accumulate(pulls.begin(), pulls.end(), 0);
    if (tot > 0) for (int i = 0; i < n; i++) probs[i] = static_cast<double>(pulls[i]) / tot;
    std::fill(pulls.begin(), pulls.end(), 0);
}

// ---------------------------------------------------------------- contextual

ContextualSelector::ContextualSelector(int n_ops, int n_ctx, AosParams p, const std::vector<double>& init, double eta)
    : uses(n_ctx, 0), uses_last(n_ctx, 1), n(n_ops) {
    for (int c = 0; c < n_ctx; c++) subs.push_back(std::make_unique<MWSelector>(n_ops, p, init, eta));
}

int ContextualSelector::select(Rng& rng, int ctx) {
    ctx = std::max(0, std::min(static_cast<int>(subs.size()) - 1, ctx));
    uses[ctx]++;
    return subs[ctx]->select(rng);
}

void ContextualSelector::reward(int op, double credit, int ctx) {
    ctx = std::max(0, std::min(static_cast<int>(subs.size()) - 1, ctx));
    subs[ctx]->reward(op, credit);
}

void ContextualSelector::endGeneration() {
    for (auto& s : subs) s->endGeneration();
    uses_last = uses;
    std::fill(uses.begin(), uses.end(), 0L);
}

std::vector<double> ContextualSelector::probabilities() const {
    std::vector<double> p(n, 0.0);
    long tot = std::accumulate(uses_last.begin(), uses_last.end(), 0L);
    for (size_t c = 0; c < subs.size(); c++) {
        double w = tot > 0 ? static_cast<double>(uses_last[c]) / tot : 1.0 / subs.size();
        auto q = subs[c]->probabilities();
        for (int i = 0; i < n; i++) p[i] += w * q[i];
    }
    return p;
}

// ---------------------------------------------------------------- checkpoints

void WindowedSelector::save(std::ostream& os) const {
    os.precision(17);
    os << "windowed " << n << "\n";
    for (int i = 0; i < n; i++) { os << rewards[i].size(); for (double r : rewards[i]) os << " " << r; os << "\n"; }
    for (int i = 0; i < n; i++) os << probs[i] << (i + 1 < n ? " " : "\n");
}

void WindowedSelector::load(std::istream& is) {
    std::string tag; int m;
    is >> tag >> m;
    if (tag != "windowed" || m != n) throw std::runtime_error("checkpoint: estado del selector incompatible");
    for (int i = 0; i < n; i++) { size_t k; is >> k; rewards[i].clear(); for (size_t j = 0; j < k; j++) { double r; is >> r; rewards[i].push_back(r); } }
    for (int i = 0; i < n; i++) is >> probs[i];
}

void UCBSelector::save(std::ostream& os) const {
    WindowedSelector::save(os);
    for (int i = 0; i < n; i++) os << pulls[i] << (i + 1 < n ? " " : "\n");
}

void UCBSelector::load(std::istream& is) {
    WindowedSelector::load(is);
    for (int i = 0; i < n; i++) is >> pulls[i];
}

void ContextualSelector::save(std::ostream& os) const {
    os << "ctx " << subs.size() << "\n";
    for (size_t c = 0; c < subs.size(); c++) os << uses_last[c] << (c + 1 < subs.size() ? " " : "\n");
    for (const auto& s : subs) s->save(os);
}

void ContextualSelector::load(std::istream& is) {
    std::string tag; size_t m;
    is >> tag >> m;
    if (tag != "ctx" || m != subs.size()) throw std::runtime_error("checkpoint: número de contextos incompatible");
    for (size_t c = 0; c < m; c++) is >> uses_last[c];
    for (auto& s : subs) s->load(is);
}

// ---------------------------------------------------------------- factory

std::unique_ptr<OperatorSelector> makeSelector(const std::string& kind,
                                               const std::vector<double>& static_probs,
                                               const AosParams& prm, double eta, int n_ctx) {
    int n = static_cast<int>(static_probs.size());
    if (kind == "mwctx")   return std::make_unique<ContextualSelector>(n, std::max(1, n_ctx), prm, static_probs, eta);
    if (kind == "static")  return std::make_unique<StaticSelector>(static_probs);
    if (kind == "uniform") return std::make_unique<UniformSelector>(n);
    if (kind == "mw")      return std::make_unique<MWSelector>(n, prm, static_probs, eta);
    if (kind == "pm")      return std::make_unique<PMSelector>(n, prm, static_probs);
    if (kind == "ap")      return std::make_unique<APSelector>(n, prm, static_probs);
    if (kind == "ucb")     return std::make_unique<UCBSelector>(n, prm, static_probs);
    throw std::runtime_error("selector desconocido: " + kind);
}

} // namespace neat
