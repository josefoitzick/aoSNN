---
id: pregunta
tipo: texto
orden: 20
titulo: ¿Qué se pregunta la tesis?
corto: Pregunta y objetivos
respuesta: Si la selección adaptativa de operadores (AOS) puede dar buenas redes aunque la mezcla de partida sea mala, y si para eso sirve mirar la red. Se responde en tres robots, partiendo de las 10 peores de cien mezclas.
estado: borrador
seccion: 34, 35, 56, 58, 62.4, 62.7
datos: docs/guion-tesis.md
etiquetas: pregunta, hipótesis, objetivo general, objetivos específicos, alcance
relacionados: idea, aportes, cien_mezclas, ap_peores10, peores10, confirmacion, limites
a_mano: 3, 10, 20, 97.5, 7500
---
## Pregunta general
¿Puede la selección adaptativa de operadores (AOS) dar redes tan buenas como las de una mezcla afinada para cada robot, aunque la corrida parta de una mala mezcla?

## Preguntas específicas
- Primera. ¿Cuánto importa la mezcla de operadores, y depende del robot?
- Segunda. ¿Llega un AOS sin estado al nivel de una buena mezcla sin que nadie la afine antes?
- Tercera. ¿Agrega algo mirar cómo está la red, con un AOS con estado, cuando la mezcla de partida es mala?

## Hipótesis
- Primera. Con pocas redes y corridas largas, la mezcla cambia mucho el resultado, y cuánto lo cambia depende del robot.
- Segunda. Un AOS sin estado que parte de una mala mezcla termina cerca del nivel de la mezcla afinada.
- Tercera. Cuando la mezcla de partida es mala, un AOS con estado que mira el tamaño de la red rinde más que un AOS sin estado.

## Objetivo general
Medir cuánto protege a NEAT de una mala mezcla la selección adaptativa de operadores, cuando evoluciona redes de neuronas de pulsos que controlan tres robots simulados.

## Objetivos específicos
- Fijar un mismo controlador para los tres robots antes de probar operadores.
- Medir cuánto cambia el resultado con cien mezclas sorteadas, y encontrar las 10 peores de cada robot.
- Elegir un AOS sin estado entre los métodos publicados, y armar un AOS con estado que mire el tamaño de la red.
- Comparar los dos desde esas 10 mezclas, contra dejar la mezcla mala y contra tres mezclas fijas de referencia: la uniforme, la estándar y la de Optuna.
- Explicar las diferencias mirando las redes que deja cada método.

## Alcance
Todo es en simulación: tres robots de una librería pública, con todos sus sensores a la vista, un mismo controlador y {{marco.ops}}. Las comparaciones principales usan 20 redes durante 7500 generaciones.

Quedan fuera los robots de verdad, la comparación entre neuronas de pulsos y neuronas comunes, y la búsqueda del mejor controlador posible para cada robot.

## Cómo va cada hipótesis
- La primera se cumple, y se nota sobre todo en el doble péndulo. Ahí, a media corrida, fracasan {{cien.idp.fracasan}} mezclas. En Hopper y en Walker2d no fracasa ninguna, una vez descontada la suerte de cada corrida.
- La segunda se cumple en el doble péndulo: {{p10.idp.ap}} con el AOS sin estado y {{p10.idp.optuna}} con la mezcla de Optuna. En los otros dos no está decidida. En promedio queda algo más de un metro abajo, {{p10.hopper.ap}} contra {{p10.hopper.optuna}} en Hopper y {{p10.walker.ap}} contra {{p10.walker.optuna}} en Walker2d, pero esas diferencias todavía pueden ser azar: {{marco.hopper.ap_optuna}} {{marco.hopper.ap_optuna|ic}} y {{ap10.walker.ap_uniforme}} {{ap10.walker.ap_uniforme|ic}}.
- La tercera se vio en Walker2d, en la primera prueba, y falta repetirla. El AOS con estado menos el AOS sin estado da {{dif.walker.rlqn_ap}} {{dif.walker.rlqn_ap|ic}} en Walker2d, con el intervalo de 97.5 % que pide la regla. Ahí no se demostró que el AOS con estado rinda más que repartir parejo. En los otros dos está abierta: {{dif.idp.rlqn_ap}} {{dif.idp.rlqn_ap|ic}} en el doble péndulo y {{dif.hopper.rlqn_ap}} {{dif.hopper.rlqn_ap|ic}} en Hopper. Esos intervalos incluyen el cero, así que puede ser azar. Durante la corrida, en Hopper, el AOS con estado va en promedio en {{curva.hopper.rlqn}} y el AOS sin estado en {{curva.hopper.ap}}. Eso se vio mirando las curvas, sin una regla escrita antes. En Walker2d, con la regla ya escrita, también va más arriba: {{curva.walker.rlqn}} contra {{curva.walker.ap}}. Ir más arriba durante la corrida no es lo mismo que terminar más arriba. Falta repetirlo todo con semillas nuevas, cerca del 3 de enero.

## No se puede escribir
- Que las hipótesis se escribieron antes de empezar. Esta redacción es de diciembre, con una parte de los resultados ya a la vista. Lo que sí es anterior son las reglas de cada comparación.
- Que la tesis busca superar a la mezcla afinada. Se pregunta cuánto se pierde cuando nadie la afina.
- Que el objetivo es demostrar que un método gana. Un objetivo dice qué se va a medir.

## Ojo
- Es un borrador. La pregunta, las hipótesis y los objetivos los decide el autor con su profesor.
- Si la confirmación no muestra una ventaja, la tercera hipótesis se queda como está y se responde que no se pudo demostrar. No conviene cambiarla para que calce.
- La comisión puede preguntar por qué se parte de mezclas malas. Es la situación de quien usa NEAT en una tarea nueva y no sabe qué tasas ponerle, llevada al extremo.
