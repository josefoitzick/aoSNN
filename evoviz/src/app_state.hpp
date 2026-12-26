// evoviz: estado de la aplicación y carga en segundo plano (campañas y episodios). Se incluye sólo desde app.cpp.
#pragma once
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
#include "library.hpp"
#include "operadores.hpp"
#include "replay.hpp"
#include "scene.hpp"
#include "stats.hpp"
#include "story.hpp"
#include "tabla.hpp"
#include "graficos.hpp"
#include "tesis.hpp"
#include "video.hpp"
#include "workers.hpp"
#include "ui_theme.hpp"
#include "editor.hpp"

#ifndef EVOVIZ_ROOT
#define EVOVIZ_ROOT "."
#endif

using namespace evoviz;

// Las pantallas de la app. Arriba se ven tres pestañas: «Tesis» (Tesis; de su índice cuelga Graphs, la lista de gráficos), «Explicar» (Story) y
// «Corridas» (Table: la tabla y las campañas; Cell: el Estudio; Viewer: el Visor). Home, Study, Status y Settings son el catálogo de campañas de
// los clusters: sólo con --avanzado.
enum class View { Story, Graphs, Table, Cell, Viewer, Home, Study, Status, Settings, Tesis };

// ---------------------------------------------------------------- simulación de episodios en segundo plano

struct LoadJob {
    std::atomic<bool> cancel{false}, done{false};
    std::atomic<int> progress{0}, total{0};
    std::vector<Trajectory> results;
    std::string error, warn; int bad = 0;      // bad: corridas cuya red no se pudo leer (se muestran las demás)
};

struct LoadRequest { std::vector<const Run*> runs; int gen = 0; Who who = Who::GenBest; int top = 1; int candidates = 9; bool best = false; std::string root;
                     bool race = false; int race_n = 5; std::shared_ptr<std::vector<Campaign>> keep; };

// Color de una generación en la carrera de fantasmas: de violeta (antigua) a amarillo (la última), estilo viridis
static void genColor(float f, float* rgb) {
    static const float st[4][3] = {{0.52f, 0.32f, 0.82f}, {0.30f, 0.47f, 0.88f}, {0.13f, 0.70f, 0.55f}, {0.99f, 0.91f, 0.14f}};
    f = std::max(0.f, std::min(1.f, f)) * 3.f; int i = std::min(2, static_cast<int>(f)); float u = f - i;
    for (int k = 0; k < 3; k++) rgb[k] = st[i][k] * (1 - u) + st[i + 1][k] * u;
}

static std::shared_ptr<LoadJob> startLoad(const LoadRequest& rq) {
    auto job = std::make_shared<LoadJob>();
    std::thread([job, rq]() {
        struct Task { const Run* run; neat::Genome g; int gen; int lane = -1; bool has_tint = false; float tint[4] = {1, 1, 1, 1}; int rank = 0; };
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
                int rank = 0;
                try { for (auto& gen : genomesAt(*r, g, rq.who, rq.top)) { Task t{r, std::move(gen), g}; t.rank = ++rank; tasks.push_back(std::move(t)); } }
                catch (const std::exception& e) { job->bad++; job->warn = r->dir.string() + ": " + e.what(); }
            }
        } catch (const std::exception& e) { job->error = e.what(); job->done = true; return; }
        job->total = static_cast<int>(tasks.size());
        job->results.resize(tasks.size());
        std::atomic<size_t> next{0};
        Workers& w = Workers::get();
        w.runAll(std::min<int>(w.size(), std::max<size_t>(1, tasks.size())), [&]() {
            for (size_t i = next++; i < tasks.size(); i = next++) {
                if (job->cancel) return;
                Trajectory tr = replayPick(*tasks[i].run, tasks[i].g, rq.root, 7000, rq.candidates, rq.best, true, &job->cancel);
                if (job->cancel) return;
                tr.gen = tasks[i].gen; tr.lane = tasks[i].lane; tr.has_tint = tasks[i].has_tint;
                for (int k = 0; k < 4; k++) tr.tint[k] = tasks[i].tint[k];
                if (rq.race) tr.label = "g" + std::to_string(tr.gen) + " · " + tr.label;
                else if (rq.who == Who::Population) tr.label = "n.º " + std::to_string(tasks[i].rank) + " · " + tr.label;
                job->results[i] = std::move(tr);
                job->progress++;
            }
        });
        job->done = true;
    }).detach();
    return job;
}

