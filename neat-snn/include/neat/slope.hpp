// Cambios del entorno a mitad de la evolucion (docs/metodologia-aos.md, secciones 28 y 29), fijados por sufijos del nombre del entorno
// en pendulo (mjidp), Hopper (mjhopper*) y Walker (mjwalker*). Con todos en su valor neutro los modelos y las recompensas no se tocan:
// todo lo anterior queda bit a bit identico.
//   _sl<k>  subida: piso inclinado k/10 grados (gravedad girada: avanzar es subir)
//   _gv<k>  gravedad baja: magnitud de la gravedad al k % (_gv40 = 0.4 g, como Marte)
//   _inv    motor invertido (pendulo): la accion del carro cambia de signo
//   _bk     caminar hacia atras (Hopper, Walker): el termino de avance de la recompensa cambia de signo
//           (forward_reward_weight = -1, argumento del constructor de Gymnasium v5)
#pragma once
struct mjModel_;
namespace neat {
inline double g_slope_deg = 0.0;
inline double g_gravity_scale = 1.0;
inline double g_ctrl_sign = 1.0;
inline double g_forward_sign = 1.0;
void applySlope(mjModel_* m);   // definida en mujoco_idp.cpp; aplica pendiente y gravedad al cargar el modelo
}
