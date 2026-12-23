// evoviz: escena MuJoCo con varios robots a la vez a partir de trayectorias de qpos.
// Aspecto: el original de cada modelo (colores, texturas, cielo y luces del XML de Gymnasium, sin retocar). Lo único que se agrega es
// la regla de distancia en el piso. Los robots que avanzan van en pistas paralelas; los péndulos, uno al lado del otro, y desde cinco en varias
// filas, para que se vean grandes.
// Sólo depende de MuJoCo (mjv/mjr); el contexto de render (mjr) se crea cuando ya existe un contexto OpenGL (GLFW o EGL).
#pragma once
#include <string>
#include <vector>
#include <mujoco/mujoco.h>
#include "replay.hpp"

namespace evoviz {

// Cámara por robot: distancia mínima, altura a la que mira, elevación, azimut, separación entre pistas y tramo máximo que encuadra tras el líder (m)
struct CamPreset { double dist0, zlook, elev, azim, lane, span; };
CamPreset camPreset(const std::string& model);
bool isPendulum(const std::string& model);
bool isLocomotion(const std::string& model);
// Posición (x, y) del robot en el mundo a partir de su qpos (para seguir con la cámara y etiquetar)
void rootXY(const std::string& model, const std::vector<double>& qpos, double& x, double& y);
// Postura en el instante t, interpolada entre dos decisiones (el péndulo y Ant deciden cada 50 ms: sin esto se ven a saltos)
void poseAt(const Trajectory& tr, double t, std::vector<double>& q);

// Opciones de vista de un cuadro
struct SceneView {
    bool top = false;        // vista cenital (útil en Ant: se ve el desvío lateral)
    bool marks = true;       // regla de distancia en el piso
    bool follow = false;     // la cámara sigue de cerca al robot elegido
    int  selected = -1;      // robot elegido (índice en trs)
    double lane_override = 0.0;
    double aspect = 1.6;     // ancho / alto del viewport
};

class Scene {
public:
    ~Scene() { freeAll(); }
    // (Re)carga el modelo si cambia y reserva n datos. `root` = carpeta neat-snn (data/mujoco/<model>). Devuelve false con error.
    bool load(const std::string& root, const std::string& model, int n_robots, std::string& err);
    // Calidad: 2 = la de MuJoCo (sombras y reflejos), 1 = sin reflejos, 0 = sin sombras ni reflejos
    void setQuality(int q) { quality = q < 0 ? 0 : q > 2 ? 2 : q; }
    int quality = 2;
    void makeContext();                  // tras crear la ventana GL (o al cambiar de modelo)
    bool hasContext() const { return ctx_ok; }
    const std::string& model() const { return xml; }
    void snapCamera() { cam_init = false; }      // el próximo cuadro coloca la cámara sin transición

    // Actualiza posturas y cámara para el tiempo t (s). trs ya vienen ordenadas (pista 0 = la más cercana a la cámara).
    // Cada trayectoria usa su pista `lane` si es >= 0 (varias pueden compartir pista).
    void frame(const std::vector<const Trajectory*>& trs, double t, const SceneView& view);
    // Marcas de distancia del último cuadro (x en metros) y el borde de pista donde rotularlas
    std::vector<double> mark_x; double mark_y = 0.0, mark_end = 0.0;      // y del borde cercano (donde van los números) y del lejano
    void render(int x, int y, int w, int h);
    void readPixels(std::vector<unsigned char>& rgb, int x, int y, int w, int h);   // RGB, de abajo hacia arriba
    bool project(const double p[3], int w, int h, float& sx, float& sy) const;      // mundo -> píxeles del viewport (y hacia abajo)
    void robotAnchor(size_t i, double out[3]) const;                                 // punto sobre el robot i para su etiqueta
    void robotMiddle(size_t i, double out[3]) const;                                 // punto en medio del robot i (para elegirlo con un clic)
    bool robotBox(size_t i, int w, int h, float box[4], float tip[2]) const;         // rectángulo que ocupa el robot i en el viewport (x0, y0, x1, y1) y su punto más alto

    const mjrContext& context() const { return con; }
    mjvCamera cam;
    double user_zoom = 1.0;              // multiplicador de distancia (rueda del ratón)
    double user_azim = 0.0, user_elev = 0.0;   // desplazamientos de órbita (arrastre)

private:
    void freeAll();
    mjModel* m = nullptr;
    std::vector<mjData*> datas;
    mjvScene scn{}; mjvOption opt{}; mjvPerturb pert{}; mjrContext con{};
    bool scn_ok = false, ctx_ok = false;
    std::string xml;
    std::vector<double> lanes_x, lanes_y, lanes_z, anchor_x, anchor_y, anchor_z;
    double cx = 0, cdist = 0, cy = 0, cz = 0; bool cam_init = false;
    double fovy = 45.0;
};

} // namespace evoviz
