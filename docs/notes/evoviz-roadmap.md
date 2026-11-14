---
name: evoviz-roadmap
description: Futuro de la app evoviz: qué está hecho (2.0 del 2026-11-14: biblioteca, conexión SSH, pantallas nuevas) y las ideas que le gustaron al autor, en orden
metadata:
  type: project
---

# evoviz: hoja de ruta (2026-11-09)

Objetivo que fijó el autor: **ver las cosas importantes para darse cuenta de por qué algo falla**. La app es primero una
herramienta de diagnóstico y después material para la defensa y el video del paper. Detalle de uso en `evoviz/README.md`.

## Hecho (2026-11-09)

- Telemetría del controlador (`neat::g_telemetry`), sin efecto sobre la evolución (verificado bit a bit).
- Pestañas Robot (sensores y motores en vivo), Red (actividad en vivo y ráster) y Diagnóstico (alertas automáticas).
- `evoviz_diag`: el mismo diagnóstico en texto, sin pantalla (corre en xi).
- Carrera de generaciones (fantasmas en la misma pista), vista cenital, estelas y marcas de distancia.
- `evoviz_shot`: capturas de la ventana completa sin pantalla (así se probó en mullo).

Estado: la ventana se estrenó en el notebook del autor el 2026-11-09; su veredicto: **"faltan muchas mejoras"**.
Pedirle el viernes 13 nov la lista concreta de lo que vio mal y anotarla aquí antes de programar nada.

## Hecho (2026-11-14): evoviz 2.0, centro de mando

Pedido del autor: que el visualizador funcione "bien y no por medio de comandos raros desde el cluster a mi PC", con datos y
conexión dentro de la app, e interfaz "a nivel de grandes empresas de robótica" que dé información para entender cómo van las
cosas y los posibles fallos. Trabajó siempre desde el notebook. Detalle de uso y arquitectura: `evoviz/README.md`.

- **Sistema de datos**: `evoviz/tools/evoviz_pack.py` (catálogo incremental de todas las campañas + paquete liviano por
  campaña: 2.3 GB → 96 MB en la prueba de métodos de Walker) y `catalog_rules.json` (nombres legibles, fase, referencia,
  corridas esperadas). La app sube el empaquetador a la máquina y lo ejecuta por SSH; descarga con rsync, con avance y
  cancelación. Biblioteca local en `~/.local/share/evoviz`.
- **Pantallas nuevas**: Biblioteca (catálogo por fase y estudio, "Corriendo ahora"), Estudio (puntaje por brazo con IC,
  curvas, dispersión por semilla, lectura automática, tabla de corridas; variante para Optuna y para grillas de una
  condición), Estado (carga, tmux / SLURM, en curso con fin estimado, detenidas) y Máquinas (conexión, prueba, ayuda de llave).
- **Visor rehecho**: tipografía Inter + iconos, escena de estudio oscuro (piso de grilla de 1 m, sombras, robots lisos
  teñidos por brazo), rótulos y leyenda con la tipografía de la app (salen en el video), línea de tiempo con la curva
  reservada, pestañas Curvas (con percentiles de la población), Operadores (mapa por generación + éxito de cada operador),
  Robot, Red, Diagnóstico, Exportar; clic en un robot para elegirlo.
- **Vigilancia**: relee las máquinas cada 10 min y avisa cuando una campaña termina o se detiene.
- Probado sin pantalla en mullo con `evoviz_shot` (capturas en `evoviz/docs/`) y con un sustituto local de ssh
  (actualizar, descargar y abrir). La versión con ventana pasa la comprobación de sintaxis con `-Wall -Wextra`.
  **Falta estrenarla en el notebook** (conexión SSH real, HiDPI, ratón): pedirle al autor qué ve mal y anotarlo aquí.

## Pendiente, en el orden acordado

1. **Pulir lo existente** según lo que el autor vea al estrenar la versión 2.0 en el notebook (la lista del 9 nov quedó
   cubierta en lo general por el rediseño; pedirle la concreta).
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

## 2026-11-14 (tarde): carpeta propia y aspecto nuevo (2.1)

- `evoviz/` pasó a la raíz del repositorio (se compila desde `neat-snn/`; binarios en `neat-snn/build/evoviz/`).
- Pedido del autor: azul con tintes de morado, parecido a twitch.tv, más amigable y menos "diseño de IA generativa". Hecho:
  superficies planas sin bordes, rótulos sin mayúsculas, Biblioteca como grilla de
  tarjetas con miniatura (curvas reales) y barra lateral "Corriendo ahora". Cámara que sigue al mejor robot y calidad de la
  escena ajustable (Baja / Media / Alta) por el retardo en el notebook (Iris Xe).
- Segunda vuelta el mismo día: el autor pidió azul y verde, referencia Crew Dragon, letra más grande y articulaciones
  visibles. Hecho: fondo casi negro con paneles de línea fina, Barlow, anillos de avance en la cabecera de la Biblioteca,
  rótulas con eje verde en las articulaciones con motor. Idea pendiente: iluminar la rótula según la orden del motor.
- Pendiente de su respuesta: si con calidad Media o Baja ya no hay retardo; qué más ve mal. En el panel izquierdo del Visor,
  "La cámara sigue a" y "Calidad de la escena" subieron (bajo Semillas); "Vista" queda al final y a 980 px hay que desplazar.

## Descartado por ahora

- Árbol genealógico con clic (el autor: no se ve en un simulador). Posible versión futura: que los fantasmas de la carrera
  sean los ancestros reales del campeón con el operador que los produjo (depende de `lineage.csv`).

## Ideas de análisis para el paper (no son de la app)

Bifurcaciones desde un punto de control (mismo pasado, clásico vs AOS), huella de operadores por robot, calendario de
operadores trasplantado entre robots, operadores propuestos por un modelo de lenguaje con el AOS como filtro, cerebro en un
microcontrolador, lesiones de neuronas del campeón.
