// evoviz: los 11 operadores de NEAT con el nombre, el grupo, el color y el orden que llevan en la tesis (evoviz/docs/tesis.md, punto 7). Es la única lista
// de la app: el Estudio, el Visor y los gráficos la usan aunque el archivo que leen los llame o los agrupe de otra manera.
#pragma once
#include <algorithm>
#include <iterator>
#include <string>
#include <vector>

namespace evoviz {

struct OpInfo { const char *code, *name; int group; };
inline const OpInfo OPERATORS[] = {
    {"perturb_w", "perturbar pesos", 0},       {"reassign_w", "reasignar un peso", 0},
    {"add_conn", "agregar conexión", 1},       {"del_conn", "borrar conexión", 1},     {"toggle", "apagar o prender conexión", 1},
    {"add_node", "agregar neurona", 2},        {"del_node", "borrar neurona", 2},
    {"flip_polarity", "invertir signo", 3},
    {"neuron_type", "cambiar tipo de neurona", 4}, {"i_offset", "corriente base", 4},  {"tau", "constante de tiempo", 4}};

inline const std::vector<std::string> OP_GROUPS = {"pesos", "conexiones", "neuronas", "signo", "dinámica"};
inline const unsigned OP_GROUP_COL[] = {0xa99df6, 0xf2b93b, 0x219cb9, 0xe0578a, 0x6f9130};      // se distinguen también sin ver el rojo o el azul; al lado, su nombre

// Su lugar en la lista, o -1 si no es uno de los once
inline int opPlace(const std::string& code) {
    const std::string c = code == "flip" ? "flip_polarity" : code;
    const auto i = std::find_if(std::begin(OPERATORS), std::end(OPERATORS), [&](const OpInfo& o) { return c == o.code; });
    return i == std::end(OPERATORS) ? -1 : static_cast<int>(i - std::begin(OPERATORS));
}

// En qué orden se muestran los operadores que trae un archivo: el de la lista, y al final los que no están en ella
inline std::vector<size_t> opOrder(const std::vector<std::string>& codes) {
    std::vector<size_t> at(codes.size());
    for (size_t i = 0; i < at.size(); i++) at[i] = i;
    auto place = [&](size_t i) { const int p = opPlace(codes[i]); return p < 0 ? static_cast<int>(std::size(OPERATORS)) : p; };
    std::stable_sort(at.begin(), at.end(), [&](size_t a, size_t b) { return place(a) < place(b); });
    return at;
}

} // namespace evoviz
