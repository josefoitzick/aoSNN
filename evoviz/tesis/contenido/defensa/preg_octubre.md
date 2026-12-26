---
id: preg_octubre
tipo: pregunta
orden: 18
titulo: ¿Qué pasó con las mejoras grandes de octubre y noviembre?
corto: Las mejoras de octubre
respuesta: No se sostuvieron, y por eso cambió el montaje. Las de octubre eran memoria: en episodios nuevos, la red de la mezcla fija aguanta {{def.oct.memoria.fija}} y la del AOS sin estado, {{def.oct.memoria.mw|v}}. La de noviembre sí se repitió, pero era pasar de {{def.nov.xi.fija|v}} a {{def.nov.xi.mw}} de 50, con un controlador que no resolvía la tarea.
estado: listo
datos: datos_tesis/indice.csv, docs/notes/campaign-c-long-runs.md, docs/notes/todo-lo-probado.md
figura: recorrido
etiquetas: octubre, noviembre, memorizar, episodios nuevos, MW
relacionados: recorrido, campanas, medida, no_funciono
a_mano: 20, 50, 61, 150, 200, 600, 1500
---
## Si preguntan más
- Las de octubre se repitieron con episodios nuevos en cada generación. En una máquina dieron {{def.oct.mullo.fija|v}} contra {{def.oct.mullo.mw}}. En la otra, {{def.oct.xi.fija|v}} contra {{def.oct.xi.mw|v}}, y ahí no se distingue del azar.
- Con un controlador mejor, el AOS sin estado va adelante a las 600 generaciones: {{def.nov.mejor600.mw}} contra {{def.nov.mejor600.fija|v}} de la mezcla fija. A las 1500 la diferencia ya no se ve: {{def.nov.mejor.mw|v}} y {{def.nov.mejor.fija}}, en las {{def.nov.mejor.mw|n}} semillas que terminaron con los dos.
- El AOS sin estado de esas pruebas era MW, no AP.
- Las dos son de la primera etapa de la figura. De ahí salieron dos reglas: evolucionar con episodios nuevos en cada generación y examinar siempre con otros cien.

## No se puede escribir
- Esas mejoras como resultado de la tesis. El 61 % de octubre se midió en los mismos episodios con que se entrenó.

## Ojo
- El controlador que da {{def.nov.mejor.fija}} llega más alto que el de la tesis, que en la comparación principal, con 20 redes, da a lo más {{cota.idp.mejor.20}}. Corría con 150 redes y simulaba 200 ms de red por cada decisión de 50 ms. El de la tesis va al mismo ritmo que el robot, y ese tiempo no se alargó para subir el nivel.
