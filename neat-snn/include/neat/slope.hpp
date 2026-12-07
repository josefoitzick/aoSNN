// Subida (docs/metodologia-aos.md, seccion 28): pendiente del piso en grados, fijada por el sufijo _sl<k> del nombre del entorno
// (k = decimas de grado; _sl50 = 5.0 grados). Se implementa girando la gravedad del modelo MuJoCo: g = (-g sen a, 0, -g cos a),
// es decir, avanzar en +x es subir. Observacion, termino y recompensa quedan en el marco del piso (velocidad a lo largo de la pendiente).
// Con 0 (defecto) los modelos no se tocan: todo lo anterior es bit a bit identico.
#pragma once
struct mjModel_;
namespace neat {
inline double g_slope_deg = 0.0;
void applySlope(mjModel_* m);   // definida en mujoco_idp.cpp
}
