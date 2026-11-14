// evoviz: ejecutar un programa externo (ssh, rsync, python3) leyendo su salida línea a línea, con cancelación.
#pragma once
#include <atomic>
#include <functional>
#include <string>
#include <vector>

namespace evoviz {

// Lanza argv (sin shell) con stdout y stderr unidos. Llama a on_line por cada línea (corta en '\n' y en '\r', que es como
// rsync informa el avance). Si `cancel` pasa a true, mata al grupo de procesos. Devuelve el código de salida
// (-1 = no se pudo lanzar, -2 = cancelado). `cwd` vacío = carpeta actual.
int runProcess(const std::vector<std::string>& argv, const std::function<void(const std::string&)>& on_line,
               const std::atomic<bool>* cancel = nullptr, const std::string& cwd = "");

// Entrecomilla un argumento para pasarlo dentro de una línea de shell remota.
std::string shellQuote(const std::string& s);

} // namespace evoviz
