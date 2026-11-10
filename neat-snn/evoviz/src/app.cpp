// evoviz: visor de la evolución de campañas NEAT-SNN sobre robots MuJoCo.
//   evoviz runs_cluster/N_walker_p_h0_g60 [más campañas...] [--env mjwalker_p_h0] [--root <neat-snn>]
// Ventana GLFW + ImGui/ImPlot; escena con el renderizador de MuJoCo; los episodios se simulan con la red real en hilos.
// La lógica de cada cuadro (tick, drawScene, drawUI, handleInput) no depende de GLFW: tests/shot.cpp la reutiliza con un
// contexto EGL sin pantalla (define EVOVIZ_NO_MAIN e incluye este archivo) para sacar capturas en el servidor.
#include <imgui.h>
#include <implot.h>
#include <backends/imgui_impl_opengl3.h>
#ifndef EVOVIZ_NO_MAIN
#define GLFW_INCLUDE_NONE   // sin cabeceras GL: la escena la dibuja MuJoCo (mjr) y la UI el backend de ImGui
#include <GLFW/glfw3.h>
#include <backends/imgui_impl_glfw.h>
#endif
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <map>
#include <memory>
#include <mutex>
#include <set>
#include <string>
#include <thread>
#include <vector>
#include "campaign.hpp"
#include "replay.hpp"
#include "scene.hpp"
#include "video.hpp"

#ifndef EVOVIZ_ROOT
#define EVOVIZ_ROOT "."
#endif

using namespace evoviz;

// ---------------------------------------------------------------- carga en segundo plano

struct LoadJob {
    std::atomic<bool> cancel{false}, done{false};
    std::atomic<int> progress{0}, total{0};
    std::vector<Trajectory> results;
    std::string error;
};

struct LoadRequest { std::vector<const Run*> runs; int gen = 0; Who who = Who::GenBest; int top = 1; int candidates = 9; bool best = false; std::string root;
                     bool race = false; int race_n = 5; };

// Color de una generación en la carrera de fantasmas: de violeta (antigua) a amarillo (la última), estilo viridis
static void genColor(float f, float* rgb) {
    static const float st[4][3] = {{0.27f, 0.00f, 0.33f}, {0.23f, 0.32f, 0.55f}, {0.13f, 0.66f, 0.52f}, {0.99f, 0.91f, 0.14f}};
    f = std::max(0.f, std::min(1.f, f)) * 3.f; int i = std::min(2, static_cast<int>(f)); float u = f - i;
    for (int k = 0; k < 3; k++) rgb[k] = st[i][k] * (1 - u) + st[i + 1][k] * u;
}

static std::shared_ptr<LoadJob> startLoad(const LoadRequest& rq) {
    auto job = std::make_shared<LoadJob>();
    std::thread([job, rq]() {
        struct Task { const Run* run; neat::Genome g; int gen; int lane = -1; bool has_tint = false; float tint[4] = {1, 1, 1, 1}; };
        std::vector<Task> tasks;
        try {
            int lane = 0;
            for (const Run* r : rq.runs) {
                if (rq.race) {   // carrera de generaciones: el mejor de varias generaciones de la MISMA corrida, en la misma pista
                    auto gs = r->availableGens(); if (gs.empty()) continue;
                    std::vector<int> pick;
                    const int m = std::min<int>(std::max(2, rq.race_n), static_cast<int>(gs.size()));
                    for (int j = 0; j < m; j++) pick.push_back(gs[m == 1 ? gs.size() - 1 : static_cast<size_t>(std::lround(j * (gs.size() - 1.0) / (m - 1)))]);
                    pick.erase(std::unique(pick.begin(), pick.end()), pick.end());
                    for (size_t j = 0; j < pick.size(); j++) {
                        Task t{r, genomesAt(*r, pick[j], Who::GenBest, 1)[0], pick[j]};
                        t.lane = lane; t.has_tint = true;
                        genColor(pick.size() == 1 ? 1.f : static_cast<float>(j) / (pick.size() - 1), t.tint);
                        t.tint[3] = j + 1 == pick.size() ? 1.f : 0.55f;
                        tasks.push_back(std::move(t));
                    }
                    lane++;
                    continue;
                }
                int g = r->nearestGen(rq.gen);
                if (g < 0) continue;
                for (auto& gen : genomesAt(*r, g, rq.who, rq.top)) tasks.push_back({r, std::move(gen), g});
            }
        } catch (const std::exception& e) { job->error = e.what(); job->done = true; return; }
        job->total = static_cast<int>(tasks.size());
        job->results.resize(tasks.size());
        std::atomic<size_t> next{0};
        int nthreads = std::max(1u, std::thread::hardware_concurrency() > 1 ? std::thread::hardware_concurrency() - 1 : 1u);
        std::vector<std::thread> pool;
        for (int t = 0; t < nthreads; t++) pool.emplace_back([&]() {
            for (size_t i = next++; i < tasks.size(); i = next++) {
                if (job->cancel) return;
                Trajectory tr = replayPick(*tasks[i].run, tasks[i].g, rq.root, 7000, rq.candidates, rq.best);
                tr.gen = tasks[i].gen; tr.lane = tasks[i].lane; tr.has_tint = tasks[i].has_tint;
                for (int k = 0; k < 4; k++) tr.tint[k] = tasks[i].tint[k];
                if (rq.race) tr.label += " g" + std::to_string(tr.gen);
                else if (rq.who == Who::Population) tr.label += " #" + std::to_string(i + 1);
                job->results[i] = std::move(tr);
                job->progress++;
            }
        });
        for (auto& th : pool) th.join();
        job->done = true;
    }).detach();
    return job;
}

// ---------------------------------------------------------------- estado de la app

struct App {
    std::string root = EVOVIZ_ROOT;
    std::vector<Campaign> camps; int camp = 0, env = 0;
    std::vector<char> cond_on; std::set<int> seeds; bool all_seeds = true;
    Who who = Who::GenBest; int top = 10, candidates = 9; bool pick_best = false, auto_load = true;
    std::vector<int> gens; int gen_idx = 0;
    std::vector<Trajectory> trajs; std::vector<const Trajectory*> order;
    std::shared_ptr<LoadJob> job; bool dirty = true;
    Scene scene; std::string scene_err;
    double t = 0, hold = 1.0, max_seconds = 0; float speed = 1.f; bool playing = true, carousel = false, tint = true, labels = true;
    float lane_override = 0;
    bool heldout = true; int ops_run = 0, robot = 0;
    VideoWriter vw; bool recording = false; char out_path[256] = "evoviz.mp4"; int fps = 30; std::vector<unsigned char> pixels;
    std::string status;
    // carrera de generaciones y vista
    bool race = false; int race_n = 5; bool top_view = false, trails = true, marks = true, follow = false;
    // telemetría del robot elegido (se calcula al elegirlo: repite su episodio con registro)
    const Trajectory* tel_of = nullptr; std::shared_ptr<neat::Telemetry> tel; std::string tel_err;
    std::vector<double> tel_t; std::vector<std::vector<double>> tel_act, tel_z;       // series por decisión
    std::vector<double> ev_t[3], ev_row[3];                                             // ráster: 0 entradas, 1 salidas, 2 ocultas
    float raster_win = 2.f; int sensor_sel = 0;
    int force_tab = -1;   // pestaña de Análisis a activar en el próximo cuadro (capturas automáticas)

    const Trajectory* current() const { return order.empty() ? nullptr : order[std::max(0, std::min(robot, static_cast<int>(order.size()) - 1))]; }
    size_t decisionAt(double ts) const {
        const Trajectory* tr = current(); if (!tr || !tel || tel->z.empty() || tr->dt <= 0) return 0;
        return std::min(tel->z.size() - 1, static_cast<size_t>(std::max(0.0, ts) / tr->dt));
    }
    void ensureTelemetry() {
        const Trajectory* tr = current();
        if (!tr || tr == tel_of) return;
        tel_of = tr; tel.reset(); tel_err.clear(); tel_t.clear(); tel_act.clear(); tel_z.clear();
        for (int k = 0; k < 3; k++) { ev_t[k].clear(); ev_row[k].clear(); }
        if (!tr->run) { tel_err = "robot sin corrida asociada"; return; }
        try { tel = std::make_shared<neat::Telemetry>(telemetry(*tr->run, tr->genome, root, tr->ep_seed)); }
        catch (const std::exception& e) { tel_err = e.what(); return; }
        const size_t T = tel->z.size(); if (T == 0) { tel_err = "episodio sin decisiones"; tel.reset(); return; }
        const int nm = tel->n_outputs / 2, ns = static_cast<int>(tel->z[0].size());
        tel_act.assign(nm, std::vector<double>(T)); tel_z.assign(ns, std::vector<double>(T)); tel_t.resize(T);
        for (size_t t = 0; t < T; t++) {
            tel_t[t] = t * tr->dt;
            for (int j = 0; j < nm; j++) tel_act[j][t] = tel->rates[t][2 * j] - tel->rates[t][2 * j + 1];
            for (int i = 0; i < ns; i++) tel_z[i][t] = tel->z[t][i];
        }
        const double per_step = tel->window_steps > 0 ? tr->dt / tel->window_steps : 0.0;
        for (auto& e : tel->events) {
            int kind = e.second < tel->n_inputs ? 0 : e.second < tel->n_inputs + tel->n_outputs ? 1 : 2;
            ev_t[kind].push_back(e.first * per_step); ev_row[kind].push_back(e.second);
        }
        sensor_sel = std::min(sensor_sel, std::max(0, ns - 1));
    }

