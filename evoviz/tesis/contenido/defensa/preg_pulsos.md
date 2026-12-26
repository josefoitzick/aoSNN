---
id: preg_pulsos
tipo: pregunta
orden: 19
titulo: ¿Por qué neuronas de pulsos?
corto: Por qué neuronas de pulsos
respuesta: Fue una decisión de partida, no un resultado. Una red de pulsos tiene más cosas que cambiar, como el tipo de cada neurona y su corriente base, y de ahí salen tres de los once operadores. Todos los métodos usan el mismo controlador, así que la comparación entre ellos es pareja.
estado: listo
figura: controlador
seccion: 46
etiquetas: pulsos, Izhikevich, controlador, once operadores
relacionados: controlador, neurona, op_mapa, limites, preg_lejos
a_mano:
---
## Si preguntan más
- Esos tres son cambiar tipo de neurona, cambiar corriente base y cambiar constante de tiempo. El NEAT original, de {{ref.stanley2002}}, tiene en total tres operadores: cambiar pesos, agregar conexión y agregar neurona.
- La idea tiene antecedentes. {{ref.maass1997}} las llama la tercera generación de redes neuronales, y {{ref.bing2018}} repasan una década de robots controlados con ellas.
- Una parte no depende de los pulsos. La cuenta de cuánto crece la red sale casi igual con el puntaje sorteado al azar, y también en otro programa de NEAT con neuronas comunes.

## No se puede escribir
- Que las neuronas de pulsos controlan mejor. No se comparó, y lo publicado con redes comunes llega más lejos.
- Que los resultados valen igual con neuronas comunes. La prueba está escrita y no se corrió.
- Que gastan menos energía. No se midió en ningún chip.
