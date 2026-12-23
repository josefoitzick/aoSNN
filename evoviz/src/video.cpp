#include "video.hpp"
#include <cstdlib>

namespace evoviz {

static std::string q(const std::string& s) { std::string o = "'"; for (char c : s) if (c == '\'') o += "'\\''"; else o += c; return o + "'"; }      // para el intérprete de comandos

bool VideoWriter::open(const std::string& path, int w_, int h_, int fps, std::string& err) {
    close();
    src_w = w_; src_h = h_; w = w_ & ~1; h = h_ & ~1;   // yuv420p necesita dimensiones pares
    if (w <= 0 || h <= 0) { err = "tamaño inválido"; return false; }
    std::string cmd = "ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s " + std::to_string(w) + "x" + std::to_string(h) +
                      " -r " + std::to_string(fps) + " -i - -vf vflip -c:v libx264 -pix_fmt yuv420p -crf 18 -movflags +faststart " + q(path);
    pipe = popen(cmd.c_str(), "w");
    if (!pipe) { err = "no se pudo lanzar ffmpeg (¿instalado?)"; return false; }
    frames = 0; bad = false;
    return true;
}

bool VideoWriter::write(const std::vector<unsigned char>& rgb) {
    if (!pipe) return false;
    if (rgb.size() != static_cast<size_t>(src_w) * src_h * 3) return false;      // cambió el tamaño de la ventana
    for (int y = 0; y < h; y++)                                                  // fila a fila: con tamaño impar se recorta la última columna o fila
        if (std::fwrite(rgb.data() + static_cast<size_t>(y) * src_w * 3, 1, static_cast<size_t>(w) * 3, pipe) != static_cast<size_t>(w) * 3) { bad = true; return false; }
    frames++;
    return true;
}

bool VideoWriter::close() {
    if (pipe) { if (pclose(pipe) != 0 && frames > 0) bad = true; pipe = nullptr; }        // sin ningún cuadro ffmpeg siempre protesta
    return !bad;
}

bool writePng(const std::string& path, const std::vector<unsigned char>& rgb, int w, int h, std::string& err) {
    std::string cmd = "ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s " + std::to_string(w) + "x" + std::to_string(h) +
                      " -i - -vf vflip -frames:v 1 " + q(path);
    FILE* p = popen(cmd.c_str(), "w");
    if (!p) { err = "no se pudo lanzar ffmpeg"; return false; }
    std::fwrite(rgb.data(), 1, rgb.size(), p);
    if (pclose(p) != 0) { err = "No se pudo guardar la captura. Revisar que ffmpeg esté instalado y que exista la carpeta: " + path; return false; }
    return true;
}

} // namespace evoviz
