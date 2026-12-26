---
id: preg_neat
tipo: pregunta
orden: 14.5
titulo: ¿Es el NEAT original, o lo que se cambió explica el resultado?
corto: Si es el NEAT original
respuesta: No es el original, y se declara. Aquí cada hijo recibe a lo más un cambio, hay operadores que borran o que cambian una neurona, y los empates del cruce se resuelven de otra manera. Eso último se probó con la regla original, repartiendo parejo en el doble péndulo: da {{cuentat.empates.nivel}} contra {{def.idp.limitados.uniforme}}, y no se distinguen.
estado: listo
tabla: neat_parametros
seccion: 38, 38.1, 62.1
etiquetas: NEAT, original, cruce, empates, diferencias
relacionados: neat, neat_parametros, op_mapa, cuenta_tamano, preg_mal_hecho
a_mano: 6, 9, 13, 14, 20, 36, 50, 80, 100
---
## Si preguntan más
- Un solo cambio por hijo permite saber qué operador lo hizo, y premiarlo por eso.
- Hay empate cuando los dos padres tienen el mismo puntaje. Aquí el hijo hereda lo que tiene cada uno, como en el dibujo del artículo de {{ref.stanley2002}}. El programa original deja sólo lo del más chico.
- Con la regla original esa red no se llena: termina con {{cuentat.empates.neuronas|v}} neuronas y no con {{cuentat.empates.nuestra|v}}. Pero le quedan 13 de las 36 conexiones con que parte. De las dos formas se deforma, y fracasan 14 de 20 corridas.
- También se probó desde dos mezclas sorteadas, una que deja la red casi sin conexiones y otra que la llena. Tampoco se distinguen.
- En la comparación principal todos los métodos llevan la misma regla, la de aquí.

## No se puede escribir
- Que se usa NEAT tal como se publicó.
- Que la regla de empates da lo mismo. Cambia mucho el tamaño de la red, y el nivel se comparó sólo en el doble péndulo: {{cuentat.empates.razon|vic}} veces.

## Ojo
- Los empates no son raros en ese caso: 9 de cada 100 cruces al comienzo de la corrida y 50 al final. En Hopper y en Walker2d, con las mezclas usuales, no pasan de 6. Si la red ya se llenó y dejó de servir, empatan más de 80 en los tres robots.
- La prueba del tamaño en el doble péndulo y las corridas con el premio nuevo sí llevan la regla original. Cada una se compara con otras que también la llevan.
