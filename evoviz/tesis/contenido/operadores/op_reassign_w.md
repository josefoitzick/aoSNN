---
id: op_reassign_w
tipo: operador
orden: 61
titulo: Reasignar un peso
corto: Reasignar un peso
respuesta: Le sortea un peso nuevo a una sola conexión, entre 0 y {{opc.w_max|v}}. En las cien mezclas su efecto en el nivel no se distingue de cero en ningún robot: {{opef.idp.reassign_w}} en el doble péndulo, {{opef.hopper.reassign_w}} en Hopper y {{opef.walker.reassign_w}} en Walker2d por cada 10 de cada 100 hijos más.
estado: en_curso
llega: 27 de diciembre (Walker2d)
figura: op_reassign_w
corridas: 10 por robot con el AOS sin estado y 50 en Hopper con el AOS con estado, de 20 redes × 7500 generaciones; el nivel, de 200 medias corridas por robot
seccion: 14, 26, 27.1, 34.4, 58.3, 58.4
datos: src/operators.cpp, evoviz/tesis/datos/op_reparto.csv, results/que_empuja.csv, evoviz/tesis/datos/op_hijo.csv, results/examenes_xi.csv
etiquetas: operador, reassign_w, pesos, mutación de pesos, peso nuevo
relacionados: op_mapa, op_reparto, op_efecto, op_hijo, op_perturb_w, neat_parametros
a_mano: 0, 10, 100, 95, 1, 50, 2
---
## Pie
Reasignar un peso: sortea de nuevo el peso de una sola conexión. A la izquierda, la red de ejemplo antes y después. Arriba a la derecha, para cuántos de cada 100 hijos lo pide cada método, en promedio durante la corrida: 10 corridas por robot con el AOS sin estado y 50 en Hopper con el AOS con estado. En el doble péndulo el AOS con estado pide siempre la misma mezcla; en Walker2d está pendiente, y ahí la mezcla de Optuna es la uniforme. Abajo a la derecha, cuánto cambia el nivel del robot si lo reciben 10 de cada 100 hijos más, según las cien mezclas al azar (2 medias corridas de cada una), con su intervalo de 95 %. En negrita y con punto lleno, los que dejan fuera el cero; en gris, los otros diez operadores. Es una relación entre esas mezclas, no una prueba de este operador solo.

## Qué hace
Elige una conexión al azar y le pone un peso nuevo. Cualquier valor entre 0 y {{opc.w_max|v}} tiene la misma probabilidad. El peso anterior se pierde; el signo no cambia.

Se puede aplicar a cualquier red que tenga conexiones. Si le toca a una apagada, el hijo se comporta igual que su padre.

En el NEAT original, de {{ref.stanley2002}}, no es un operador aparte: va dentro del cambio de pesos, donde 1 de cada 10 recibe un valor nuevo.

## Qué muestra
Cambia los pesos de a uno, y por eso estropea menos que perturbarlos todos. Pierden más de un quinto de su puntaje {{oph.idp.reassign_w.pierde|v}}, {{oph.hopper.reassign_w.pierde|v}} y {{oph.walker.reassign_w.pierde|v}} de cada 100 hijos en el doble péndulo, Hopper y Walker2d. Al perturbar pesos son {{oph.idp.perturb_w.pierde|v}}, {{oph.hopper.perturb_w.pierde|v}} y {{oph.walker.perturb_w.pierde|v}}.

Ningún método lo carga. NEAT estándar lo pide para {{op.idp.estandar.reassign_w|v}} de cada 100 hijos, y el AOS sin estado (AP), para {{op.idp.ap.reassign_w|v}}, {{op.hopper.ap.reassign_w|v}} y {{op.walker.ap.reassign_w|v}} en el doble péndulo, Hopper y Walker2d.

En las cien mezclas, las que lo piden más no rinden ni más ni menos de forma distinguible. En Walker2d se probó además pedirlo tres veces menos, y tampoco hubo diferencia: {{opf.solo.walker.reassign_w.baja.razon|vic}} veces la mezcla uniforme.

## Se puede escribir
- Reasignar un peso le da un valor nuevo, entre 0 y {{opc.w_max|v}}, a una conexión elegida al azar.
- En las cien mezclas no se distingue un efecto de reasignar un peso en el nivel: {{opef.idp.reassign_w|vic}} s en el doble péndulo, {{opef.hopper.reassign_w|vic}} m en Hopper y {{opef.walker.reassign_w|vic}} m en Walker2d por cada 10 de cada 100 hijos más.

## No se puede escribir
- Que se puede sacar sin que pase nada. No distinguir un efecto no demuestra que no exista, y no se probó NEAT sin este operador.
- Que Optuna lo descartó. Le dio {{op.idp.optuna.reassign_w|v}} de cada 100 hijos en el doble péndulo y {{op.hopper.optuna.reassign_w|v}} en Hopper, pero elige las once tasas juntas.

## Ojo
- En el doble péndulo, {{oph.idp.reassign_w.igual|v}} de cada 100 hijos rinden exactamente lo mismo que su padre. El cambio cayó en una conexión apagada, o en una que no influía.
