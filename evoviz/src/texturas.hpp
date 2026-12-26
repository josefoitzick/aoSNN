// evoviz: las figuras de la tesis como texturas. Se leen en un hilo aparte sólo cuando se ven, del tamaño justo, y se sueltan cuando dejan de verse.
// Se incluye sólo desde app.cpp. No usa cabeceras de OpenGL: las funciones las entrega el cargador que ya trae el backend de ImGui.
#pragma once
#include <condition_variable>
#include <deque>
#include <list>
#include <mutex>
#include <string>
#include <thread>
#include <imgui.h>
#include "imagen.hpp"
#include "tesis.hpp"

extern "C" { typedef void (*EvzGlProc)(void); EvzGlProc imgl3wGetProcAddress(const char* name); }

namespace evoviz {

struct Texture {
    enum State { Waiting, Loading, Ready, Missing } state = Waiting;      // Waiting: se pedirá si la caja sigue igual un momento
    std::string path, err; int box_w = 0, box_h = 0;               // la caja en que se pidió que quepa, en píxeles de la pantalla
    unsigned id = 0; int w = 0, h = 0, src_w = 0, src_h = 0;
    long long stamp = 0; double used = 0, checked = 0, since = 0;  // fecha del archivo; última vez que se vio y que se miró si cambió; cuándo se pidió
    ImTextureID tex() const { return reinterpret_cast<ImTextureID>(static_cast<intptr_t>(id)); }
};

class Textures {
public:
    static Textures& get() { static Textures* t = new Textures; return *t; }      // no se destruye: al cerrar la app todo termina con el proceso

    // La figura para esa caja. Mientras se lee devuelve, si la hay, la misma figura de otro tamaño (así no parpadea al cambiar la ventana)
    const Texture& find(const std::string& path, int box_w, int box_h) {
        const double now = ImGui::GetTime(); Texture* other = nullptr;
        for (auto& t : all) {
            if (t.path != path) continue;
            if (t.box_w == box_w && t.box_h == box_h) { refresh(t, now); if (t.state == Texture::Ready || t.state == Texture::Missing) return t; }
            else if (t.state == Texture::Ready) other = &t;
        }
        Texture* mine = nullptr;
        for (auto& t : all) if (t.path == path && t.box_w == box_w && t.box_h == box_h) mine = &t;
        if (!mine) { all.emplace_back(); mine = &all.back(); mine->path = path; mine->box_w = box_w; mine->box_h = box_h; mine->used = mine->checked = mine->since = now; }
        if (mine->state == Texture::Waiting && (!other || now - mine->since > 0.12)) ask(*mine);      // al arrastrar el borde de la ventana sólo se lee el tamaño final
        if (other) { other->used = now; return *other; }
        return *mine;
    }

    // Una vez por cuadro, con el contexto de OpenGL activo: sube lo que terminó de leerse y suelta lo que ya no se mira
    void step() {
        std::deque<Answer> ready;
        { std::lock_guard<std::mutex> l(m); ready.swap(answers); }
        for (auto& r : ready) for (auto& t : all) if (t.path == r.path && t.box_w == r.box_w && t.box_h == r.box_h && t.stamp == r.stamp) receive(t, r);
        const double now = ImGui::GetTime();
        for (auto it = all.begin(); it != all.end();) {
            const bool big = static_cast<double>(it->w) * it->h > 250000;                // las grandes se sueltan pronto; las miniaturas esperan por si se vuelve
            const double keep = it->state == Texture::Waiting ? 0.5 : big ? 4 : 60;
            if (it->state != Texture::Loading && now - it->used > keep) { release(*it); it = all.erase(it); } else ++it;
        }
    }
    // El tamaño del archivo, si esa figura ya se leyó alguna vez (tesis.json casi siempre lo dice; esto es por si falta)
    bool fileSize(const std::string& path, float& w, float& h) const {
        for (auto& t : all) if (t.path == path && t.src_w > 0) { w = static_cast<float>(t.src_w); h = static_cast<float>(t.src_h); return true; }
        return false;
    }
    bool busy() const {
        for (auto& t : all) if (t.state == Texture::Loading || t.state == Texture::Waiting) return true;
        return false;
    }

private:
    struct Question { std::string path; int box_w, box_h; long long stamp; };
    struct Answer { std::string path; int box_w, box_h; long long stamp; bool ok; Image img; std::string err; };

