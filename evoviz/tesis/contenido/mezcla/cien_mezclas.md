---
id: cien_mezclas
tipo: figura
orden: 10
titulo: ¿Sirve cualquier mezcla de operadores?
corto: Las cien mezclas al azar
respuesta: En el doble péndulo no: van de {{cien.idp.peor|v}} a {{cien.idp.mejor}}, y {{cien.idp.fracasan}} no llegan a la mitad de la de Optuna. En Hopper sirve casi cualquiera. En Walker2d la suerte de la corrida pesa más que la mezcla.
estado: listo
figura: cien_mezclas
tabla: cien_mezclas
grafico:
corridas: 2 por mezcla y robot, y 40 por línea de referencia; 20 redes × 3750 generaciones (media corrida)
seccion: 34, 34.1, 34.3, 34.4
datos: results/azar100_examenes.csv, data/rates/azar100.txt
etiquetas: mezcla al azar, tasas, Optuna, uniforme, semilla, suerte
relacionados: mezcla_comun, amplios_limitados, diez_peores, forma_red, peores10
ver:
a_mano: 2, 4, 5, 6, 10, 11, 20, 25, 30, 40, 150, 3750, 4000
---
## Pie
Las mismas cien mezclas de operadores, sorteadas al azar, ordenadas en cada robot de la peor a la mejor. Cada punto es el promedio de 2 corridas de 3750 generaciones. Los puntos grandes son las 10 peores, elegidas con 4 corridas más. La banda es donde caerían los puntos si las cien mezclas fueran iguales y sólo cambiara la suerte de cada corrida. Las líneas cortadas son la mezcla uniforme, que reparte parejo entre los operadores, y la de Optuna, un programa que prueba mezclas y se queda con la mejor. Son 40 corridas cada una y en Walker2d son la misma. La línea roja es la mitad de la de Optuna: bajo ella una mezcla fracasa. En los otros dos robots no se dibuja, porque al descontar la suerte no fracasa ninguna.

## Qué muestra
Aquí cada hijo de NEAT recibe a lo más un cambio en su red. Hay 11 clases de cambio, los operadores, y la mezcla dice cuántos hijos recibe cada uno. Para saber si importa acertar se sortearon cien mezclas y se corrieron las mismas cien en los tres robots.

En el doble péndulo la mezcla decide el resultado. La peor lo deja en pie {{cien.idp.peor}} y la mejor, {{cien.idp.mejor}}. De las cien, {{cien.idp.fracasan|v}} no llegan a la mitad de lo que da la de Optuna, y a eso aquí se le llama fracasar.

En Hopper importa bastante menos. Unas pocas mezclas arruinan la corrida, pero la mayoría queda cerca de las dos líneas, y la uniforme no se distingue de la de Optuna.

En Walker2d todos los puntos caen dentro de la banda: la suerte de cada corrida mueve el resultado más que cambiar de mezcla. Aun así la mezcla algo pesa, porque en promedio las cien dan {{cien.walker.promedio}} y la uniforme, {{cien.walker.uniforme}}.

## Cómo se hizo
Las cien mezclas se sortearon una sola vez, con todas las combinaciones igual de probables y un mínimo de 5 hijos de cada mil para cada operador. Las cien corrieron con las mismas 2 semillas. La semilla es el número que fija el azar de una corrida.

Las 25 más bajas de cada robot corrieron con 4 semillas más, y con las 6 se eligieron las 10 peores. La figura usa sólo las 2 que tienen todas, para que ningún punto corra con ventaja. Por eso las 10 elegidas no ocupan justo los 10 primeros lugares.

La banda sale de sortear 4000 veces cien mezclas iguales, con el azar que se mide entre las 2 corridas de cada mezcla. Cuando se dice cuántas de las cien fracasan, ese azar ya está descontado.

## Se puede escribir
- En el doble péndulo la mezcla de operadores decide el resultado: entre cien mezclas sorteadas, la peor lo deja en pie {{cien.idp.peor}} y la mejor, {{cien.idp.mejor}}; {{cien.idp.fracasan}} {{cien.idp.fracasan|ic}} no llegan a la mitad de lo que da la de Optuna.
- En Hopper, de las mismas cien, {{cien.hopper.pierden30|v}} {{cien.hopper.pierden30|ic}} pierden más de 30 % contra la uniforme, y la uniforme no se distingue de la mezcla afinada con Optuna ({{cien.hopper.uniforme_optuna}} {{cien.hopper.uniforme_optuna|ic}}).
- En Walker2d la mezcla pesa menos que la suerte de cada corrida: el nivel cambia {{cien.walker.entre}} de una mezcla a otra y {{cien.walker.dentro}} entre corridas de la misma mezcla (desvíos estándar).
- En Walker2d una mezcla al azar rinde en promedio menos que la uniforme: {{cien.walker.promedio}} contra {{cien.walker.uniforme}} {{cien.walker.uniforme|ic}}.

## No se puede escribir
- Que en Walker2d sirve cualquier mezcla, o que da lo mismo cuál. Con 2 corridas por mezcla no se alcanza a contar cuántas sirven.
- Que las mezclas de la punta derecha le ganan a la de Optuna. Con 2 corridas, la más alta de cien siempre se ve mejor de lo que es.
- Que en Hopper no fracasa ninguna mezcla, sin decir que es a media corrida. En corridas enteras las 10 peores dan {{p10.hopper.mala}}, menos de la mitad de los {{p10.hopper.optuna}} de Optuna, y fracasan {{p10.hopper.mala.fracasos}} corridas.

## Ojo
- Son medias corridas con recursos limitados, 20 redes. Con 150 redes y corridas cortas las mezclas se separan menos.
- Las 10 peores se eligieron por salir mal, así que una parte de su mal resultado es mala suerte. Por eso los métodos se comparan después con corridas nuevas y enteras. Ahí la mezcla mala da {{p10.idp.mala}}, {{p10.hopper.mala}} y {{p10.walker.mala}}.
- Caer dentro de la banda no prueba que dos mezclas sean iguales: dice que con 2 corridas no se distinguen. Se salen de ella {{cien.idp.fuera_banda|v}} puntos en el doble péndulo, {{cien.hopper.fuera_banda|v}} en Hopper y {{cien.walker.fuera_banda|v}} en Walker2d.
- En Hopper y en Walker2d hay {{cien.hopper.bajo_mitad}} y {{cien.walker.bajo_mitad}} puntos bajo la mitad de la de Optuna. Con 2 corridas por mezcla eso puede ser mala suerte. Al descontarla quedan {{cien.hopper.fracasan}} {{cien.hopper.fracasan|ic}} en los dos.
- Con otra forma de sortear, las 10 peores serían otras. Ésta representa a quien configura NEAT sin saber nada.
