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
    void close();
    bool isOpen() const { return pipe != nullptr; }
    int frames = 0;
private:
    FILE* pipe = nullptr; int w = 0, h = 0;
};

bool writePng(const std::string& path, const std::vector<unsigned char>& rgb_bottom_up, int w, int h, std::string& err);

} // namespace evoviz
