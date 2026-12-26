// evoviz: pestaña «Tesis», lo que pasa por debajo: leer tesis.json y volver a leerlo cuando cambia, guardar las notas del autor y lo que se va llevando al
// informe, correr construye.py en segundo plano y moverse entre el inicio, los capítulos y las fichas. Lo que se ve está en view_tesis, view_ficha,
// view_presentar y view_buscar.
#pragma once
#include "proc.hpp"
#include "texto.hpp"
#include "texturas.hpp"
#include "view_graficos.hpp"

// ---------------------------------------------------------------- moverse

// Side: al elemento de al lado; Link: siguiendo un enlace (se puede volver); Fresh: desde el índice o una pestaña (se olvida lo andado)
enum class Go { Side, Link, Fresh };

static void tesisGo(App& a, TsPlace::Page page, const std::string& id = "", Go how = Go::Link) {
    TesisState& s = a.ts;
    if (how == Go::Link) a.remember(); else if (how == Go::Fresh) a.back.clear();
    if (page == TsPlace::Chapter && s.filter_of != id) { s.filter = 0; s.filter_of = id; }
    s.at = {page, id, 0}; s.scroll_to = 0; s.reveal = true; s.explore = false; s.focus.clear();
    if (page != TsPlace::Home) s.renewed.clear();
    a.view = View::Tesis;
}

// Una miga de pan: si se pasó por ahí se vuelve a ese mismo punto; si no, se abre desde el principio
static void tesisClimb(App& a, TsPlace::Page page, const std::string& id) {
    for (size_t i = a.back.size(); i-- > 0;) {
        const Place& p = a.back[i];
        if (p.view == View::Tesis && p.ts.page == page && p.ts.id == id) { a.back.resize(i + 1); a.goBack(); return; }
    }
    tesisGo(a, page, id, Go::Fresh);
}

// Un paso atrás: por donde se vino y, si se llegó directo, de la ficha a su capítulo y del capítulo al inicio. false: no hay adónde volver
static bool stepBack(App& a) {
    TesisState& s = a.ts;
    if (a.view == View::Tesis && s.explore) { s.explore = false; s.scroll_to = 0; return true; }
    if (a.goBack()) return true;
    if (a.view != View::Tesis || s.at.page == TsPlace::Home) return false;
    const TsItem* it = s.at.page == TsPlace::Item ? s.T.find(s.at.id) : nullptr;
    if (it && s.T.chapter(it->chapter)) tesisGo(a, TsPlace::Chapter, it->chapter, Go::Side); else tesisGo(a, TsPlace::Home, "", Go::Side);
    return true;
}

// El elemento siguiente (d = 1) o el anterior (-1) en el orden de la tesis; `keep` elige cuáles cuentan
static const TsItem* tesisNext(const Tesis& T, const std::string& id, int d, const std::function<bool(const TsItem&)>& keep = nullptr) {
    std::vector<const TsItem*> all;
    for (auto& c : T.chapters) for (auto* it : T.of(c.id)) if (it->id == id || !keep || keep(*it)) all.push_back(it);
    for (size_t i = 0; i < all.size(); i++) {
        if (all[i]->id != id) continue;
        const size_t j = i + d;                        // antes del primero da un número enorme: tampoco hay
        return j < all.size() ? all[j] : nullptr;
    }
    return nullptr;
}

static std::string chapterTitle(const TsChapter& c) { return c.number.empty() ? c.name : c.number + ". " + c.name; }

// Los elementos previstos de un capítulo que todavía no están en tesis.json
static std::vector<std::string> pending(const Tesis& T, const TsChapter& c) {
    std::vector<std::string> v;
    for (auto& id : c.planned) if (!T.find(id)) v.push_back(id);
    return v;
}

// Las cuentas de un capítulo: previstos, armados, y hasta dónde llegó el autor con ellos
struct Tally { int total = 0, have = 0, draft = 0, written = 0; };
static Tally tallyOf(const App& a, const TsChapter& c) {
    Tally t; const Tesis& T = a.ts.T;
    for (auto* it : T.of(c.id)) { const int p = a.ts.notes.at(it->id).progress; t.have++; t.draft += p == 1; t.written += p == 2; }
    t.total = t.have + static_cast<int>(pending(T, c).size());
    return t;
}