    const Campaign& C() const { return camps[camp]; }
    std::string envName() const { return C().envs.empty() ? "" : C().envs[env]; }
    std::vector<std::string> condsOn() const { std::vector<std::string> v; for (size_t i = 0; i < C().conds.size(); i++) if (cond_on[i]) v.push_back(C().conds[i]); return v; }
    std::vector<int> seedsOn() const { auto all = C().seedsOf(envName()); if (all_seeds) return all; std::vector<int> v; for (int s : all) if (seeds.count(s)) v.push_back(s); return v; }
    std::vector<const Run*> selected() const { return C().select(envName(), condsOn(), seedsOn()); }
    double totalDuration() const { double d = 0; for (auto& tr : trajs) d = std::max(d, tr.duration()); if (max_seconds > 0) d = std::min(d, max_seconds); return d; }

    void resetSelection() {
        cond_on.assign(C().conds.size(), 1);
        seeds.clear(); for (int s : C().seedsOf(envName())) if (s <= 20) seeds.insert(s);
        all_seeds = C().seedsOf(envName()).size() <= 20;
        refreshGens(); dirty = true;
    }
    void refreshGens() {
        auto rs = selected(); gens = C().gensOf(rs);
        if (gens.empty()) gen_idx = 0; else gen_idx = std::min(gen_idx, static_cast<int>(gens.size()) - 1);
        if (!gens.empty() && gen_idx == 0) gen_idx = static_cast<int>(gens.size()) - 1;   // por defecto, la última
    }
    void requestLoad() {
        if (gens.empty()) { status = "sin puntos de control ni campeones en la selección"; return; }
        if (job) job->cancel = true;
        LoadRequest rq; rq.runs = selected(); rq.gen = gens[gen_idx]; rq.who = who; rq.top = top; rq.candidates = candidates; rq.best = pick_best; rq.root = root;
        rq.race = race; rq.race_n = race_n;
        job = startLoad(rq); dirty = false;
        status = "simulando episodios...";
    }
    void pollJob() {
        if (!job || !job->done) return;
        if (!job->error.empty()) { status = "error: " + job->error; job.reset(); return; }
        trajs.clear();
        for (auto& tr : job->results) if (tr.ok) trajs.push_back(std::move(tr)); else status = "error: " + tr.error;
        job.reset(); tel_of = nullptr; tel.reset();
        order.clear(); for (auto& tr : trajs) order.push_back(&tr);
        std::sort(order.begin(), order.end(), [](const Trajectory* a, const Trajectory* b) {
            if (a->lane != b->lane) return a->lane < b->lane;
            if (a->seed != b->seed) return a->seed < b->seed;
            if (a->group != b->group) return a->group < b->group;
            return a->gen < b->gen; });
        if (race && !order.empty()) robot = static_cast<int>(order.size()) - 1;
        t = 0; robot = std::min(robot, static_cast<int>(trajs.size()) - 1); if (robot < 0) robot = 0;
        if (!trajs.empty()) {
            std::string err; std::string old = scene.model();
            if (!scene.load(root, trajs[0].model, static_cast<int>(trajs.size()), err)) scene_err = err;
            else if (scene.model() != old || !scene.hasContext()) scene.makeContext();
            if (race) {
                std::set<int> gs; for (auto& tr : trajs) gs.insert(tr.gen);
                status = std::to_string(trajs.size()) + " robots de " + std::to_string(gs.size()) + " generaciones";
                if (gs.size() < 2) status += " (estas corridas sólo guardan al campeón final: lanzar con --checkpoint-every 50 --keep-checkpoints)";
            } else status = std::to_string(trajs.size()) + " robots en la generación " + std::to_string(trajs[0].gen);
        }
    }
    void stepGen(int delta) {
        if (gens.empty()) return;
        gen_idx = (gen_idx + delta + static_cast<int>(gens.size())) % static_cast<int>(gens.size());
        requestLoad();
    }
};

// La fuente de MuJoCo (HUD y etiquetas de la escena) sólo tiene ASCII: quitar tildes
static std::string ascii(const std::string& in) {
    static const std::pair<const char*, const char*> m[] = {{"á", "a"}, {"é", "e"}, {"í", "i"}, {"ó", "o"}, {"ú", "u"}, {"ñ", "n"}, {"Á", "A"}, {"É", "E"}, {"Í", "I"}, {"Ó", "O"}, {"Ú", "U"}, {"Ñ", "N"}, {"·", "-"}};
    std::string s = in;
    for (auto& [a, b] : m) for (size_t p = s.find(a); p != std::string::npos; p = s.find(a, p)) s.replace(p, std::strlen(a), b);
    return s;
}

static ImVec4 col(const Group& g, float a = 1.f) { return ImVec4(g.rgb[0], g.rgb[1], g.rgb[2], a); }

// ---------------------------------------------------------------- paneles

static void panelCampaign(App& a) {
    const Campaign& C = a.C();
    if (a.camps.size() > 1) {
        if (ImGui::BeginCombo("campaña", C.name.c_str())) {
            for (size_t i = 0; i < a.camps.size(); i++) if (ImGui::Selectable(a.camps[i].name.c_str(), i == static_cast<size_t>(a.camp))) { a.camp = static_cast<int>(i); a.env = 0; a.resetSelection(); }
            ImGui::EndCombo();
        }
    } else ImGui::TextDisabled("%s", C.name.c_str());
    if (ImGui::BeginCombo("entorno", a.envName().c_str())) {
        for (size_t i = 0; i < C.envs.size(); i++) if (ImGui::Selectable(C.envs[i].c_str(), i == static_cast<size_t>(a.env))) { a.env = static_cast<int>(i); a.resetSelection(); }
        ImGui::EndCombo();
    }
    ImGui::SeparatorText("condiciones");
    for (size_t i = 0; i < C.conds.size(); i++) {
        const Group& g = groupOf(C.conds[i]);
        ImGui::PushStyleColor(ImGuiCol_CheckMark, col(g));
        bool on = a.cond_on[i];
        if (ImGui::Checkbox((g.label + "##c" + std::to_string(i)).c_str(), &on)) { a.cond_on[i] = on; a.refreshGens(); a.dirty = true; }
        ImGui::PopStyleColor();
        ImGui::SameLine(); ImGui::TextDisabled("(%s)", C.conds[i].c_str());
    }
    ImGui::SeparatorText("semillas");
    auto all = C.seedsOf(a.envName());
    if (ImGui::Checkbox("todas", &a.all_seeds)) { a.refreshGens(); a.dirty = true; }
    ImGui::SameLine(); ImGui::TextDisabled("%zu disponibles", all.size());
    if (!a.all_seeds) {
        ImGui::BeginChild("seeds", ImVec2(0, 120), true);
        int perrow = 6, k = 0;
        for (int s : all) {
            bool on = a.seeds.count(s) > 0;
            if (ImGui::Selectable(std::to_string(s).c_str(), on, 0, ImVec2(34, 0))) { if (on) a.seeds.erase(s); else a.seeds.insert(s); a.refreshGens(); a.dirty = true; }
            if (++k % perrow) ImGui::SameLine();
        }
        ImGui::EndChild();
    }
    ImGui::SeparatorText("qué mostrar");
    int who = static_cast<int>(a.who);
    if (ImGui::RadioButton("mejor de la generación", &who, 0)) a.dirty = true;
    if (ImGui::RadioButton("mejor histórico", &who, 1)) a.dirty = true;
    if (ImGui::RadioButton("población (los k mejores)", &who, 2)) a.dirty = true;
    a.who = static_cast<Who>(who);
    if (a.who == Who::Population) { ImGui::SetNextItemWidth(120); if (ImGui::SliderInt("k", &a.top, 1, 150)) a.dirty = true; }
    ImGui::SetNextItemWidth(120); if (ImGui::SliderInt("episodios probados", &a.candidates, 1, 25)) a.dirty = true;
    ImGui::SameLine(); if (ImGui::Checkbox("el mejor", &a.pick_best)) a.dirty = true;
    ImGui::TextDisabled("%s", a.pick_best ? "se muestra el mejor episodio" : "se muestra el episodio mediano (honesto)");
    ImGui::SeparatorText("carrera de generaciones");
    if (ImGui::Checkbox("fantasmas de generaciones anteriores", &a.race)) a.dirty = true;
    if (a.race) {
        ImGui::SetNextItemWidth(120); if (ImGui::SliderInt("generaciones", &a.race_n, 2, 8)) a.dirty = true;
        ImGui::TextDisabled("el mejor de cada generación, misma pista;\nvioleta = antigua, amarillo = la última");
    }
    ImGui::SeparatorText("vista");
    ImGui::Checkbox("teñir por grupo", &a.tint); ImGui::SameLine(); ImGui::Checkbox("etiquetas", &a.labels);
    ImGui::Checkbox("cenital (T)", &a.top_view); ImGui::SameLine(); ImGui::Checkbox("seguir al elegido (F)", &a.follow);
    ImGui::Checkbox("estelas", &a.trails); ImGui::SameLine(); ImGui::Checkbox("marcas de distancia", &a.marks);
    ImGui::SetNextItemWidth(120); ImGui::SliderFloat("pista (m)", &a.lane_override, 0.f, 6.f, a.lane_override > 0 ? "%.1f" : "auto");
    ImGui::Checkbox("recargar al cambiar", &a.auto_load); ImGui::SameLine();
    if (ImGui::Button("Cargar") ) a.requestLoad();
    if (a.job) { ImGui::ProgressBar(a.job->total > 0 ? static_cast<float>(a.job->progress) / a.job->total : 0.f, ImVec2(-1, 0), (std::to_string(a.job->progress.load()) + "/" + std::to_string(a.job->total.load())).c_str()); }
    ImGui::TextWrapped("%s", a.status.c_str());
    if (!a.scene_err.empty()) ImGui::TextColored(ImVec4(1, 0.4f, 0.4f, 1), "%s", a.scene_err.c_str());
}

