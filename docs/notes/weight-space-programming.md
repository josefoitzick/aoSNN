---
name: weight-space-programming
description: Idea para después de las 3 fases: un modelo de lenguaje repara o edita a mano los pesos de un campeón (sin gradientes)
metadata:
  type: project
---

# Edición razonada de pesos (para probar al FINAL, con las fases 0–2 completas)

Decisión del autor (2026-11-13): se anota y no se toca hasta tener las tres fases cerradas.

**Fuente:** https://jstranghoener.github.io/blog/robotic-weight-space-programming/ (se apoya en "Sparks of Weight-Space Programming",
Takehi et al. 2026, y en arXiv:2611.09376). Un modelo de lenguaje recibe los pesos, las trazas y las imágenes de una política ya
entrenada que falla tras un cambio del entorno, razona por qué falla y escribe pesos nuevos a mano (sin gradientes ni búsqueda
automática), con 25 rondas de 100 episodios de prueba y ~320 turnos de razonamiento. Pasa de ~0 % a 33–95 % de éxito según el caso.
Límites: repara, no entrena desde cero; sin comparación contra reentrenar o evolucionar; sólo simulación; varios modelos explotaron un
defecto de la medida de éxito.

**Dónde calza con la tesis** (sin cambiar el foco, que es la selección adaptativa de operadores):
1. Como operador del portafolio ("edición razonada", aplicada rara vez al campeón) con el AOS como filtro.
2. En el experimento del robot dañado: recuperación por evolución con AOS frente a reparación razonada del campeón (visible en evoviz).

**Piloto barato (una tarde):** tomar un campeón de Walker2d, leer su diagnóstico (`evoviz_diag --full`) y su genoma, editar pesos a
mano justificando cada cambio y evaluar con `--eval-genome` en 100 episodios nuevos contra el original. A favor: redes diminutas y
diagnóstico en texto ya disponible. En contra: neuronas de impulsos con recurrencia, más difíciles de razonar que una red ReLU.
