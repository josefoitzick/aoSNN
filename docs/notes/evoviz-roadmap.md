---
name: evoviz-roadmap
description: Futuro de la app evoviz: qué está hecho (5.0 del 2026-12-26: pestaña Tesis con todo lo que va en el informe; 4.0 del 22 dic: tabla de la tesis y datos en local; 3.0 del 21 dic: Explicar) y las ideas que le gustaron al autor, en orden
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

## Hecho (2026-12-21): evoviz 3.0, «Explicar»

Pedido del autor antes de la reunión del 22 dic: "da como demasiadas opciones de todo", "se ha vuelto emborrosa", "algo más ordenado",
que sirva para explicar los avances, con los colores originales de MuJoCo y como único agregado la distancia que recorren los robots.

- La app abre en **Explicar**: 4 robots × 5 preguntas (19 escenas), con la escena, un gráfico y la lectura en una frase. Las pantallas de
  trabajo quedan detrás de «Avanzado». Reproducir, repetir, velocidad, video y pantalla completa; todo con el teclado o con un control de
  presentación.
- Datos en `evoviz/historia/` (viajan con el repositorio, no usa red): `tools/evoviz_historia.py` lee los exámenes por ssh, elige las
  corridas por regla, calcula las razones y escribe los textos; `evoviz_historia` repite los 100 episodios del examen de cada robot y
  guarda el que se muestra. (Corregido el 22 dic: las corridas de mullo se repiten idénticas sólo con la red completa, `campeon.txt`; con
  `best_genome.txt`, que está redondeado, no, y algunas de xi difieren un poco por el procesador.)
- Colores y luces del modelo de MuJoCo, sin tinte por brazo; piso con regla en metros y rótulo por robot.
- `evoviz --probar`: autoprueba con la ventana real (60 cuadros por segundo en el notebook). Encontró que el video salía inclinado con
  alturas impares: corregido en `video.cpp`.
- En Ant los «metros» de los exámenes son el puntaje dividido por 20: descuentan el gasto de los motores (6 a 9 m menos que la distancia
  recorrida). En Hopper y Walker puntaje y distancia coinciden.
- Revisión final (21 dic, noche): teclas sin repetición, el `+` del teclado latinoamericano, pantalla completa que no se minimiza al hacer
  clic en otra ventana, aviso cuando una grabación se corta o falla y videos que nunca se pisan. Falta probar a mano: pantalla completa en
  un proyector y la tecla `+`.
- Pregunta 5 corregida (22 dic, lo notó el autor): el AOS sin estado era MW, el que corrió junto al crítico; ahora es AP, el definitivo, con el
  aviso de que usó otras semillas y otro cluster. Los intervalos de «con estado vs AP» se remuestrean sin pares (`razon_sin_pares`).
- Al terminar las corridas de Ant (~24 dic): volver a correr los dos programas para completar sus escenas.

## Hecho (2026-12-22): evoviz 4.0, la tesis entera en local

Pedidos del autor la noche antes de la reunión: que Explicar sea una pestaña más y no tape las demás; que la Biblioteca sirva para mirar los
resultados por camino, fase, caso y robot, no para vigilar corridas; que cada casilla tenga su propio estudio, con las redes reales; todos los
datos en el notebook y ordenados; los gráficos importantes de la tesis, fáciles de digerir; icono nuevo.

- **Cinco pestañas siempre a la vista**: Explicar, Gráficos, Biblioteca, Estudio y Visor. El catálogo de los clusters quedó en `--avanzado`; sin esa
  opción la app no se conecta a nada.
- **Datos**: `/home/jose/Escritorio/aoSNN/datos_tesis` (fuera del repositorio) tiene las 32 600 corridas terminadas de xi y mullo con la red final, el
  examen, las curvas y los operadores: 2 GB. `tabla/` las ordena por camino, fase, caso y robot; `indice.csv` tiene una fila por corrida.
  Se actualiza con `python3 evoviz/tools/evoviz_datos.py`. El linaje y los puntos de control siguen sólo en los clusters.
- **Biblioteca**: la tabla camino × caso × fase × robot, con la media, la razón contra la mezcla afinada de su tanda y si la diferencia es clara; al lado,
  las 40 campañas en 9 secciones, con el nombre de cada brazo en palabras, qué se probó y qué mostró. Las frases de resultado salen de
  `tools/evoviz_resultados.py`, que comprueba cada afirmación contra las corridas y avisa «REVISAR» si deja de ser cierta.
- **Estudio**: una casilla por dentro, con sus robots (el examen de cada corrida repetido aquí con la red real), el examen, el aprendizaje, los
  operadores y la red con sus disparos.
