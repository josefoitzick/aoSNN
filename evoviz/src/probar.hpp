// evoviz --probar: la app se recorre sola en un minuto, dice en la terminal qué falló y se cierra. Pasa por todas las escenas de Explicar, la pantalla
// completa, un video corto, cada pantalla de Tesis y de Corridas (en claro y en oscuro) y una imagen del Visor. Para correrla antes de presentar.
#pragma once
#include "view_buscar.hpp"
#include "view_corridas.hpp"

class Probe {
public:
    // Un cuadro más. true: terminó
    bool step(App& a, const Layout& L, double dt) {
        t += dt; if (t > 0.25) { sum += dt; worst = std::max(worst, dt); frames++; }
        switch (stage) {
            case 0: scenes(a, L); break;
            case 1: fullScreen(a, L, true, 1.5); break;
            case 2: fullScreen(a, L, false, 1.0); break;
            case 3: video(a, L); break;
            case 4: screens(a, L); break;
            case 5: viewer(a, L); break;
            case 6: image(a); break;
            default: std::printf(bad ? "\n%d COSAS MAL\n" : "\nTodo bien\n", bad); return true;
        }
        return false;
    }

private:
    // Una pantalla que se visita: cómo se abre y qué anda mal en ella (vacío: nada)
    struct Stop { std::string name; std::function<void()> open; std::function<std::string()> check; };

    // ---------------------------------------------------------------- el paso de una etapa a otra

    void clear() { t = sum = worst = 0; frames = 0; }
    bool first() {                                               // el cuadro que abre una etapa: lo que haya demorado cerrar la anterior no cuenta en ella
        if (!fresh) return false;
        fresh = false; clear(); return true;
    }
    void restart() { clear(); fresh = true; }
    void next() { restart(); stage++; }
    void mark(bool ok, const std::string& what, const Layout& L, const App& a, const std::string& why = "") {
        bad += !ok;
        std::string name = (ok ? "" : "MAL ") + what; int letters = 0;
        for (char c : name) letters += (c & 0xC0) != 0x80;                                   // las tildes ocupan dos bytes
        if (letters < 54) name.append(54 - letters, ' ');
        const double mean = 1000 * sum / std::max(1, frames);
        std::printf("%s %4dx%-4d  %5.1f ms por cuadro, el peor %5.1f  (calidad %d)\n", name.c_str(), L.ww, L.wh, mean, 1000 * worst, a.quality);
        if (!ok && !why.empty()) std::printf("    %s\n", why.c_str());
        std::fflush(stdout);
    }

    // ---------------------------------------------------------------- Explicar, pantalla completa y video

    void scenes(App& a, const Layout& L) {                       // las escenas de Explicar, una por segundo
        StoryState& s = a.story;
        if (!s.ok || i >= s.st.scenes.size()) { if (!s.ok) mark(false, "Explicar", L, a, s.err); next(); return; }
        const StoryScene& e = s.st.scenes[i]; int r = 0, q = 0;
        for (size_t k = 0; k < s.st.robots.size(); k++) if (s.st.robots[k].id == e.robot) r = static_cast<int>(k);
        for (size_t k = 0; k < s.st.questions.size(); k++) if (s.st.questions[k].id == e.question) q = static_cast<int>(k);
        if (first()) { a.view = View::Story; storyGo(a, r, q); s.speed = 4; return; }
        if (t < 1.0) return;
        mark(s.cur == &e && s.err.empty() && !s.order.empty(), "Explicar: " + e.robot + ", " + e.question, L, a, s.err);
        restart(); i++;
    }

    void fullScreen(App& a, const Layout& L, bool on, double wait) {
        if (first()) { a.toggle_full = true; return; }
        if (t <= wait) return;
        mark(a.fullscreen == on, on ? "pantalla completa" : "de vuelta en la ventana", L, a); next();
    }

    void video(App& a, const Layout& L) {
        if (first()) { a.view = View::Story; storyGo(a, 1, 0); started = false; return; }
        if (!started) {
            if (t < 0.5) return;
            a.story.speed = 4; storyRecord(a, L, "prueba"); started = true;
            if (!a.recording) { mark(false, "video", L, a, "no empezó a grabar"); next(); }
            return;
        }
        if (a.recording && t < 60) return;
        std::error_code ec; const auto size = std::filesystem::file_size(a.out_path, ec); const bool ok = !ec && size > 10000;
        mark(ok, "video " + std::string(a.out_path) + (ec ? "" : ui::fmt(" (%.1f MB)", size / 1e6)), L, a, "quedó vacío o no se escribió");
        std::filesystem::remove(a.out_path, ec); next();
    }

    // ---------------------------------------------------------------- cada pantalla de Tesis y de Corridas

    void add(const std::string& name, std::function<void()> open, std::function<std::string()> check = nullptr) {
        stops.push_back({name, std::move(open), std::move(check)});
    }
    // Una pantalla que lee sus datos de un archivo: está bien si se leyó; si no, lo que dijo al leerlo
    static std::function<std::string()> say(const bool& read, const std::string& error) {
        return [ok = &read, err = &error]() { return *ok ? std::string() : *err; };
    }