static void panelTimeline(App& a) {
    if (a.gens.empty()) { ImGui::TextDisabled("Esta selección no tiene puntos de control: relanzar la campaña con --checkpoint-every 50 --keep-checkpoints"); return; }
    int g = a.gens[a.gen_idx];
    if (ImGui::Button("|<")) { a.gen_idx = 0; a.requestLoad(); } ImGui::SameLine();
    if (ImGui::Button("<")) { a.stepGen(-1); } ImGui::SameLine();
    if (ImGui::Button(a.playing ? "pausa" : "play")) { a.playing = !a.playing; } ImGui::SameLine();
    if (ImGui::Button("reiniciar")) { a.t = 0; } ImGui::SameLine();
    if (ImGui::Button(">")) { a.stepGen(+1); } ImGui::SameLine();
    if (ImGui::Button(">|")) { a.gen_idx = static_cast<int>(a.gens.size()) - 1; a.requestLoad(); } ImGui::SameLine();
    ImGui::Checkbox("carrusel", &a.carousel); ImGui::SameLine();
    ImGui::SetNextItemWidth(110); ImGui::SliderFloat("velocidad", &a.speed, 0.1f, 4.f, "x%.1f");
    ImGui::SameLine(); ImGui::SetNextItemWidth(90); double ms = a.max_seconds; if (ImGui::InputDouble("máx s", &ms, 0, 0, "%.0f")) a.max_seconds = std::max(0.0, ms);
    ImGui::SetNextItemWidth(-1);
    if (ImGui::SliderInt("##gen", &a.gen_idx, 0, static_cast<int>(a.gens.size()) - 1, ("generación " + std::to_string(g) + "  (" + std::to_string(a.gen_idx + 1) + "/" + std::to_string(a.gens.size()) + ")").c_str()))
        a.dirty = true;
    if (ImGui::IsItemDeactivatedAfterEdit() && a.auto_load) a.requestLoad();
    ImGui::Text("t = %.1f s de %.1f s", a.t, a.totalDuration());
}

static void plotFitness(App& a) {
    const Campaign& C = a.C();
    Units u = unitsFor(a.envName());
    ImGui::Checkbox("curva reservada (test.csv)", &a.heldout); ImGui::SameLine(); ImGui::TextDisabled(a.heldout ? "episodios no vistos" : "mejor de la generación en entrenamiento");
    if (ImPlot::BeginPlot("##fit", ImVec2(-1, 260))) {
        ImPlot::SetupAxes("generación", u.unit.empty() ? "fitness" : u.unit.c_str());
        for (size_t ci = 0; ci < C.conds.size(); ci++) {
            if (!a.cond_on[ci]) continue;
            const std::string& cond = C.conds[ci];
            std::map<int, std::vector<double>> by_gen;
            for (const Run* r : a.selected()) {
                if (r->cond != cond) continue;
                if (a.heldout) for (auto& t : r->tests) by_gen[t.gen].push_back(t.probe_gen_best / u.div);
                else for (auto& g : r->gens) if (g.gen % 10 == 0 || g.gen == r->lastGen()) by_gen[g.gen].push_back(g.best_fit / u.div);
            }
            if (by_gen.empty()) continue;
            std::vector<double> xs, mean, lo, hi;
            for (auto& [g, v] : by_gen) {
                double s = 0; for (double x : v) s += x;
                xs.push_back(g); mean.push_back(s / v.size());
                lo.push_back(*std::min_element(v.begin(), v.end())); hi.push_back(*std::max_element(v.begin(), v.end()));
            }
            const Group& grp = groupOf(cond);
            ImPlot::SetNextFillStyle(col(grp, 0.15f));
            ImPlot::PlotShaded(("##sh" + grp.label).c_str(), xs.data(), lo.data(), hi.data(), static_cast<int>(xs.size()));
            ImPlot::SetNextLineStyle(col(grp), 2.f);
            ImPlot::PlotLine(grp.label.c_str(), xs.data(), mean.data(), static_cast<int>(xs.size()));
        }
        if (!a.gens.empty()) { double gx = a.gens[a.gen_idx]; ImPlot::SetNextLineStyle(ImVec4(0.6f, 0.6f, 0.6f, 0.8f), 1.f); ImPlot::PlotInfLines("##g", &gx, 1); }
        ImPlot::EndPlot();
    }
    // Resumen de la generación actual por condición: media de la curva y examen final si existe
    if (!a.gens.empty()) {
        int g = a.gens[a.gen_idx];
        if (ImGui::BeginTable("sum", 4, ImGuiTableFlags_SizingStretchProp | ImGuiTableFlags_RowBg)) {
            ImGui::TableSetupColumn("condición"); ImGui::TableSetupColumn("n"); ImGui::TableSetupColumn(("reservada g" + std::to_string(g)).c_str()); ImGui::TableSetupColumn("examen final"); ImGui::TableHeadersRow();
            for (size_t ci = 0; ci < C.conds.size(); ci++) {
                if (!a.cond_on[ci]) continue;
                double s = 0, e = 0; int n = 0, ne = 0;
                for (const Run* r : a.selected()) if (r->cond == C.conds[ci]) { if (auto* t = r->testRow(g)) { s += t->probe_gen_best; n++; } if (r->has_exam) { e += r->exam; ne++; } }
                ImGui::TableNextRow(); ImGui::TableNextColumn(); ImGui::TextColored(col(groupOf(C.conds[ci])), "%s", groupOf(C.conds[ci]).label.c_str());
                ImGui::TableNextColumn(); ImGui::Text("%d", n);
                ImGui::TableNextColumn(); if (n) ImGui::Text("%.2f %s", s / n / u.div, u.unit.c_str()); else ImGui::TextDisabled("-");
                ImGui::TableNextColumn(); if (ne) ImGui::Text("%.2f %s (n %d)", e / ne / u.div, u.unit.c_str(), ne); else ImGui::TextDisabled("-");
            }
            ImGui::EndTable();
        }
    }
}

