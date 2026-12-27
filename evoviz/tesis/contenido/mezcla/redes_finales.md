---
id: redes_finales
tipo: figura
orden: 130
titulo: ¿Qué red entrega cada método?
corto: Las redes, dibujadas
respuesta: En el doble péndulo la red parte con 20 neuronas y 36 conexiones. La mezcla mala la deja con {{redfin.mala.conexiones}} y NEAT estándar la lleva a {{redfin.estandar.neuronas}}. Con Optuna, con el AOS sin estado y con el AOS con estado queda una red chica y bien conectada.
estado: en_curso
llega: 29 de diciembre (las tasas estándar en Walker2d, sólo en la tabla)
figura: redes_finales
tabla: redes_finales
grafico:
corridas: una red por método en la figura; en la tabla, 50 corridas por método desde las 10 peores mezclas y 40 en las dos líneas de referencia
seccion: 60, 60.2, 60.5, 60.7
datos: evoviz/tesis/datos/redes_finales.json, evoviz/tesis/datos/redes_medidas.csv, results/red_final_peores10.csv, results/red_final_campanas_viejas.csv, results/red_final_peores10_xi.csv
etiquetas: red, neuronas, conexiones, red llena, red sana, sensores, AP, Q-learning, Optuna
relacionados: peores10, sensores_perdidos, tres_sensores, tamano_causa, controlador
ver:
a_mano: 3, 10, 18, 20, 29, 32, 36, 100, 7500
---
## Pie
Una red del doble péndulo por método, tal como la entregó su corrida. A la izquierda, las 18 entradas, dos por sensor; a la derecha, las dos neuronas del motor; al medio, las ocultas. El grosor de cada línea es el peso de la conexión, salvo en la red de NEAT estándar, que tiene demasiadas. En rojo, las entradas que no llegan al motor por ningún camino. Debajo, los segundos en pie de esa red y el promedio de su método.

## Qué muestra
Todas las corridas parten de la misma forma: 20 neuronas y 36 conexiones, con cada entrada unida a las dos neuronas del motor. Lo que se ve es en qué la convirtió cada método.

La mezcla mala borró conexiones hasta dejar {{redfin.mala.conexiones|v}}, y {{redfin.mala.sueltas|v}} de las 18 entradas ya no llegan al motor. NEAT estándar hizo lo contrario y terminó con {{redfin.estandar.neuronas}}. La uniforme queda entre medio: pocas neuronas, pero con {{redfin.uniforme.sueltas}} sueltas.

La mezcla de Optuna, el AOS sin estado (AP) y el AOS con estado (Q-learning tabular) entregan redes parecidas entre sí: de {{redfin.ap.neuronas|v}} a {{redfin.rlqn.neuronas}}, con casi todas las entradas conectadas.

## Cómo se hizo
Nadie eligió las redes a ojo. De las corridas de cada método se dibuja la más típica: la que queda más cerca de la mitad de la lista en neuronas, conexiones, entradas sueltas y segundos en pie a la vez.

La tabla mira además con qué población termina la corrida. A una población le falta un sensor si más de la mitad de sus redes perdió alguno de los que no tienen reemplazo. Está llena si los conserva y pasa de 32 neuronas ocultas. Si no, está sana.

Cada corrida va a un solo grupo. La uniforme del doble péndulo pasa de 32 ocultas en {{ap10.idp.uniforme.llenas}} corridas, pero casi siempre perdió además un sensor, y aquí se cuenta por eso.

## Se puede escribir
- En el doble péndulo, partiendo de las 10 peores mezclas, el AOS sin estado (AP) entrega redes de {{redfin.idp.ap.neuronas}} y {{redfin.idp.ap.conexiones}}, y el AOS con estado, de {{redfin.idp.rlqn.neuronas|v}} y {{redfin.idp.rlqn.conexiones|v}} (medianas). Las de la mezcla mala quedan con {{redfin.idp.mala.conexiones}}.
- En el doble péndulo terminan con una población sana {{redfin.idp.ap.sana|v}} de cada 100 corridas con el AOS sin estado (AP) y {{redfin.idp.rlqn.sana|v}} con el AOS con estado (Q-learning tabular). Con la mezcla uniforme son {{redfin.idp.uniforme.sana|v}}.
- En Hopper y en Walker2d la mezcla uniforme ya deja sanas {{redfin.hopper.uniforme.sana|v}} y {{redfin.walker.uniforme.sana|v}} de cada 100 corridas. El AOS con estado deja sanas {{redfin.hopper.rlqn.sana|v}} y {{redfin.walker.rlqn.sana|v}}; el AOS sin estado, {{redfin.hopper.ap.sana|v}} y {{redfin.walker.ap.sana|v}}.

## No se puede escribir
- Que un método rinde más porque deja la red sana. Las dos cosas van juntas; una red que no aprende también puede quedar dañada.
- Que éstas son las mejores redes de cada método. Son las típicas.
- Que el AOS con estado deja mejores redes que el AOS sin estado. La comparación entre los dos espera la confirmación con semillas nuevas, cerca del 3 de enero.
- Nada sobre NEAT estándar en Walker2d hasta el 29 de diciembre.

## Ojo
- La red que se entrega es la mejor de toda la corrida, no la última. Por eso la de la uniforme se ve chica: es de la generación {{redfin.uniforme.generacion}} de 7500, y la población siguió creciendo después.
- Una red llena no siempre fracasa. NEAT estándar llena la suya y aun así queda en {{p10.idp.estandar}}. Casi siempre conserva las tres señales sin reemplazo: {{tresen.estandar.conservan}} redes.
- Tener la red sana no es todo. Entre las corridas de Hopper que terminan sanas, el AOS sin estado (AP) avanza {{redfin.hopper.ap.entre_sanas}} {{redfin.hopper.ap.entre_sanas|ic}} y la uniforme, {{redfin.hopper.uniforme.entre_sanas}} {{redfin.hopper.uniforme.entre_sanas|ic}}.
- Qué es una red sana no se fijó antes de mirar. Los sensores que se cuentan y el corte de 32 neuronas salieron de corridas anteriores. Que en el doble péndulo sean tres señales y no cuatro se decidió mirando también las corridas de la tabla.
- En {{redfin.viejas.corridas}} anteriores, de noviembre y diciembre, el orden es el que se esperaba en los tres robots. En el doble péndulo las sanas dan {{redfin.viejas.idp.sana}}; las llenas, {{redfin.viejas.idp.llena}}, y las que perdieron un sensor, {{redfin.viejas.idp.falta}}. No es una prueba aparte, porque de esas mismas corridas salió la definición. Y en una de las dos tandas, la relación entre cuántas redes sanas deja un método y cuánto rinde salió más débil de lo que se esperaba.
- Los números del AOS con estado son de la primera prueba, sin repetir todavía con semillas nuevas.
