---
id: preg_veinte_redes
tipo: pregunta
orden: 15
titulo: ¿Por qué 20 redes y no 150?
corto: Por qué 20 redes
respuesta: Porque con 20 se ve si la mezcla importa. En el doble péndulo, con 150 redes repartir parejo da {{def.idp.amplios.uniforme}} y la mezcla de Optuna, {{def.idp.amplios.optuna}}. Con 20 redes y la misma cantidad de evaluaciones, {{def.idp.limitados.uniforme}} y {{def.idp.limitados.optuna}}.
estado: listo
figura: amplios_limitados
grafico: poblacion
seccion: 9, 14, 15, 43.0
etiquetas: población, recursos limitados, recursos amplios
relacionados: amplios_limitados, recursos, cuenta_tamano, se_estanca, donde_sirve
a_mano: 10, 20, 150, 1000, 7500, 39
---
## Si preguntan más
- Son las mismas evaluaciones: 150 redes durante 1000 generaciones o 20 durante 7500.
- Quien pueda usar 150 redes, que las use. En promedio, los 39 métodos que se corrieron de las dos formas rinden más así. Es la recomendación más simple que deja la tesis.
- Con pocas redes la corrida dura más generaciones, y una mezcla que agrega más de lo que borra tiene más tiempo para llenar la red.
- Se probó también 150 redes durante 7500 generaciones, sólo con las tasas estándar y en el doble péndulo. La red se llena igual y el nivel no sube: {{amplim.150x7500.corta}} en la generación 1000 y {{amplim.150x7500.larga}} al final. Si un programa aparte mantiene el tamaño de la red, al final son {{amplim.150x7500.cuidada.larga}}, {{amplim.150x7500.cuidada_estandar.larga}} {{amplim.150x7500.cuidada_estandar.larga|ic}} veces lo otro.

## No se puede escribir
- «Recursos limitados» sin explicar que las evaluaciones son las mismas y sólo cambia cómo se reparten.
- Que 20 redes es una buena elección para NEAT.
- Que la causa es tener pocas redes, ni que es la corrida larga. Entre las dos formas cambian a la vez cuántas redes hay y cuántas generaciones dura la corrida.
- Que con 150 redes cualquier mezcla sirve. En el doble péndulo, la peor de cinco mezclas al azar da {{def.idp.amplios.azar.min}}.

## Ojo
- En las corridas de las 10 peores mezclas, repartir parejo da {{p10.idp.uniforme}} y la mezcla de Optuna, {{p10.idp.optuna}}. No son los niveles de aquí porque se corrieron con otras semillas.
