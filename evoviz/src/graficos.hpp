// evoviz: los gráficos esenciales de la tesis (pestaña «Gráficos»), ya calculados en evoviz/numeros/graficos.json por tools/evoviz_graficos.py.
// Las piezas (filas, puntos, series, ejes) sirven también para los gráficos del Estudio: las dibuja charts.hpp. Sin dependencias gráficas.
#pragma once
#include <cmath>
#include <string>
#include <vector>
#include "json.hpp"

namespace evoviz {

// Qué robots abrir desde un gráfico: una casilla de la tabla (Estudio) o unas corridas cualesquiera (Visor)
struct GrLink { int kind = 0, path = 0, phase = 0, kase = 0, mix = 0; std::string robot, folder, env, text; std::vector<std::string> arms; bool operator!() const { return kind == 0; } };      // kind: 1 casilla, 2 corridas
struct GrDot { double v = NAN, lo = NAN, hi = NAN; unsigned color = 0xA9B4C2; int shape = 0; std::string tip; float size = 1.f, alpha = 1.f; int tag = -1; };       // shape: 0 círculo, 1 cuadrado, 2 rombo, 3 triángulo, 4 aro
struct GrPart { double v = 0; unsigned color = 0xA9B4C2; std::string text; };          // un tramo de una barra repartida (v = parte del total, 0 a 1)
struct GrRow {
    std::string name, note, value, tip; bool head = false, on = false, join = false, click = false;       // head: encabezado de grupo; on: resaltada; join: línea del primer punto al último
    double bar = NAN, tick = NAN; unsigned bar_color = 0x4F9BFF; std::vector<GrDot> dots; std::vector<GrPart> parts; GrLink link; int tag = -1;       // tick: referencia propia de la fila
};
struct GrAxis { double lo = 0, hi = 1, ref = NAN; bool log = false; std::vector<double> ticks; std::string name, unit, ref_name; unsigned ref_color = 0x4F9BFF; };          // ref: línea de referencia; azul = la mezcla afinada
struct GrSeries { std::string name; unsigned color = 0xA9B4C2; bool dashed = false; float width = 1.f; std::vector<double> x, y, lo, hi; };
struct GrKey { std::string name; unsigned color = 0xA9B4C2; int shape = 0; };      // leyenda; shape como en GrDot, más 5 línea, 6 línea de guiones, 7 barra
struct GrPoint { double x = 0, y = 0; unsigned color = 0xA9B4C2; int shape = 0; bool on = false; std::string name, tip; };
struct GrView { std::vector<int> key; std::string answer, how, type; GrAxis x, y; std::vector<GrKey> keys; std::vector<GrRow> rows; std::vector<GrSeries> series; std::vector<GrPoint> points; GrLink link; };      // type: filas | lineas | nube; how: su propio «Cómo se lee» (vacío = el del gráfico)
struct GrPick { std::string name; std::vector<std::string> options; };             // un selector (recursos, robot…)
struct Grafico {          // key: uno de los esenciales (la ruta corta)
    std::string id, section, brief, question, answer, how, source; bool key = false; std::vector<GrPick> picks; std::vector<GrView> views;
    const GrView* find(const std::vector<int>& key) const { for (auto& v : views) if (v.key == key) return &v; return nullptr; }
};
struct GrSection { std::string id, name, detail; };
struct Graficos { std::string date; std::vector<GrSection> sections; std::vector<Grafico> items; bool load(const std::string& file, std::string& err); };

} // namespace evoviz
