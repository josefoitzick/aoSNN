---
id: sinapsis
tipo: diagrama
orden: 30
titulo: ¿Qué pasa cuando llega un disparo?
corto: La sinapsis
respuesta: Deja en la neurona que lo recibe una corriente del tamaño del peso, que se apaga sola. A los 20 ms queda {{sinap.exc.queda}} si la conexión excita y {{sinap.inh.queda}} si frena.
estado: listo
figura: sinapsis
tabla:
grafico:
seccion: fenotipo 2
datos: snn-simulator/src/core/neuron.cpp, snn-simulator/include/core/neuron.hpp, include/neat/config.hpp, src/operators.cpp
etiquetas: sinapsis, corriente, peso, constante de tiempo, excitación, inhibición, decaimiento exponencial
relacionados: neurona, controlador, controlador_parametros, op_tau, op_flip_polarity, op_perturb_w
ver:
a_mano: 0, 10, 20, 24, 100, 8.2
---
## Pie
La corriente que deja un disparo. Arriba, la fórmula. A la izquierda, un solo disparo por una conexión de peso {{sinap.peso.inicial}}, según excite o frene a la neurona que lo recibe. A la derecha, varios disparos: cada marca de abajo es uno, las áreas son la corriente que deja cada uno y la línea oscura es la suma. En el ejemplo la corriente base es 0.

## Qué muestra
Las neuronas se comunican por conexiones. Cuando una dispara, a la que recibe le llega un golpe de corriente. El tamaño del golpe es el peso de la conexión.

La corriente no desaparece de una vez. Se va apagando, rápido si la conexión excita y a la mitad de velocidad si frena. Por eso, si llegan varios disparos seguidos, se acumulan.

Eso le da a la red una memoria muy corta. Una neurona todavía siente lo que le llegó hace unos milisegundos.

## Cómo se hizo
Se dibujó la misma fórmula que usa el simulador, con los tiempos con que parte cada neurona: {{ctrl.exc}} para lo que excita y {{ctrl.inh}} para lo que frena. Cada neurona tiene sus dos tiempos, y un operador los cambia, siempre entre {{sinap.tau.min|v}} y {{sinap.tau.max}}.

El peso va de 0 a {{sinap.peso.max}} y al comienzo no pasa de {{sinap.peso.inicial}}. El signo se guarda aparte: dice si la conexión excita o frena. En la red inicial excitan {{sinap.peso.excita|v}} de cada 100, y lo mismo vale para las que pone el operador de agregar conexión. Al agregar una neurona nacen dos: la que entra a ella siempre excita, y la que sale hereda el signo de la conexión que reemplaza.

## Se puede escribir
- Cada disparo deja en la neurona que lo recibe una corriente igual al peso de la conexión, que cae de forma exponencial. Las corrientes de distintos disparos se suman.
- Al comienzo, la corriente que excita se apaga con una constante de {{ctrl.exc}} y la que frena, con una de {{ctrl.inh}}. Son parte de lo que evoluciona.
- Es una sinapsis de corriente: lo que aporta un disparo no depende del voltaje de la neurona que lo recibe.

## No se puede escribir
- «Sinapsis de conductancia». En ese modelo, que describen {{ref.brette2007}}, lo que entra depende del voltaje de la neurona que recibe. Aquí no.
- Que las conexiones aprenden mientras el robot se mueve. Los pesos cambian sólo de padre a hijo.

## Ojo
- En el programa estas variables se llaman conductancias, y hasta el 24 de diciembre los textos del proyecto lo decían así, por error. Si alguien lee el código, conviene explicarlo.
- El disparo llega un milisegundo después y ya un poco apagado: de un peso de 10 se alcanzan a sentir 8.2 si excita. La figura dibuja la curva ideal.
- No hay retardos distintos por conexión. Todos los disparos demoran lo mismo en llegar.

## LaTeX
1. La corriente que recibe una neurona. Su corriente base, más lo que dejaron los disparos que excitan, menos lo que dejaron los que frenan. De cada disparo k cuentan el peso de su conexión y el momento en que llegó.
$$ I(t) = I_0 + \sum_{\mathrm{excitan}} w_k\,e^{-(t - t_k)/\tau_e} - \sum_{\mathrm{frenan}} w_k\,e^{-(t - t_k)/\tau_f} $$
2. Cómo se calcula. Hay una suma, g, para lo que excita y otra para lo que frena. En cada milisegundo se le agregan los pesos de las conexiones que dispararon y se apaga un poco.
$$ g \leftarrow \left(g + \sum_{\mathrm{disparan}} w\right) e^{-1/\tau} $$
3. Las constantes de tiempo. Parten en {{ctrl.exc}} para lo que excita y en {{ctrl.inh}} para lo que frena.
$$ \tau_e = {{ctrl.exc|v}}\ \mathrm{ms} \qquad \tau_f = {{ctrl.inh|v}}\ \mathrm{ms} $$
