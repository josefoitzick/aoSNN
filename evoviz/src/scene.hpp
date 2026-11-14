// evoviz: escena MuJoCo con varios robots a la vez (pistas paralelas, estilo Isaac Gym) a partir de trayectorias de qpos.
// Sólo depende de MuJoCo (mjv/mjr); el contexto de render (mjr) se crea cuando ya existe un contexto OpenGL (GLFW).
#pragma once
#include <string>
#include <vector>
#include <mujoco/mujoco.h>
#include "replay.hpp"

namespace evoviz {

struct CamPreset { double dist0, zlook, elev, azim, lane; };
CamPreset camPreset(const std::string& model);
// Posición (x, y) del robot en el mundo a partir de su qpos (para seguir con la cámara y etiquetar)
void rootXY(const std::string& model, const std::vector<double>& qpos, double& x, double& y);

// Opciones de vista de un cuadro
struct SceneView {
    bool top = false;        // vista cenital (útil en Ant: se ve el desvío lateral)
    bool trails = false;     // estela del recorrido de cada robot
    bool marks = false;      // líneas de distancia en el piso
    bool joints = true;      // rótulas en las articulaciones que mueve la red
    bool follow = false;     // la cámara sigue al robot elegido
    int  focus = -1;         // robot al que sigue la cámara en x sin cambiar el encuadre de las pistas (p. ej. el mejor)
    int  selected = -1;      // robot elegido (índice en trs): lleva un marcador encima
    double lane_override = 0.0;
    double aspect = 1.6;     // ancho / alto del viewport (para encuadrar la vista cenital)
};

class Scene {
public:
    ~Scene() { freeAll(); }
    // (Re)carga el modelo si cambia y reserva n datos. `root` = carpeta neat-snn (data/mujoco/<model>). Devuelve false con error.
    bool load(const std::string& root, const std::string& model, int n_robots, std::string& err);
    // Calidad de la escena: 0 baja (sin sombras ni reflejos), 1 media (sombras), 2 alta (sombras finas y reflejos en el piso)
    void setQuality(int q);
    int quality = 1;
    void makeContext();                  // tras crear la ventana GL (o al cambiar de modelo)
    bool hasContext() const { return ctx_ok; }
    const std::string& model() const { return xml; }

    // Actualiza posturas, colores y cámara para el tiempo t (s). trs ya vienen ordenadas (pista 0 = la más cercana a y<0).
    // Cada trayectoria usa su pista `lane` si es >= 0 (varias pueden compartir pista: fantasmas) y su color `tint` si lo trae.
    void frame(const std::vector<const Trajectory*>& trs, double t, bool tint_groups, const SceneView& view);
    void frame(const std::vector<const Trajectory*>& trs, double t, bool tint_groups, double lane_override = 0.0) { SceneView v; v.lane_override = lane_override; frame(trs, t, tint_groups, v); }
    // Marcas de distancia del último cuadro (x en metros) y el borde de pista donde rotularlas
    std::vector<double> mark_x; double mark_y = 0.0;
    void render(int x, int y, int w, int h);
    void readPixels(std::vector<unsigned char>& rgb, int x, int y, int w, int h);   // RGB, de abajo hacia arriba
    bool project(const double p[3], int w, int h, float& sx, float& sy) const;      // mundo -> píxeles del viewport (y hacia abajo)
    void robotAnchor(size_t i, double out[3]) const;                                 // punto sobre el robot i para su etiqueta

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
    std::vector<double> lanes_y, anchor_x, anchor_y, anchor_z;
    double cx = 0, cdist = 0, cz = 0; bool cam_init = false;
    double fovy = 45.0;
};

} // namespace evoviz
