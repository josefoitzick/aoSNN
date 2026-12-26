#include "imagen.hpp"
#include <algorithm>
#include <cmath>
#define STB_IMAGE_IMPLEMENTATION
#define STBI_ONLY_PNG
#if defined(__GNUC__)
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wunused-function"
#pragma GCC diagnostic ignored "-Wmissing-field-initializers"
#pragma GCC diagnostic ignored "-Wsign-compare"
#endif
#include "stb_image.h"
#if defined(__GNUC__)
#pragma GCC diagnostic pop
#endif

namespace evoviz {

// Reduce cada fila de n_in a n_out muestras de 4 canales, promediando el tramo que cubre cada una. `stride`: separación entre muestras de una fila
static void shrink(const float* in, float* out, int n_in, int n_out, size_t stride_in, size_t stride_out) {
    const double k = static_cast<double>(n_in) / n_out;
    for (int i = 0; i < n_out; i++) {
        const double a = i * k, b = std::min<double>(n_in, (i + 1) * k);
        double acc[4] = {0, 0, 0, 0};
        for (int s = static_cast<int>(a); s < n_in && s < b; s++) {
            const double w = std::min<double>(s + 1, b) - std::max<double>(s, a);
            const float* p = in + static_cast<size_t>(s) * stride_in;
            for (int c = 0; c < 4; c++) acc[c] += w * p[c];
        }
        float* q = out + static_cast<size_t>(i) * stride_out;
        for (int c = 0; c < 4; c++) q[c] = static_cast<float>(acc[c] / (b - a));
    }
}

bool readImage(const std::string& path, int box_w, int box_h, Image& out, std::string& err) {
    int w = 0, h = 0, n = 0; const std::string name = path.substr(path.find_last_of('/') + 1);
    if (stbi_info(path.c_str(), &w, &h, &n) && static_cast<double>(w) * h > 60e6) {              // sin abrirla: ocuparía cientos de megas de memoria
        err = name + " es demasiado grande para mostrarla (" + std::to_string(w) + " × " + std::to_string(h) + ")"; return false;
    }
    unsigned char* raw = stbi_load(path.c_str(), &w, &h, &n, 4);
    if (!raw) { err = "El archivo " + name + " está dañado: hay que volver a dibujarlo"; return false; }
    const double k = std::min(1.0, std::min(static_cast<double>(std::max(1, box_w)) / w, static_cast<double>(std::max(1, box_h)) / h));
    out.src_w = w; out.src_h = h;
    out.w = std::max(1, static_cast<int>(std::lround(w * k))); out.h = std::max(1, static_cast<int>(std::lround(h * k)));
    const size_t row = static_cast<size_t>(w) * 4, small_row = static_cast<size_t>(out.w) * 4;
    out.rgba.resize(small_row * static_cast<size_t>(out.h));
    if (out.w == w && out.h == h) { std::copy(raw, raw + out.rgba.size(), out.rgba.begin()); stbi_image_free(raw); return true; }

    std::vector<float> line(row), mid(small_row * static_cast<size_t>(h)), col(small_row * static_cast<size_t>(out.h));
    for (int y = 0; y < h; y++) {                                   // a lo ancho, con el color multiplicado por el alfa
        const unsigned char* p = raw + static_cast<size_t>(y) * row;
        for (size_t i = 0; i < row; i += 4) {
            const float a = p[i + 3] / 255.f;
            line[i] = p[i] * a; line[i + 1] = p[i + 1] * a; line[i + 2] = p[i + 2] * a; line[i + 3] = a;
        }
        shrink(line.data(), &mid[static_cast<size_t>(y) * small_row], w, out.w, 4, 4);
    }
    stbi_image_free(raw);
    for (size_t x = 0; x < small_row; x += 4) shrink(&mid[x], &col[x], h, out.h, small_row, small_row);                    // y a lo alto
    for (size_t i = 0; i < col.size(); i += 4) {
        const float a = col[i + 3];
        for (int c = 0; c < 3; c++) out.rgba[i + c] = a > 1e-4f ? static_cast<unsigned char>(std::min(255.f, col[i + c] / a + 0.5f)) : 0;
        out.rgba[i + 3] = static_cast<unsigned char>(std::min(255.f, a * 255.f + 0.5f));
    }
    return true;
}

} // namespace evoviz
