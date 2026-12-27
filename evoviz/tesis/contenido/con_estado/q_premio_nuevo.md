---
id: q_premio_nuevo
tipo: diagrama
orden: 70
titulo: ¿Y si el premio mira la red del hijo?
corto: El premio nuevo
respuesta: Todavía no se sabe; se lee desde el 29 de diciembre. La idea es premiar al operador que conecta un sensor suelto o saca una neurona de más, y castigar al que hace lo contrario. Así el AOS con estado aprende dentro de la misma corrida, sin entrenarse antes.
estado: en_curso
llega: Desde el 29 de diciembre
figura: q_premio_nuevo
tabla: q_premio_nuevo
seccion: 62, 62.1, 62.2, 62.4, 62.5
etiquetas: premio nuevo, sensor suelto, daño, Q-learning, AP
relacionados: ap_mejorar, ap_premio, sensores_perdidos, redes_finales, confirmacion, antes_q, rescate_anexo
a_mano: 29, 1.25, 10, 5, 0.2, 26, 27, 23
---
## Pie
Cómo se calcula el premio nuevo. A la izquierda, la red antes del operador; a la derecha, cuatro hijos posibles. Cada círculo hueco es un punto de daño: un sensor sin conexión directa a ningún motor, o una neurona que pasa de 1.25 veces las iniciales. El premio es lo que baja el daño. Es un esquema: la red del doble péndulo parte con {{robot.idp.neuronas}} y la de Walker2d, con {{robot.walker.neuronas|v}}.

## Qué muestra
Las mezclas malas dañan la red de dos formas: se le sueltan sensores o se llena de neuronas. Eso se puede contar en la red misma, sin mover al robot.

El premio nuevo hace esa cuenta antes y después de aplicar el operador. Si el hijo queda con menos daño, el premio es positivo. Si queda con más, negativo. Si el operador no cambia nada de eso, es cero.

Como el premio se sabe al instante, el AOS con estado puede aprender en cada corrida desde cero. También se le suma al premio de siempre del AOS sin estado (AP), para ver si le hacía falta.

## Cómo se hizo
El AOS con estado tiene aquí otra tabla, más chica. Hace dos preguntas: ¿hay algún sensor suelto?, ¿sobran neuronas? Con cada hijo corrige lo que vale el operador que usó, y reparte más hijos a los que valen más. Los números son los mismos en los tres robots.

Corre desde las mismas 10 peores mezclas, con 5 semillas cada una, en corridas enteras. El 26 y el 27 de diciembre terminan las del AOS con estado. La tabla de abajo dice qué se va a escribir según lo que salga, y quedó escrita antes de leer nada.

## Se puede escribir
- El premio nuevo cuenta dos cosas en la red del hijo: cuántos sensores quedaron sueltos y cuántas neuronas sobran. No usa nada del robot y no necesita corridas previas.
- Lo que rinde desde las 10 peores mezclas está por leerse.

## No se puede escribir
- Cuánto rinde, hasta que estén todas las corridas.
- Que gana, si sale a favor en la primera lectura. Hace falta repetirlo con semillas nuevas.
- Que planifica o que mira a futuro. Su descuento es 0.2: cuenta casi sólo el premio del momento.

## Ojo
- La meta la pusimos nosotros, después de ver cómo fallan estos mismos robots: todos los sensores conectados y pocas neuronas de más. Lo que el método aprende solo es qué operador acerca la red a esa meta. No es una prueba a ciegas.
- No es la primera vez que se prueba algo así. El 23 de diciembre otro Q-learning aprendió dentro de la corrida, con un premio por el tamaño de la red. En el doble péndulo dio {{antesq.cuida}}, y una mezcla fija corregida a mano, {{antesq.cuida.mano}}. Lo nuevo es que cuenta los sensores sueltos y que con la red sana reparte parejo.
- Este premio ya se probó una vez, en redes dañadas a mitad de corrida y sólo en el doble péndulo. Está en el anexo.
- Supone que todos los sensores sirven y que no hacen falta muchas neuronas ocultas. Donde eso no se cumpla, premiaría lo que no conviene.
- Con la red sana casi todos los premios son cero y el reparto queda parejo. Por eso en Hopper y en Walker2d no se espera que pase de la mezcla uniforme.
- Esas corridas llevan además dos arreglos del programa. No se sortea un operador que no se puede aplicar, y si los dos padres empatan, el hijo recibe la forma del más chico, como en el NEAT original. Para no confundir una cosa con otra, al lado corre AP con los mismos arreglos y su premio de siempre.
- La tesis acepta esa regla de empates en las versiones con el premio nuevo. Las demás corridas usan la otra, y hay que declararlo.
