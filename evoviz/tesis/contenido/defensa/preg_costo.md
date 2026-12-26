---
id: preg_costo
tipo: pregunta
orden: 9
titulo: ¿Cuánto costó entrenar el Q-learning?
corto: Cuánto cuesta el Q-learning
respuesta: Gastó {{gasto.idp.rlqn}} en el doble péndulo y {{gasto.hopper.rlqn|v}} en Hopper. Optuna gasta {{gasto.optuna|v}} por robot y el AOS sin estado (AP), ninguna. Entrenarlo cuesta más que afinar una mezcla fija.
estado: en_curso
llega: 27 de diciembre (Walker2d)
figura: costo
seccion: 58.2, 58.3, 58.5
etiquetas: costo, entrenamiento, Q-learning, Optuna
relacionados: costo, q_entrenamiento, preg_optuna, preg_con_sin
a_mano: 10, 37, 60, 480
---
## Si preguntan más
- En el doble péndulo habrían bastado unas {{def.idp.bastaban|v}}: desde ahí la tabla ya pedía lo mismo. En Hopper no se sabe.
- En Walker2d todavía se entrena, con el mismo plan que en Hopper: {{gasto.hopper.rlqn}}.
- Se entrena en el mismo robot en que se usa. No se probó llevar la tabla de un robot a otro.
- El AOS sin estado no se entrena, pero sus parámetros salieron de una búsqueda de 37 variantes en estos mismos robots. Ese gasto se hizo una vez y no está en la figura.
- En otros trabajos pasa parecido. {{ref.adriaensen2022}} cuentan que aprender a controlar un algoritmo a veces costó menos, pero casi siempre más, hasta 10 veces más, que dejarlo bien afinado y fijo. {{ref.sharma2019}} entrenaron un AOS con estado con 60 480 corridas y no se distingue de los AOS sin estado ya afinados. Ellos lo justifican porque se paga una vez y sirve para problemas que no se han visto; aquí la tabla se usa en el mismo robot.

## No se puede escribir
- Que el AOS con estado ahorra corridas.
- Que en Hopper hacían falta las {{gasto.hopper.rlqn|v}}.
- Que su tabla sirve en otro robot.