// Los robots de una ficha: una escena de Explicar, una casilla de la tabla o unas corridas en el Visor
static void tesisOpenLink(App& a, const TsLink& l) {
    auto indexOf = [&](const auto& robots) { for (size_t i = 0; i < robots.size(); i++) if (robots[i].id == l.robot) return static_cast<int>(i); return -1; };
    if (l.kind == TsLink::Story) {
        const int r = indexOf(a.story.st.robots), q = l.question - 1;
        if (!a.story.ok || r < 0 || q < 0 || !a.story.st.find(r, q)) { a.toast("Esa escena no está en Explicar", 1); return; }
        a.remember(); a.view = View::Story; storyGo(a, r, q);
    } else if (l.kind == TsLink::Cell) {
        const int r = indexOf(a.tb.T.robots);
        if (!a.tb.ok || r < 0 || !a.tb.T.find(l.path, l.phase, l.kase, r, l.mix)) { a.toast("Esa casilla de la tabla todavía no tiene corridas en este equipo", 1); return; }
        tablaGo(a, l.path, l.phase, l.kase, r, l.mix);
    } else if (l.kind == TsLink::Folder) openRunsInViewer(a, datosDir() + "/corridas/" + l.folder, l.env, l.arms, {}, runsTitle(a, l.folder, l.env, l.text));
}

// ---------------------------------------------------------------- lo que se escribe: las notas y lo que el autor se llevó

// Escribe lo pendiente. Si no se puede (disco lleno, carpeta sin permiso) queda pendiente y se vuelve a intentar cada diez segundos. Devuelve si escribió
template <class File> static bool flushFile(App& a, File& f, double& tried, bool now) {
    if (!a.ts.keep || !f.dirty() || (!now && a.now - tried < 10 && tried > 0)) return false;
    std::string notice; const bool ok = f.save(notice);
    tried = ok ? 0 : a.now;
    if (!notice.empty()) a.toast(notice, ok ? 1 : 2);
    return ok;
}
static void notesFlush(App& a, bool now = false) { flushFile(a, a.ts.notes, a.ts.tried, now); }
static bool usesFlush(App& a, bool now = false) { return flushFile(a, a.ts.uses, a.ts.uses_tried, now); }
// El cuadro de notas pasa a ser el de este elemento. Si ya lo era y otra ventana cambió la nota, muestra lo de ahora, también con el cursor adentro
static void notesEdit(App& a, const std::string& id) {
    TesisState& s = a.ts;
    if (s.editing != id) { notesFlush(a, true); s.editing = id; s.editor.reset(s.notes.at(id).text); }
    else if (s.editor.text != s.notes.at(id).text) s.editor.follow(s.notes.at(id).text);
}

// Qué cambió en lo que el autor se llevó. Se compara al leer tesis.json o las anotaciones, y no en cada cuadro. Lo recién anotado no tiene cambios
static void usesCompare(App& a) {
    TesisState& s = a.ts; s.news.clear();
    for (auto& it : s.T.items) if (const TsTaken* was = s.uses.at(it.id)) {
        TsChanges c = changesSince(*was, it);
        if (!c.parts.empty()) s.news[it.id] = std::move(c);
    }
}
static void useRenew(App& a, const TsItem& it) {
    a.ts.uses.renew(it); a.ts.news.erase(it.id); a.ts.news_open.clear();
    a.toast("Anotado. Si vuelve a cambiar, se avisa aquí", 3);
}
// Todos de una vez: quien volvió a bajar el documento entero ya tiene lo de ahora, y si no, serían decenas de avisos que quitar uno por uno
static void useRenewAll(App& a, const std::vector<const TsItem*>& items) {
    TesisState& s = a.ts; s.renewed.clear();
    for (auto* it : items) { s.renewed[it->id] = *s.uses.at(it->id); s.uses.renew(*it); }
    s.news.clear(); s.news_open.clear(); s.all_news = false; s.scroll_to = 0;                          // la lista se encoge: que se vea lo que quedó de ella
}
static void useUndo(App& a) {
    for (auto& kv : a.ts.renewed) a.ts.uses.put(kv.first, kv.second);
    a.ts.renewed.clear(); usesCompare(a);
}
static void useForget(App& a, const TsItem& it) { a.ts.uses.forget(it.id); a.ts.news.erase(it.id); }

// ---------------------------------------------------------------- leer y volver a leer

