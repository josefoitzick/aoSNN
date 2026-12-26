---
id: preg_pendulo
tipo: pregunta
orden: 11
titulo: ¿Por qué el AOS sin estado supera a repartir parejo sólo en el doble péndulo?
corto: Por qué el doble péndulo
respuesta: Por lo que se ve, porque ahí la red se estropea con más facilidad. Repartiendo parejo, la red termina sana en {{def.idp.uniforme.sanas.de}} corridas en el doble péndulo, en {{def.hopper.uniforme.sanas.de}} en Hopper y en {{def.walker.uniforme.sanas.de}} en Walker2d. Donde ya termina sana, al AOS sin estado (AP) le queda poco que arreglar.
estado: listo
figura: tres_sensores
seccion: 60.5, 60.7, 61
etiquetas: doble péndulo, sensores, red sana, red llena
relacionados: ap_coincidencia, tres_sensores, sensores_perdidos, redes_finales, forma_red, preg_uniforme
a_mano: 32, 2, 6, 12
---
## Si preguntan más
- En los tres robots AP saca a la corrida de una mezcla mala. Lo que pasa sólo en el doble péndulo es que rinde más que repartir parejo.
- Y parece una coincidencia. AP pide sobre todo borrar neurona en los tres robots, haga falta o no, y al doble péndulo le conviene (figura: La coincidencia del doble péndulo).
- Una red está sana si conserva las señales que necesita y no pasa de 32 neuronas ocultas. Con AP termina sana en {{def.idp.ap.sanas.de}} corridas en el doble péndulo.
- El doble péndulo no puede perder tres señales: el ángulo entre las dos barras y la velocidad de giro de cada una. De las redes que perdieron alguna fracasan {{tresen.sin.fracasos}}. De las que las conservan, {{tresen.con.fracasos}}.
- Entre las redes que perdieron alguna, la que más falta es la velocidad de giro de la barra de abajo, en {{tresen.pierden.abajo}}. A una misma red le puede faltar más de una.
- En el doble péndulo cada sensor llega a 2 neuronas de motor; en Hopper, a 6, y en Walker2d, a 12. Con pocos caminos es más fácil que un sensor quede suelto.

## No se puede escribir
- Que perder una señal es la causa. Explica cerca de un tercio de lo que le falta ahí a repartir parejo para llegar a Optuna, y la prueba que lo decidía quedó fuera por tiempo.
- Que en Hopper y en Walker2d la red no se daña. También se daña, pero cuesta menos.

## Ojo
- En Hopper esta explicación no alcanza: con AP terminan sanas más redes, {{def.hopper.ap.sanas.de}}, y aun así no rinde más que repartir parejo.
- En Walker2d pasa al revés: con AP termina sana en {{def.walker.ap.sanas.de}} corridas, menos que repartiendo parejo.