// ---------------------------------------------------------------- lectura de campañas en segundo plano

struct CampLoad {
    std::atomic<bool> done{false}; std::atomic<int> progress{0}; int total = 0;
    std::shared_ptr<std::vector<Campaign>> camps = std::make_shared<std::vector<Campaign>>();
    std::string error, title, want_env; std::vector<std::string> want_conds; std::vector<int> want_seeds;      // qué dejar elegido al abrir (vacío = lo habitual)
};

static std::shared_ptr<CampLoad> startCampLoad(const std::vector<std::string>& dirs, const std::string& title, int total_runs) {
    auto cl = std::make_shared<CampLoad>(); cl->title = title; cl->total = total_runs;
    std::thread([cl, dirs]() {
        for (auto& d : dirs) {
            try { Campaign c = loadCampaign(d, &cl->progress); if (!c.runs.empty()) cl->camps->push_back(std::move(c)); }
            catch (const std::exception& e) { cl->error = e.what(); }
        }
        if (cl->camps->empty() && cl->error.empty()) cl->error = "las carpetas elegidas no tienen corridas";
        cl->done = true;
    }).detach();
    return cl;
}

// Un aviso en la esquina. stays: cuántos segundos queda; 0, lo de siempre
struct Toast {
    std::string msg; int level = 0; double t0 = 0, stays = 0;
    double life() const { return stays > 0 ? stays : level == 2 ? 10 : std::max(5.0, 0.08 * msg.size()); }      // lo que toma leerlo
};

// ---------------------------------------------------------------- estado

// Pantalla «Explicar»: escenas preparadas (evoviz/historia); tiene su propia escena para no pisar la del Visor
struct StoryState {
    Story st; bool ok = false; std::string err;
    int robot = 0, question = 0, want_robot = -1, want_question = 0; StoryScene* cur = nullptr;
    Scene scene; std::vector<const Trajectory*> order; std::vector<ImVec2> label_pos, label_box; std::vector<int> label_at;      // cabeza de cada robot y su etiqueta, suavizadas; dónde quedó en el cuadro anterior
    double t = 0, hold = 3.0; float speed = 1.f; bool playing = true, scroll_top = false;
    double total() const { double d = 0; for (auto* tr : order) d = std::max(d, tr->duration()); return d; }
};

// Disparos de la red del robot elegido en el Estudio: se vuelve a correr su episodio en segundo plano
struct TelJob { std::atomic<bool> done{false}; bool ok = false; neat::Telemetry tel; std::string err; };

// Tabla y Estudio: la tabla de la tesis (camino × fase × caso × robot) con todas sus corridas en este equipo
struct TablaState {
    Tabla T; bool ok = false; std::string err; int versus = 0, part = 0;          // versus: 0 = contra la mezcla afinada, 1 = contra la misma mezcla fija. part: 0 = la tabla, 1 = todas las corridas
    int path = 2, phase = 1, kase = 1, robot = 0, mix = 0, tab = 0;                // lo elegido en el Estudio. path y kase: 0 = todos; phase y robot: -1 = todos; mix: 0 = todas las aleatorias
    bool want = true, scroll_top = false; const TablaCell* cur = nullptr;          // want: leer los episodios de la casilla en el próximo tick
    std::string star;                                                              // «9 de 10» si alguna casilla lo resumió en un asterisco (la leyenda lo explica)
    std::vector<int> shown; int sel = 0; size_t missing = 0;                       // corridas de `cur` que se ven, en el orden de las pistas; missing: sin episodio guardado
    std::vector<Trajectory> trs; std::vector<const Trajectory*> order; Scene scene; std::string scene_err;
    double t = 0, hold = 3.0; float speed = 1.f; bool playing = true;
    neat::Genome genome; Run run; int genome_of = -1; std::string genome_err; std::shared_ptr<TelJob> tel;      // red del robot elegido
    double total() const { double d = 0; for (auto* tr : order) d = std::max(d, tr->duration()); return d; }
    bool whole() const { return path > 0 && phase >= 0 && kase > 0 && robot >= 0; }            // una sola casilla (si no, un grupo)
};

// Pestaña «Tesis»: dónde se está. id: el capítulo o el elemento
struct TsPlace { enum Page { Home, Chapter, Item } page = Home; std::string id; float scroll = 0; };