static std::string changeNotice(const std::vector<std::string>& names) {
    if (names.empty()) return "Se actualizó la tesis";
    if (names.size() == 1) return "Cambió: " + names[0];
    std::string t = "Cambiaron " + std::to_string(names.size()) + " elementos: ";
    for (size_t i = 0; i < names.size() && i < 3; i++) t += (i ? ", " : "") + names[i];
    return names.size() > 3 ? t + "…" : t;
}

static void tesisLoad(App& a) {
    TesisState& s = a.ts; const std::string file = tesisDir() + "/tesis.json"; const long long stamp = fileStamp(file);
    Tesis t; std::string err;
    if (!t.load(file, err)) {                          // a medio escribir o con un error: se sigue con lo que había y se prueba de nuevo en dos segundos
        s.fails++; s.err = err;
        if (s.ok && s.fails == 4) a.toast("No se pudo leer tesis.json y se sigue mostrando lo anterior. " + err, 1);
        return;
    }
    std::vector<std::string> names; const bool first = !s.ok;
    for (auto& it : t.items) {
        const auto old = s.before.find(it.id);
        if (!first && (old == s.before.end() || old->second != it.print)) { s.changed.insert(it.id); names.push_back(it.brief); }
    }
    s.before.clear(); for (auto& it : t.items) s.before[it.id] = it.print;
    if (t.signs != ui::EXTRA_SIGNS) { ui::EXTRA_SIGNS = t.signs; a.refont = true; }
    s.T = std::move(t); s.ok = true; s.err.clear(); s.fails = 0; s.stamp = stamp; usesCompare(a);
    if (!first) a.toast(changeNotice(names), 3);
    if (s.at.page == TsPlace::Item && !s.T.find(s.at.id)) s.at = {};                                  // el elemento que se miraba ya no está
    if (s.at.page == TsPlace::Chapter && !s.T.chapter(s.at.id)) s.at = {};
}

static void tesisInit(App& a) {
    TesisState& s = a.ts; a.now = nowUnix(); tesisLoad(a);
    std::string err;
    if (!s.notes.open(tesisDir() + "/mis_notas.json", err)) a.toast("No se pudieron leer tus notas: " + err, 2);
    if (!s.uses.open(tesisDir() + "/mis_usos.json", err)) a.toast("No se pudo leer lo que te llevaste: " + err, 2);
    usesCompare(a);
}

// ---------------------------------------------------------------- actualizar

static bool building(const App& a) { return a.ts.build && !a.ts.build->done; }

constexpr int NO_PYTHON = -3;                            // no hay ningún Python que sirva (runProcess usa -1 y -2)

// Un Python con lo que pide construye.py, o vacío. Abierta desde su icono la app no ve el Python de la terminal, y al del sistema le faltan esos módulos:
// por eso se prueba uno por uno. EVOVIZ_PYTHON lo elige a mano
static std::string pythonForBuild(const std::atomic<bool>* cancel) {
    const char* own = std::getenv("EVOVIZ_PYTHON"); if (own && *own) return own;
    const char* h = std::getenv("HOME"); const std::string home = h ? h : "";
    const std::string has_all = "import sys, importlib.util as u; sys.exit(any(u.find_spec(m) is None for m in ('numpy', 'matplotlib', 'pandas', 'scipy', 'PIL')))";
    for (const std::string& py : {std::string("python3"), home + "/.pyenv/shims/python3", home + "/neat-venv/bin/python3", home + "/miniconda3/bin/python3", home + "/.local/bin/python3"}) {
        if (*cancel) break;
        if (runProcess({py, "-c", has_all}, nullptr, cancel) == 0) return py;
    }
    return "";
}

static void tesisBuild(App& a) {
    TesisState& s = a.ts; if (building(a)) return;
    const char* test = std::getenv("EVOVIZ_CONSTRUYE");                                                // para probar el botón con otro programa
    const std::string script = test ? test : std::string(EVOVIZ_DIR) + "/tools/tesis/construye.py"; std::error_code ec;
    if (!std::filesystem::exists(script, ec)) { a.toast("Falta el programa que arma la tesis: " + script, 2); return; }
    if (NO_EXTERNAL && !test) return;
    auto job = std::make_shared<BuildJob>(); s.build = job;
    std::thread([job, script]() {
        auto line = [job](const std::string& t) { if (t.empty()) return; std::lock_guard<std::mutex> l(job->m); job->line = t; };
        const std::string py = pythonForBuild(&job->cancel), dir = std::filesystem::path(script).parent_path().string();
        job->code = job->cancel ? -2 : py.empty() ? NO_PYTHON : runProcess({"nice", "-n", "10", py, script}, line, &job->cancel, dir);
        job->done = true;
    }).detach();
}

