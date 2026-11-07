// evoviz: visor de la evolución de campañas NEAT-SNN sobre robots MuJoCo.
//   evoviz runs_cluster/N_walker_p_h0_g60 [más campañas...] [--env mjwalker_p_h0] [--root <neat-snn>]
// Ventana GLFW + ImGui/ImPlot; escena con el renderizador de MuJoCo; los episodios se simulan con la red real en hilos.
#define GLFW_INCLUDE_NONE   // sin cabeceras GL: la escena la dibuja MuJoCo (mjr) y la UI el backend de ImGui
#include <GLFW/glfw3.h>
#include <imgui.h>
#include <implot.h>
#include <backends/imgui_impl_glfw.h>
#include <backends/imgui_impl_opengl3.h>
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdio>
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

struct LoadRequest { std::vector<const Run*> runs; int gen = 0; Who who = Who::GenBest; int top = 1; int candidates = 9; bool best = false; std::string root; };

static std::shared_ptr<LoadJob> startLoad(const LoadRequest& rq) {
    auto job = std::make_shared<LoadJob>();
    std::thread([job, rq]() {
        struct Task { const Run* run; neat::Genome g; int gen; };
        std::vector<Task> tasks;
        try {
            for (const Run* r : rq.runs) {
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
                tr.gen = tasks[i].gen;
                if (rq.who == Who::Population) tr.label += " #" + std::to_string(i + 1);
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
        job = startLoad(rq); dirty = false;
        status = "simulando episodios...";
    }
    void pollJob() {
        if (!job || !job->done) return;
        if (!job->error.empty()) { status = "error: " + job->error; job.reset(); return; }
        trajs.clear();
        for (auto& tr : job->results) if (tr.ok) trajs.push_back(std::move(tr)); else status = "error: " + tr.error;
        job.reset();
        order.clear(); for (auto& tr : trajs) order.push_back(&tr);
        std::sort(order.begin(), order.end(), [](const Trajectory* a, const Trajectory* b) { return a->seed != b->seed ? a->seed < b->seed : a->group < b->group; });
        t = 0; robot = std::min(robot, static_cast<int>(trajs.size()) - 1); if (robot < 0) robot = 0;
        if (!trajs.empty()) {
            std::string err; std::string old = scene.model();
            if (!scene.load(root, trajs[0].model, static_cast<int>(trajs.size()), err)) scene_err = err;
            else if (scene.model() != old || !scene.hasContext()) scene.makeContext();
            status = std::to_string(trajs.size()) + " robots en la generación " + std::to_string(trajs[0].gen);
        }
    }
    void stepGen(int delta) {
        if (gens.empty()) return;
        gen_idx = (gen_idx + delta + static_cast<int>(gens.size())) % static_cast<int>(gens.size());
        requestLoad();
    }
};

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
    ImGui::SeparatorText("vista");
    ImGui::Checkbox("teñir por grupo", &a.tint); ImGui::SameLine(); ImGui::Checkbox("etiquetas", &a.labels);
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
            ImPlot::PlotShaded((grp.label + "##sh").c_str(), xs.data(), lo.data(), hi.data(), static_cast<int>(xs.size()));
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
        if (ImPlot::BeginPlot(("generación " + std::to_string(r->gens[idx].gen) + "##bars").c_str(), ImVec2(-1, 200))) {
            ImPlot::SetupAxes(nullptr, "p", ImPlotAxisFlags_NoGridLines, 0);
            ImPlot::SetupAxisTicks(ImAxis_X1, pos.data(), static_cast<int>(nop), lab.data());
            ImPlot::SetupAxisLimits(ImAxis_Y1, 0, 0.6, ImPlotCond_Always);
            ImPlot::SetNextFillStyle(col(groupOf(r->cond)));
            ImPlot::PlotBars("##p", vals.data(), static_cast<int>(nop), 0.7);
            ImPlot::EndPlot();
        }
    }
}

static void drawNetwork(const neat::Genome& g) {
    ImVec2 p0 = ImGui::GetCursorScreenPos(), sz = ImGui::GetContentRegionAvail(); sz.y = std::max(sz.y, 220.f);
    ImDrawList* dl = ImGui::GetWindowDrawList();
    dl->AddRectFilled(p0, ImVec2(p0.x + sz.x, p0.y + sz.y), IM_COL32(24, 28, 34, 255), 4.f);
    std::vector<const neat::NeuronGene*> in, hid, out;
    for (auto& n : g.neurons) (n.role == neat::Role::Input ? in : n.role == neat::Role::Output ? out : hid).push_back(&n);
    std::map<int, ImVec2> pos;
    auto column = [&](const std::vector<const neat::NeuronGene*>& v, float x) { for (size_t i = 0; i < v.size(); i++) pos[v[i]->id] = ImVec2(p0.x + x * sz.x, p0.y + (i + 1.f) / (v.size() + 1.f) * sz.y); };
    column(in, 0.08f); column(out, 0.92f);
    { int cols = std::max(1, static_cast<int>(std::ceil(std::sqrt(hid.size())))); int rows = std::max(1, static_cast<int>(std::ceil(hid.size() / static_cast<double>(cols))));
      for (size_t i = 0; i < hid.size(); i++) pos[hid[i]->id] = ImVec2(p0.x + (0.25f + 0.5f * ((i % cols) + 0.5f) / cols) * sz.x, p0.y + ((i / cols) + 0.5f) / rows * sz.y); }
    for (auto& c : g.connections) {
        if (!c.enabled || !pos.count(c.pre) || !pos.count(c.post)) continue;
        float w = 0.6f + std::min(2.5f, static_cast<float>(c.magnitude) * 0.5f);
        dl->AddLine(pos[c.pre], pos[c.post], c.excitatory ? IM_COL32(80, 160, 255, 150) : IM_COL32(255, 90, 80, 150), w);
    }
    for (auto& [id, p] : pos) {
        const neat::NeuronGene* n = g.findNeuron(id);
        ImU32 cc = n->role == neat::Role::Input ? IM_COL32(170, 170, 170, 255) : n->role == neat::Role::Output ? IM_COL32(255, 200, 60, 255) : IM_COL32(120, 220, 160, 255);
        dl->AddCircleFilled(p, 4.5f, cc);
    }
    ImGui::Dummy(sz);
    ImGui::TextDisabled("entradas %zu · ocultas %zu · salidas %zu · conexiones %d activas de %zu (azul excitatoria, roja inhibitoria)", in.size(), hid.size(), out.size(), g.numEnabled(), g.connections.size());
}

static void panelNetwork(App& a) {
    if (a.order.empty()) { ImGui::TextDisabled("Carga una generación para ver sus redes."); return; }
    a.robot = std::min(a.robot, static_cast<int>(a.order.size()) - 1);
    const Trajectory* tr = a.order[a.robot];
    if (ImGui::BeginCombo("robot", tr->label.c_str())) {
        for (size_t i = 0; i < a.order.size(); i++) if (ImGui::Selectable(a.order[i]->label.c_str(), i == static_cast<size_t>(a.robot))) a.robot = static_cast<int>(i);
        ImGui::EndCombo();
    }
    Units u = unitsFor(a.envName());
    ImGui::Text("generación %d · episodio: %.2f %s (%d pasos, %.1f s)", tr->gen, tr->fitness / u.div, u.unit.c_str(), tr->steps, tr->duration());
    ImGui::Text("red: %d neuronas, %d conexiones", tr->neurons, tr->conns);
    drawNetwork(tr->genome);
}

// ---------------------------------------------------------------- main

int main(int argc, char** argv) {
    App a;
    std::vector<std::string> dirs; std::string want_env;
    for (int i = 1; i < argc; i++) {
        std::string s = argv[i];
        if (s == "--root" && i + 1 < argc) a.root = argv[++i];
        else if (s == "--env" && i + 1 < argc) want_env = argv[++i];
        else if (s == "-h" || s == "--help") { std::printf("uso: evoviz <carpeta de campaña>... [--env <env>] [--root <neat-snn>]\n"); return 0; }
        else dirs.push_back(s);
    }
    if (dirs.empty()) { std::fprintf(stderr, "uso: evoviz <carpeta de campaña>... [--env <env>] [--root <neat-snn>]\n"); return 1; }
    for (auto& d : dirs) {
        try { a.camps.push_back(loadCampaign(d)); } catch (const std::exception& e) { std::fprintf(stderr, "%s\n", e.what()); return 1; }
        if (a.camps.back().runs.empty()) { std::fprintf(stderr, "%s: sin corridas\n", d.c_str()); a.camps.pop_back(); }
    }
    if (a.camps.empty()) return 1;
    if (!want_env.empty()) for (size_t i = 0; i < a.C().envs.size(); i++) if (a.C().envs[i] == want_env) a.env = static_cast<int>(i);
    a.resetSelection();

    if (!glfwInit()) { std::fprintf(stderr, "glfwInit falló\n"); return 1; }
    glfwWindowHint(GLFW_SAMPLES, 4);
    GLFWwindow* win = glfwCreateWindow(1600, 900, "evoviz · NEAT-SNN", nullptr, nullptr);
    if (!win) { std::fprintf(stderr, "no se pudo crear la ventana\n"); return 1; }
    glfwMakeContextCurrent(win); glfwSwapInterval(1);
    IMGUI_CHECKVERSION(); ImGui::CreateContext(); ImPlot::CreateContext();
    ImGuiIO& io = ImGui::GetIO(); io.IniFilename = nullptr; ImGui::StyleColorsDark();
    ImGui::GetStyle().WindowRounding = 0; ImGui::GetStyle().FrameRounding = 3;
    ImGui_ImplGlfw_InitForOpenGL(win, true); ImGui_ImplOpenGL3_Init("#version 130");

    a.requestLoad();
    auto last = std::chrono::steady_clock::now();
    const int LEFT = 330, RIGHT = 430, BOTTOM = 92;
    while (!glfwWindowShouldClose(win)) {
        glfwPollEvents();
        a.pollJob();
        int W, H, ww, wh; glfwGetFramebufferSize(win, &W, &H); glfwGetWindowSize(win, &ww, &wh);
        const float fsx = ww > 0 ? static_cast<float>(W) / ww : 1.f, fsy = wh > 0 ? static_cast<float>(H) / wh : 1.f;   // HiDPI
        auto now = std::chrono::steady_clock::now(); double dt = std::chrono::duration<double>(now - last).count(); last = now;
        if (a.recording) dt = 1.0 / a.fps;
        if (a.playing && !a.trajs.empty()) a.t += dt * (a.recording ? 1.0 : a.speed);
        double total = a.totalDuration();
        if (!a.trajs.empty() && a.t > total + a.hold) {
            if (a.recording) { a.vw.close(); a.recording = false; a.status = "video guardado: " + std::string(a.out_path) + " (" + std::to_string(a.vw.frames) + " cuadros)"; a.t = 0; }
            else if (a.carousel && !a.job) a.stepGen(+1);
            else a.t = 0;
        }
        if (a.dirty && a.auto_load && !a.job) a.requestLoad();

        // --- escena
        int vx = static_cast<int>(LEFT * fsx), vy = static_cast<int>(BOTTOM * fsy);
        int vw_ = std::max(16, W - vx - static_cast<int>(RIGHT * fsx)), vh = std::max(16, H - vy);
        const bool scene_drawn = !a.order.empty() && a.scene.hasContext();
        if (scene_drawn) {
            a.scene.frame(a.order, std::min(a.t, total), a.tint, a.lane_override);
            a.scene.render(vx, vy, vw_, vh);
            // Etiquetas y HUD con el texto de MuJoCo (quedan dentro del video)
            mjrRect vp{vx, vy, vw_, vh};
            Units u = unitsFor(a.envName());
            char l1[256], l2[256];
            std::snprintf(l1, sizeof l1, "%s  ·  %s\ngeneracion %d\nt = %.1f s", u.name.c_str(), a.C().name.c_str(), a.order[0]->gen, std::min(a.t, total));
            std::string l2s; std::map<int, int> cnt; for (auto* tr : a.order) cnt[tr->group]++;
            for (auto& [g, n] : cnt) l2s += groupAt(g).label + ": " + std::to_string(n) + "\n";
            std::snprintf(l2, sizeof l2, "%s", l2s.c_str());
            mjr_overlay(mjFONT_NORMAL, mjGRID_TOPLEFT, vp, l1, l2, &a.scene.context());
            if (a.labels) {
                for (size_t i = 0; i < a.order.size(); i++) {
                    double p[3]; a.scene.robotAnchor(i, p); float sx, sy;
                    if (!a.scene.project(p, vw_, vh, sx, sy)) continue;
                    const Trajectory* tr = a.order[i]; double rx, ry; rootXY(tr->model, tr->at(std::min(a.t, total)), rx, ry);
                    char txt[96];
                    if (u.unit == "m") std::snprintf(txt, sizeof txt, "s%d  %.1f m", tr->seed, rx); else std::snprintf(txt, sizeof txt, "s%d", tr->seed);
                    const Group& g = groupAt(tr->group);
                    bool ended = tr->ended(a.t);
                    mjr_text(mjFONT_SHADOW, txt, &a.scene.context(), sx / vw_, 1.f - sy / vh, ended ? 0.6f : g.rgb[0] * 0.5f + 0.5f, ended ? 0.6f : g.rgb[1] * 0.5f + 0.5f, ended ? 0.6f : g.rgb[2] * 0.5f + 0.5f);
                }
            }
            if (a.recording && a.vw.isOpen()) { a.scene.readPixels(a.pixels, vx, vy, vw_, vh); a.vw.write(a.pixels); }
        }

        // --- UI
        ImGui_ImplOpenGL3_NewFrame(); ImGui_ImplGlfw_NewFrame(); ImGui::NewFrame();
        if (!scene_drawn) ImGui::GetBackgroundDrawList()->AddRectFilled(ImVec2(static_cast<float>(LEFT), 0), ImVec2(static_cast<float>(ww - RIGHT), static_cast<float>(wh - BOTTOM)), IM_COL32(24, 26, 31, 255));
        { int W = ww, H = wh;   // la UI se posiciona en coordenadas de ventana (ImGui escala al framebuffer)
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
                if (ImGui::BeginTabItem("Fitness")) { plotFitness(a); ImGui::EndTabItem(); }
                if (ImGui::BeginTabItem("Operadores")) { plotOperators(a); ImGui::EndTabItem(); }
                if (ImGui::BeginTabItem("Red")) { panelNetwork(a); ImGui::EndTabItem(); }
                if (ImGui::BeginTabItem("Exportar")) {
                    ImGui::InputText("archivo", a.out_path, sizeof a.out_path);
                    ImGui::SetNextItemWidth(100); ImGui::SliderInt("fps", &a.fps, 24, 60);
                    ImGui::TextDisabled("Graba la escena (sin los paneles) desde t = 0 hasta el final del episodio más largo.");
                    if (!a.recording && ImGui::Button("Grabar mp4")) {
                        std::string err;
                        if (a.vw.open(a.out_path, vw_, vh, a.fps, err)) { a.recording = true; a.playing = true; a.t = 0; a.status = "grabando..."; } else a.status = err;
                    }
                    if (a.recording && ImGui::Button("Detener")) { a.vw.close(); a.recording = false; }
                    ImGui::SameLine();
                    if (ImGui::Button("Captura png")) {
                        std::string png = std::string(a.out_path); auto k = png.rfind('.'); png = (k == std::string::npos ? png : png.substr(0, k)) + ".png";
                        a.scene.readPixels(a.pixels, vx, vy, vw_, vh); std::string err;
                        a.status = writePng(png, a.pixels, vw_, vh, err) ? "captura: " + png : err;
                    }
                    ImGui::EndTabItem();
                }
                ImGui::EndTabBar();
            }
        }
        ImGui::End();
        }

        // --- teclado y ratón sobre la escena
        if (!io.WantTextInput) {
            if (ImGui::IsKeyPressed(ImGuiKey_Space)) a.playing = !a.playing;
            if (ImGui::IsKeyPressed(ImGuiKey_R)) a.t = 0;
            if (ImGui::IsKeyPressed(ImGuiKey_RightArrow)) a.stepGen(+1);
            if (ImGui::IsKeyPressed(ImGuiKey_LeftArrow)) a.stepGen(-1);
            if (ImGui::IsKeyPressed(ImGuiKey_Equal) || ImGui::IsKeyPressed(ImGuiKey_KeypadAdd)) a.speed = std::min(4.f, a.speed * 1.25f);
            if (ImGui::IsKeyPressed(ImGuiKey_Minus) || ImGui::IsKeyPressed(ImGuiKey_KeypadSubtract)) a.speed = std::max(0.1f, a.speed / 1.25f);
            if (ImGui::IsKeyPressed(ImGuiKey_C)) a.carousel = !a.carousel;
        }
        if (!io.WantCaptureMouse) {
            if (ImGui::IsMouseDragging(ImGuiMouseButton_Left)) { ImVec2 d = io.MouseDelta; a.scene.user_azim += d.x * 0.3; a.scene.user_elev = std::max(-85.0, std::min(85.0, a.scene.user_elev - d.y * 0.3)); }
            if (io.MouseWheel != 0) a.scene.user_zoom = std::max(0.2, std::min(5.0, a.scene.user_zoom * std::pow(0.9, io.MouseWheel)));
            if (ImGui::IsMouseDoubleClicked(ImGuiMouseButton_Left)) { a.scene.user_azim = a.scene.user_elev = 0; a.scene.user_zoom = 1; }
        }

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