// construye.py corriendo en segundo plano, a pedido del botón «Actualizar»
struct BuildJob { std::atomic<bool> done{false}, cancel{false}; std::atomic<int> code{0}; std::mutex m; std::string line; std::string last() { std::lock_guard<std::mutex> l(m); return line; } };

struct TesisState {
    Tesis T; bool ok = false; std::string err;
    long long stamp = 0; double checked = 0; int fails = 0;                 // la fecha del tesis.json leído, cuándo se miró por última vez y cuántas veces seguidas no se pudo leer
    std::map<std::string, size_t> before; std::set<std::string> changed;    // la huella de cada elemento y cuáles cambiaron desde que se abrió la app
    TsPlace at; float scroll_to = 0, nudge = 0;                            // scroll_to: altura pedida para el próximo cuadro (-1 = ninguna); nudge: lo que piden las flechas
    std::map<std::string, bool> folds;                                      // capítulos abiertos o cerrados a mano en el índice (si no, se ve abierto el actual)
    bool reveal = false;                                                    // que el índice muestre el elemento actual
    int filter = 0; std::string filter_of; bool all_dues = false;           // filter: la clase de elementos que se ve en el capítulo (0 = todas); all_dues: el calendario entero en Inicio
    std::string focus; bool focus_new = false;                              // el término o la referencia a la que se llegó desde el buscador; focus_new: todavía hay que llevarla a la vista
    bool paper = false, explore = false;                                    // en la ficha: «Ver como en el informe» y «Explorar los datos»
    Notes notes; ui::NoteEditor editor; std::string editing; double typed = 0, tried = 0; bool keep = true;      // editing: de qué elemento es el cuadro de notas; typed: última tecla; tried: último intento de guardar; keep = false: no escribir el archivo
    Uses uses; std::map<std::string, TsChanges> news; double uses_tried = 0;      // uses: lo que el autor se llevó; news: de eso, lo que cambió desde entonces
    std::string news_open; bool all_news = false;                           // news_open: la ficha con «Ver qué cambió» abierto; all_news: en Inicio, la lista entera
    std::map<std::string, TsTaken> renewed;                                 // cómo eran los que se pusieron al día de una vez en Inicio: para deshacerlo, hasta que se sale de ahí
    bool present = false, present_full = false; double present_from = 0;    // «Presentar»; present_full: la pantalla completa la pidió la presentación
    bool find = false, find_new = false; char query[128] = ""; int find_sel = 0;      // el buscador
    std::shared_ptr<BuildJob> build;
};

// Un lugar de la app, para poder volver a él
struct Place {
    View view = View::Tesis; TsPlace ts;
    int part = 0, path = 0, phase = 0, kase = 0, robot = 0, mix = 0, tab = 0;      // la tabla y el Estudio
    int section = 0, campaign = 0, run_robot = 0;                                  // las campañas
    int scene_robot = 0, question = 0, chart = 0;                                  // Explicar y la lista de gráficos
};

struct GraphState { Graficos G; bool ok = false, all = false; std::string err; int cur = 0; std::vector<int> pick; std::map<std::string, std::string> last; bool scroll_top = false; };      // all: todos o sólo los esenciales; last: última opción elegida por nombre de selector
struct RunsState { Corridas C; bool ok = false; std::string err; int section = 0, campaign = 0, robot = 0; bool scroll_top = false; };                                             // Corridas, «Campañas»

// Tareas con robot en 3D: las de MuJoCo que guardan la posición del cuerpo. De las otras (doble poste, carro, alunizaje…) el Visor muestra curvas y operadores
static bool hasBody(const std::string& env) { for (const char* p : {"mjidp", "mjip", "mjhopper", "mjwalker", "mjant", "mjhalfcheetah", "mjswimmer"}) if (env.rfind(p, 0) == 0) return true; return false; }

struct App {
    std::string root = EVOVIZ_ROOT;
    Library lib;
    View view = View::Tesis; bool advanced = false;                                            // advanced (--avanzado): además, el catálogo de los clusters
    StoryState story; bool fullscreen = false, toggle_full = false, machines_read = false;     // las máquinas se leen recién al entrar al catálogo
    TesisState ts; TablaState tb; GraphState gr; RunsState rn;

