---
id: preg_otros_robots
tipo: pregunta
orden: 22
titulo: ¿Vale para otros robots o para otras malas configuraciones?
corto: Si vale en otros casos
respuesta: Para otros robots no se sabe: son tres, y los tres se mueven en un plano. Para otras malas configuraciones, el AOS sin estado (AP) no alcanza: sin operadores que borren, el doble péndulo da {{def.mal.sinborrar.ap}} y fracasan {{def.mal.sinborrar.ap.fracasos}} corridas. El AOS con estado no se ha probado ahí.
estado: listo
tabla: donde_sirve
seccion: 39.1
etiquetas: límites, otras configuraciones, otros robots, Ant
relacionados: donde_sirve, limites, futuro, preg_aporte
a_mano: 10
---
## Si preguntan más
- Si la red parte casi sin conexiones, AP da {{def.mal.rala.ap}} y fracasan {{def.mal.rala.ap.fracasos}} corridas.
- Esas dos pruebas son medias corridas, con 10 semillas, sólo en el doble péndulo.
- Lo que sostiene a AP en ese robot es borrar neuronas. Si no puede, la red se llena.
- Hay una prueba escrita con otros seis robots de librería, para ver a cuántos les cuesta caro elegir mal los operadores. Salió de la cola para dejarle las máquinas al AOS con estado.

## No se puede escribir
- Que AP protege de una mala configuración de NEAT. Protege de una mala mezcla.
- Que vale para robots que se mueven en tres dimensiones. Las corridas con Ant no son parte de la tesis.
