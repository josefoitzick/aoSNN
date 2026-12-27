---
id: hilo_introduccion
tipo: texto
orden: 1
titulo: Cómo se cuenta este capítulo
corto: El hilo del capítulo
respuesta: Del problema a la pregunta. En NEAT hay que decidir cuántos hijos recibe cada operador, equivocarse puede salir caro, y la tesis mide si lo evita un método que cambia ese reparto durante la corrida.
estado: borrador
figura:
tabla:
grafico:
corridas:
seccion: 34, 35.2, 35.3, 58.3, 58.5
datos:
etiquetas: hilo, guion, capítulo, introducción
relacionados: idea, cien_mezclas, peores10, optuna, pregunta, robots, preg_pulsos, aportes, recorrido
ver:
a_mano: 3, 10
---
## El orden
- NEAT evoluciona redes, y aquí cada hijo nace con un cambio. Hay {{marco.ops|v}} clases de cambio, los operadores, y alguien tiene que decidir cuántos hijos recibe cada uno. Ese reparto es la mezcla (diagrama: La idea de la tesis).
- Elegir mal puede salir caro, y antes de correr no se sabe si se eligió mal. De cien mezclas sorteadas, en el doble péndulo fracasan {{cien.idp.fracasan|v}}: no llegan a la mitad de lo que da una mezcla buscada para ese robot. En Hopper y en Walker2d no fracasa ninguna, a media corrida y descontada la suerte (figura: Las cien mezclas al azar).
- No pasa sólo con mezclas raras. Con las tasas estándar de NEAT el doble péndulo aguanta en pie {{p10.idp.estandar}}; con la mezcla buscada, {{p10.idp.optuna}} (figura: Las 10 peores mezclas).
- Hay dos salidas. Una es buscar antes una buena mezcla, que aquí costó {{gasto.optuna}} por robot (figura: La búsqueda de Optuna). La otra es la selección adaptativa de operadores (AOS): un método que cambia la mezcla durante la corrida.
- Hay dos familias. Un AOS sin estado se guía por cómo salieron los hijos de cada operador. Un AOS con estado mira además cómo está la red (el mismo diagrama: La idea de la tesis).
- Con eso se hace la pregunta. ¿Dan buenas redes aunque la mezcla de partida sea mala? ¿Agrega algo mirar la red? (texto: Pregunta y objetivos).
- Se contesta en tres robots simulados de una librería pública, de menos a más complejo, partiendo de las 10 peores de esas cien mezclas (diagrama: Los tres robots).
- Los controla una red de neuronas de pulsos, la misma clase para todos los métodos. Fue una decisión de partida y conviene decirlo aquí: una neurona de pulsos tiene más cosas que cambiar, y de ahí salen tres de los operadores (pregunta: Por qué neuronas de pulsos).
- Se adelanta lo que salió. En el doble péndulo el AOS sin estado llega a {{p10.idp.ap}}, el nivel de la mezcla buscada. En Hopper y en Walker2d mejora a la mezcla mala, y en promedio queda algo más de un metro abajo de la buscada; esa diferencia todavía puede ser azar. El AOS con estado, en una primera lectura, llega a {{p10.idp.rlqn}}, {{p10.hopper.rlqn}} y {{p10.walker.rlqn}}, pero hay que entrenarlo antes en cada robot. Si mirar la red agrega algo, aún no se sabe (la misma figura: Las 10 peores mezclas).
- Se dice qué aporta la tesis y qué ya se sabía (texto: Aportes).
- El camino que se siguió cabe en un párrafo, o en un anexo: {{recor.total}} en ocho etapas (figura: El recorrido).
- Cierra con cómo está ordenado el informe, una frase por capítulo. Están más abajo.

## Cómo empieza
Para que un robot camine hay que decidir, muchas veces por segundo, cuánto empuja cada motor. Eso lo puede hacer una red de neuronas. Una manera de encontrar una buena red es evolucionarla: se prueban muchas, las que mejor controlan al robot tienen hijos, y los hijos nacen con algún cambio. Así trabaja NEAT.

A las clases de cambio se les llama operadores. Agregar una neurona es uno, borrar una conexión es otro, y en esta tesis hay {{marco.ops|v}}. Cuántos hijos recibe cada uno es la mezcla de operadores, y hay que elegirla antes de empezar, cuando todavía no se sabe qué le sirve a ese robot. Esta tesis mide cuánto cuesta equivocarse en esa elección, y si lo evita un método que cambia la mezcla durante la corrida.

## A quién citar en los primeros párrafos
- NEAT es de {{ref.stanley2002}}.
- Evolucionar redes sirve para controlar robots como éstos: {{ref.salimans2017}} en el doble péndulo y {{ref.pagliuca2020}} en Hopper y en Walker2d. Ellos cambian sólo los pesos, en redes de neuronas comunes.
- NEAT ya se usó con neuronas de pulsos, en tareas de control más simples: {{ref.loyola2026}}.
- Elegir los operadores durante la corrida tampoco es nuevo. {{ref.francesca2011}} lo comparan con afinar antes, y {{ref.kohl2009}} lo hizo dentro de NEAT.

## Cómo está ordenado el informe
- Lo que hay que saber: cómo trabaja NEAT, cómo dispara una neurona de pulsos, qué hacen las dos familias de métodos y qué hicieron otros.
- Cómo se hizo: los robots, el controlador, los recursos, el examen y las reglas para comparar.
- ¿Importa la mezcla?: cien mezclas sorteadas, cuánto cambian el resultado y qué les pasa a las redes cuando la mezcla es mala.
- AOS sin estado: cómo se eligió AP y hasta dónde llega desde las 10 peores mezclas.
- AOS con estado: cómo aprende el Q-learning tabular, y la misma prueba.
- Discusión: cuánto se gana, cuánto cuesta y cuándo conviene cada método.
- Conclusiones: qué se demostró, qué no y qué vendría después.

## Cómo termina
Para seguir el resto hacen falta unas pocas piezas. El capítulo siguiente las explica una por una: cómo trabaja NEAT, cómo dispara una neurona de pulsos, y qué hacen un AOS sin estado y un AOS con estado.

## Ojo
- Los primeros párrafos hablan del doble péndulo, que es donde más se nota. Hay que decir ahí mismo que en los otros dos robots la mezcla importa mucho menos. Si no, el resto del informe parece una marcha atrás.
- El adelanto de resultados es lo que puede cambiar. Falta la repetición con semillas nuevas, cerca del 3 de enero.
- La introducción no puede prometer que mirar la red sirve. Hoy es una pregunta abierta.