    Textures() { std::thread([this]() { work(); }).detach(); }

    void work() {
        for (;;) {
            Question q;
            { std::unique_lock<std::mutex> l(m); cv.wait(l, [this]() { return !questions.empty(); }); q = std::move(questions.front()); questions.pop_front(); }
            Answer r{q.path, q.box_w, q.box_h, q.stamp, false, {}, {}};
            r.ok = readImage(q.path, q.box_w, q.box_h, r.img, r.err);
            std::lock_guard<std::mutex> l(m); answers.push_back(std::move(r));
        }
    }
    void ask(Texture& t) {
        t.stamp = fileStamp(t.path);
        if (!t.stamp) { t.state = Texture::Missing; t.err = "Falta dibujar esta figura"; return; }
        if (t.state != Texture::Ready) t.state = Texture::Loading;                     // si ya había una, se sigue viendo hasta que llegue la nueva
        { std::lock_guard<std::mutex> l(m); questions.push_back({t.path, t.box_w, t.box_h, t.stamp}); }
        cv.notify_one();
    }
    void refresh(Texture& t, double now) {                                             // ¿cambió el archivo?
        t.used = now;
        if (t.state == Texture::Waiting || t.state == Texture::Loading || now - t.checked < 1.5) return;
        t.checked = now;
        if (fileStamp(t.path) != t.stamp) ask(t);
    }

    template <class F> static F proc(const char* name) { return reinterpret_cast<F>(imgl3wGetProcAddress(name)); }
    static void bind(unsigned id) { static const auto f = proc<void (*)(unsigned, unsigned)>("glBindTexture"); f(0x0DE1 /*TEXTURE_2D*/, id); }
    void receive(Texture& t, const Answer& r) {
        if (!r.ok) { if (t.state != Texture::Ready) { t.state = Texture::Missing; t.err = r.err; } return; }
        static const auto gen = proc<void (*)(int, unsigned*)>("glGenTextures"); static const auto param = proc<void (*)(unsigned, unsigned, int)>("glTexParameteri");
        static const auto store = proc<void (*)(unsigned, int)>("glPixelStorei"); static const auto getint = proc<void (*)(unsigned, int*)>("glGetIntegerv");
        static const auto image = proc<void (*)(unsigned, int, int, int, int, int, unsigned, unsigned, const void*)>("glTexImage2D");
        if (!gen || !param || !store || !getint || !image) { t.state = Texture::Missing; t.err = "Este equipo no entrega las funciones de OpenGL para mostrar figuras"; return; }
        int before = 0; getint(0x8069 /*TEXTURE_BINDING_2D*/, &before);
        if (!t.id) gen(1, &t.id);
        bind(t.id);
        param(0x0DE1, 0x2801 /*MIN_FILTER*/, 0x2601 /*LINEAR*/); param(0x0DE1, 0x2800 /*MAG_FILTER*/, 0x2601);
        param(0x0DE1, 0x2802 /*WRAP_S*/, 0x812F /*CLAMP_TO_EDGE*/); param(0x0DE1, 0x2803 /*WRAP_T*/, 0x812F);
        store(0x0CF2 /*UNPACK_ROW_LENGTH*/, 0); store(0x0CF5 /*UNPACK_ALIGNMENT*/, 4);
        image(0x0DE1, 0, 0x1908 /*RGBA*/, r.img.w, r.img.h, 0, 0x1908, 0x1401 /*UNSIGNED_BYTE*/, r.img.rgba.data());
        bind(static_cast<unsigned>(before));
        t.w = r.img.w; t.h = r.img.h; t.src_w = r.img.src_w; t.src_h = r.img.src_h; t.state = Texture::Ready;
    }
    void release(Texture& t) {
        if (!t.id) return;
        static const auto del = proc<void (*)(int, const unsigned*)>("glDeleteTextures");
        if (del) del(1, &t.id);
        t.id = 0;
    }

    std::list<Texture> all;                                                            // lista: las referencias que entrega find() no se mueven
    std::mutex m; std::condition_variable cv; std::deque<Question> questions; std::deque<Answer> answers;
};

} // namespace evoviz
