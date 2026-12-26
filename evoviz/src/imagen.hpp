// evoviz: leer una figura PNG y dejarla del tamaño exacto con que se va a ver. Sin dependencias gráficas: corre en un hilo aparte (texturas.hpp).
#pragma once
#include <string>
#include <vector>

namespace evoviz {

struct Image { int w = 0, h = 0, src_w = 0, src_h = 0; std::vector<unsigned char> rgba; };      // src: el tamaño del archivo

// La reduce para que quepa en box_w × box_h conservando la proporción; nunca la agranda. Promedia áreas, con el alfa bien tratado: así el texto de una
// figura de 1890 píxeles se sigue leyendo a 700, y los bordes sobre fondo transparente quedan limpios
bool readImage(const std::string& path, int box_w, int box_h, Image& out, std::string& err);

} // namespace evoviz