    // --- claro u oscuro: se guarda en los ajustes y se aplica en el próximo tick, fuera del cuadro de ImGui
    bool light() const { const auto it = lib.prefs.find("tema"); return it != lib.prefs.end() && it->second == "claro"; }
    void setLight(bool on) { lib.prefs["tema"] = on ? "claro" : "oscuro"; lib.saveSettings(); }

    // --- volver: los lugares por los que se pasó siguiendo un enlace. Esc y las migas de pan retroceden por aquí
    bool refont = false;                                   // hay signos nuevos que mostrar: rehacer las letras antes del próximo cuadro
    std::vector<Place> back; View runs_view = View::Table;                                     // runs_view: lo último que se vio en Corridas
    Place here() const {
        Place p; p.view = view; p.ts = ts.at;
        p.part = tb.part; p.path = tb.path; p.phase = tb.phase; p.kase = tb.kase; p.robot = tb.robot; p.mix = tb.mix; p.tab = tb.tab;
        p.section = rn.section; p.campaign = rn.campaign; p.run_robot = rn.robot;
        p.scene_robot = story.robot; p.question = story.question; p.chart = gr.cur;
        return p;
    }
    void remember() { back.push_back(here()); if (back.size() > 40) back.erase(back.begin()); }
    void goTo(const Place& p) {
        view = p.view;
        if (view == View::Tesis) { ts.at = p.ts; ts.scroll_to = p.ts.scroll; ts.reveal = true; ts.explore = false; }
        if (view == View::Table) { tb.part = p.part; rn.section = p.section; rn.campaign = p.campaign; rn.robot = p.run_robot; }
        if (view == View::Cell && (tb.path != p.path || tb.phase != p.phase || tb.kase != p.kase || tb.robot != p.robot || tb.mix != p.mix)) {
            tb.path = p.path; tb.phase = p.phase; tb.kase = p.kase; tb.robot = p.robot; tb.mix = p.mix; tb.tab = p.tab; tb.want = tb.scroll_top = true;
        }
        if (view == View::Story && (story.robot != p.scene_robot || story.question != p.question)) { story.want_robot = p.scene_robot; story.want_question = p.question; }
        if (view == View::Graphs && gr.cur != p.chart) { gr.cur = p.chart; gr.pick.clear(); gr.scroll_top = true; }
    }
    bool goBack() { if (back.empty()) return false; const Place p = back.back(); back.pop_back(); goTo(p); return true; }
    // La ficha (o la página de Tesis) desde la que se llegó hasta aquí; nullptr si no se vino de ahí
    const Place* fromTesis() const { for (size_t i = back.size(); i-- > 0;) if (back[i].view == View::Tesis) return &back[i]; return nullptr; }
    bool stripped() const { return view != View::Tesis && fromTesis(); }      // bajo la barra va la franja «Volver a la ficha»
    void backToTesis() { while (!back.empty() && back.back().view != View::Tesis) back.pop_back(); goBack(); }
    // Cambiar a otra pantalla de Corridas con el selector no es seguir un enlace: se olvida lo andado, salvo la ficha de la que se vino
    void hop(View v) { while (!back.empty() && back.back().view != View::Tesis) back.pop_back(); view = v; }

    bool rec_new = false;                                                                      // la grabación se pidió en este cuadro: el video parte en el siguiente
    int rec_w = 0, rec_h = 0;                                                                  // tamaño con que partió la grabación
    std::vector<Toast> toasts; double now = 0;
    void toast(const std::string& m, int level = 0, double stays = 0) {
        if (stays > 0) toasts.erase(std::remove_if(toasts.begin(), toasts.end(), [](const Toast& t) { return t.stays > 0; }), toasts.end());      // el largo de antes ya no sirve
        toasts.push_back({m, level, now, stays}); if (toasts.size() > 4) toasts.erase(toasts.begin());
    }

