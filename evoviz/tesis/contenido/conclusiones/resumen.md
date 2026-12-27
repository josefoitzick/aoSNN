---
id: resumen
tipo: texto
orden: 30
titulo: ¿Cómo se resume la tesis en una página?
corto: El resumen del informe
respuesta: En cuatro párrafos: el problema, qué se hizo, qué salió y qué no se pudo demostrar. Los números se ponen al día solos. Una frase puede cambiar cuando llegue la repetición con semillas nuevas.
estado: borrador
seccion: 34.1, 34.2, 34.4, 35.2, 35.3, 58.3, 58.5, 62.4
datos: results/azar100_examenes.csv, results/peores10_mullo.csv, results/peores10_xi_hopper.csv, results/peores10_xi_walker.csv
etiquetas: resumen, abstract, ficha
relacionados: conclusiones, idea, pregunta, cien_mezclas, peores10, regla_p10
a_mano: 3, 10
---
## Resumen
NEAT evoluciona redes neuronales cambiándolas de a poco con varios operadores. Cuánto se usa cada uno, que aquí se llama la mezcla, se decide antes de empezar. Esta tesis mide cuánto importa esa decisión, y si conviene que un método elija los operadores durante la corrida. Las redes son de neuronas de pulsos y controlan tres robots simulados: un doble péndulo, Hopper y Walker2d.

Se sortearon cien mezclas y se probaron en corridas cortas. En el doble péndulo, {{cien.idp.fracasan|v}} no llegan a la mitad de lo que da una mezcla afinada con Optuna. En los otros dos robots no le pasa a ninguna, descontada la suerte de cada corrida. Desde las 10 peores de cada robot, ahora con corridas enteras, se compararon dos métodos de selección adaptativa de operadores. El AOS sin estado (AP) premia a los operadores que dieron buenos hijos hace poco. El AOS con estado (Q-learning tabular) mira cuántas neuronas y conexiones tiene la red, y decide con una tabla que se aprende antes, en otras corridas.

El AOS sin estado saca a los tres robots de la mala mezcla sin corridas previas. El doble péndulo pasa de {{p10.idp.mala|v}} a {{p10.idp.ap}} en pie, y la mezcla afinada da {{p10.idp.optuna}}. Hopper pasa de {{p10.hopper.mala|v}} a {{p10.hopper.ap}} y Walker2d, de {{p10.walker.mala|v}} a {{p10.walker.ap}}. El AOS con estado también saca a los tres, en una primera prueba. Llega a {{p10.idp.rlqn}}, {{p10.hopper.rlqn}} y {{p10.walker.rlqn}}, después de un entrenamiento de {{gasto.idp.rlqn|v}} a {{gasto.hopper.rlqn}} por robot.

En Walker2d, en la primera prueba, el AOS con estado rinde más que el AOS sin estado, y falta repetirlo. Ahí no se demostró que rinda más que repartir los operadores parejo. En los otros dos robots no se ha demostrado que rinda más que el AOS sin estado. Tampoco se ha demostrado que mirar la red haga falta. En Hopper y en Walker2d, además, repartir parejo ya da lo que la mezcla afinada: {{p10.hopper.uniforme}} contra {{p10.hopper.optuna}} en Hopper, y en Walker2d las dos son la misma. Pero en el doble péndulo repartir parejo se queda en {{p10.idp.uniforme}}. Por eso, a quien no sabe si su mezcla es buena le conviene un AOS sin estado (AP): en su peor robot da el {{sirve.peor.ap}} de lo que da la mezcla afinada, sin nada que entrenar. El AOS con estado da el {{sirve.peor.rlqn}}, pero hay que entrenarlo antes en cada robot.

## Palabras para la ficha
NEAT, redes de neuronas de pulsos, selección adaptativa de operadores, Q-learning, control de robots simulados.

## Abstract
NEAT evolves neural networks by changing them little by little with several operators. How much each operator is used, called here the mix, is decided before the run. This thesis measures how much that decision matters, and whether it pays to let a method choose the operators during the run. The networks are made of spiking neurons and control three simulated robots: a double pendulum, Hopper and Walker2d.

One hundred random mixes were drawn and tested in short runs. In the double pendulum, {{cien.idp.fracasan|v}} of them stay below half of what a mix tuned with Optuna achieves. In the other two robots none does, once the luck of each run is discounted. From the 10 worst mixes of each robot, now with full runs, two adaptive operator selection methods were compared. The stateless one (adaptive pursuit) rewards the operators that recently produced good offspring. The state-based one (tabular Q-learning) looks at how many neurons and connections the network has, and decides with a table learned beforehand in other runs.

The stateless method takes the three robots out of the bad mix with no prior runs. The double pendulum goes from {{p10.idp.mala|v}} to {{p10.idp.ap}} upright, and the tuned mix gives {{p10.idp.optuna}}. Hopper goes from {{p10.hopper.mala|v}} to {{p10.hopper.ap}} and Walker2d from {{p10.walker.mala|v}} to {{p10.walker.ap}}. The state-based method also takes all three out, in a first test. It reaches {{p10.idp.rlqn}}, {{p10.hopper.rlqn}} and {{p10.walker.rlqn}}, after {{gasto.idp.rlqn|v}} to {{gasto.hopper.rlqn|v}} half-length training runs per robot.

In Walker2d, in the first test, the state-based method performs better than the stateless one, and this still has to be repeated. It was not shown there to perform better than an even share of the operators. In the other two robots it has not been shown that it performs better than the stateless one. Nor has it been shown that looking at the network is needed. In Hopper and Walker2d, moreover, an even share already gives what the tuned mix gives: {{p10.hopper.uniforme}} against {{p10.hopper.optuna}} in Hopper, and in Walker2d both are the same mix. In the double pendulum, however, an even share stays at {{p10.idp.uniforme}}. Someone who does not know whether their mix is good is therefore better off with the stateless method: in its worst robot it gives {{sirve.peor.ap}} of what the tuned mix gives, with nothing to train. The state-based method gives {{sirve.peor.rlqn}}, but it has to be trained beforehand in each robot.

## Keywords
NEAT, spiking neural networks, adaptive operator selection, Q-learning, simulated robot control.

## Lo que cambia cuando llegue lo que falta
- La repetición con semillas nuevas, cerca del 3 de enero: si se demostró que rinde más que el AOS sin estado.

## No se puede escribir
- Que estos métodos mejoran a NEAT, sin decir contra qué. Protegen de partir mal. Contra una buena mezcla fija no hay una ventaja demostrada.

## Ojo
- El abstract dice lo mismo que el resumen, párrafo por párrafo. Si se cambia uno, hay que cambiar el otro.
