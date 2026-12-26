---
id: recursos
tipo: figura
orden: 50
titulo: ¿Qué son recursos amplios y recursos limitados?
corto: Amplios y limitados
respuesta: El mismo gasto con otra forma. Son 150 redes durante 1000 generaciones o 20 redes durante 7500; las dos suman {{rec.evaluaciones|v}} pruebas de una red.
estado: listo
figura: recursos
tabla: recursos
grafico: poblacion
corridas: los hijos se contaron en 120 corridas con recursos amplios y 60 con limitados, todas con la mezcla uniforme
seccion: 12, 15
datos: evoviz/tesis/datos/hijos.csv, fenotipo_congelado.sh, scripts_ciclo.sh
etiquetas: recursos amplios, recursos limitados, población, generaciones, evaluaciones, hijos, media corrida
relacionados: amplios_limitados, neat_parametros, optuna, preg_veinte_redes
ver: casilla 2 0 1 idp | Ver al doble péndulo con recursos limitados
a_mano: 2, 11, 20, 30, 150, 300, 500, 1000, 3750, 7500
---
## Pie
Las dos formas de gastar lo mismo. Arriba, una corrida con recursos amplios y otra con recursos limitados, dibujadas a la misma escala: las dos áreas son iguales. Abajo, cuántos hijos le tocan a cada uno de los 11 operadores en una generación si se reparten parejo.

## Qué muestra
Una corrida cuesta lo que cuesta probar sus redes. Se pueden probar muchas redes durante pocas generaciones, o pocas durante muchas. En los dos casos son {{rec.evaluaciones|v}} pruebas de una red.

Para un AOS sin estado la diferencia es grande. Con 20 redes nacen {{rec.limitados.hijos}} por generación y a cada operador le tocan menos de 2: en una generación no hay cómo saber cuál sirve. Para juntar 300 hijos de cada operador hacen falta {{rec.limitados.ventana|v}} generaciones, contra {{rec.amplios.ventana|v}} con 150 redes.

También cambia lo que una red puede acumular. Cada generación agrega un cambio, así que una red del final puede llevar miles encima. En una corrida larga hay más tiempo para que la red se llene de neuronas o pierda conexiones.

## Cómo se hizo
Las dos formas usan el mismo controlador, los mismos episodios y el mismo examen. Cambian la población, las generaciones y las especies que se buscan: {{neat.especies.amplios|v}} con recursos amplios y {{neat.especies.limitados|v}} con limitados.

Nacen algo menos hijos que redes hay, porque las mejores pasan a la generación siguiente sin cambios.

Media corrida es la mitad de las generaciones: 500 con recursos amplios y 3750 con limitados. Con medias corridas se buscaron las mezclas de Optuna y se midieron las cien mezclas al azar.

## Se puede escribir
- Se comparan dos formas de gastar lo mismo, {{rec.evaluaciones|v}} evaluaciones de una red. Recursos amplios son {{rec.amplios.redes|v}} redes durante {{rec.amplios.generaciones|v}} generaciones y recursos limitados, {{rec.limitados.redes|v}} redes durante {{rec.limitados.generaciones|v}}.
- Con recursos limitados nacen {{rec.limitados.hijos}} por generación, {{rec.limitados.por_operador|v}} por operador si se reparten parejo. Con recursos amplios son {{rec.amplios.hijos|v}} y {{rec.amplios.por_operador|v}}.
- En toda la corrida nacen casi los mismos hijos, {{rec.amplios.total|v}} y {{rec.limitados.total|v}}. Lo que cambia es en cuántas generaciones se reparten.

## No se puede escribir
- Que recursos limitados quiere decir menos cómputo. El gasto es el mismo; lo limitado es cuántas redes se prueban a la vez.
- Que una diferencia entre los dos casos se debe a tener pocas redes. También cambia el número de generaciones.

## Ojo
- Probar las mismas redes no es tardar lo mismo. Una red llena de neuronas demora más en simularse, y un episodio se acorta si el robot se cae.
- Se probaron poblaciones de 150, 30 y 20 redes con el mismo gasto, y se siguió con la más chica. La pregunta de por qué 20 está respondida aparte.
- Con la mezcla uniforme los hijos se reparten parejo. Con cualquier otra, a algunos operadores les toca todavía menos.