    // --- vigilancia: lectura periódica de las máquinas y avisos de lo que cambió entre dos lecturas
    std::map<std::string, std::vector<int>> seen; double last_auto = 0;
    bool autoRefresh() const { auto it = lib.prefs.find("auto_refresh"); return it == lib.prefs.end() || it->second != "0"; }
    void noteChanges() {
        std::map<std::string, std::vector<int>> cur;
        for (auto& kv : lib.catalogs) {
            if (!kv.second.ok) continue;
            for (auto& f : kv.second.folders) cur[kv.first + "/" + f.name] = {f.n_done, f.expected, f.n_running, f.n_stalled};
            for (auto& o : kv.second.optuna) cur[kv.first + "/" + o.name] = {o.done, o.target, o.count("RUNNING"), o.count("FAIL")};
        }
        for (auto& kv : cur) {
            auto it = seen.find(kv.first); if (it == seen.end()) continue;
            const std::vector<int>& p = it->second; const std::vector<int>& n = kv.second; const std::string name = kv.first.substr(kv.first.find('/') + 1);
            if (p[0] < p[1] && n[0] >= n[1] && n[1] > 0) toast(name + " terminó: " + std::to_string(n[0]) + " de " + std::to_string(n[1]) + ".", 3);
            else if (n[3] > p[3] && n[2] < p[2]) toast(name + ": " + std::to_string(n[3] - p[3]) + " se detuvieron o fallaron sin terminar.", 1);
        }
        seen = std::move(cur);
    }
    // --- catálogo (--avanzado)
    char search[96] = ""; std::string f_phase; int f_state = 0; std::set<std::string> expanded; std::string home_sel;   // home_sel = estudio abierto en el Catálogo ("máquina/id")
    // --- estudio abierto
    std::string st_machine, st_id; int st_metric = 0, st_col = 0, st_tab = 0; std::string st_ref; std::set<std::string> st_shown; bool st_shown_init = false; int st_optuna = 0;
    void openStudy(const std::string& m, const std::string& id) { st_machine = m; st_id = id; st_col = 0; st_ref.clear(); st_shown.clear(); st_shown_init = false; st_tab = 0; st_optuna = 0; view = View::Study; }
    const Catalog* stCatalog() const { auto it = lib.catalogs.find(st_machine); return it == lib.catalogs.end() ? nullptr : &it->second; }
    const StudyInfo* stStudy() const { const Catalog* c = stCatalog(); return c ? c->study(st_id) : nullptr; }
    // --- ajustes
    int set_machine = 0; char e_name[64] = "", e_host[128] = "", e_user[64] = "", e_root[256] = "", e_runs[128] = "", e_py[64] = ""; int e_kind = 0, e_port = 0; int e_loaded = -1;
    std::shared_ptr<Job> test_job;

    // --- visor
    std::shared_ptr<std::vector<Campaign>> camps = std::make_shared<std::vector<Campaign>>(); int camp = 0, env = 0;
    std::shared_ptr<CampLoad> camp_load; std::string viewer_title;
    std::vector<std::pair<std::string, std::string>> pending_open; std::string pending_title;     // (máquina, carpeta) a abrir cuando termine la descarga
    std::vector<char> cond_on; std::set<int> seeds; bool all_seeds = true;
    Who who = Who::GenBest; int top = 5, candidates = 9; bool pick_best = false, auto_load = true;
    std::vector<int> gens; int gen_idx = 0;
    std::vector<Trajectory> trajs; std::vector<const Trajectory*> order;
    std::shared_ptr<LoadJob> job; bool dirty = true;
    Scene scene; std::string scene_err;
    double t = 0, hold = 1.0, max_seconds = 0; float speed = 1.f; bool playing = true, carousel = false;
    bool heldout = true; int ops_run = 0, robot = 0, ops_mode = 0;
    VideoWriter vw; bool recording = false; View rec_view = View::Story;      // rec_view: la pestaña donde partió la grabación
    char out_path[256] = "", viewer_path[256] = ""; int fps = 30;             // out_path: el video que se está grabando; viewer_path: lo escrito en «Exportar»
    std::vector<unsigned char> pixels; bool want_png = false;
    std::string status;
    bool race = false; int race_n = 5; bool top_view = false, follow = false;
    const Trajectory* tel_of = nullptr; std::shared_ptr<neat::Telemetry> tel; std::string tel_err;
    std::vector<double> tel_t; std::vector<std::vector<double>> tel_act, tel_z;
    std::vector<double> ev_t[3], ev_row[3];
    float raster_win = 2.f; int sensor_sel = 0;
    int insp_tab = 0, force_tab = -1;
    int quality = 2;         // escena: 2 = la de MuJoCo (sombras y reflejos), 1 sin reflejos, 0 sin sombras; baja sola si el equipo no alcanza