    // El Inicio, los capítulos con algo armado y una ficha con su figura
    void planTesis(App& a, const std::string& tail) {
        TesisState& s = a.ts;
        add("Tesis: inicio" + tail, [&a]() { tesisGo(a, TsPlace::Home, "", Go::Fresh); }, say(s.ok, s.err));
        for (auto& c : s.T.chapters)
            if (!s.T.of(c.id).empty()) add("Tesis: " + c.name + tail, [&a, id = c.id]() { tesisGo(a, TsPlace::Chapter, id, Go::Fresh); });
        for (auto& it : s.T.items) {
            if (!it.has_fig) continue;
            add("Tesis: la ficha «" + it.brief + "»" + tail, [&a, id = it.id]() { tesisGo(a, TsPlace::Item, id, Go::Fresh); }, [&a, id = it.id]() {
                const TsItem* q = a.ts.T.find(id);
                return std::string(q && !figFile(*q, false, false).path.empty() ? "" : "no está su figura");
            });
            break;
        }
    }
    void planPresent(App& a) {
        for (auto& it : a.ts.T.items) {
            if (!it.has_fig) continue;
            add("Tesis: presentar", [&a, id = it.id]() { tesisGo(a, TsPlace::Item, id, Go::Fresh); presentStart(a); },
                [&a]() { const bool on = a.ts.present; presentStop(a); return std::string(on ? "" : "no se abrió"); });
            break;
        }
        for (auto& it : a.ts.T.items) {
            const int chart = graphIndex(a, it.chart); if (chart < 0) continue;
            add("Tesis: explorar los datos", [&a, id = it.id, chart]() { tesisGo(a, TsPlace::Item, id, Go::Fresh); graphGo(a, chart); a.ts.explore = true; });
            break;
        }
    }
    void planRuns(App& a) {
        add("Todos los gráficos", [&a]() { a.view = View::Graphs; }, say(a.gr.ok, a.gr.err));
        add("Tabla", [&a]() { a.view = View::Table; a.tb.part = 0; }, say(a.tb.ok, a.tb.err));
        add("Campañas", [&a]() { a.view = View::Table; a.tb.part = 1; }, say(a.rn.ok, a.rn.err));
        add("Estudio", [&a]() { a.tb.part = 0; tablaGo(a, 2, 1, 1, 0); }, [&a]() {
            if (!a.tb.ok) return a.tb.err;
            return !a.tb.order.empty() ? std::string() : a.tb.missing ? "faltan episodios" : a.tb.scene_err;
        });
    }
    void plan(App& a) {
        const bool light = a.light();
        auto theme = [&](const char* name, bool on) {            // sin guardarlo en los ajustes
            add(name, [&a, on]() { a.lib.prefs["tema"] = on ? "claro" : "oscuro"; }, [on]() { return std::string(ui::LIGHT == on ? "" : "no cambió"); });
        };
        planTesis(a, ""); planPresent(a); planRuns(a);
        theme(light ? "a oscuro" : "a claro", !light); planTesis(a, light ? ", en oscuro" : ", en claro");
        theme("de vuelta al tema de antes", light);
    }
    void screens(App& a, const Layout& L) {
        if (stops.empty()) { plan(a); i = 0; }
        if (i >= stops.size()) { next(); return; }
        if (first()) { stops[i].open(); return; }
        if (t < 0.7) return;
        const std::string why = stops[i].check ? stops[i].check() : "";
        mark(why.empty(), stops[i].name, L, a, why); restart(); i++;
    }

    // ---------------------------------------------------------------- el Visor

    void viewer(App& a, const Layout& L) {                       // un ejemplo de verdad, con sus robots recién simulados
        if (first()) { since = 0; a.view = View::Viewer; viewerExample(a, 1); return; }
        const bool ready = a.hasCamps() && !a.camp_load && !a.job && !a.order.empty();
        if (!ready && t < 25) { since = t; sum = worst = 0; frames = 0; return; }
        if (t < since + 1.0) return;
        mark(ready, "Visor", L, a, "no abrió el ejemplo");
        if (ready) std::printf("    %d robots, listos en %.1f s\n", static_cast<int>(a.order.size()), since);
        next();
    }
    void image(App& a) {                                         // y una imagen de esa escena
        if (first()) { png = freePath(std::filesystem::path(a.viewer_path).replace_extension(".png").string()); a.want_png = true; return; }
        if (t < 0.4) return;
        std::error_code ec; const auto size = std::filesystem::file_size(png, ec); const bool ok = !ec && size > 10000;
        bad += !ok; std::printf("%s imagen %s (%.1f MB)\n", ok ? "" : "MAL", png.c_str(), ec ? 0.0 : size / 1e6);
        if (!ec) std::filesystem::remove(png, ec);
        next();
    }

    int stage = 0, frames = 0, bad = 0; size_t i = 0;
    double t = 0, sum = 0, worst = 0, since = 0; bool fresh = true, started = false;
    std::vector<Stop> stops; std::string png;
};
