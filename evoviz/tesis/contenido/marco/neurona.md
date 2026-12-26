---
id: neurona
tipo: diagrama
orden: 20
titulo: ¿Cómo dispara cada tipo de neurona?
corto: La neurona de Izhikevich
respuesta: Con dos ecuaciones: el voltaje sube con la corriente y, al llegar a {{neu.umbral}}, dispara y vuelve abajo. Con la misma corriente, los {{neu.tipos}} que usa la tesis dan entre {{neu.regular_spiking.disparos|v}} y {{neu.fast_spiking.disparos}} en {{neu.ms}}.
estado: listo
figura: neurona
tabla: neurona
grafico:
seccion: fenotipo 2
datos: snn-simulator/src/core/neuron.cpp, snn-simulator/include/core/neuron.hpp, include/neat/config.hpp, src/operators.cpp
etiquetas: Izhikevich, neurona de pulsos, voltaje, disparo, umbral, ráfaga, resonador, tipo de neurona, corriente base
relacionados: sinapsis, controlador, controlador_parametros, op_neuron_type, op_i_offset, preg_pulsos
ver:
a_mano: 0, 1, 20, 25
---
## Pie
El modelo de neurona de Izhikevich. Arriba, sus dos ecuaciones y lo que pasa cuando dispara. Abajo, el voltaje de los {{neu.tipos|v}} tipos que puede usar una red de la tesis, con la misma corriente durante {{neu.ms}}. Cada punta es un disparo. Los tipos se diferencian sólo en los valores de a, b, c y d.

## Qué muestra
Una neurona de pulsos no entrega un número continuo. Acumula la corriente que le llega y, cuando su voltaje alcanza cierto nivel, dispara y vuelve a empezar. Lo que les pasa a las demás es ese disparo.

El modelo de Izhikevich lo describe con dos variables. Una es el voltaje, que sube con la corriente. La otra es un freno, que crece con cada disparo y lo aleja del siguiente.

Cambiando cuatro números cambia la manera de disparar. Con la misma corriente una neurona dispara de a poco y a un ritmo parejo, otra lo hace muy seguido y otra dispara en grupos. NEAT puede elegir entre {{neu.tipos}} para cada neurona oculta o de salida.

## Cómo se hizo
Los trazos se calcularon con los mismos parámetros y las mismas cuentas que usa el simulador. Cada trazo parte 20 milisegundos antes de que llegue la corriente, que es siempre la misma, {{neu.corriente}}.

Los parámetros vienen de {{ref.izhikevich2003}}. El simulador trae 25 tipos y la tesis usa {{neu.tipos|v}}. Al comenzar una corrida todas las neuronas son de disparo regular; una neurona oculta nueva recibe un tipo al azar.

Cada neurona oculta o de salida tiene además una corriente base propia, que parte en 0 y puede ir de {{neu.base.min}} a {{neu.base.max}}. Uno de los operadores la cambia.

## Se puede escribir
- Las neuronas siguen el modelo de {{ref.izhikevich2003}}: dos ecuaciones y una regla de disparo, con cuatro parámetros que fijan la forma de disparar.
- Cada red puede usar {{neu.tipos}} de neurona. Con la misma corriente, en {{neu.ms}} la de disparo regular da {{neu.regular_spiking.disparos}} y la de disparo rápido, {{neu.fast_spiking.disparos|v}}.
- El tipo y la corriente base de las neuronas ocultas y de salida también evolucionan. Los cambian dos de los {{marco.ops}}.

## No se puede escribir
- Que la red imita a un cerebro. El modelo copia formas de disparo de neuronas reales, pero aquí la red se arma para mover un robot.
- Que alguno de los tipos es mejor para controlar. No se midió por separado.
- Que las neuronas de pulsos gastan menos energía o controlan mejor que las comunes. Nada de eso se midió.

## Ojo
- El simulador avanza de a 1 milisegundo, en dos medios pasos. Es un paso grueso para los dos tipos que disparan más seguido, y por eso se ven disparejos aunque la corriente sea constante. Con un paso cien veces más fino, el de disparo rápido daría {{neu.fast_spiking.fino|v}} disparos y no {{neu.fast_spiking.disparos|v}}; el resonador, {{neu.resonator.fino|v}} y no {{neu.resonator.disparos|v}}. Es igual para todos los métodos.
- La corriente de la figura es de ejemplo. Dentro de una red cambia en cada milisegundo, con los disparos que van llegando.

## LaTeX
1. El voltaje. Sube con la corriente que llega y baja con el freno.
$$ \dfrac{dv}{dt} = 0.04\,v^2 + 5\,v + 140 - u + I $$
2. El freno. Sigue al voltaje con cierto retraso.
$$ \dfrac{du}{dt} = a\,(b\,v - u) $$
3. El disparo. Al llegar al umbral la neurona dispara, el voltaje vuelve a c y el freno sube en d.
$$ v \geq {{neu.umbral}}: \quad v \leftarrow c, \quad u \leftarrow u + d $$
4. Cómo se calcula. Cada milisegundo son dos medios pasos, primero el voltaje y después el freno.
$$ v \leftarrow v + 0.5\,(0.04\,v^2 + 5\,v + 140 - u + I) $$
$$ u \leftarrow u + 0.5\,a\,(b\,v - u) $$