- **Gráficos**: 18, ordenados por fase; 9 son los esenciales. Las respuestas salen de los datos.
- **Colores por tipo de método en toda la app**: gris mezcla fija, azul afinada, naranjo AOS sin estado, verde AOS con estado. Nunca «AOS» a secas.
- **Escena**: desde cinco péndulos van en varias filas, para que se vean grandes (`Scene::frame`).
- **Prueba de resistencia**: `evoviz_shot --mono` hace miles de clics y teclas al azar, también con revisión de memoria (compilar aparte con
  `-fsanitize=address,undefined`). Encontró que cada simulación dejaba 4 MB por hilo sin liberar: los entornos de `neat-snn` guardan sus datos de
  MuJoCo por hilo. La app ahora reutiliza un grupo fijo de hilos (`src/workers.hpp`); el simulador de la tesis no se tocó.
- **Icono**: el Ant de MuJoCo en metal líquido, dibujado por un programa propio (`assets/icon/fuente/`); el anterior quedó en `assets/icon/anterior/`.

## Hecho (2026-12-26): evoviz 5.0, la tesis lista para escribirse

Pedido del autor (25 dic, 19:26): «practicamente quiero que mejores la app y que practicamente sea un repositorio vivo de elementos necesarios cuando escriba el informe final»,
con gráficos de lo consolidado, gráficos de operadores, más accesible y con un diseño unificado.

- **Pestaña Tesis**, la que se abre primero: los ocho capítulos del informe, los 11 operadores, 25 preguntas de defensa, el glosario y las referencias. Cada elemento tiene su figura en
  papel y en pantalla, el pie, la tabla (Word, LaTeX, Excel, Markdown), qué se puede escribir, qué no, con qué tener cuidado y de dónde sale. Se marca lo que ya se usó y se dejan notas.
- **Los números están vivos**: `evoviz/tools/tesis/` los calcula desde los archivos de resultados y los pone en figuras, tablas y textos. `revisa.py` avisa si un número está escrito a
  mano, si se dice «AOS» a secas o si una cita no existe; `banco.py --comprobar` rehace los de control desde los datos crudos. El contrato está en `evoviz/docs/tesis.md`.
- **Tres pestañas en vez de cinco**: Tesis, Explicar y Corridas (Tabla, Campañas, Estudio, Visor). Los gráficos con opciones de la 4.0 se abren desde su ficha, con «Explorar los datos».
- **Se numera como el informe**: «Figura 6.4» y «Tabla 6.2», cada una en su cuenta.
- **Buscar** (`/`), presentar una figura a pantalla completa, tema claro y oscuro, tamaño de la letra.
- **Explicar**: la pregunta 5 es ahora «Las 10 peores mezclas», con el Q-learning tabular. La anterior mostraba el modelo de árboles, que el autor dejó de lado el 23 de diciembre.
- **Probada en una ventana** (en una pantalla virtual, 26 dic, 01:49): `--probar` termina con «Todo bien»; copiar el pie, el texto y la tabla en sus tres formatos, abrir los archivos, las notas,
  la pantalla completa y el cierre funcionan. Quieta casi no gasta: dibuja 4 veces por segundo y despierta con el ratón o el teclado.

- **Llevarse un capítulo entero** (26 dic, 05:34): `informe_tesis/word/` trae un documento de Word por capítulo y la tesis completa, con títulos, texto, figuras, tablas, fórmulas y referencias; `tesis_overleaf.zip`,
  lo mismo en LaTeX. Un documento en el que el autor escribió no se borra nunca: el nuevo queda al lado, con «(nuevo)» en el nombre. Se comprobaron contra el esquema oficial de Word, con LibreOffice y con pdfLaTeX;
  no se abrieron en Word, en Google Docs ni en Overleaf de verdad. En el notebook del autor no hay programa para Word: el botón abre la carpeta y dice qué subir.
- **«Cambió después de que lo usaste»**: al copiar algo o marcarlo como usado, la app guarda cómo era. Si después cambia, lo dice en Inicio y en la ficha, con el antes y el ahora. Se guarda en
  `evoviz/tesis/mis_usos.json`; las notas, en `mis_notas.json`. Los dos se suben con el repositorio, así que sirven de respaldo.

Lo que queda para después, sin urgencia:

- Los videos de los robots como elementos de la tesis, para el anexo o la defensa.

## Pendiente, en el orden acordado

1. **Pulir la 4.0** según lo que el autor vea al usarla (pedirle la lista concreta). Al terminar Ant (~24–25 dic): los cuatro comandos de
   «Los datos» del README completan sus casillas, sus gráficos y sus escenas.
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
