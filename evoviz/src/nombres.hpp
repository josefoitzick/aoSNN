// evoviz: lo que se corrige al leer los archivos de números de noviembre y diciembre, en un solo lugar, para que toda la app hable como la tesis.
//   - Llaman «AOS con estado», a secas, a un modelo de árboles entrenado antes. El AOS con estado de la tesis es hoy el Q-learning tabular.
//   - Nombran distinto tres operadores (los once, en operadores.hpp).
//   - Entre las 37 variantes de AOS sin estado no dicen cuál es la de la tesis.
//   - Pintan ese modelo con el verde que hoy es del Q-learning, y los grupos de operadores con otros cinco colores.
//   - Traen unas pocas frases que hoy se dicen de otra forma (rephrase).
#pragma once
#include <cctype>
#include <map>
#include <string>

namespace evoviz {

inline std::string swapAll(std::string s, const std::string& from, const std::string& to) {
    for (size_t p = s.find(from); p != std::string::npos; p = s.find(from, p + to.size())) s.replace(p, from.size(), to);
    return s;
}

inline const char* const OLDER_NOTE = "Es una versión anterior: el AOS con estado de la tesis es hoy el Q-learning tabular.";

// «AOS con estado» -> «AOS con estado (versión anterior)»; si ya venía algo entre paréntesis, lo comparte. No toca lo que ya está aclarado
inline std::string markOlder(std::string s) {
    static const std::string who = "AOS con estado", tag = "versión anterior";
    for (size_t p = s.find(who); p != std::string::npos; p = s.find(who, p)) {
        p += who.size();
        if (s.compare(p, 2, " (") != 0) { s.insert(p, " (" + tag + ")"); p += tag.size() + 3; continue; }
        p += 2;
        bool clear = false;
        for (const char* known : {"versión anterior", "anterior", "Q-learning"}) clear |= s.compare(p, std::string(known).size(), known) == 0;
        if (!clear) s.insert(p, tag + ", ");
    }
    return s;
}
// La forma corta, para rótulos angostos: «AOS con estado (anterior)»
inline std::string shortOlder(std::string s) { return swapAll(std::move(s), "(versión anterior", "(anterior"); }
inline bool isOlder(const std::string& s) { return s.find("(versión anterior") != std::string::npos || s.find("(anterior") != std::string::npos; }

inline std::string renameOps(std::string s) {
    static const std::pair<std::string, std::string> R[] = {
        {"activar/desactivar", "apagar o prender conexión"}, {"Activar/desactivar", "Apagar o prender conexión"}, {"cambiar tipo", "cambiar tipo de neurona"},
        {"Cambiar tipo", "Cambiar tipo de neurona"},         {"constante tau", "constante de tiempo"},            {"Constante tau", "Constante de tiempo"}};
    for (auto& [from, to] : R)
        for (size_t p = s.find(from); p != std::string::npos; p = s.find(from, p + to.size()))
            if (s.compare(p, to.size(), to) != 0) s.replace(p, from.size(), to);                    // puede que ya venga con el nombre de hoy
    return s;
}

// El AOS sin estado de la tesis, entre las variantes de AP que se probaron
inline const char* const THESIS_AP = "AP, el de la tesis (crédito rango y linaje, β 0.8)";
inline std::string markThesisAp(std::string s) { return swapAll(std::move(s), "AP, crédito rango y linaje, β 0.8", THESIS_AP); }

// Los colores entre comillas, «#rrggbb» o «rrggbb». Si el archivo ya trae al Q-learning tabular, su verde se respeta
inline std::string recolor(std::string s) {
    static const std::map<std::string, std::string> to = {
        {"2fdc9b", "6fa38d"}, {"218a66", "4e7266"}, {"1a654e", "3b574f"},                            // el modelo de árboles, y sus dos tonos apagados
        {"9085e9", "a99df6"}, {"c98500", "f2b93b"}, {"1e9db0", "219cb9"}, {"d55181", "e0578a"}, {"7f9c2e", "6f9130"}};
    const bool today = s.find("Q-learning tabular") != std::string::npos;
    for (size_t p = s.find('"'); p != std::string::npos; p = s.find('"', p + 1)) {
        const size_t b = p + (s.compare(p + 1, 1, "#") == 0 ? 2 : 1);
        if (b + 6 >= s.size() || s[b + 6] != '"') continue;
        std::string c = s.substr(b, 6);
        for (char& x : c) x = static_cast<char>(std::tolower(static_cast<unsigned char>(x)));
        const auto i = to.find(c);
        if (i != to.end() && !(today && c == "2fdc9b")) s.replace(b, 6, i->second);
    }
    return s;
}

// Frases sueltas: un nombre que con «versión anterior» quedaba larguísimo, dos títulos con «AOS» a secas y un color que cambia con el tema
inline std::string rephrase(std::string s) {
    static const std::pair<std::string, std::string> R[] = {
        {"AOS con estado entrenado antes (crítico)", "AOS con estado (versión anterior, entrenada antes)"},
        {"¿Algún AOS supera a la mezcla afinada?", "¿Algún AOS, con o sin estado, supera a la mezcla afinada?"},
        {"¿Algún AOS supera a la afinada?", "¿Quién supera a la afinada?"},
        {"El cuadrado blanco es", "El cuadrado es"}};
    for (auto& [from, to] : R) s = swapAll(std::move(s), from, to);
    return s;
}

// El texto de uno de esos archivos, corregido
inline std::string asInThesis(std::string s) { return recolor(markThesisAp(renameOps(markOlder(rephrase(std::move(s)))))); }

} // namespace evoviz
