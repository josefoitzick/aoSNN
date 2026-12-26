---
id: preg_robots
tipo: pregunta
orden: 21.5
titulo: ¿Por qué estos tres robots, y qué se les cambió?
corto: Por qué estos robots
respuesta: Son tareas públicas, de la librería Gymnasium sobre el simulador MuJoCo, y van de un cuerpo simple a uno más complejo. El controlador recibe todos los sensores que entrega la librería. Se cambió una sola cosa: en Hopper y en Walker2d no se premia seguir en pie, porque con ese premio la red aprende a quedarse quieta.
estado: listo
figura: robots
seccion: fenotipo 2 y 12
etiquetas: robots, Gymnasium, MuJoCo, premio por seguir en pie, elección
relacionados: robots, medida, recorrido, limites, preg_otros_robots, preg_lejos
a_mano: 12, 14
---
## Si preguntan más
- La librería se cita con {{ref.towers2024}}, y el simulador, con {{ref.todorov2012}}.
- Quitar ese premio es una opción de la propia librería. {{ref.mania2018}} hacen lo mismo al entrenar.
- Los tres se escribieron de nuevo en C++. Comparados con los originales, los episodios salen idénticos: 12 en el doble péndulo y 14 en cada uno de los otros dos.

## No se puede escribir
- Que el doble péndulo se eligió sin saber cómo le iba ahí a un AOS sin estado.
- Que los puntajes se comparan directamente con los publicados. A los de aquí les falta el premio por seguir en pie.

## Ojo
- El doble péndulo venía de antes. Entre octubre y noviembre se buscó en qué tareas rendía más un AOS sin estado, y ésta quedó porque ahí la variante de entonces, MW, superaba a la mezcla fija. Hopper y Walker2d se sumaron después, por su cuerpo. En Walker2d, con otro controlador, esa variante había rendido menos. Si preguntan, se dice.
- Hubo un cuarto robot, Ant. Parte de sus corridas quedó sin leer y no entra en la tesis.
