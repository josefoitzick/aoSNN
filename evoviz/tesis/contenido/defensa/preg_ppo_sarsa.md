---
id: preg_ppo_sarsa
tipo: pregunta
orden: 10
titulo: ¿Probaste PPO o SARSA?
corto: PPO y SARSA
respuesta: Se empezaron y no se terminaron. Cada uno corrió una tanda de entrenamiento en el doble péndulo, y el 24 de diciembre se retiraron para dejarle las máquinas al Q-learning. Nunca llegaron a las 10 peores mezclas, así que no se sabe cuál de los tres rinde más.
estado: listo
tabla: antes_q
seccion: 56, 57.1
etiquetas: PPO, SARSA, aprendizaje por refuerzo, Q-learning
relacionados: qlearning, familias, antes_q, ap_senal, futuro
a_mano: 24, 75, 10
---
## Si preguntan más
- El Q-learning tabular quedó como el principal antes de correr ninguno de los tres. Su tabla se puede leer y explicar casilla por casilla.
- Un método con más cosas que aprender necesita más corridas, y la señal ya es débil: con lo que sube el robot en 75 generaciones, distinguir al mejor operador del peor pide al menos {{apsenal.idp.corridas}} en el doble péndulo, {{apsenal.hopper.corridas|v}} en Hopper y {{apsenal.walker.corridas|v}} en Walker2d.
- Sí se probó otro Q-learning, que aprende dentro de la misma corrida con el premio de AP. En el doble péndulo da {{def.idp.ql}}, y AP, {{p10.idp.ap}}.

## No se puede escribir
- Que PPO y SARSA no funcionan aquí.
- Que se compararon los tres y ganó el Q-learning.

## Ojo
- En esa única tanda SARSA dio {{def.tanda.sarsa}}, PPO {{def.tanda.ppo}} y la primera versión del Q-learning {{def.tanda.corto}}. Son corridas para aprender, con una parte de las decisiones al azar, y no una prueba. Esa versión del Q-learning se dejó: no es la de la tesis.