static void plotOperators(App& a) {
    std::vector<const Run*> aos; for (const Run* r : a.selected()) if (!r->op_probs.empty() && r->cond != "static") aos.push_back(r);
    if (aos.empty()) { ImGui::TextDisabled("Selecciona una condición con AOS para ver sus probabilidades por operador."); return; }
    a.ops_run = std::min(a.ops_run, static_cast<int>(aos.size()) - 1);
    const Run* r = aos[a.ops_run];
    std::string cur = groupOf(r->cond).label + " s" + std::to_string(r->seed);
    if (ImGui::BeginCombo("corrida", cur.c_str())) {
        for (size_t i = 0; i < aos.size(); i++) { std::string l = groupOf(aos[i]->cond).label + " s" + std::to_string(aos[i]->seed); if (ImGui::Selectable(l.c_str(), i == static_cast<size_t>(a.ops_run))) a.ops_run = static_cast<int>(i); }
        ImGui::EndCombo();
    }
    const size_t nop = r->op_names.size();
    std::vector<double> xs; for (auto& g : r->gens) xs.push_back(g.gen);
    if (ImPlot::BeginPlot("##ops", ImVec2(-1, 240))) {
        ImPlot::SetupAxes("generación", "probabilidad");
        ImPlot::SetupAxisLimits(ImAxis_Y1, 0, 0.6);
        for (size_t op = 0; op < nop; op++) {
            std::vector<double> ys; for (auto& row : r->op_probs) ys.push_back(row[op]);
            ImPlot::PlotLine(r->op_names[op].c_str(), xs.data(), ys.data(), static_cast<int>(xs.size()));
        }
        if (!a.gens.empty()) { double gx = a.gens[a.gen_idx]; ImPlot::SetNextLineStyle(ImVec4(0.6f, 0.6f, 0.6f, 0.8f), 1.f); ImPlot::PlotInfLines("##g", &gx, 1); }
        ImPlot::EndPlot();
    }
    // Barras de la generación actual (la más cercana por debajo)
    if (!a.gens.empty() && !r->op_probs.empty()) {
        int g = a.gens[a.gen_idx]; size_t idx = 0;
        for (size_t i = 0; i < r->gens.size(); i++) if (r->gens[i].gen <= g) idx = i;
        std::vector<double> vals(r->op_probs[idx].begin(), r->op_probs[idx].end()), pos; std::vector<const char*> lab;
        for (size_t i = 0; i < nop; i++) { pos.push_back(static_cast<double>(i)); lab.push_back(r->op_names[i].c_str()); }
        if (ImPlot::BeginPlot(("generación " + std::to_string(r->gens[idx].gen) + "##bars").c_str(), ImVec2(-1, 250))) {
            ImPlot::SetupAxes("probabilidad", nullptr, 0, ImPlotAxisFlags_NoGridLines | ImPlotAxisFlags_Invert);
            ImPlot::SetupAxisTicks(ImAxis_Y1, pos.data(), static_cast<int>(nop), lab.data());
            ImPlot::SetupAxisLimits(ImAxis_X1, 0, 0.6, ImPlotCond_Always);
            ImPlot::SetupAxisLimits(ImAxis_Y1, -0.6, nop - 0.4, ImPlotCond_Always);
            ImPlot::SetNextFillStyle(col(groupOf(r->cond)));
            ImPlot::PlotBars("##p", vals.data(), static_cast<int>(nop), 0.7, 0, ImPlotBarsFlags_Horizontal);
            ImPlot::EndPlot();
        }
    }
}

// Elegir el robot que se inspecciona (compartido por las pestañas Robot, Red y Diagnóstico)
static const Trajectory* robotCombo(App& a) {
    if (a.order.empty()) { ImGui::TextDisabled("Carga una generación para inspeccionar un robot."); return nullptr; }
    a.robot = std::max(0, std::min(a.robot, static_cast<int>(a.order.size()) - 1));
    const Trajectory* tr = a.order[a.robot];
    ImGui::SetNextItemWidth(230);
    if (ImGui::BeginCombo("robot ([ ])", tr->label.c_str())) {
        for (size_t i = 0; i < a.order.size(); i++) if (ImGui::Selectable((a.order[i]->label + "##r" + std::to_string(i)).c_str(), i == static_cast<size_t>(a.robot))) a.robot = static_cast<int>(i);
        ImGui::EndCombo();
    }
    tr = a.order[a.robot];
    a.ensureTelemetry();
    Units u = unitsFor(a.envName());
    ImGui::Text("generación %d · episodio %.2f %s (%d pasos, %.1f s)", tr->gen, tr->fitness / u.div, u.unit.c_str(), tr->steps, tr->duration());
    if (!a.tel_err.empty()) ImGui::TextColored(ImVec4(1, 0.4f, 0.4f, 1), "telemetría: %s", a.tel_err.c_str());
    return tr;
}

// Barra centrada para un valor en [-1, 1]; roja si está saturado
static void signedBar(double v, bool sat, float w = 110.f, float h = 11.f) {
    ImVec2 p = ImGui::GetCursorScreenPos(); ImDrawList* dl = ImGui::GetWindowDrawList();
    dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), IM_COL32(45, 50, 58, 255), 2.f);
    const float c = p.x + w * 0.5f, x = c + static_cast<float>(std::max(-1.0, std::min(1.0, v))) * w * 0.5f;
    dl->AddRectFilled(ImVec2(std::min(c, x), p.y + 1), ImVec2(std::max(c, x), p.y + h - 1), sat ? IM_COL32(235, 80, 70, 255) : v >= 0 ? IM_COL32(90, 170, 255, 255) : IM_COL32(255, 170, 80, 255), 2.f);
    dl->AddLine(ImVec2(c, p.y), ImVec2(c, p.y + h), IM_COL32(160, 160, 160, 200));
    ImGui::Dummy(ImVec2(w, h));
}

static void timeCursor(App& a) { double tx = std::min(a.t, a.totalDuration()); ImPlot::SetNextLineStyle(ImVec4(1, 1, 1, 0.7f), 1.f); ImPlot::PlotInfLines("##t", &tx, 1); }

// Red del robot; con telemetría, cada neurona se enciende según sus disparos en la decisión actual y las conexiones
// cuya neurona de origen disparó se iluminan.
static void drawNetwork(const neat::Genome& g, const std::vector<uint8_t>* counts, float height) {
    ImVec2 p0 = ImGui::GetCursorScreenPos(), sz = ImGui::GetContentRegionAvail(); sz.y = height;
    ImDrawList* dl = ImGui::GetWindowDrawList();
    dl->AddRectFilled(p0, ImVec2(p0.x + sz.x, p0.y + sz.y), IM_COL32(24, 28, 34, 255), 4.f);
    std::vector<const neat::NeuronGene*> in, hid, out;
    for (auto& n : g.neurons) (n.role == neat::Role::Input ? in : n.role == neat::Role::Output ? out : hid).push_back(&n);
    std::map<int, ImVec2> pos; std::map<int, int> fired;   // id del genoma -> posición / disparos en la ventana
    { std::vector<int> order = netOrder(g); if (counts) for (size_t i = 0; i < order.size() && i < counts->size(); i++) fired[order[i]] = (*counts)[i]; }
    auto column = [&](const std::vector<const neat::NeuronGene*>& v, float x) { for (size_t i = 0; i < v.size(); i++) pos[v[i]->id] = ImVec2(p0.x + x * sz.x, p0.y + (i + 1.f) / (v.size() + 1.f) * sz.y); };
    column(in, 0.07f); column(out, 0.93f);
    { int cols = std::max(1, static_cast<int>(std::ceil(std::sqrt(hid.size())))); int rows = std::max(1, static_cast<int>(std::ceil(hid.size() / static_cast<double>(cols))));
      for (size_t i = 0; i < hid.size(); i++) pos[hid[i]->id] = ImVec2(p0.x + (0.22f + 0.56f * ((i % cols) + 0.5f) / cols) * sz.x, p0.y + ((i / cols) + 0.5f) / rows * sz.y); }
    for (int pass = 0; pass < 2; pass++)   // primero las apagadas, encima las activas
        for (auto& c : g.connections) {
            if (!c.enabled || !pos.count(c.pre) || !pos.count(c.post)) continue;
            const bool on = counts && fired[c.pre] > 0;
            if (on != (pass == 1)) continue;
            float w = 0.6f + std::min(2.5f, static_cast<float>(c.magnitude) * 0.5f);
            const int al = counts ? (on ? 235 : 45) : 150;
            dl->AddLine(pos[c.pre], pos[c.post], c.excitatory ? IM_COL32(80, 160, 255, al) : IM_COL32(255, 90, 80, al), on ? w + 0.8f : w);
        }
    for (auto& [id, p] : pos) {
        const neat::NeuronGene* n = g.findNeuron(id);
        ImU32 cc = n->role == neat::Role::Input ? IM_COL32(170, 170, 170, 255) : n->role == neat::Role::Output ? IM_COL32(255, 200, 60, 255) : IM_COL32(120, 220, 160, 255);
        const int f = counts ? fired[id] : 0;
        if (counts && f == 0) cc = (cc & 0x00FFFFFF) | (static_cast<ImU32>(90) << 24);
        dl->AddCircleFilled(p, 4.f + std::min(5.f, f * 0.8f), cc);
        if (f > 0) dl->AddCircle(p, 5.5f + std::min(5.f, f * 0.8f), IM_COL32(255, 255, 255, 230), 0, 1.5f);
    }
    ImGui::Dummy(sz);
    ImGui::TextDisabled("entradas %zu · ocultas %zu · salidas %zu · conexiones %d activas de %zu\n(azul excitatoria, roja inhibitoria; anillo blanco = disparó en esta decisión)", in.size(), hid.size(), out.size(), g.numEnabled(), g.connections.size());
}

