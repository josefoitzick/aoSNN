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

// ---------------------------------------------------------------- PPM (§26)

void PPMSelector::endGeneration() {
    std::vector<double> s(n, 0.0), c(n, 0.0);
    double S = 0.0, C = 0.0;
    for (int i = 0; i < n; i++) {
        c[i] = static_cast<double>(rewards[i].size());
        s[i] = std::accumulate(rewards[i].begin(), rewards[i].end(), 0.0);
        S += s[i]; C += c[i];
    }
    if (C <= 0.0 || S <= 0.0) return;                // sin éxitos todavía: conservar la mezcla vigente
    const double pbar = S / C;
    std::vector<double> p(n);
    double z = 0.0;
    for (int i = 0; i < n; i++) { p[i] = (s[i] + prm.ppm_k * pbar) / (c[i] + prm.ppm_k); z += p[i]; }
    if (prm.ppm_temp > 0.0) {                          // pesos exponenciales sobre la diferencia RELATIVA a la tasa media (sin estandarizar)
        const double m = z / n;
        double mx = -1e300;
        for (int i = 0; i < n; i++) { p[i] = (p[i] / m - 1.0) / prm.ppm_temp; mx = std::max(mx, p[i]); }
        z = 0.0;
        for (int i = 0; i < n; i++) { p[i] = std::exp(p[i] - mx); z += p[i]; }
    }
    double tot = 0.0;
    for (int i = 0; i < n; i++) {
        double target = prm.p_min + (1.0 - n * prm.p_min) * p[i] / z;
        probs[i] = (1.0 - prm.beta) * probs[i] + prm.beta * target;
        tot += probs[i];
    }
    for (auto& x : probs) x /= tot;
}

// ---------------------------------------------------------------- AP