    bool hasCamps() const { return !camps->empty(); }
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
        for (size_t i = 0; i < T; i++) {
            tel_t[i] = i * tr->dt;
            for (int j = 0; j < nm; j++) tel_act[j][i] = tel->rates[i][2 * j] - tel->rates[i][2 * j + 1];
            for (int k = 0; k < ns; k++) tel_z[k][i] = tel->z[i][k];
        }
        const double per_step = tel->window_steps > 0 ? tr->dt / tel->window_steps : 0.0;
        for (auto& e : tel->events) {
            int kind = e.second < tel->n_inputs ? 0 : e.second < tel->n_inputs + tel->n_outputs ? 1 : 2;
            ev_t[kind].push_back(e.first * per_step); ev_row[kind].push_back(e.second);
        }
        sensor_sel = std::min(sensor_sel, std::max(0, ns - 1));
    }

    const Campaign& C() const { return (*camps)[camp]; }
    std::string envName() const { return !hasCamps() || C().envs.empty() ? "" : C().envs[env]; }
    std::vector<std::string> condsOn() const { std::vector<std::string> v; for (size_t i = 0; i < C().conds.size(); i++) if (cond_on[i]) v.push_back(C().conds[i]); return v; }
    std::vector<int> seedsOn() const { auto all = C().seedsOf(envName()); if (all_seeds) return all; std::vector<int> v; for (int s : all) if (seeds.count(s)) v.push_back(s); return v; }
    std::vector<const Run*> selected() const { return hasCamps() ? C().select(envName(), condsOn(), seedsOn()) : std::vector<const Run*>(); }
    double totalDuration() const { double d = 0; for (auto& tr : trajs) d = std::max(d, tr.duration()); if (max_seconds > 0) d = std::min(d, max_seconds); return d; }

    void clearRobots() { if (job) { job->cancel = true; job.reset(); } trajs.clear(); order.clear(); tel_of = nullptr; tel.reset(); t = 0; }
    void resetSelection() {
        // Con muchos brazos o semillas no se simula todo de entrada: referencias y los primeros brazos de esta tarea, 4 semillas
        const auto& conds = C().conds; cond_on.assign(conds.size(), 0);
        std::set<std::string> here; for (auto& r : C().runs) if (r.env == envName()) here.insert(r.cond);
        int on = 0;
        for (size_t i = 0; i < conds.size(); i++) if (here.count(conds[i]) && (here.size() <= 3 || armStyle(conds[i]).reference)) { cond_on[i] = 1; on++; }
        for (size_t i = 0; i < conds.size() && on < static_cast<int>(std::min<size_t>(2, here.size())); i++) if (!cond_on[i] && here.count(conds[i])) { cond_on[i] = 1; on++; }
        auto all = C().seedsOf(envName());
        seeds.clear(); for (size_t i = 0; i < all.size() && i < 4; i++) seeds.insert(all[i]);
        all_seeds = all.size() <= 4 && on <= 2;
        gen_idx = 0; refreshGens(); dirty = true;
    }
    void refreshGens() {
        auto rs = selected(); gens = C().gensOf(rs);
        if (gens.empty()) gen_idx = 0; else gen_idx = std::min(gen_idx, static_cast<int>(gens.size()) - 1);
        if (!gens.empty() && gen_idx == 0) gen_idx = static_cast<int>(gens.size()) - 1;   // por defecto, la última
        if (gens.size() < 2) { race = false; who = Who::GenBest; }                        // sólo la red final: no hay otra generación que mostrar
    }
    void requestLoad() {
        if (!hasCamps()) return;
        if (!hasBody(envName())) { status.clear(); dirty = false; return; }
        if (gens.empty()) { status = "esta selección no tiene campeones ni puntos de control"; return; }
        if (job) job->cancel = true;
        LoadRequest rq; rq.runs = selected(); rq.gen = gens[gen_idx]; rq.who = who; rq.top = top; rq.candidates = candidates; rq.best = pick_best; rq.root = root;
        rq.race = race; rq.race_n = race_n; rq.keep = camps;
        job = startLoad(rq); dirty = false;
        status = "simulando episodios";
    }
    void pollJob() {
        if (!job || !job->done) return;
        if (!job->error.empty()) { status = "error: " + job->error; toast(job->error, 2); job.reset(); return; }
        if (job->bad) toast("No se pudo leer la red de " + std::to_string(job->bad) + (job->bad == 1 ? " corrida (" : " corridas (") + job->warn + ")", 1);
        trajs.clear();
        std::string err;
        for (auto& tr : job->results) if (tr.ok) trajs.push_back(std::move(tr)); else err = tr.error;
        if (!err.empty()) toast("Un episodio no se pudo simular: " + err, 2);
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
            std::string e2; std::string old = scene.model();
            if (!scene.load(root, trajs[0].model, static_cast<int>(trajs.size()), e2)) scene_err = e2;
            else if (scene.model() != old || !scene.hasContext()) scene.makeContext();
            if (race) {
                std::set<int> gs; for (auto& tr : trajs) gs.insert(tr.gen);
                status = std::to_string(trajs.size()) + " robots de " + std::to_string(gs.size()) + " generaciones";
                if (gs.size() < 2) toast("Estas corridas sólo guardan al campeón final: la carrera necesita puntos de control (--keep-checkpoints).", 1);
            } else status = std::to_string(trajs.size()) + " robots · generación " + std::to_string(trajs[0].gen);
        } else status = "sin robots";
    }
    void stepGen(int delta) {
        if (gens.empty()) return;
        gen_idx = (gen_idx + delta + static_cast<int>(gens.size())) % static_cast<int>(gens.size());
        requestLoad();
    }
    // Abre campañas en el visor: las que están en este equipo se leen ya; las que no, se descargan y se abren al terminar.
    void openFolders(const std::vector<std::pair<std::string, std::string>>& items, const std::string& title) {
        std::vector<std::string> dirs; std::map<std::string, std::vector<std::string>> missing; int total = 0;
        for (auto& it : items) {
            const std::string p = lib.campaignPath(it.first, it.second);
            auto c = lib.catalogs.find(it.first);
            const FolderInfo* f = c == lib.catalogs.end() ? nullptr : c->second.folder(it.second);
            if (p.empty()) missing[it.first].push_back(it.second); else { dirs.push_back(p); total += f ? f->n_runs : 0; }
        }
        if (!missing.empty()) {
            for (auto& kv : missing) lib.download(kv.first, kv.second);
            pending_open = items; pending_title = title;
            toast("Descargando lo que falta; se abrirá al terminar.", 0);
            return;
        }
        if (dirs.empty()) return;
        camp_load = startCampLoad(dirs, title, total);
        view = View::Viewer;
    }
    // Los brazos de la campaña y la tarea abiertas, con su nombre en palabras: los códigos de las carpetas no dicen si el AOS es con o sin estado. Va antes de resetSelection()
    void nameArms() {
        if (!hasCamps()) return;
        Campaign& c = (*camps)[camp]; const std::string d = c.dir.string(), e = envName(); std::map<std::string, std::pair<int, std::string>> best;      // brazo -> (0 = nombre de esta tarea, 1 = de otra; nombre)
        for (auto& s : rn.C.sections) for (auto& k : s.campaigns) for (auto& r : k.robots) for (auto& z : r.arms) if (d.size() >= z.folder.size() && d.compare(d.size() - z.folder.size(), z.folder.size(), z.folder) == 0) {
            const std::pair<int, std::string> q{z.env == e ? 0 : 1, z.name}; auto it = best.find(z.arm);
            if (it == best.end() || q.first < it->second.first || (q.first == it->second.first && z.name.size() < it->second.second.size())) best[z.arm] = q;      // el más corto: sin «, a 300 generaciones»
        }
        std::map<std::string, std::string> m; for (auto& kv : best) m[kv.first] = kv.second.second;
        setArmNames(m); std::stable_sort(c.conds.begin(), c.conds.end(), [](const std::string& x, const std::string& y) { return armOrder(x) < armOrder(y); });          // el orden depende del nombre
        // lo que comparten los nombres de los brazos de esta tarea, hasta el último «: », se escribe una sola vez, en el título
        std::set<std::string> here; for (auto& r : c.runs) if (r.env == e) here.insert(armShort(armStyle(r.cond).label));
        arms_common = here.size() > 1 ? *here.begin() : "";
        for (auto& n : here) { size_t k = 0; while (k < arms_common.size() && k < n.size() && arms_common[k] == n[k]) k++; arms_common.resize(k); }
        const size_t cut = arms_common.rfind(": "); arms_common.resize(cut == std::string::npos ? 0 : cut + 2);
    }
    std::string arms_common;
    std::string armHere(const std::string& cond) const { const std::string n = armShort(armStyle(cond).label); return n.compare(0, arms_common.size(), arms_common) == 0 ? n.substr(arms_common.size()) : n; }
    void openDirs(const std::vector<std::string>& dirs, const std::string& title) { camp_load = startCampLoad(dirs, title, 0); view = View::Viewer; }
    void pollCampLoad() {
        if (!camp_load || !camp_load->done) return;
        if (camp_load->camps->empty()) { toast(camp_load->error.empty() ? "No se pudo leer la campaña" : camp_load->error, 2); camp_load.reset(); return; }
        clearRobots();
        camps = camp_load->camps; viewer_title = camp_load->title; camp = 0; env = 0;
        if (!camp_load->want_env.empty()) for (size_t i = 0; i < C().envs.size(); i++) if (C().envs[i] == camp_load->want_env) env = static_cast<int>(i);
        nameArms();
        const std::vector<std::string> wc = camp_load->want_conds; const std::vector<int> ws = camp_load->want_seeds;
        camp_load.reset();
        resetSelection();
        if (!wc.empty()) {                   // vienen elegidos desde el Estudio o desde un gráfico
            std::vector<char> on(C().conds.size(), 0); bool any = false;
            for (size_t i = 0; i < on.size(); i++) if (std::find(wc.begin(), wc.end(), C().conds[i]) != wc.end()) { on[i] = 1; any = true; }
            if (any) {
                cond_on = on; seeds.clear(); for (int x : ws) seeds.insert(x);
                if (ws.empty()) {            // las semillas de esos brazos: en una misma carpeta cada brazo puede tener las suyas
                    std::set<int> of; for (auto& r : C().runs) if (r.env == envName() && std::find(wc.begin(), wc.end(), r.cond) != wc.end()) of.insert(r.seed);
                    const bool slow = envName().rfind("mjant", 0) == 0; const size_t all = slow ? 5 : 10, some = slow ? 5 : 4;      // hasta `all` se abren todas; si hay más, las primeras `some` (Ant tarda en simularse)
                    for (int x : of) if (of.size() <= all || seeds.size() < some) seeds.insert(x);
                }
                all_seeds = seeds.size() == C().seedsOf(envName()).size(); gen_idx = 0; refreshGens(); dirty = true;
            }
        }
    }
};

