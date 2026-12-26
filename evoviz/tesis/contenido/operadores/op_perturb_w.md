---
id: op_perturb_w
tipo: operador
orden: 60
titulo: Perturbar pesos
corto: Perturbar pesos
respuesta: Suma un número al azar a casi todos los pesos a la vez. NEAT estándar lo pide para {{op.idp.estandar.perturb_w|v}} de cada 100 hijos. Es el que más hijos estropea, y en las cien mezclas su efecto en el nivel no se distingue de cero.
estado: en_curso
llega: 27 de diciembre (Walker2d)
figura: op_perturb_w
corridas: 10 por robot con el AOS sin estado y 50 en Hopper con el AOS con estado, de 20 redes × 7500 generaciones; el nivel, de 200 medias corridas por robot
seccion: 14, 26, 27.1, 34.1, 34.4, 58.3, 58.4, 60.5
datos: src/operators.cpp, evoviz/tesis/datos/op_reparto.csv, results/que_empuja.csv, evoviz/tesis/datos/op_hijo.csv, results/examenes_xi.csv, results/azar100_examenes.csv, evoviz/tesis/datos/op_golpe.csv
etiquetas: operador, perturb_w, pesos, mutación de pesos, tasas estándar, ajuste fino
relacionados: op_mapa, op_reparto, op_efecto, op_hijo, op_reassign_w, neat_parametros, ap_premio
a_mano: 100, 10, 95, 0, 80, 1, 20, 50, 2
---
## Pie
Perturbar pesos: suma un número al azar a casi todos los pesos. A la izquierda, la red de ejemplo antes y después. Arriba a la derecha, para cuántos de cada 100 hijos lo pide cada método, en promedio durante la corrida: 10 corridas por robot con el AOS sin estado y 50 en Hopper con el AOS con estado. En el doble péndulo el AOS con estado pide siempre la misma mezcla; en Walker2d está pendiente, y ahí la mezcla de Optuna es la uniforme. Abajo a la derecha, cuánto cambia el nivel del robot si lo reciben 10 de cada 100 hijos más, según las cien mezclas al azar (2 medias corridas de cada una), con su intervalo de 95 %. En negrita y con punto lleno, los que dejan fuera el cero; en gris, los otros diez operadores. Es una relación entre esas mezclas, no una prueba de este operador solo.

## Qué hace
Recorre todas las conexiones de la red. A cada una, con {{opc.perturb_fraction}} de probabilidad, le suma al peso un número al azar, de promedio cero y desvío {{opc.w_sigma|v}}. El peso queda siempre entre 0 y {{opc.w_max|v}}, y el signo no cambia.

Toca también las conexiones apagadas. Se puede aplicar a cualquier red que tenga conexiones.

El NEAT original, de {{ref.stanley2002}}, cambia así los pesos de 80 de cada 100 hijos. En el mismo paso, 1 de cada 10 pesos recibe un valor nuevo. Aquí eso es otro operador, reasignar un peso.

## Qué muestra
Es el que más daña a un hijo recién nacido. Pierden más de un quinto del puntaje de su padre {{oph.idp.perturb_w.pierde|v}}, {{oph.hopper.perturb_w.pierde|v}} y {{oph.walker.perturb_w.pierde|v}} de cada 100 en el doble péndulo, Hopper y Walker2d.

El premio del AOS sin estado (AP) mira justo eso: cuánto cambió el puntaje del hijo. Por eso lo deja en el mínimo, {{ap.pmin|v}} de cada 100 hijos, en los tres robots. La mezcla de Optuna también lo usa poco en el doble péndulo y en Hopper.

Que dañe al hijo no quiere decir que no le sirva al robot. En Walker2d, pedirlo tres veces menos desde el comienzo bajó el nivel de {{opf.solo.walker.base}} a {{opf.solo.walker.perturb_w.baja}}.

## Se puede escribir
- Perturbar pesos es el operador que más daña a un hijo recién nacido: pierden más de un quinto del puntaje de su padre {{oph.idp.perturb_w.pierde|v}}, {{oph.hopper.perturb_w.pierde|v}} y {{oph.walker.perturb_w.pierde|v}} de cada 100 hijos en el doble péndulo, Hopper y Walker2d.
- NEAT estándar pide perturbar pesos para {{op.idp.estandar.perturb_w|v}} de cada 100 hijos. El AOS sin estado (AP) lo baja a {{op.idp.ap.perturb_w|v}} en los tres robots.
- En Walker2d, pedirlo tres veces menos dejó el nivel en {{opf.solo.walker.perturb_w.baja.razon|vic}} veces el de la mezcla uniforme (20 semillas).

## No se puede escribir
- Que es un ajuste fino. Mueve casi todos los pesos a la vez: una red ya entrenada que lo recibe una sola vez conserva {{opf.golpe.idp.perturb_w}} de su examen en el doble péndulo, {{opf.golpe.hopper.perturb_w}} en Hopper y {{opf.golpe.walker.perturb_w}} en Walker2d.
- Que el nivel de NEAT estándar se debe a este operador. Entre esa mezcla y las otras cambian las once tasas a la vez.

## Ojo
- La prueba de Walker2d es una de {{opf.solo.todas|v}} en que se cambió una sola tasa. En {{opf.solo.firmes|v}} la diferencia deja fuera el azar, y mirando tantas alguna puede salir por suerte.
- En Walker2d, pedirlo menos recién desde la mitad de la corrida no mostró diferencia: {{opf.solo.walker.perturb_w.baja.mitad.razon|vic}} veces.
- Antes de ver ningún dato se predijo que en Walker2d las mezclas que más lo piden serían las que más rinden. No se cumplió: la correlación de rangos, que va de −1 a 1, da {{opra.walker.perturb_w|vic}}. En el doble péndulo y en Hopper sale algo a favor, {{opra.idp.perturb_w|vic}} y {{opra.hopper.perturb_w|vic}}, pero ahí no había predicción y son varios los operadores que se miraron.