static void panelNetwork(App& a) {
    const Trajectory* tr = robotCombo(a); if (!tr) return;
    const neat::Telemetry* tel = a.tel.get();
    const size_t k = a.decisionAt(a.t);
    drawNetwork(tr->genome, tel ? &tel->counts[k] : nullptr, 250.f);
    if (!tel) return;
    int s_in = 0, s_out = 0, s_hid = 0;
    for (int i = 0; i < tel->n_neurons; i++) { int c = tel->counts[k][i]; (i < tel->n_inputs ? s_in : i < tel->n_inputs + tel->n_outputs ? s_out : s_hid) += c; }
    ImGui::Text("disparos en esta decisión (%d ms): entradas %d · ocultas %d · salidas %d", tel->window_steps, s_in, s_hid, s_out);
    ImGui::SeparatorText("disparos en el tiempo");
    ImGui::SetNextItemWidth(160); ImGui::SliderFloat("ventana (s)", &a.raster_win, 0.f, 10.f, a.raster_win > 0 ? "%.1f" : "todo el episodio");
    const double tnow = std::min(a.t, tr->duration()), t0 = a.raster_win > 0 ? std::max(0.0, tnow - a.raster_win) : 0.0, t1 = a.raster_win > 0 ? std::max(tnow, static_cast<double>(a.raster_win)) : tr->duration();
    if (ImPlot::BeginPlot("##raster", ImVec2(-1, 260))) {
        ImPlot::SetupAxes("tiempo (s)", "neurona", 0, ImPlotAxisFlags_Invert);
        ImPlot::SetupLegend(ImPlotLocation_North, ImPlotLegendFlags_Outside | ImPlotLegendFlags_Horizontal);
        ImPlot::SetupAxisLimits(ImAxis_X1, t0, t1, ImPlotCond_Always);
        ImPlot::SetupAxisLimits(ImAxis_Y1, -1, tel->n_neurons, ImPlotCond_Always);
        static const char* nm[3] = {"entradas", "salidas", "ocultas"};
        static const ImVec4 colr[3] = {ImVec4(0.67f, 0.67f, 0.67f, 1), ImVec4(1, 0.78f, 0.24f, 1), ImVec4(0.47f, 0.86f, 0.63f, 1)};
        for (int kind = 0; kind < 3; kind++) {
            const auto& ts = a.ev_t[kind];
            const size_t i0 = std::lower_bound(ts.begin(), ts.end(), t0) - ts.begin(), i1 = std::upper_bound(ts.begin(), ts.end(), t1) - ts.begin();
            if (i1 <= i0) continue;
            const int cnt = static_cast<int>(i1 - i0), stride = std::max(1, cnt / 15000);   // tope de puntos por cuadro
            ImPlot::SetNextLineStyle(colr[kind]); ImPlot::SetNextMarkerStyle(ImPlotMarker_Square, 1.6f, colr[kind], 0.f, colr[kind]);
            ImPlot::PlotScatter(nm[kind], &ts[i0], &a.ev_row[kind][i0], cnt / stride, 0, 0, static_cast<int>(sizeof(double)) * stride);
        }
        timeCursor(a);
        ImPlot::EndPlot();
    }
    ImGui::TextDisabled("filas: entradas (arriba), luego salidas y ocultas. Una fila vacía = neurona muda.");
}

static void panelRobot(App& a) {
    const Trajectory* tr = robotCombo(a); if (!tr) return;
    const neat::Telemetry* tel = a.tel.get(); if (!tel) return;
    const size_t k = a.decisionAt(a.t);
    const double tnow = std::min(a.t, tr->duration());
    // estado del cuerpo
    { const auto& q = tr->at(tnow); const auto& qp = tr->at(std::max(0.0, tnow - 0.2));
      double x, y, xp, yp; rootXY(tr->model, q, x, y); rootXY(tr->model, qp, xp, yp);
      const double h = tr->model == "ant.xml" ? (q.size() > 2 ? q[2] : 0) : (q.size() > 1 ? q[1] : 0);
      if (tr->model == "inverted_double_pendulum.xml") ImGui::Text("carro x %.2f m", x);
      else ImGui::Text("avance %.2f m · lateral %.2f m · altura %.2f m · velocidad %.2f m/s", x, y, h, tnow > 0.2 ? (x - xp) / 0.2 : 0.0);
      ImGui::TextDisabled("%s", tr->diag.end_cause.c_str()); }

    const int ns = static_cast<int>(tel->z[k].size()), per_var = ns > 0 ? std::max(1, tel->n_inputs / ns) : 1;
    auto snames = sensorNames(tr->model, ns);
    ImGui::SeparatorText("sensores (lo que entra a la red)");
    if (ImGui::BeginTable("sens", 5, ImGuiTableFlags_RowBg | ImGuiTableFlags_SizingFixedFit | ImGuiTableFlags_ScrollY, ImVec2(0, std::min(330.f, 24.f + 19.f * ns)))) {
        ImGui::TableSetupScrollFreeze(0, 1);
        ImGui::TableSetupColumn("sensor"); ImGui::TableSetupColumn("valor"); ImGui::TableSetupColumn("z"); ImGui::TableSetupColumn("normalizado [-1, 1]"); ImGui::TableSetupColumn("disparos"); ImGui::TableHeadersRow();
        for (int i = 0; i < ns; i++) {
            const double z = tel->z[k][i]; const bool sat = std::fabs(z) >= 1.0;
            int sp = 0; for (int c = 0; c < per_var && per_var * i + c < tel->n_inputs; c++) sp += tel->counts[k][per_var * i + c];
            ImGui::TableNextRow(); ImGui::TableNextColumn();
            if (ImGui::Selectable((snames[i] + "##s" + std::to_string(i)).c_str(), a.sensor_sel == i, ImGuiSelectableFlags_SpanAllColumns)) a.sensor_sel = i;
            ImGui::TableNextColumn(); ImGui::Text("%+.3f", tel->obs[k][i]);
            ImGui::TableNextColumn(); if (sat) ImGui::TextColored(ImVec4(1, 0.4f, 0.35f, 1), "%+.2f", z); else ImGui::Text("%+.2f", z);
            ImGui::TableNextColumn(); signedBar(z, sat);
            ImGui::TableNextColumn(); if (sp > 0) ImGui::Text("%d", sp); else ImGui::TextDisabled("·");
        }
        ImGui::EndTable();
    }
    ImGui::TextDisabled("rojo = saturado (|z| >= 1: la red no distingue valores más allá). Clic en una fila para ver su curva.");
    if (a.sensor_sel < static_cast<int>(a.tel_z.size()) && ImPlot::BeginPlot(("##sz" + std::to_string(a.sensor_sel)).c_str(), ImVec2(-1, 130))) {
        ImPlot::SetupAxes(nullptr, "z", ImPlotAxisFlags_NoTickLabels, 0);
        ImPlot::SetupAxisLimits(ImAxis_X1, 0, std::max(0.1, tr->duration()), ImPlotCond_Always);
        ImPlot::SetupAxisLimits(ImAxis_Y1, -2.2, 2.2, ImPlotCond_Once);
        ImPlot::PlotLine(snames[a.sensor_sel].c_str(), a.tel_t.data(), a.tel_z[a.sensor_sel].data(), static_cast<int>(a.tel_t.size()));
        const double lim[2] = {-1.0, 1.0}; ImPlot::SetNextLineStyle(ImVec4(1, 0.4f, 0.35f, 0.7f), 1.f);
        ImPlot::PlotInfLines("##lim", lim, 2, ImPlotInfLinesFlags_Horizontal);
        timeCursor(a);
        ImPlot::EndPlot();
    }

    const int nm = tel->n_outputs / 2; auto mnames = motorNames(tr->model, nm);
    ImGui::SeparatorText("motores (lo que sale de la red)");
    if (ImGui::BeginTable("mot", 5, ImGuiTableFlags_RowBg | ImGuiTableFlags_SizingFixedFit)) {
        ImGui::TableSetupColumn("motor"); ImGui::TableSetupColumn("acción"); ImGui::TableSetupColumn("[-1, 1]"); ImGui::TableSetupColumn("salida +"); ImGui::TableSetupColumn("salida -"); ImGui::TableHeadersRow();
        for (int j = 0; j < nm; j++) {
            const double p = tel->rates[k][2 * j], n = tel->rates[k][2 * j + 1], act = p - n;
            ImGui::TableNextRow(); ImGui::TableNextColumn(); ImGui::TextUnformatted(mnames[j].c_str());
            ImGui::TableNextColumn(); ImGui::Text("%+.2f", act);
            ImGui::TableNextColumn(); signedBar(act, std::fabs(act) >= 0.98);
            ImGui::TableNextColumn(); ImGui::Text("%.2f", p);
            ImGui::TableNextColumn(); ImGui::Text("%.2f", n);
        }
        ImGui::EndTable();
    }
    if (ImPlot::BeginPlot("##acts", ImVec2(-1, 210))) {
        ImPlot::SetupAxes("tiempo (s)", "acción");
        ImPlot::SetupLegend(ImPlotLocation_North, ImPlotLegendFlags_Outside | ImPlotLegendFlags_Horizontal);
        ImPlot::SetupAxisLimits(ImAxis_X1, 0, std::max(0.1, tr->duration()), ImPlotCond_Always);
        ImPlot::SetupAxisLimits(ImAxis_Y1, -1.05, 1.05, ImPlotCond_Always);
        for (int j = 0; j < nm && j < static_cast<int>(a.tel_act.size()); j++) ImPlot::PlotLine(mnames[j].c_str(), a.tel_t.data(), a.tel_act[j].data(), static_cast<int>(a.tel_t.size()));
        timeCursor(a);
        ImPlot::EndPlot();
    }
}

