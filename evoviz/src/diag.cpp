#include "diag.hpp"
#include <algorithm>
#include <cmath>
#include <cstdarg>
#include <cstdio>
#include <map>
#include <set>
#include <sstream>
#include "replay.hpp"

namespace evoviz {

std::vector<std::string> sensorNames(const std::string& model, int n) {
    std::vector<std::string> v;
    if (model == "hopper.xml")
        v = {"altura", "ang torso", "ang muslo", "ang pierna", "ang pie", "vel x", "vel z", "vel torso", "vel muslo", "vel pierna", "vel pie"};
    else if (model == "walker2d.xml")
        v = {"altura", "ang torso", "ang muslo D", "ang pierna D", "ang pie D", "ang muslo I", "ang pierna I", "ang pie I",
             "vel x", "vel z", "vel torso", "vel muslo D", "vel pierna D", "vel pie D", "vel muslo I", "vel pierna I", "vel pie I"};
    else if (model == "inverted_double_pendulum.xml")
        v = {"x carro", "sen ang1", "sen ang2", "cos ang1", "cos ang2", "vel carro", "vel ang1", "vel ang2", "fuerza tope"};
    else if (model == "ant.xml")
        v = {"altura", "quat w", "quat x", "quat y", "quat z", "cadera 1", "tobillo 1", "cadera 2", "tobillo 2", "cadera 3", "tobillo 3", "cadera 4", "tobillo 4",
             "vel x", "vel y", "vel z", "giro x", "giro y", "giro z",
             "v cadera 1", "v tobillo 1", "v cadera 2", "v tobillo 2", "v cadera 3", "v tobillo 3", "v cadera 4", "v tobillo 4"};
    for (int i = static_cast<int>(v.size()); i < n; i++) v.push_back("obs " + std::to_string(i));
    v.resize(n);
    return v;
}

std::vector<std::string> motorNames(const std::string& model, int n) {
    std::vector<std::string> v;
    if (model == "hopper.xml") v = {"muslo", "pierna", "pie"};
    else if (model == "walker2d.xml") v = {"muslo D", "pierna D", "pie D", "muslo I", "pierna I", "pie I"};
    else if (model == "inverted_double_pendulum.xml") v = {"fuerza carro"};
    else if (model == "ant.xml") v = {"cadera 4", "tobillo 4", "cadera 1", "tobillo 1", "cadera 2", "tobillo 2", "cadera 3", "tobillo 3"};   // orden de actuadores del XML
    for (int i = static_cast<int>(v.size()); i < n; i++) v.push_back("motor " + std::to_string(i));
    v.resize(n);
    return v;
}

std::vector<int> netOrder(const neat::Genome& g) {
    std::vector<int> ids;
    for (auto role : {neat::Role::Input, neat::Role::Output, neat::Role::Hidden})
        for (auto& n : g.neurons) if (n.role == role) ids.push_back(n.id);
    return ids;
}

static std::string fmt(const char* f, ...) {
    char b[512]; va_list ap; va_start(ap, f); std::vsnprintf(b, sizeof b, f, ap); va_end(ap); return b;
}

static std::string joinNames(const std::vector<std::string>& v, size_t max_n = 6) {
    std::string s;
    for (size_t i = 0; i < v.size() && i < max_n; i++) s += (i ? ", " : "") + v[i];
    if (v.size() > max_n) s += fmt(" y %zu más", v.size() - max_n);
    return s;
}

Diagnosis diagnose(const Run& r, const Trajectory& tr, const neat::Telemetry& tel, const neat::Config& cfg) {
    Diagnosis d;
    const neat::Genome& g = tr.genome;
    const size_t T = tel.z.size();
    if (T == 0) { d.alerts.push_back({2, "sin telemetría: el episodio no ejecutó ninguna decisión"}); return d; }
    const Units u = unitsFor(r.env);
    const int n_obs = static_cast<int>(tel.z[0].size());
    const std::vector<int> order = netOrder(g);
    const int n_in = tel.n_inputs, n_out = tel.n_outputs, n_all = tel.n_neurons;
    d.n_in = n_in; d.n_out = n_out; d.n_hidden = n_all - n_in - n_out; d.conns = g.numEnabled();
    const double window_s = tel.window_steps * cfg.dt / 1000.0, total_s = T * window_s;

    // Disparos totales por neurona
    std::vector<double> spikes(n_all, 0.0);
    for (auto& row : tel.counts) for (int i = 0; i < n_all && i < static_cast<int>(row.size()); i++) spikes[i] += row[i];

    // Alcanzabilidad sobre conexiones activas (ids del genoma)
    std::map<int, std::vector<int>> fwd, bwd;
    for (auto& c : g.connections) if (c.enabled) { fwd[c.pre].push_back(c.post); bwd[c.post].push_back(c.pre); }
    auto reach = [](const std::map<int, std::vector<int>>& adj, std::vector<int> start) {
        std::set<int> seen(start.begin(), start.end());
        while (!start.empty()) {
            int x = start.back(); start.pop_back();
            auto it = adj.find(x); if (it == adj.end()) continue;
            for (int y : it->second) if (seen.insert(y).second) start.push_back(y);
        }
        return seen;
    };
    std::vector<int> in_ids(order.begin(), order.begin() + std::min<size_t>(n_in, order.size()));
    std::vector<int> out_ids; for (int i = n_in; i < n_in + n_out && i < static_cast<int>(order.size()); i++) out_ids.push_back(order[i]);
    const std::set<int> from_in = reach(fwd, in_ids), to_out = reach(bwd, out_ids);

    // ---- sensores
    const int per_var = n_obs > 0 ? std::max(1, n_in / n_obs) : 1;
    auto names = sensorNames(tr.model, n_obs);
    std::vector<std::string> saturated, invisible, unplugged;
    for (int i = 0; i < n_obs; i++) {
        SensorStat s; s.name = names[i];
        double sz = 0, sz2 = 0, so = 0; int sat = 0;
        for (size_t t = 0; t < T; t++) { double z = tel.z[t][i]; sz += z; sz2 += z * z; so += tel.obs[t][i]; if (std::fabs(z) >= 1.0) sat++; }
        s.mean_z = sz / T; s.sd_z = std::sqrt(std::max(0.0, sz2 / T - s.mean_z * s.mean_z)); s.mean_obs = so / T; s.frac_sat = static_cast<double>(sat) / T;
        double sp = 0;
        for (int k = 0; k < per_var; k++) {
            int idx = per_var * i + k; if (idx >= n_in) break;
            sp += spikes[idx];
            for (size_t t = 0; t < T; t++) if (idx < static_cast<int>(tel.cur[t].size())) s.max_in = std::max<double>(s.max_in, tel.cur[t][idx]);
            if (idx < static_cast<int>(order.size()) && fwd.count(order[idx])) s.connected = true;
        }
        s.fires = sp > 0; s.rate_hz = sp / per_var / total_s;
        if (s.frac_sat >= 0.3) saturated.push_back(fmt("%s (%.0f %%)", s.name.c_str(), 100 * s.frac_sat));
        if (!s.fires && s.sd_z > 1e-4) invisible.push_back(fmt("%s (entrada máx. %.1f)", s.name.c_str(), s.max_in));
        if (!s.connected) unplugged.push_back(s.name);
        d.sensors.push_back(s);
    }
    if (!saturated.empty()) d.alerts.push_back({saturated.size() * 2 >= static_cast<size_t>(n_obs) ? 2 : 1,
        fmt("%zu de %d sensores saturados (|z| >= 1; revisar ganancia o normalización): %s", saturated.size(), n_obs, joinNames(saturated).c_str())});
    if (!invisible.empty()) d.alerts.push_back({invisible.size() * 2 >= static_cast<size_t>(n_obs) ? 2 : 1,
        fmt("%zu de %d sensores no llegan a la red (sus neuronas de entrada nunca disparan): %s", invisible.size(), n_obs, joinNames(invisible).c_str())});
    if (!unplugged.empty()) d.alerts.push_back({0, fmt("%zu sensores sin conexiones activas hacia la red: %s", unplugged.size(), joinNames(unplugged).c_str())});

    // ---- motores (acción j = salida 2j − salida 2j+1)
    const int n_mot = n_out / 2;
    auto mnames = motorNames(tr.model, n_mot);
    std::vector<std::string> dead, stuck, constant, cut, cancel;
    for (int j = 0; j < n_mot; j++) {
        MotorStat m; m.name = mnames[j];
        double sa = 0, sa2 = 0, rp = 0, rn = 0; int sat = 0, both = 0;
        for (size_t t = 0; t < T; t++) {
            double p = tel.rates[t][2 * j], n = tel.rates[t][2 * j + 1], a = p - n;
            sa += a; sa2 += a * a; rp += p; rn += n; if (std::fabs(a) >= 0.98) sat++; if (p >= 0.98 && n >= 0.98) both++;
        }
        m.mean = sa / T; m.sd = std::sqrt(std::max(0.0, sa2 / T - m.mean * m.mean)); m.frac_sat = static_cast<double>(sat) / T; m.rate_pos = rp / T; m.rate_neg = rn / T;
        if (2 * j + 1 < static_cast<int>(out_ids.size())) { m.reach_pos = from_in.count(out_ids[2 * j]) > 0; m.reach_neg = from_in.count(out_ids[2 * j + 1]) > 0; }
        if (!m.reach_pos && !m.reach_neg) cut.push_back(m.name);
        else if (static_cast<double>(both) / T > 0.9) cancel.push_back(m.name);
        else if (m.sd < 0.02 && std::fabs(m.mean) < 0.02) dead.push_back(m.name);
        else if (m.sd < 0.02 && std::fabs(m.mean) > 0.5) stuck.push_back(fmt("%s (%+.2f)", m.name.c_str(), m.mean));
        else if (m.sd < 0.02) constant.push_back(fmt("%s (%+.2f)", m.name.c_str(), m.mean));
        d.motors.push_back(m);
    }
    if (!cut.empty()) d.alerts.push_back({2, fmt("%zu de %d motores sin camino desde ninguna entrada: %s", cut.size(), n_mot, joinNames(cut).c_str())});
    if (!cancel.empty()) d.alerts.push_back({2, fmt("motores con las dos salidas al máximo (se anulan, torque 0): %s", joinNames(cancel).c_str())});
    if (!dead.empty()) d.alerts.push_back({dead.size() * 2 >= static_cast<size_t>(n_mot) ? 2 : 1, fmt("%zu de %d motores sin señal (torque siempre 0): %s", dead.size(), n_mot, joinNames(dead).c_str())});
    if (!stuck.empty()) d.alerts.push_back({1, fmt("motores pegados en un extremo: %s", joinNames(stuck).c_str())});
    if (!constant.empty()) d.alerts.push_back({1, fmt("motores con torque constante (no reaccionan a los sensores): %s", joinNames(constant).c_str())});

    // ---- red
    double sp_work = 0;
    for (int i = n_in; i < n_all; i++) sp_work += spikes[i];
    d.mean_rate_hz = n_all > n_in ? sp_work / (n_all - n_in) / total_s : 0.0;
    for (int i = n_in + n_out; i < n_all; i++) {
        if (spikes[i] == 0) d.hidden_silent++;
        if (i < static_cast<int>(order.size()) && !(from_in.count(order[i]) && to_out.count(order[i]))) d.hidden_useless++;
    }
    if (d.n_hidden > 0 && d.hidden_silent * 2 > d.n_hidden) d.alerts.push_back({0, fmt("%d de %d neuronas ocultas nunca disparan", d.hidden_silent, d.n_hidden)});
    if (d.n_hidden > 0 && d.hidden_useless * 2 > d.n_hidden) d.alerts.push_back({0, fmt("%d de %d neuronas ocultas no conectan entradas con salidas", d.hidden_useless, d.n_hidden)});
    double sp_out = 0; for (int i = n_in; i < n_in + n_out; i++) sp_out += spikes[i];
    if (sp_out == 0 && cfg.decode != "membrane") d.alerts.push_back({2, "ninguna neurona de salida dispara en todo el episodio"});

    // ---- qué hizo el robot
    const int max_steps = 1000;
    const std::vector<double>& q0 = tr.qpos.front(); const std::vector<double>& q1 = tr.qpos.back();
    const bool loco = walks(r.env);
    if (loco && !q0.empty()) { d.distance = q1[0] - q0[0]; if (tr.model == "ant.xml" && q1.size() > 1) d.drift = q1[1] - q0[1]; }
    const double secs = tr.duration();
    if (tr.steps >= max_steps - 1) d.end_cause = "episodio completo";
    else {
        std::string why = "condición de término de la librería";
        if (tr.model == "hopper.xml" && q1.size() > 2) {
            if (q1[1] <= 0.7) why = fmt("el torso bajó de 0.7 m (altura %.2f m)", q1[1]);
            else if (std::fabs(q1[2]) >= 0.2) why = fmt("el torso se inclinó más de 0.2 rad hacia %s (%.2f rad)", q1[2] > 0 ? "adelante" : "atrás", q1[2]);
            else why = "estado fuera de rango (velocidad o ángulo > 100)";
        } else if (tr.model == "walker2d.xml" && q1.size() > 2) {
            if (q1[1] <= 0.8) why = fmt("el torso bajó de 0.8 m (altura %.2f m)", q1[1]);
            else if (std::fabs(q1[2]) >= 1.0) why = fmt("el torso se inclinó más de 1 rad hacia %s (%.2f rad)", q1[2] > 0 ? "adelante" : "atrás", q1[2]);
            else if (q1[1] >= 2.0) why = "el torso subió de 2 m";
        } else if (tr.model == "ant.xml" && q1.size() > 2) {
            why = q1[2] < 0.2 ? fmt("el torso bajó de 0.2 m (altura %.2f m)", q1[2]) : fmt("el torso subió de 1 m (altura %.2f m)", q1[2]);
        } else if (tr.model == "inverted_double_pendulum.xml") why = "la punta del péndulo bajó de 1 m";
        d.end_cause = fmt("terminó a los %.1f s: %s", secs, why.c_str());
        d.alerts.push_back({1, d.end_cause});
    }
    if (loco) {
        if (tr.steps >= max_steps - 1 && std::fabs(d.distance) < 1.0) d.alerts.push_back({2, fmt("sobrevive el episodio completo sin avanzar (%.2f m)", d.distance)});
        if (d.distance < -0.5) d.alerts.push_back({1, fmt("retrocede (%.1f m)", d.distance)});
        if (tr.model == "ant.xml") {
            if (std::fabs(d.drift) > 0.5 * std::max(1.0, std::fabs(d.distance))) d.alerts.push_back({1, fmt("se desvía: %.1f m de avance y %.1f m de lado (el desvío no cuenta)", d.distance, d.drift)});
            if (q1.size() > 6) { double up = 1.0 - 2.0 * (q1[4] * q1[4] + q1[5] * q1[5]); if (up < 0) d.alerts.push_back({2, "termina volcado (el episodio no se corta al darse vuelta)"}); }
        }
    }

    // ---- consistencia entre episodios y brecha entrenamiento / examen
    if (tr.cand.size() >= 3) {
        std::vector<double> c = tr.cand; std::sort(c.begin(), c.end());
        double m = 0; for (double x : c) m += x; m /= c.size();
        double v = 0; for (double x : c) v += (x - m) * (x - m); v = std::sqrt(v / c.size());
        if (std::fabs(m) > 1e-9 && v / std::fabs(m) > 0.5)
            d.alerts.push_back({1, fmt("inconsistente entre episodios: de %.2f a %.2f %s (mediana %.2f) en %zu episodios nuevos", c.front() / u.div, c.back() / u.div, u.unit.c_str(), c[c.size() / 2] / u.div, c.size())});
    }
    if (r.has_exam && !r.gens.empty() && tr.gen == r.lastGen() && r.exam > 0 && r.gens.back().best_fit > 1.5 * r.exam)
        d.alerts.push_back({1, fmt("entrenamiento %.2f contra examen %.2f%s: el puntaje de entrenamiento sobrestima (suerte de pocos episodios o memorización)", r.gens.back().best_fit / u.div, r.exam / u.div, u.unit.empty() ? "" : (" " + u.unit).c_str())});

    std::stable_sort(d.alerts.begin(), d.alerts.end(), [](const Alert& a, const Alert& b) { return a.level > b.level; });
    d.ok = true;
    return d;
}

std::string reportText(const Run& r, const Trajectory& tr, bool full) {
    std::ostringstream o;
    const Units u = unitsFor(r.env); const Diagnosis& d = tr.diag;
    o << fmt("%s | %s s%d gen %d | episodio %.2f %s (%d pasos, %.1f s)", r.env.c_str(), r.cond.c_str(), r.seed, tr.gen, tr.fitness / u.div, u.unit.c_str(), tr.steps, tr.duration());
    if (r.has_exam) o << fmt(" | examen %.2f %s", r.exam / u.div, u.unit.c_str());
    o << "\n";
    o << fmt("  config: ganancia %s, ventana %s ms, codificador %s, lector %s%s%s\n", r.config.count("i_max") ? r.config.at("i_max").c_str() : "?",
             r.config.count("window_ms") ? r.config.at("window_ms").c_str() : "?", r.config.count("encoder") ? r.config.at("encoder").c_str() : "current",
             r.config.count("decode") ? r.config.at("decode").c_str() : "count",
             r.config.count("decode_tau") && r.config.at("decode_tau") != "0" ? (" tau " + r.config.at("decode_tau")).c_str() : "",
             r.config.count("obs_norm") && r.config.at("obs_norm") != "none" ? ", normalizado" : ", sin normalizar");
    if (!d.ok && d.alerts.empty()) { o << "  (sin diagnóstico)\n"; return o.str(); }
    o << fmt("  red: %d entradas, %d ocultas (%d mudas, %d sin camino útil), %d salidas, %d conexiones; tasa media %.1f Hz\n", d.n_in, d.n_hidden, d.hidden_silent, d.hidden_useless, d.n_out, d.conns, d.mean_rate_hz);
    o << "  fin: " << d.end_cause << "\n";
    static const char* tag[] = {"nota ", "AVISO", "GRAVE"};
    for (auto& a : d.alerts) o << "  [" << tag[std::max(0, std::min(2, a.level))] << "] " << a.text << "\n";
    if (d.alerts.empty()) o << "  sin alertas\n";
    if (full) {
        o << "  sensor               obs media   z media   z sd   saturado   entrada máx   tasa Hz   dispara   conectado\n";
        for (auto& s : d.sensors) o << fmt("  %-18s %10.3f %9.2f %6.2f %8.0f %% %12.1f %9.1f %9s %11s\n", s.name.c_str(), s.mean_obs, s.mean_z, s.sd_z, 100 * s.frac_sat, s.max_in, s.rate_hz, s.fires ? "sí" : "NO", s.connected ? "sí" : "NO");
        o << "  motor                acción media     sd   en extremo   salida +   salida −   camino + / −\n";
        for (auto& m : d.motors) o << fmt("  %-18s %13.2f %6.2f %10.0f %% %10.2f %10.2f   %s / %s\n", m.name.c_str(), m.mean, m.sd, 100 * m.frac_sat, m.rate_pos, m.rate_neg, m.reach_pos ? "sí" : "NO", m.reach_neg ? "sí" : "NO");
    }
    return o.str();
}

} // namespace evoviz