void APSelector::endGeneration() {
    auto q = quality();
    double s = std::accumulate(q.begin(), q.end(), 0.0);
    if (s <= 0.0) return;
    if (!avail.empty()) for (int i = 0; i < n; i++) if (avail[i] == 0) q[i] = -1.0;   // --op-mask: nadie podía recibirlo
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

std::vector<double> MWSelector::zscores() const {
    auto q = quality();
    double mean = std::accumulate(q.begin(), q.end(), 0.0) / n;
    double var = 0; for (double v : q) var += (v - mean) * (v - mean);
    double sd = std::sqrt(var / n);
    std::vector<double> z(n, 0.0);
    if (sd <= 1e-12) return z;
    for (int i = 0; i < n; i++) z[i] = std::max(-2.0, std::min(2.0, (q[i] - mean) / sd));
    return z;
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

// ---------------------------------------------------------------- bandidos con ventana global (FRRMAB, F-AUC-MAB)

SlidingBanditSelector::SlidingBanditSelector(int n_ops, AosParams p)
    : n(n_ops), prm(p), pending(n_ops, 0), gen_pulls(n_ops, 0), probs(n_ops, 1.0 / n_ops) {}

void SlidingBanditSelector::push(int op, double v) {
    win.emplace_back(op, v);
    while (static_cast<int>(win.size()) > prm.window) win.pop_front();
}

void SlidingBanditSelector::observe(int op, double child_fit, double parent_fit) {
    scale = std::max({scale, std::fabs(child_fit), std::fabs(parent_fit)});
    push(op, value(child_fit, parent_fit));
}

void SlidingBanditSelector::failed(int op) {
    if (pending[op] > 0) pending[op]--;          // la jugada ya quedó registrada en la ventana, con valor 0
    push(op, nullValue());
}

int SlidingBanditSelector::select(Rng& rng) {
    std::vector<int> cnt(pending);
    for (const auto& e : win) cnt[e.first]++;
    std::vector<int> unplayed;
    for (int i = 0; i < n; i++) if (cnt[i] == 0) unplayed.push_back(i);
    int best = 0;
    if (!unplayed.empty()) {
        if (random_when_unplayed) {              // FRRMAB, Algoritmo 2: uno al azar de todo el portafolio
            std::uniform_int_distribution<int> d(0, n - 1);
            best = d(rng);
        } else {                                 // UCB: primero un operador sin jugadas en la ventana
            std::uniform_int_distribution<int> d(0, static_cast<int>(unplayed.size()) - 1);
            best = unplayed[d(rng)];
        }
    } else {
        const auto q = credit();
        double total = 0; for (int c : cnt) total += c;
        double best_v = -1e300;
        for (int i = 0; i < n; i++) {
            double v = q[i] + prm.ucb_c * std::sqrt(2.0 * std::log(total) / cnt[i]);
            if (v > best_v) { best_v = v; best = i; }
        }
    }
    pending[best]++; gen_pulls[best]++;
    return best;
}

void SlidingBanditSelector::endGeneration() {
    int tot = std::accumulate(gen_pulls.begin(), gen_pulls.end(), 0);
    if (tot > 0) for (int i = 0; i < n; i++) probs[i] = static_cast<double>(gen_pulls[i]) / tot;
    std::fill(gen_pulls.begin(), gen_pulls.end(), 0);
    std::fill(pending.begin(), pending.end(), 0);   // todos los hijos de la generación ya fueron evaluados
}

void SlidingBanditSelector::save(std::ostream& os) const {
    os.precision(17);
    os << "sliding " << n << " " << win.size() << " " << scale << "\n";
    for (const auto& e : win) os << e.first << " " << e.second << "\n";
    for (int i = 0; i < n; i++) os << probs[i] << (i + 1 < n ? " " : "\n");
}

void SlidingBanditSelector::load(std::istream& is) {
    std::string tag; int m; size_t k;
    is >> tag >> m >> k >> scale;
    if (tag != "sliding" || m != n) throw std::runtime_error("checkpoint: estado del selector incompatible");
    win.clear();
    for (size_t j = 0; j < k; j++) { int op; double v; is >> op >> v; win.emplace_back(op, v); }
    for (int i = 0; i < n; i++) is >> probs[i];
}

// FIR = (hijo - padre) / |padre| si mejora, 0 si no. El denominador tiene piso (1 % del mayor |fitness| visto) para que
// un padre con fitness cercano a 0 no dispare la tasa (en el original el fitness es positivo y se minimiza).
double FRRMABSelector::value(double child_fit, double parent_fit) {
    if (child_fit <= parent_fit) return 0.0;
    return (child_fit - parent_fit) / std::max({std::fabs(parent_fit), 0.01 * scale, 1e-12});
}

std::vector<double> FRRMABSelector::credit() const {
    std::vector<double> reward(n, 0.0), frr(n, 0.0);
    for (const auto& e : win) reward[e.first] += e.second;
    std::vector<int> order(n);
    std::iota(order.begin(), order.end(), 0);
    std::stable_sort(order.begin(), order.end(), [&](int a, int b) { return reward[a] > reward[b]; });
    double sum = 0;
    for (int r = 0; r < n; r++) {                 // rango 1 = mayor recompensa
        int i = order[r];
        frr[i] = std::pow(prm.decay, r + 1) * reward[i];
        sum += frr[i];
    }
    if (sum > 0) for (auto& x : frr) x /= sum;
    return frr;
}

// AUC-B guarda la mejora; F-AUC-B guarda el fitness del hijo si superó al padre. La recompensa nula (sin mejora, o
// operador no aplicable) se guarda como -infinito para que quede al final del orden y empatada entre sí.
static const double AUC_NULL = -1e300;

double AUCMABSelector::value(double child_fit, double parent_fit) {
    if (child_fit <= parent_fit) return AUC_NULL;
    return by_fitness ? child_fit : child_fit - parent_fit;
}

std::vector<double> AUCMABSelector::credit() const {
    const int L = static_cast<int>(win.size());
    std::vector<double> auc(n, 0.0);
    if (L == 0) return auc;
    auto val = [&](int k) { return win[k].second; };
    std::vector<int> order(L);
    std::iota(order.begin(), order.end(), 0);
    std::stable_sort(order.begin(), order.end(), [&](int a, int b) { return val(a) > val(b); });
    std::vector<double> w(L);
    for (int r = 1; r <= L; r++) w[r - 1] = std::pow(prm.decay, r) * (L - r);      // posición r: D^r (W - r)
    std::vector<double> y(n, 0.0);
    std::vector<int> cnt(n);
    for (int a = 0; a < L;) {                     // bloque de posiciones empatadas [a, b]
        int b = a;
        while (b + 1 < L && val(order[b + 1]) == val(order[a])) b++;
        std::fill(cnt.begin(), cnt.end(), 0);
        double gw = 0;
        for (int r = a; r <= b; r++) { cnt[win[order[r]].first]++; gw += w[r]; }
        const double d = gw / (b - a + 1);        // Alg. 1: en un empate cada posición vale el peso medio del bloque
        for (int i = 0; i < n; i++) {
            const double dy = cnt[i] * d, dx = (b - a + 1 - cnt[i]) * d;
            auc[i] += y[i] * dx + 0.5 * dx * dy;  // rectángulo bajo la curva + triángulo del tramo diagonal
            y[i] += dy;
        }
        a = b + 1;
    }
    double sum = std::accumulate(auc.begin(), auc.end(), 0.0);
    if (sum > 0) for (auto& x : auc) x /= sum;    // los créditos suman 1
    return auc;
}

// ---------------------------------------------------------------- RecPM-AOS

RecPMSelector::RecPMSelector(int n_ops, AosParams p, const std::vector<double>& init, double gamma_)
    : n(n_ops), prm(p), gamma(gamma_), probs(init), acc(n_ops, 0.0), surv(n_ops, 0) {
    double s = std::accumulate(probs.begin(), probs.end(), 0.0);
    for (auto& x : probs) x /= s;
}

int RecPMSelector::select(Rng& rng) {
    std::discrete_distribution<int> d(probs.begin(), probs.end());
    return d(rng);
}

void RecPMSelector::endGeneration() {
    if (born == 0) return;
    for (int i = 0; i < n; i++) acc[i] = static_cast<double>(surv[i]) / born + 0.5 * acc[i];   // Ec. 10
    // Q = (I - gamma P)^-1 R, P_kj = p_k + p_j (eliminación gaussiana con pivoteo parcial; K es chico)
    std::vector<std::vector<double>> A(n, std::vector<double>(n + 1));
    for (int k = 0; k < n; k++) {
        for (int j = 0; j < n; j++) A[k][j] = (k == j ? 1.0 : 0.0) - gamma * (probs[k] + probs[j]);
        A[k][n] = acc[k];
    }
    bool ok = true;
    for (int c = 0; c < n && ok; c++) {
        int piv = c;
        for (int r = c + 1; r < n; r++) if (std::fabs(A[r][c]) > std::fabs(A[piv][c])) piv = r;
        if (std::fabs(A[piv][c]) < 1e-12) { ok = false; break; }
        std::swap(A[c], A[piv]);
        for (int r = 0; r < n; r++) {
            if (r == c) continue;
            const double f = A[r][c] / A[c][c];
            for (int j = c; j <= n; j++) A[r][j] -= f * A[c][j];
        }
    }
    std::vector<double> q(n);
    for (int k = 0; k < n; k++) q[k] = ok ? A[k][n] / A[k][k] : acc[k];      // matriz singular: se usa R
    const double qmax = *std::max_element(q.begin(), q.end());
    double z = 0;
    for (auto& x : q) { x = std::exp(x - qmax); z += x; }                    // softmax
    for (int i = 0; i < n; i++) probs[i] = prm.p_min + (1.0 - n * prm.p_min) * q[i] / z;   // Ec. 4
    std::fill(surv.begin(), surv.end(), 0);
    born = 0;
}

void RecPMSelector::save(std::ostream& os) const {
    os.precision(17);
    os << "recpm " << n << "\n";
    for (int i = 0; i < n; i++) os << probs[i] << " " << acc[i] << "\n";
}

void RecPMSelector::load(std::istream& is) {
    std::string tag; int m;
    is >> tag >> m;
    if (tag != "recpm" || m != n) throw std::runtime_error("checkpoint: estado del selector incompatible");
    for (int i = 0; i < n; i++) is >> probs[i] >> acc[i];
}

// ---------------------------------------------------------------- DYTS

DYTSSelector::DYTSSelector(int n_ops, AosParams p)
    : n(n_ops), prm(p), alpha(n_ops, 1.0), beta(n_ops, 1.0), gen_pulls(n_ops, 0), probs(n_ops, 1.0 / n_ops) {}

void DYTSSelector::update(int op, double r) {
    const double C = prm.ts_cap;
    if (alpha[op] + beta[op] < C) { alpha[op] += r; beta[op] += 1.0 - r; }
    else { alpha[op] = (alpha[op] + r) * C / (C + 1.0); beta[op] = (beta[op] + 1.0 - r) * C / (C + 1.0); }
}

int DYTSSelector::select(Rng& rng) {
    int best = 0; double best_v = -1.0;
    for (int i = 0; i < n; i++) {                 // theta_i ~ Beta(alfa_i, beta_i) con dos gammas
        std::gamma_distribution<double> ga(alpha[i], 1.0), gb(beta[i], 1.0);
        double a = ga(rng), b = gb(rng);
        double v = (a + b) > 0 ? a / (a + b) : 0.5;
        if (v > best_v) { best_v = v; best = i; }
    }
    gen_pulls[best]++;
    return best;
}

void DYTSSelector::endGeneration() {
    int tot = std::accumulate(gen_pulls.begin(), gen_pulls.end(), 0);
    if (tot > 0) for (int i = 0; i < n; i++) probs[i] = static_cast<double>(gen_pulls[i]) / tot;
    std::fill(gen_pulls.begin(), gen_pulls.end(), 0);
}

void DYTSSelector::save(std::ostream& os) const {
    os.precision(17);
    os << "dyts " << n << "\n";
    for (int i = 0; i < n; i++) os << alpha[i] << " " << beta[i] << " " << probs[i] << "\n";
}

void DYTSSelector::load(std::istream& is) {
    std::string tag; int m;
    is >> tag >> m;
    if (tag != "dyts" || m != n) throw std::runtime_error("checkpoint: estado del selector incompatible");
    for (int i = 0; i < n; i++) is >> alpha[i] >> beta[i] >> probs[i];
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

// ---------------------------------------------------------------- qmix (fase 2)

QMixSelector::QMixSelector(const std::vector<double>& base_probs, const std::vector<int>& groups, QMixParams p)
    : n(static_cast<int>(base_probs.size())), q(p), base(base_probs), group(groups) {
    double s = std::accumulate(base.begin(), base.end(), 0.0);
    for (auto& x : base) x /= s;
    n_states = q.use_state ? 18 : 1;
    Q.assign(static_cast<size_t>(n_states) * n_actions, 0.0);
    rs = q.seed * 0x9E3779B97F4A7C15ULL + 0x1234567ULL;
    recompute();
}

double QMixSelector::urand() {                       // splitmix64 → [0, 1)
    unsigned long long z = (rs += 0x9E3779B97F4A7C15ULL);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    z ^= z >> 31;
    return (z >> 11) * (1.0 / 9007199254740992.0);
}

void QMixSelector::recompute() {
    probs.assign(n, 0.0);
    double s = 0;
    for (int i = 0; i < n; i++) { probs[i] = base[i] * std::exp(t[group[i]]); s += probs[i]; }
    for (auto& x : probs) x = std::max(q.p_min / 2.0, x / s);
    s = std::accumulate(probs.begin(), probs.end(), 0.0);
    for (auto& x : probs) x /= s;
}

int QMixSelector::state(const GenStats& g) const {
    if (!q.use_state) return 0;
    int phase = std::min(2, static_cast<int>(3.0 * g.gen / std::max(1, g.total_gens)));
    int stalled = stall_wins >= 1 ? 1 : 0;
    double ratio = neurons_prev > 0 ? g.mean_neurons / neurons_prev : 1.0;
    int trend = ratio > 1.05 ? 2 : (ratio < 0.95 ? 0 : 1);
    return (phase * 2 + stalled) * 3 + trend;
}

int QMixSelector::select(Rng& rng) {
    std::discrete_distribution<int> d(probs.begin(), probs.end());
    return d(rng);
}

void QMixSelector::observeGeneration(const GenStats& g) {
    if (neurons_prev <= 0) neurons_prev = g.mean_neurons;
    if (best_ever_at_win < -1e299) best_ever_at_win = g.best_ever;
    win_sum += g.top_mean; win_n++;
    if (win_n < q.period) return;
    double cur = win_sum / win_n;
    stall_wins = g.best_ever > best_ever_at_win ? 0 : stall_wins + 1;
    int s = state(g);
    if (have_prev && prev_a >= 0) {
        double raw = cur - prev_win;
        scale = scale <= 0 ? std::fabs(raw) : 0.9 * scale + 0.1 * std::fabs(raw);
        double r = std::max(-3.0, std::min(3.0, raw / (scale + 1e-12)));
        double best_next = *std::max_element(Q.begin() + s * n_actions, Q.begin() + (s + 1) * n_actions);
        double& qa = Q[prev_s * n_actions + prev_a];
        qa += q.alpha * (r + q.gamma * best_next - qa);
    }
    int a;
    if (urand() < q.eps) a = static_cast<int>(urand() * n_actions) % n_actions;
    else {                                            // argmax con empates al azar
        double m = *std::max_element(Q.begin() + s * n_actions, Q.begin() + (s + 1) * n_actions);
        std::vector<int> best;
        for (int k = 0; k < n_actions; k++) if (Q[s * n_actions + k] >= m - 1e-12) best.push_back(k);
        a = best[static_cast<size_t>(urand() * best.size()) % best.size()];
    }
    if (a > 0) t[a - 1] += q.delta;
    double mean = (t[0] + t[1] + t[2]) / 3.0;
    for (double& x : t) x = std::max(-q.t_max, std::min(q.t_max, x - mean));
    recompute();
    prev_s = s; prev_a = a; prev_win = cur; have_prev = true;
    best_ever_at_win = g.best_ever; neurons_prev = g.mean_neurons;
    win_sum = 0; win_n = 0; decisions++;
}

void QMixSelector::save(std::ostream& os) const {
    os.precision(17);
    os << "qmix " << n_states << " " << rs << " " << t[0] << " " << t[1] << " " << t[2] << " " << prev_s << " " << prev_a << " "
       << decisions << " " << win_sum << " " << win_n << " " << prev_win << " " << scale << " " << (have_prev ? 1 : 0) << " "
       << best_ever_at_win << " " << neurons_prev << " " << stall_wins << "\n";
    for (size_t i = 0; i < Q.size(); i++) os << Q[i] << (i + 1 < Q.size() ? " " : "\n");
}

void QMixSelector::load(std::istream& is) {
    std::string tag; int ns, hp;
    is >> tag >> ns;
    if (tag != "qmix" || ns != n_states) throw std::runtime_error("checkpoint: estado de qmix incompatible");
    is >> rs >> t[0] >> t[1] >> t[2] >> prev_s >> prev_a >> decisions >> win_sum >> win_n >> prev_win >> scale >> hp
       >> best_ever_at_win >> neurons_prev >> stall_wins;
    have_prev = hp != 0;
    for (auto& x : Q) is >> x;
    recompute();
}

// ---------------------------------------------------------------- freno / timon (fase 2, segunda vuelta)

BrakeSelector::BrakeSelector(const std::vector<double>& base_probs, const std::vector<int>& groups, BrakeParams p)
    : n(static_cast<int>(base_probs.size())), b(p), base(base_probs), group(groups) {
    double s = std::accumulate(base.begin(), base.end(), 0.0);
    for (auto& x : base) x /= s;
    recompute();
}

void BrakeSelector::recompute() {
    probs.assign(n, 0.0);
    double s = 0;
    for (int i = 0; i < n; i++) { probs[i] = base[i] * (group[i] == 1 ? std::exp(t) : 1.0); s += probs[i]; }
    for (auto& x : probs) x = std::max(b.floor, x / s);
    s = std::accumulate(probs.begin(), probs.end(), 0.0);
    for (auto& x : probs) x /= s;
}

int BrakeSelector::select(Rng& rng) {
    std::discrete_distribution<int> d(probs.begin(), probs.end());
    return d(rng);
}

void BrakeSelector::observeGeneration(const GenStats& g) {
    f_sum += g.top_mean; s_sum += g.mean_neurons; win_n++;
    if (win_n < b.period) return;
    double F = f_sum / win_n, S = s_sum / win_n;
    f_sum = 0; s_sum = 0; win_n = 0; windows++;
    if (s_ref <= 0) s_ref = S;
    if (F > f_best) { f_best = F; s_ref = S; stall = 0; return; }
    stall++;
    if (S > s_ref * (1.0 + b.grow)) { t = std::max(-b.t_max, t - b.delta); s_ref = S; brakes++; recompute(); return; }
    if (stall % b.release == 0) {
        double top = b.two_way ? b.t_up : 0.0;
        if (t < top) { t = std::min(top, t + b.delta); releases++; recompute(); }
    }
}

void BrakeSelector::save(std::ostream& os) const {
    os.precision(17);
    os << "freno " << t << " " << f_sum << " " << s_sum << " " << f_best << " " << s_ref << " " << win_n << " " << stall << " "
       << windows << " " << brakes << " " << releases << "\n";
}

void BrakeSelector::load(std::istream& is) {
    std::string tag;
    is >> tag >> t >> f_sum >> s_sum >> f_best >> s_ref >> win_n >> stall >> windows >> brakes >> releases;
    if (tag != "freno") throw std::runtime_error("checkpoint: estado de freno incompatible");
    recompute();
}

// ---------------------------------------------------------------- mwg (fase 2, segunda vuelta)

GatedMWSelector::GatedMWSelector(int n_ops, AosParams p, const std::vector<double>& init, double eta_, int period_, double step_)
    : WindowedSelector(n_ops, p, init), prior(init), eta(eta_), step(step_), period(period_) {
    double s = std::accumulate(prior.begin(), prior.end(), 0.0);
    for (auto& x : prior) x /= s;
    probs = prior;
}

void GatedMWSelector::observeGeneration(const GenStats& g) {
    f_sum += g.top_mean; win_n++;
    if (win_n < period) return;
    double F = f_sum / win_n; f_sum = 0; win_n = 0;
    if (F > f_best) { f_best = F; d = std::max(0.0, d - step); }
    else d = std::min(1.0, d + step);
}

void GatedMWSelector::endGeneration() {
    auto q = quality();
    double mean = std::accumulate(q.begin(), q.end(), 0.0) / n;
    double var = 0; for (double v : q) var += (v - mean) * (v - mean);
    double sd = std::sqrt(var / n);
    if (sd <= 1e-12 || d <= 0.0) { probs = prior; return; }
    double s = 0;
    for (int i = 0; i < n; i++) {
        double z = std::max(-2.0, std::min(2.0, (q[i] - mean) / sd));
        probs[i] = prior[i] * std::exp(eta * d * z);
        s += probs[i];
    }
    for (auto& x : probs) x = std::max(prm.p_min / 2.0, x / s);
    s = std::accumulate(probs.begin(), probs.end(), 0.0);
    for (auto& x : probs) x /= s;
}

void GatedMWSelector::save(std::ostream& os) const {
    WindowedSelector::save(os);
    os.precision(17);
    os << "mwg " << d << " " << f_sum << " " << f_best << " " << win_n << "\n";
}

void GatedMWSelector::load(std::istream& is) {
    WindowedSelector::load(is);
    std::string tag; is >> tag >> d >> f_sum >> f_best >> win_n;
    if (tag != "mwg") throw std::runtime_error("checkpoint: estado de mwg incompatible");
}

// ---------------------------------------------------------------- forma: AOS con estado sobre la forma de la red

FormaSelector::FormaSelector(const std::vector<double>& base_probs, FormaParams p)
    : n(static_cast<int>(base_probs.size())), f(p), base(base_probs), dn(n, 0.0), dc(n, 0.0), times(n, 0), Q((p.n_lo > 0 ? 12 : 6) * n, 0.0), N((p.n_lo > 0 ? 12 : 6) * n, 0) {
    double t = std::accumulate(base.begin(), base.end(), 0.0);
    for (auto& x : base) x /= t;
    probs = base;
    if (f.hand) { dn = f.en; dc = f.ec; }
}

double FormaSelector::distance(double nr, double cr) const {
    return std::max(0.0, nr - f.n_hi) + std::max(0.0, f.n_lo - nr) + std::max(0.0, f.c_lo - cr) + std::max(0.0, cr - f.c_hi);
}

std::vector<double> FormaSelector::keep(const std::vector<char>* can) const {
    std::vector<double> b(n, 0.0), w(n), p(n); double sb = 0;
    for (int i = 0; i < n; i++) if (!can || (*can)[i]) { b[i] = base[i]; sb += b[i]; }
    if (sb <= 0) return base;
    for (auto& x : b) x /= sb;
    // cambio medio por hijo que se busca: una fracción de lo que falta, a lo más media neurona y media conexión (ahí basta con «al menos eso»)
    const double fn = f.gain * (f.n_obj - nn) * f.n0, fc = f.gain * (f.c_obj - cc) * f.c0, qn = std::clamp(fn, -0.5, 0.5), qc = std::clamp(fc, -0.5, 0.5);
    double x = 0, y = 0;
    auto mean = [&](const std::vector<double>& d, double mx, double my) {      // cambio medio de d con la mezcla inclinada
        double top = -1e300, s = 0, m = 0;
        for (int i = 0; i < n; i++) if (b[i] > 0) { w[i] = mx * dn[i] + my * dc[i]; top = std::max(top, w[i]); }
        for (int i = 0; i < n; i++) if (b[i] > 0) { const double e = b[i] * std::exp(w[i] - top); s += e; m += e * d[i]; }
        return m / s;
    };
    auto solve = [&](const std::vector<double>& d, bool of_x, double q, double full) {   // el cambio medio crece con el multiplicador: bisección
        double& v = of_x ? x : y; auto at = [&](double z) { return of_x ? mean(d, z, y) : mean(d, x, z); };
        if (full != q && (q < 0 ? at(0.0) <= q : at(0.0) >= q)) { v = 0.0; return; }
        double lo = -12, hi = 12;
        for (int k = 0; k < 30; k++) { const double m = 0.5 * (lo + hi); (at(m) < q ? lo : hi) = m; }
        v = 0.5 * (lo + hi);
    };
    for (int k = 0; k < 25; k++) { const double x0 = x, y0 = y; solve(dn, true, qn, fn); solve(dc, false, qc, fc); if (std::abs(x - x0) + std::abs(y - y0) < 1e-4) break; }
    double top = -1e300, s = 0, tv = 0;
    for (int i = 0; i < n; i++) if (b[i] > 0) { w[i] = x * dn[i] + y * dc[i]; top = std::max(top, w[i]); }
    for (int i = 0; i < n; i++) { p[i] = b[i] > 0 ? b[i] * std::exp(w[i] - top) : 0.0; s += p[i]; }
    for (int i = 0; i < n; i++) { p[i] /= s; tv += 0.5 * std::abs(p[i] - b[i]); }
    if (const double cap = 1.0 - f.eps; tv > cap) for (int i = 0; i < n; i++) p[i] = b[i] + cap / tv * (p[i] - b[i]);   // a lo más 1 − eps de los hijos cambia de operador
    return p;
}

std::vector<double> FormaSelector::pruneMix() const {        // CreateSimplifyingSettings: 0.6 a los pesos (aquí, a lo que no cambia la estructura, en la proporción de la mezcla) y 0.4 a borrar una conexión
    std::vector<double> p(n, 0.0); double still = 0; int m = 0; auto calm = [&](int i) { return f.en[i] == 0 && f.ec[i] == 0; };
    for (int i = 0; i < n; i++) if (calm(i)) { still += base[i]; m++; }
    for (int i = 0; i < n; i++) p[i] = calm(i) ? 0.6 * (still > 0 ? base[i] / still : 1.0 / m) : f.en[i] == 0 && f.ec[i] < 0 ? 0.4 : 0.0;
    return p;
}

std::vector<double> FormaSelector::single(const std::vector<char>& can) const {
    // lo que le sobra o le falta a este hijo, y el operador escrito a mano para cada caso; manda lo que más se sale de la zona
    const double out[4] = {kn - f.n_hi, kc - f.c_hi, f.c_lo - kc, f.n_lo > 0 ? f.n_lo - kn : 0.0}; const double sn[4] = {-1, 0, 0, 1}, sc[4] = {0, -1, 1, 0};
    int best = -1; double w = 0;
    for (int q = 0; q < 4; q++) for (int i = 0; i < n; i++) {
        const bool es = sn[q] != 0 ? f.en[i] * sn[q] > 0 : f.en[i] == 0 && f.ec[i] * sc[q] > 0;
        if (es && can[i] && out[q] > w) { w = out[q]; best = i; }
    }
    if (best < 0) return base;
    std::vector<double> p(n, 0.0); p[best] = 1.0; return p;
}

std::vector<double> FormaSelector::compose(const std::vector<char>* can) const {
    if (f.hold) return keep(can);
    if (f.sharp) return pruning ? pruneMix() : base;
    if (f.single) return base;                               // la mezcla que recibe un hijo con buen tamaño; lo demás lo decide single(), hijo por hijo
    std::vector<double> probs = base;
    if (s == 0) return probs;
    std::vector<double> gain(n, 0.0); std::vector<char> untried(n, 0); bool any = false; double best = 0.0;
    const double here = distance(nn, cc);
    for (int i = 0; i < n; i++) {
        if (can && !(*can)[i]) continue;
        const size_t k = static_cast<size_t>(s) * n + i;
        if (f.q_mode ? N[k] == 0 : times[i] == 0) { untried[i] = 1; any = true; continue; }
        gain[i] = f.q_mode ? Q[k] : here - distance(nn + dn[i] / f.n0, cc + dc[i] / f.c0);
        best = std::max(best, gain[i]);
    }
    std::vector<double> top(n, 0.0), mix(n, 0.0); double st = 0, sm = 0;
    for (int i = 0; i < n; i++) {
        if (can && !(*can)[i]) continue;
        if (any ? untried[i] : best > 1e-9 && gain[i] >= best - 1e-12) { top[i] = 1.0; st += 1.0; }
        if (untried[i] || gain[i] >= -1e-9) { mix[i] = base[i]; sm += base[i]; }
    }
    if (st <= 0 && sm <= 0) return probs;                    // todos la alejan: no se toca nada
    const double e = st <= 0 ? 1.0 : sm <= 0 ? 0.0 : f.eps;
    for (int i = 0; i < n; i++) probs[i] = (st > 0 ? (1.0 - e) * top[i] / st : 0.0) + (sm > 0 ? e * mix[i] / sm : 0.0);
    if (f.q_mode) for (auto& x : probs) x = (1.0 - f.explore) * x + f.explore / n;
    return probs;
}

void FormaSelector::observeShape(double neurons, double conns) {
    nn = neurons / f.n0; cc = conns / f.c0;
    s = (nn > f.n_hi ? 1 : 0) + 2 * (cc < f.c_lo ? 1 : cc > f.c_hi ? 2 : 0) + (nn < f.n_lo ? 6 : 0);
    if (f.sharp) {                                           // AbsoluteComplexityRegulationStrategy.UpdateMode
        hist.push_back(conns); if (hist.size() > 100) hist.pop_front();
        const double m = std::accumulate(hist.begin(), hist.end(), 0.0) / hist.size(), top = f.c_obj * f.c0;
        since++;
        if (!pruning) { if (conns > top) { pruning = true; since = 0; avg = m; } }
        else { if (since > 10 && conns < top && m - avg >= 0.0) { pruning = false; since = 0; } avg = m; }
    }
    recompute();
}

void FormaSelector::applied(int op, double nb, double cb, double na, double ca) {
    times[op]++;
    if (f.hand) return;
    const double a = std::max(f.alpha, 1.0 / times[op]);
    dn[op] += a * (na - nb - dn[op]); dc[op] += a * (ca - cb - dc[op]);
    if (f.q_mode) {
        const size_t k = static_cast<size_t>(s) * n + op;
        N[k]++;
        Q[k] += std::max(f.alpha, 1.0 / N[k]) * (distance(nb / f.n0, cb / f.c0) - distance(na / f.n0, ca / f.c0) - Q[k]);
    }
    recompute();
}

int FormaSelector::select(Rng& rng) {
    std::discrete_distribution<int> d(probs.begin(), probs.end());
    return d(rng);
}

void FormaSelector::save(std::ostream& os) const {
    os.precision(17);
    os << "forma " << n << " " << s << " " << nn << " " << cc << "\n";
    for (int i = 0; i < n; i++) os << dn[i] << " " << dc[i] << " " << times[i] << (i + 1 < n ? " " : "\n");
    for (size_t i = 0; i < Q.size(); i++) os << Q[i] << " " << N[i] << ((i + 1) % n ? " " : "\n");
    if (f.sharp) { os << pruning << " " << since << " " << avg << " " << hist.size(); for (double x : hist) os << " " << x; os << "\n"; }
}

void FormaSelector::load(std::istream& is) {
    std::string tag; int m;
    is >> tag >> m >> s >> nn >> cc;
    if (tag != "forma" || m != n) throw std::runtime_error("checkpoint: estado de forma incompatible");
    for (int i = 0; i < n; i++) is >> dn[i] >> dc[i] >> times[i];
    for (size_t i = 0; i < Q.size(); i++) is >> Q[i] >> N[i];
    if (f.sharp) { size_t k; is >> pruning >> since >> avg >> k; hist.assign(k, 0.0); for (auto& x : hist) is >> x; }
    recompute();
}

// ---------------------------------------------------------------- Q-learning y SARSA dentro de la corrida

int QSelector::cell(double neurons, double conns) const {
    const double a = neurons / p.n0, b = conns / p.c0;
    return ((a > 1.25) + (a > 3.0)) * 3 + (b > 0.4) + (b > 1.5);
}

std::vector<double> QSelector::policy(int s, const std::vector<char>* can) const {
    std::vector<double> q(n, 0.0); int best = -1, m = 0;
    for (int i = 0; i < n; i++) {
        if (can && !(*can)[i]) continue;
        m++; if (best < 0 || Q[s * n + i] > Q[s * n + best]) best = i;
    }
    if (best < 0) return q;
    if (p.temp > 0.0) {                                    // softmax: se resta el mejor valor para que la exponencial no se desborde
        double z = 0.0;
        for (int i = 0; i < n; i++) if (!can || (*can)[i]) { q[i] = std::exp((Q[s * n + i] - Q[s * n + best]) / p.temp); z += q[i]; }
        for (double& x : q) x /= z;
        return q;
    }
    for (int i = 0; i < n; i++) if (!can || (*can)[i]) q[i] = p.eps / m;
    q[best] += 1.0 - p.eps;
    return q;
}

int QSelector::select(Rng& rng) {
    const auto q = policy(here, nullptr);
    std::discrete_distribution<int> d(q.begin(), q.end());
    return d(rng);
}

void QSelector::transition(int s, int op, double r, double neurons, double conns, int sana) {
    const int t = p.estado == "tamano" ? cell(neurons, conns) : p.estado == "sana" ? sana : 0;
    double next = Q[t * n]; for (int i = 1; i < n; i++) next = std::max(next, Q[t * n + i]);              // Q-learning: la mejor acción
    if (p.sarsa) {                                                                                          // SARSA: lo que su propia política haría ahí
        const auto q = policy(t, nullptr); next = 0; for (int i = 0; i < n; i++) next += q[i] * Q[t * n + i];
    }
    Q[s * n + op] += p.alpha * (r + p.gamma * next - Q[s * n + op]);
}

void QSelector::save(std::ostream& os) const {
    os.precision(17); os << (p.estado == "tamano" ? "qtabla" : "qtabla_" + p.estado) << " " << n << " " << here << "\n";
    for (size_t i = 0; i < Q.size(); i++) os << Q[i] << ((i + 1) % n ? " " : "\n");
}

void QSelector::load(std::istream& is) {
    std::string tag; int m; is >> tag >> m >> here;
    if (tag != (p.estado == "tamano" ? "qtabla" : "qtabla_" + p.estado) || m != n) throw std::runtime_error("checkpoint: estado de Q-learning incompatible (revisar --selector y --q-estado)");
    for (double& x : Q) is >> x;
}

// ---------------------------------------------------------------- factory

std::unique_ptr<OperatorSelector> makeSelector(const std::string& kind,
                                               const std::vector<double>& static_probs,
                                               const AosParams& prm, double eta, int n_ctx, double gamma) {
    int n = static_cast<int>(static_probs.size());
    if (kind == "mwctx")   return std::make_unique<ContextualSelector>(n, std::max(1, n_ctx), prm, static_probs, eta);
    if (kind == "static")  return std::make_unique<StaticSelector>(static_probs);
    if (kind == "uniform") return std::make_unique<UniformSelector>(n);
    if (kind == "mw")      return std::make_unique<MWSelector>(n, prm, static_probs, eta);
    if (kind == "pm")      return std::make_unique<PMSelector>(n, prm, static_probs);
    if (kind == "ap")      return std::make_unique<APSelector>(n, prm, static_probs);
    if (kind == "ppm")     return std::make_unique<PPMSelector>(n, prm, static_probs);
    if (kind == "ucb")     return std::make_unique<UCBSelector>(n, prm, static_probs);
    if (kind == "frrmab")  return std::make_unique<FRRMABSelector>(n, prm);
    if (kind == "faucmab") return std::make_unique<AUCMABSelector>(n, prm, true);
    if (kind == "aucmab")  return std::make_unique<AUCMABSelector>(n, prm, false);
    if (kind == "recpm")   return std::make_unique<RecPMSelector>(n, prm, static_probs, gamma);
    if (kind == "dyts")    return std::make_unique<DYTSSelector>(n, prm);
    throw std::runtime_error("selector desconocido: " + kind);
}

} // namespace neat