static ImVec4 alertColor(int level) { return level >= 2 ? ImVec4(1, 0.38f, 0.33f, 1) : level == 1 ? ImVec4(1, 0.8f, 0.3f, 1) : ImVec4(0.65f, 0.7f, 0.75f, 1); }

static void panelDiag(App& a) {
    const Trajectory* tr = robotCombo(a); if (!tr) return;
    const Diagnosis& d = tr->diag; Units u = unitsFor(a.envName());
    if (tr->run) {
        auto cfgv = [&](const char* k, const char* def) { auto it = tr->run->config.find(k); return it == tr->run->config.end() ? std::string(def) : it->second; };
        ImGui::TextDisabled("ganancia %s · ventana %s ms · codificador %s · lector %s%s", cfgv("i_max", "?").c_str(), cfgv("window_ms", "?").c_str(), cfgv("encoder", "current").c_str(), cfgv("decode", "count").c_str(),
                            cfgv("decode_tau", "0") != "0" ? (" tau " + cfgv("decode_tau", "0")).c_str() : "");
        if (tr->run->has_exam) ImGui::TextDisabled("examen final de la corrida: %.2f %s", tr->run->exam / u.div, u.unit.c_str());
    }
    ImGui::Text("red: %d entradas · %d ocultas (%d mudas, %d sin camino útil) · %d salidas · %d conexiones", d.n_in, d.n_hidden, d.hidden_silent, d.hidden_useless, d.n_out, d.conns);
    ImGui::Text("tasa media de disparo: %.1f Hz", d.mean_rate_hz);
    ImGui::SeparatorText("alertas de este robot");
    if (d.alerts.empty()) ImGui::TextColored(ImVec4(0.5f, 0.9f, 0.6f, 1), "sin alertas");
    static const char* tag[3] = {"nota", "AVISO", "GRAVE"};
    for (auto& al : d.alerts) { ImGui::PushStyleColor(ImGuiCol_Text, alertColor(al.level)); ImGui::TextWrapped("[%s] %s", tag[std::max(0, std::min(2, al.level))], al.text.c_str()); ImGui::PopStyleColor(); }
    if (ImGui::CollapsingHeader("resumen por sensor (todo el episodio)")) {
        if (ImGui::BeginTable("dsens", 6, ImGuiTableFlags_RowBg | ImGuiTableFlags_SizingFixedFit)) {
            ImGui::TableSetupColumn("sensor"); ImGui::TableSetupColumn("z media"); ImGui::TableSetupColumn("z sd"); ImGui::TableSetupColumn("saturado"); ImGui::TableSetupColumn("dispara"); ImGui::TableSetupColumn("conectado"); ImGui::TableHeadersRow();
            for (auto& s : d.sensors) {
                ImGui::TableNextRow(); ImGui::TableNextColumn(); ImGui::TextUnformatted(s.name.c_str());
                ImGui::TableNextColumn(); ImGui::Text("%+.2f", s.mean_z); ImGui::TableNextColumn(); ImGui::Text("%.2f", s.sd_z);
                ImGui::TableNextColumn(); if (s.frac_sat >= 0.3) ImGui::TextColored(alertColor(1), "%.0f %%", 100 * s.frac_sat); else ImGui::Text("%.0f %%", 100 * s.frac_sat);
                ImGui::TableNextColumn(); if (s.fires) ImGui::Text("%.0f Hz", s.rate_hz); else ImGui::TextColored(alertColor(1), "NO");
                ImGui::TableNextColumn(); if (s.connected) ImGui::TextUnformatted("sí"); else ImGui::TextColored(alertColor(0), "no");
            }
            ImGui::EndTable();
        }
    }
    if (ImGui::CollapsingHeader("resumen por motor (todo el episodio)")) {
        if (ImGui::BeginTable("dmot", 5, ImGuiTableFlags_RowBg | ImGuiTableFlags_SizingFixedFit)) {
            ImGui::TableSetupColumn("motor"); ImGui::TableSetupColumn("acción media"); ImGui::TableSetupColumn("sd"); ImGui::TableSetupColumn("en extremo"); ImGui::TableSetupColumn("camino + / -"); ImGui::TableHeadersRow();
            for (auto& m : d.motors) {
                ImGui::TableNextRow(); ImGui::TableNextColumn(); ImGui::TextUnformatted(m.name.c_str());
                ImGui::TableNextColumn(); ImGui::Text("%+.2f", m.mean); ImGui::TableNextColumn(); if (m.sd < 0.02) ImGui::TextColored(alertColor(1), "%.2f", m.sd); else ImGui::Text("%.2f", m.sd);
                ImGui::TableNextColumn(); ImGui::Text("%.0f %%", 100 * m.frac_sat);
                ImGui::TableNextColumn(); ImGui::Text("%s / %s", m.reach_pos ? "sí" : "NO", m.reach_neg ? "sí" : "NO");
            }
            ImGui::EndTable();
        }
    }
    ImGui::SeparatorText("todos los robots cargados");
    if (ImGui::BeginTable("dall", 4, ImGuiTableFlags_RowBg | ImGuiTableFlags_ScrollY, ImVec2(0, 260))) {
        ImGui::TableSetupScrollFreeze(0, 1);
        ImGui::TableSetupColumn("robot", ImGuiTableColumnFlags_WidthFixed, 132.f); ImGui::TableSetupColumn(u.unit.empty() ? "fitness" : u.unit.c_str(), ImGuiTableColumnFlags_WidthFixed, 48.f);
        ImGui::TableSetupColumn("graves / avisos", ImGuiTableColumnFlags_WidthFixed, 96.f); ImGui::TableSetupColumn("la más grave", ImGuiTableColumnFlags_WidthStretch); ImGui::TableHeadersRow();
        for (size_t i = 0; i < a.order.size(); i++) {
            const Trajectory* o = a.order[i]; const Diagnosis& od = o->diag;
            ImGui::TableNextRow(); ImGui::TableNextColumn();
            if (ImGui::Selectable((o->label + "##d" + std::to_string(i)).c_str(), static_cast<int>(i) == a.robot, ImGuiSelectableFlags_SpanAllColumns)) a.robot = static_cast<int>(i);
            ImGui::TableNextColumn(); ImGui::Text("%.2f", o->fitness / u.div);
            ImGui::TableNextColumn(); ImGui::TextColored(alertColor(od.worst()), "%d / %d", od.count(2), od.count(1));
            ImGui::TableNextColumn(); if (!od.alerts.empty()) { ImGui::TextColored(alertColor(od.alerts.front().level), "%s", od.alerts.front().text.c_str()); if (ImGui::IsItemHovered()) ImGui::SetTooltip("%s", od.alerts.front().text.c_str()); } else ImGui::TextDisabled("-");
        }
        ImGui::EndTable();
    }
}

