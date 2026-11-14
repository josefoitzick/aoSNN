// evoviz: estadística mínima para las tablas de la app (medias, cuantiles, A12, Mann-Whitney, IC por remuestreo).
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace evoviz { namespace stats {

inline std::vector<double> finite(const std::vector<double>& v) { std::vector<double> o; for (double x : v) if (std::isfinite(x)) o.push_back(x); return o; }
inline double mean(const std::vector<double>& v) {
    if (v.empty()) return NAN;
    double s = 0; for (double x : v) s += x;
    return s / v.size();
}
inline double sd(const std::vector<double>& v) {
    if (v.size() < 2) return 0.0;
    const double m = mean(v); double s = 0; for (double x : v) s += (x - m) * (x - m);
    return std::sqrt(s / (v.size() - 1));
}
inline double quantile(std::vector<double> v, double q) {
    if (v.empty()) return NAN;
    std::sort(v.begin(), v.end());
    const double p = q * (v.size() - 1); const size_t i = static_cast<size_t>(p); const double f = p - i;
    return i + 1 < v.size() ? v[i] * (1 - f) + v[i + 1] * f : v[i];
}
inline double median(const std::vector<double>& v) { return quantile(v, 0.5); }

// A12 de Vargha-Delaney: probabilidad de que un valor de `a` supere a uno de `b` (0.5 = iguales)
inline double a12(const std::vector<double>& a, const std::vector<double>& b) {
    if (a.empty() || b.empty()) return NAN;
    double w = 0;
    for (double x : a) for (double y : b) w += x > y ? 1.0 : x == y ? 0.5 : 0.0;
    return w / (a.size() * b.size());
}

// Mann-Whitney bilateral, aproximación normal con corrección por empates y por continuidad
inline double mannWhitneyP(const std::vector<double>& a, const std::vector<double>& b) {
    const size_t n1 = a.size(), n2 = b.size(); if (n1 < 2 || n2 < 2) return NAN;
    std::vector<std::pair<double, int>> all; for (double x : a) all.push_back({x, 0}); for (double y : b) all.push_back({y, 1});
    std::sort(all.begin(), all.end());
    const size_t n = all.size(); std::vector<double> rank(n); double ties = 0;
    for (size_t i = 0; i < n;) { size_t j = i; while (j < n && all[j].first == all[i].first) j++; const double r = 0.5 * (i + j - 1) + 1.0; for (size_t k = i; k < j; k++) rank[k] = r; const double t = static_cast<double>(j - i); ties += t * t * t - t; i = j; }
    double r1 = 0; for (size_t i = 0; i < n; i++) if (all[i].second == 0) r1 += rank[i];
    const double u = r1 - n1 * (n1 + 1) / 2.0, mu = n1 * n2 / 2.0;
    const double var = n1 * n2 / 12.0 * ((n + 1.0) - ties / (n * (n - 1.0)));
    if (var <= 0) return 1.0;
    const double z = (std::fabs(u - mu) - 0.5) / std::sqrt(var);
    return std::erfc(std::max(0.0, z) / std::sqrt(2.0));
}

struct Rng { uint64_t s; explicit Rng(uint64_t seed) : s(seed ? seed : 0x9E3779B97F4A7C15ull) {}
    uint64_t next() { s += 0x9E3779B97F4A7C15ull; uint64_t z = s; z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull; z = (z ^ (z >> 27)) * 0x94D049BB133111EBull; return z ^ (z >> 31); }
    size_t below(size_t n) { return static_cast<size_t>(next() % n); } };

struct CI { double lo = NAN, hi = NAN; };

// Puntaje = media entre robots de (media del brazo / media de la referencia). IC 95 % remuestreando semillas dentro de cada
// robot (brazo y referencia por separado), como analysis/f1_metodos.py. arm[r] y ref[r] = valores por semilla del robot r.
inline double ratioScore(const std::vector<std::vector<double>>& arm, const std::vector<std::vector<double>>& ref) {
    double s = 0; int k = 0;
    for (size_t r = 0; r < arm.size() && r < ref.size(); r++) { if (arm[r].empty() || ref[r].empty()) continue; const double d = mean(ref[r]); if (d == 0 || !std::isfinite(d)) continue; s += mean(arm[r]) / d; k++; }
    return k ? s / k : NAN;
}
inline CI bootRatio(const std::vector<std::vector<double>>& arm, const std::vector<std::vector<double>>& ref, int nboot = 2000, uint64_t seed = 20261114) {
    Rng rng(seed); std::vector<double> sc; sc.reserve(nboot);
    std::vector<std::vector<double>> a = arm, b = ref;
    for (int it = 0; it < nboot; it++) {
        for (size_t r = 0; r < arm.size(); r++) for (size_t i = 0; i < arm[r].size(); i++) a[r][i] = arm[r][rng.below(arm[r].size())];
        for (size_t r = 0; r < ref.size(); r++) for (size_t i = 0; i < ref[r].size(); i++) b[r][i] = ref[r][rng.below(ref[r].size())];
        const double s = ratioScore(a, b); if (std::isfinite(s)) sc.push_back(s);
    }
    CI ci; if (sc.size() < 20) return ci;
    std::sort(sc.begin(), sc.end()); ci.lo = sc[static_cast<size_t>(0.025 * sc.size())]; ci.hi = sc[static_cast<size_t>(0.975 * sc.size()) - 1];
    return ci;
}
inline CI bootMean(const std::vector<double>& v, int nboot = 2000, uint64_t seed = 20261114) {
    CI ci; if (v.size() < 2) return ci; Rng rng(seed); std::vector<double> ms; ms.reserve(nboot);
    for (int it = 0; it < nboot; it++) { double s = 0; for (size_t i = 0; i < v.size(); i++) s += v[rng.below(v.size())]; ms.push_back(s / v.size()); }
    std::sort(ms.begin(), ms.end()); ci.lo = ms[static_cast<size_t>(0.025 * ms.size())]; ci.hi = ms[static_cast<size_t>(0.975 * ms.size()) - 1];
    return ci;
}

}} // namespace evoviz::stats
