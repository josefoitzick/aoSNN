---
name: evoviz-roadmap
description: Futuro de la app evoviz: qué está hecho al 2026-11-09 y las ideas que le gustaron al autor, en orden
metadata:
  type: project
---

# evoviz: hoja de ruta (2026-11-09)

Objetivo que fijó el autor: **ver las cosas importantes para darse cuenta de por qué algo falla**. La app es primero una
herramienta de diagnóstico y después material para la defensa y el video del paper. Detalle de uso en `neat-snn/evoviz/README.md`.

## Hecho (2026-11-09)

- Telemetría del controlador (`neat::g_telemetry`), sin efecto sobre la evolución (verificado bit a bit).
- Pestañas Robot (sensores y motores en vivo), Red (actividad en vivo y ráster) y Diagnóstico (alertas automáticas).
- `evoviz_diag`: el mismo diagnóstico en texto, sin pantalla (corre en xi).
- Carrera de generaciones (fantasmas en la misma pista), vista cenital, estelas y marcas de distancia.
- `evoviz_shot`: capturas de la ventana completa sin pantalla (así se probó en mullo).

Estado: la ventana se estrenó en el notebook del autor el 2026-11-09; su veredicto: **"faltan muchas mejoras"**.
Pedirle el viernes 13 nov la lista concreta de lo que vio mal y anotarla aquí antes de programar nada.

## Pendiente, en el orden acordado

1. **Pulir lo existente** según la lista del autor (cámara, legibilidad, etiquetas, lo que haya notado en el notebook).
2. **Carrera de generaciones con campañas reales**: las fases 1 y 2 deben lanzarse con `--checkpoint-every 50 --keep-checkpoints`
   (la grilla P0 sólo guarda al campeón final). En Hopper y Walker2d pista recta; en Ant vista cenital con la estela de cada
   generación en su color (idea del autor: "un radio según el avance").
3. **Panel del robot más completo**: contacto de los pies, descomposición de la recompensa (avance, costo de control),
   información propia de la SNN por neurona (tipo, tasa, potencial).
4. **Caja de arena**: empujar al robot con el ratón, cambiar piso (roce) y gravedad, apagar una pata. Requiere simular en
   vivo con la red en el lazo en vez de repetir trayectorias grabadas (cambio de arquitectura).
5. **Pista de etapas** (capítulo de demostración después de la fase 2, no reemplaza a los 4 robots estándar): pista recta con
   tramos de dificultad creciente (normal, resbaloso, subida, lomos, mezcla), fitness = metros. Fabrica la "escalera larga sin
   techo" donde el AOS ha ganado. Primero sonda con NEAT clásico para calibrar tramos; 40 pares sólo si hay progreso y dispersión.
6. **Daño a mitad de la evolución** (idea del autor: el robot pierde una pierna): evolucionar sano, apagar una pata, seguir
   evolucionando y medir generaciones hasta recuperar. Es el experimento donde la adaptación de tasas del AOS tiene un mecanismo
   para ganar; evaluar al campeón ya evolucionado en piso raro mide robustez, no al AOS.
7. Para la defensa: modo director (video con cortes y títulos), humano contra bandido (mover las tasas a mano), evolución en
   directo del péndulo, olimpiadas de campeones en terrenos no vistos.

## Descartado por ahora

- Árbol genealógico con clic (el autor: no se ve en un simulador). Posible versión futura: que los fantasmas de la carrera
  sean los ancestros reales del campeón con el operador que los produjo (depende de `lineage.csv`).

## Ideas de análisis para el paper (no son de la app)

Bifurcaciones desde un punto de control (mismo pasado, clásico vs AOS), huella de operadores por robot, calendario de
operadores trasplantado entre robots, operadores propuestos por un modelo de lenguaje con el AOS como filtro, cerebro en un
microcontrolador, lesiones de neuronas del campeón.