// ---------------------------------------------------------------- un cuadro

static const int LEFT = 330, RIGHT = 480, BOTTOM = 92;
struct Layout {
    int W = 0, H = 0, ww = 0, wh = 0;         // framebuffer (píxeles) y ventana (coordenadas de ImGui)
    int vx = 0, vy = 0, vw = 16, vh = 16;     // viewport de la escena en el framebuffer
    void set(int W_, int H_, int ww_, int wh_) {
        W = W_; H = H_; ww = ww_; wh = wh_;
        const float fsx = ww > 0 ? static_cast<float>(W) / ww : 1.f, fsy = wh > 0 ? static_cast<float>(H) / wh : 1.f;   // HiDPI
        vx = static_cast<int>(LEFT * fsx); vy = static_cast<int>(BOTTOM * fsy);
        vw = std::max(16, W - vx - static_cast<int>(RIGHT * fsx)); vh = std::max(16, H - vy);
    }
};

// Avanza el tiempo del episodio, cierra la grabación al terminar, carrusel y recarga pendiente
static void tick(App& a, double dt) {
    a.pollJob();
    if (a.recording) dt = 1.0 / a.fps;
    if (a.playing && !a.trajs.empty()) a.t += dt * (a.recording ? 1.0 : a.speed);
    const double total = a.totalDuration();
    if (!a.trajs.empty() && a.t > total + a.hold) {
        if (a.recording) { a.vw.close(); a.recording = false; a.status = "video guardado: " + std::string(a.out_path) + " (" + std::to_string(a.vw.frames) + " cuadros)"; a.t = 0; }
        else if (a.carousel && !a.job && !a.race) a.stepGen(+1);
        else a.t = 0;
    }
    if (a.dirty && a.auto_load && !a.job) a.requestLoad();
}

// Escena MuJoCo con etiquetas y HUD (quedan dentro del video). Devuelve si se dibujó.
static bool drawScene(App& a, const Layout& L) {
    if (a.order.empty() || !a.scene.hasContext()) return false;
    const int vx = L.vx, vy = L.vy, vw_ = L.vw, vh = L.vh;
    const double total = a.totalDuration();
    SceneView view; view.top = a.top_view; view.trails = a.trails; view.marks = a.marks; view.follow = a.follow;
    view.selected = a.robot; view.lane_override = a.lane_override; view.aspect = static_cast<double>(vw_) / vh;
    a.scene.frame(a.order, std::min(a.t, total), a.tint, view);
    a.scene.render(vx, vy, vw_, vh);
    mjrRect vp{vx, vy, vw_, vh};
    Units u = unitsFor(a.envName());
    char l1[256], l2[256];
    if (a.race) std::snprintf(l1, sizeof l1, "%s  -  %s\ncarrera de generaciones\nt = %.1f s", ascii(u.name).c_str(), a.C().name.c_str(), std::min(a.t, total));
    else std::snprintf(l1, sizeof l1, "%s  -  %s\ngeneracion %d\nt = %.1f s", ascii(u.name).c_str(), a.C().name.c_str(), a.order[0]->gen, std::min(a.t, total));
    std::string l2s; std::map<int, int> cnt; for (auto* tr : a.order) cnt[tr->group]++;
    for (auto& [g, n] : cnt) l2s += groupAt(g).label + ": " + std::to_string(n) + "\n";
    std::snprintf(l2, sizeof l2, "%s", ascii(l2s).c_str());
    if (a.labels) {
        for (size_t i = 0; i < a.order.size(); i++) {
            double p[3]; a.scene.robotAnchor(i, p); float sx, sy;
            if (!a.scene.project(p, vw_, vh, sx, sy)) continue;
            const Trajectory* tr = a.order[i]; double rx, ry; rootXY(tr->model, tr->at(std::min(a.t, total)), rx, ry);
            char txt[96];
            const char* mark = static_cast<int>(i) == a.robot && a.order.size() > 1 ? "> " : "";
            if (a.race) { if (u.unit == "m") std::snprintf(txt, sizeof txt, "%sg%d  %.1f m", mark, tr->gen, rx); else std::snprintf(txt, sizeof txt, "%sg%d", mark, tr->gen); }
            else if (u.unit == "m") std::snprintf(txt, sizeof txt, "%ss%d  %.1f m", mark, tr->seed, rx); else std::snprintf(txt, sizeof txt, "%ss%d", mark, tr->seed);
            const Group& g = groupAt(tr->group);
            bool ended = tr->ended(a.t);
            float cr = g.rgb[0] * 0.5f + 0.5f, cg = g.rgb[1] * 0.5f + 0.5f, cb = g.rgb[2] * 0.5f + 0.5f;
            if (tr->has_tint) { cr = tr->tint[0] * 0.6f + 0.4f; cg = tr->tint[1] * 0.6f + 0.4f; cb = tr->tint[2] * 0.6f + 0.4f; }
            mjr_text(mjFONT_SHADOW, txt, &a.scene.context(), sx / vw_, 1.f - sy / vh, ended ? 0.6f : cr, ended ? 0.6f : cg, ended ? 0.6f : cb);
        }
    }
    if (a.marks) for (double mx : a.scene.mark_x) {   // rótulos de las marcas de distancia
        double p[3] = {mx, a.scene.mark_y, 0.0}; float sx, sy;
        if (!a.scene.project(p, vw_, vh, sx, sy) || sx < 0 || sx > vw_ || sy < 0 || sy > vh) continue;
        char txt[32]; std::snprintf(txt, sizeof txt, "%g m", mx);
        mjr_text(mjFONT_SHADOW, txt, &a.scene.context(), sx / vw_, 1.f - sy / vh, 0.85f, 0.85f, 0.85f);
    }
    // el HUD va al final: mjr_overlay cambia el viewport de GL y mjr_text dibuja relativo al viewport vigente
    mjr_overlay(mjFONT_NORMAL, mjGRID_TOPLEFT, vp, l1, l2, &a.scene.context());
    if (a.recording && a.vw.isOpen()) { a.scene.readPixels(a.pixels, vx, vy, vw_, vh); a.vw.write(a.pixels); }
    return true;
}

