// evoviz: escritura de mp4 (y png) por una tubería a ffmpeg. Los píxeles llegan como RGB de abajo hacia arriba (mjr_readPixels).
#pragma once
#include <cstdio>
#include <string>
#include <vector>

namespace evoviz {

class VideoWriter {
public:
    bool open(const std::string& path, int w, int h, int fps, std::string& err);
    bool write(const std::vector<unsigned char>& rgb_bottom_up);
    bool close();                                  // false si ffmpeg falló (disco lleno, carpeta sin permiso, no instalado)
    bool isOpen() const { return pipe != nullptr; }
    int frames = 0;
private:
    FILE* pipe = nullptr; int w = 0, h = 0, src_w = 0, src_h = 0; bool bad = false;      // del video y de lo que se lee de la ventana
};

bool writePng(const std::string& path, const std::vector<unsigned char>& rgb_bottom_up, int w, int h, std::string& err);

} // namespace evoviz