static void tesisBuildDone(App& a) {
    TesisState& s = a.ts; const int code = s.build->code; const std::string last = s.build->last(); s.build.reset(); s.checked = 0;
    if (code == 0) a.toast(last.empty() ? "La tesis quedó al día" : last, 3);
    else if (code == -2) a.toast("Actualización cancelada: sigue lo anterior", 0);
    else if (code == NO_PYTHON) a.toast("Para actualizar hace falta un Python con numpy, matplotlib, pandas y scipy, y no se encontró", 2);
    else if (code == -1) a.toast("No se pudo lanzar el programa que arma la tesis", 2);
    else a.toast("La actualización no terminó bien y sigue lo anterior. " + last, 2);
}

// ---------------------------------------------------------------- cada cuadro

static void tesisTick(App& a) {
    TesisState& s = a.ts; Textures::get().step();
    if (s.notes.dirty() && a.now - s.typed > 0.8) notesFlush(a);                                      // al dejar de escribir
    if (usesFlush(a)) usesCompare(a);                                                                 // al escribir se lee lo que haya anotado otra ventana
    if (s.build && s.build->done) tesisBuildDone(a);
    if (a.now - s.checked < 2) return;
    s.checked = a.now;
    if (fileStamp(tesisDir() + "/tesis.json") != s.stamp || !s.ok) tesisLoad(a);
    s.notes.poll();
    if (s.uses.poll()) usesCompare(a);
}

// Al cerrar la app: guarda las notas y, si construye.py está trabajando, lo detiene y le da un segundo para terminar
static void tesisClose(App& a) {
    notesFlush(a, true); usesFlush(a, true);
    if (a.ts.build) a.ts.build->cancel = true;
    for (int i = 0; i < 40 && building(a); i++) std::this_thread::sleep_for(std::chrono::milliseconds(25));
}

// ---------------------------------------------------------------- llevar cosas al informe

// from: el elemento del que sale. La primera vez que el autor se lleva algo de él queda anotado cómo era (mis_usos.json)
static void copyText(App& a, const std::string& what, const std::string& text, const TsItem* from = nullptr) {
    ImGui::SetClipboardText(text.c_str()); a.toast("Copiado: " + what, 3);
    if (from) a.ts.uses.take(*from);
}

static void openFile(App& a, const std::string& path, const TsItem* from = nullptr) {
    std::string err;
    if (!openExternal(path, err)) { a.toast(err, 2); return; }
    a.toast("Abriendo " + std::filesystem::path(path).filename().string(), 0);
    if (from) a.ts.uses.take(*from);
}

// Un capítulo o la tesis entera, en Word o para Overleaf. Lo de Overleaf se sube desde el navegador y lo de Word también, si en este equipo no hay con qué
// abrirlo: entonces se abre su carpeta y se dice qué hacer. items: lo que lleva, que queda anotado
static void takeDocument(App& a, const std::string& rel, const std::vector<const TsItem*>& items) {
    const std::string newest = newestCopy(informeDir(), rel), beside = newest == rel ? "" : ". El que tú cambiaste quedó al lado";
    const std::filesystem::path file = std::filesystem::path(informeDir()) / newest; const std::string name = "«" + file.filename().string() + "»";
    const char* const type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document";
    const bool word = file.extension() == ".docx", opens = word && !programFor(type).empty();
    std::string err;
    if (!openExternal(opens ? file.string() : file.parent_path().string(), err)) { a.toast(err, 2); return; }
    if (opens) a.toast("Abriendo " + name + beside, 0, beside.empty() ? 0 : 20);
    else if (word) a.toast("Aquí no hay un programa para Word. Se abrió la carpeta: sube " + name + " a Google Docs o a Word en la web" + beside, 0, 20);
    else a.toast("Se abrió la carpeta con " + name + ". En Overleaf: New Project, Upload Project" + beside, 0, 20);
    for (auto* it : items) if (it->state != TsState::Missing) a.ts.uses.take(*it);
}