// Paneles de ImGui (entre NewFrame y Render)
static void drawUI(App& a, const Layout& L, bool scene_drawn) {
    const int W = L.ww, H = L.wh;   // la UI se posiciona en coordenadas de ventana (ImGui escala al framebuffer)
    if (!scene_drawn) ImGui::GetBackgroundDrawList()->AddRectFilled(ImVec2(static_cast<float>(LEFT), 0), ImVec2(static_cast<float>(W - RIGHT), static_cast<float>(H - BOTTOM)), IM_COL32(24, 26, 31, 255));
    const ImGuiWindowFlags fixed = ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoCollapse;
    ImGui::SetNextWindowPos(ImVec2(0, 0)); ImGui::SetNextWindowSize(ImVec2(static_cast<float>(LEFT), static_cast<float>(H)));
    if (ImGui::Begin("Campaña", nullptr, fixed)) panelCampaign(a);
    ImGui::End();
    ImGui::SetNextWindowPos(ImVec2(static_cast<float>(LEFT), static_cast<float>(H - BOTTOM))); ImGui::SetNextWindowSize(ImVec2(static_cast<float>(W - LEFT - RIGHT), static_cast<float>(BOTTOM)));
    if (ImGui::Begin("Línea de tiempo", nullptr, fixed)) panelTimeline(a);
    ImGui::End();
    ImGui::SetNextWindowPos(ImVec2(static_cast<float>(W - RIGHT), 0)); ImGui::SetNextWindowSize(ImVec2(static_cast<float>(RIGHT), static_cast<float>(H)));
    if (ImGui::Begin("Análisis", nullptr, fixed)) {
        if (ImGui::BeginTabBar("tabs")) {
            auto tab = [&](int idx, const char* name) { return ImGui::BeginTabItem(name, nullptr, a.force_tab == idx ? ImGuiTabItemFlags_SetSelected : 0); };
            if (tab(0, "Fitness")) { plotFitness(a); ImGui::EndTabItem(); }
            if (tab(1, "Operadores")) { plotOperators(a); ImGui::EndTabItem(); }
            if (tab(2, "Robot")) { panelRobot(a); ImGui::EndTabItem(); }
            if (tab(3, "Red")) { panelNetwork(a); ImGui::EndTabItem(); }
            if (tab(4, "Diagnóstico")) { panelDiag(a); ImGui::EndTabItem(); }
            if (tab(5, "Exportar")) {
                ImGui::InputText("archivo", a.out_path, sizeof a.out_path);
                ImGui::SetNextItemWidth(100); ImGui::SliderInt("fps", &a.fps, 24, 60);
                ImGui::TextDisabled("Graba la escena (sin los paneles) desde t = 0 hasta el final del episodio más largo.");
                if (!a.recording && ImGui::Button("Grabar mp4")) {
                    std::string err;
                    if (a.vw.open(a.out_path, L.vw, L.vh, a.fps, err)) { a.recording = true; a.playing = true; a.t = 0; a.status = "grabando..."; } else a.status = err;
                }
                if (a.recording && ImGui::Button("Detener")) { a.vw.close(); a.recording = false; }
                ImGui::SameLine();
                if (ImGui::Button("Captura png")) {
                    std::string png = std::string(a.out_path); auto k = png.rfind('.'); png = (k == std::string::npos ? png : png.substr(0, k)) + ".png";
                    a.scene.readPixels(a.pixels, L.vx, L.vy, L.vw, L.vh); std::string err;
                    a.status = writePng(png, a.pixels, L.vw, L.vh, err) ? "captura: " + png : err;
                }
                ImGui::EndTabItem();
            }
            a.force_tab = -1;
            ImGui::EndTabBar();
        }
    }
    ImGui::End();
}

// Teclado y ratón sobre la escena
static void handleInput(App& a) {
    ImGuiIO& io = ImGui::GetIO();
    if (!io.WantTextInput) {
        if (ImGui::IsKeyPressed(ImGuiKey_Space)) a.playing = !a.playing;
        if (ImGui::IsKeyPressed(ImGuiKey_R)) a.t = 0;
        if (ImGui::IsKeyPressed(ImGuiKey_RightArrow)) a.stepGen(+1);
        if (ImGui::IsKeyPressed(ImGuiKey_LeftArrow)) a.stepGen(-1);
        if (ImGui::IsKeyPressed(ImGuiKey_Equal) || ImGui::IsKeyPressed(ImGuiKey_KeypadAdd)) a.speed = std::min(4.f, a.speed * 1.25f);
        if (ImGui::IsKeyPressed(ImGuiKey_Minus) || ImGui::IsKeyPressed(ImGuiKey_KeypadSubtract)) a.speed = std::max(0.1f, a.speed / 1.25f);
        if (ImGui::IsKeyPressed(ImGuiKey_C)) a.carousel = !a.carousel;
        if (ImGui::IsKeyPressed(ImGuiKey_T)) a.top_view = !a.top_view;
        if (ImGui::IsKeyPressed(ImGuiKey_F)) a.follow = !a.follow;
        if (!a.order.empty() && ImGui::IsKeyPressed(ImGuiKey_RightBracket)) a.robot = (a.robot + 1) % static_cast<int>(a.order.size());
        if (!a.order.empty() && ImGui::IsKeyPressed(ImGuiKey_LeftBracket)) a.robot = (a.robot + static_cast<int>(a.order.size()) - 1) % static_cast<int>(a.order.size());
    }
    if (!io.WantCaptureMouse) {
        if (ImGui::IsMouseDragging(ImGuiMouseButton_Left)) { ImVec2 d = io.MouseDelta; a.scene.user_azim += d.x * 0.3; a.scene.user_elev = std::max(-85.0, std::min(85.0, a.scene.user_elev - d.y * 0.3)); }
        if (io.MouseWheel != 0) a.scene.user_zoom = std::max(0.2, std::min(5.0, a.scene.user_zoom * std::pow(0.9, io.MouseWheel)));
        if (ImGui::IsMouseDoubleClicked(ImGuiMouseButton_Left)) { a.scene.user_azim = a.scene.user_elev = 0; a.scene.user_zoom = 1; }
    }
}

// Carga las campañas de la línea de comandos. Devuelve false (con mensaje) si no hay nada que mostrar.
static bool loadArgs(App& a, int argc, char** argv) {
    std::vector<std::string> dirs; std::string want_env;
    for (int i = 1; i < argc; i++) {
        std::string s = argv[i];
        if (s == "--root" && i + 1 < argc) a.root = argv[++i];
        else if (s == "--env" && i + 1 < argc) want_env = argv[++i];
        else if (s == "--race") a.race = true;
        else if (s == "--top") a.top_view = true;
        else if (s == "-h" || s == "--help") { dirs.clear(); break; }
        else dirs.push_back(s);
    }
    if (dirs.empty()) { std::fprintf(stderr, "uso: evoviz <carpeta de campaña>... [--env <env>] [--root <neat-snn>] [--race] [--top]\n"); return false; }
    for (auto& d : dirs) {
        try { a.camps.push_back(loadCampaign(d)); } catch (const std::exception& e) { std::fprintf(stderr, "%s\n", e.what()); return false; }
        if (a.camps.back().runs.empty()) { std::fprintf(stderr, "%s: sin corridas\n", d.c_str()); a.camps.pop_back(); }
    }
    if (a.camps.empty()) return false;
    if (!want_env.empty()) for (size_t i = 0; i < a.C().envs.size(); i++) if (a.C().envs[i] == want_env) a.env = static_cast<int>(i);
    a.resetSelection();
    return true;
}

static void styleUI() {
    ImGuiIO& io = ImGui::GetIO(); io.IniFilename = nullptr; ImGui::StyleColorsDark();
    ImGui::GetStyle().WindowRounding = 0; ImGui::GetStyle().FrameRounding = 3;
}

// ---------------------------------------------------------------- main

#ifndef EVOVIZ_NO_MAIN
int main(int argc, char** argv) {
    App a;
    if (!loadArgs(a, argc, argv)) return 1;

    if (!glfwInit()) { std::fprintf(stderr, "glfwInit falló\n"); return 1; }
    glfwWindowHint(GLFW_SAMPLES, 4);
    GLFWwindow* win = glfwCreateWindow(1680, 950, "evoviz · NEAT-SNN", nullptr, nullptr);
    if (!win) { std::fprintf(stderr, "no se pudo crear la ventana\n"); return 1; }
    glfwMakeContextCurrent(win); glfwSwapInterval(1);
    IMGUI_CHECKVERSION(); ImGui::CreateContext(); ImPlot::CreateContext();
    styleUI();
    ImGui_ImplGlfw_InitForOpenGL(win, true); ImGui_ImplOpenGL3_Init("#version 130");

    a.requestLoad();
    auto last = std::chrono::steady_clock::now();
    Layout L;
    while (!glfwWindowShouldClose(win)) {
        glfwPollEvents();
        int W, H, ww, wh; glfwGetFramebufferSize(win, &W, &H); glfwGetWindowSize(win, &ww, &wh);
        L.set(W, H, ww, wh);
        auto now = std::chrono::steady_clock::now(); double dt = std::chrono::duration<double>(now - last).count(); last = now;
        tick(a, dt);
        const bool scene_drawn = drawScene(a, L);
        ImGui_ImplOpenGL3_NewFrame(); ImGui_ImplGlfw_NewFrame(); ImGui::NewFrame();
        drawUI(a, L, scene_drawn);
        handleInput(a);
        ImGui::Render();
        ImGui_ImplOpenGL3_RenderDrawData(ImGui::GetDrawData());
        glfwSwapBuffers(win);
    }
    if (a.job) a.job->cancel = true;
    a.vw.close();
    ImGui_ImplOpenGL3_Shutdown(); ImGui_ImplGlfw_Shutdown(); ImPlot::DestroyContext(); ImGui::DestroyContext();
    glfwDestroyWindow(win); glfwTerminate();
    return 0;
}
#endif
