// evoviz: hilos que simulan episodios y que viven mientras la app está abierta.
// MuJoCo reserva datos por hilo (4 MB o más) y los entornos de neat-snn no los liberan cuando el hilo termina, porque en la evolución los hilos
// duran toda la corrida. Con hilos nuevos en cada simulación, la memoria de la app crecería sin parar.
#pragma once
#include <algorithm>
#include <condition_variable>
#include <cstdlib>
#include <deque>
#include <functional>
#include <memory>
#include <mutex>
#include <thread>

namespace evoviz {

class Workers {
public:
    static Workers& get() { static Workers* w = new Workers; return *w; }        // no se destruye: al cerrar la app los hilos terminan con el proceso
    int size() const { return n; }
    void post(std::function<void()> f) { { std::lock_guard<std::mutex> l(m); q.push_back(std::move(f)); } cv.notify_one(); }
    // Corre `f` en `k` hilos a la vez y espera a que terminen los k. No se llama desde uno de estos hilos.
    void runAll(int k, const std::function<void()>& f) {
        struct Left { std::mutex m; std::condition_variable cv; int n; }; auto left = std::make_shared<Left>(); left->n = k;
        for (int i = 0; i < k; i++) post([left, &f]() { f(); std::lock_guard<std::mutex> l(left->m); left->n--; left->cv.notify_all(); });
        std::unique_lock<std::mutex> l(left->m); left->cv.wait(l, [&]() { return left->n == 0; });
    }
private:
    Workers() {
        const unsigned hw = std::thread::hardware_concurrency(); n = hw > 1 ? static_cast<int>(hw) - 1 : 1;
        if (const char* e = std::getenv("EVOVIZ_THREADS")) n = std::max(1, std::atoi(e));
        for (int i = 0; i < n; i++) std::thread([this]() {
            for (;;) { std::function<void()> f; { std::unique_lock<std::mutex> l(m); cv.wait(l, [this]() { return !q.empty(); }); f = std::move(q.front()); q.pop_front(); } f(); }
        }).detach();
    }
    int n = 1; std::mutex m; std::condition_variable cv; std::deque<std::function<void()>> q;
};

} // namespace evoviz
