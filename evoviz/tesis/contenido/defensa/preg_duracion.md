---
id: preg_duracion
tipo: pregunta
orden: 20
titulo: ¿Por qué un episodio dura 50 segundos en el doble péndulo y 8 en los otros dos?
corto: Por qué 50 y 8 segundos
respuesta: Porque el tope de la librería son {{robot.idp.pasos}}, y cada robot decide a su ritmo. El doble péndulo decide cada {{robot.idp.decide}}, y eso da {{robot.idp.dura}}. Hopper y Walker2d deciden cada {{robot.hopper.decide}}, y eso da {{robot.hopper.dura}}. Si el robot se cae, el episodio termina antes.
estado: listo
datos: src/mujoco_idp.cpp, src/mujoco_hopper.cpp, src/mujoco_walker.cpp
figura: robots
etiquetas: episodio, duración, segundos, metros, decisiones
relacionados: robots, medida, controlador_parametros
a_mano: 50, 8, 20, 150
---
## Si preguntan más
- No se eligió ningún tiempo. Son los que trae la librería Gymnasium, de {{ref.towers2024}}, y no se tocaron.
- Por eso el doble péndulo se informa en segundos en pie y los otros dos en metros recorridos.
- En Hopper y en Walker2d aguantar los 8 segundos no basta: importa cuánto se avanza, y para eso no hay tope.

## No se puede escribir
- Que 50 segundos en pie es más difícil que 8. Son tareas distintas.
- Que el doble péndulo está resuelto. En la comparación principal, con 20 redes, lo más alto es {{cota.idp.mejor.20}}. Con 150 redes y las mismas evaluaciones, {{cota.idp.mejor.150}}.