// Carpeta de videos y capturas, y el primer nombre libre: nunca se pisa un archivo que ya existe
static std::string videoDir() { const char* h = std::getenv("HOME"); return std::string(h ? h : ".") + "/evoviz_videos"; }
static std::string freePath(const std::string& want) {
    std::filesystem::path p(want), f; std::error_code ec; if (p.has_parent_path()) std::filesystem::create_directories(p.parent_path(), ec);
    f = p; for (int k = 2; std::filesystem::exists(f, ec) && k < 10000; k++) f = p.parent_path() / (p.stem().string() + "_" + std::to_string(k) + p.extension().string());
    return f.string();
}

// ---------------------------------------------------------------- utilidades de presentación

static std::string robotName(const std::string& r) {
    static const std::pair<const char*, const char*> names[] = {{"idp", "Doble péndulo"}, {"hopper", "Hopper"}, {"walker", "Walker2d"}, {"ant", "Ant"}, {"cheetah", "HalfCheetah"},
        {"swimmer", "Swimmer"}, {"ip", "Péndulo"}, {"reacher", "Reacher"}, {"pusher", "Pusher"}, {"dmc", "DM Control"}, {"dpole", "Doble poste"}, {"popgym", "POPGym"}, {"lunar", "LunarLander"}};
    for (auto& kv : names) if (r == kv.first) return kv.second;
    return r;
}
static std::string joinRobots(const std::vector<std::string>& rs) { std::string s; for (auto& r : rs) s += (s.empty() ? "" : ", ") + robotName(r); return s; }

// Valor con las unidades de la tarea ("12.3 m", "27.9 s")
static std::string unitsText(double v, const Units& u, int dec = -1) {
    if (!std::isfinite(v)) return "–";
    const double x = v / u.div; char b[48];
    if (dec < 0) dec = std::fabs(x) >= 100 ? 0 : std::fabs(x) >= 10 ? 1 : 2;
    std::snprintf(b, sizeof b, "%.*f%s%s", dec, x, u.unit.empty() ? "" : " ", u.unit.c_str());
    return b;
}

