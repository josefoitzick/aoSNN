---
id: diez_peores
tipo: figura
orden: 40
titulo: ¿Qué tienen en común las 10 peores mezclas?
corto: Qué comparten las 10 peores
respuesta: En el doble péndulo y en Hopper, que borran demasiadas conexiones: {{diezp.idp.del_conn|v}} y {{diezp.hopper.del_conn|v}} de cada cien hijos, contra {{diezp.uniforme|v}} de la uniforme. En Walker2d unas borran conexiones y otras agregan neuronas de más.
estado: listo
figura: diez_peores
tabla: diez_peores
grafico:
corridas: 10 mezclas por robot, elegidas entre cien con 6 medias corridas cada una; 20 redes × 3750 generaciones
seccion: 34.1, 34.2, 34.4, 58.2
datos: results/diez_peores.csv, results/que_empuja.csv, data/rates/azar100.txt
etiquetas: operadores, borrar conexión, agregar neurona, mezcla mala, uniforme
relacionados: diez_peores_lista, cien_mezclas, forma_red, op_efecto, peores10
ver:
a_mano: 1, 10, 11, 90, 95, 100, 20 000
---
## Pie
De cada cien hijos, cuántos le dan a cada operador las 10 peores mezclas de cada robot. La barra es el promedio de las 10 y cada punto, una mezcla. La línea cortada es lo que le da la uniforme a cada operador, {{diezp.uniforme|v}} de cada cien. Con color fuerte y su número, los operadores que reciben más de lo que saldría eligiendo 10 mezclas cualesquiera del sorteo.

## Qué muestra
Cada operador es una clase de cambio en la red: perturbar pesos, agregar o borrar conexiones, agregar o borrar neuronas, y otras. La figura dice cuáles tienen de más las mezclas que salieron mal.

En el doble péndulo y en Hopper es una sola: borrar conexión. Se lleva {{diezp.idp.del_conn|v}} y {{diezp.hopper.del_conn|v}} de cada cien hijos, cerca del triple que con la uniforme.

En Walker2d hay dos maneras de salir mal. De las 10, {{diezp.walker.borran|v}} borran demasiadas conexiones y {{diezp.walker.agregan|v}} agregan muchas más neuronas de las que borran; una hace las dos cosas y otra, ninguna.

## Cómo se hizo
Las 10 peores de cada robot salen de las cien mezclas sorteadas. Para no marcar una casualidad, se eligieron 20 000 veces 10 mezclas cualesquiera de las cien y se anotó cuánto se apartan de las otras 90. Un operador se marca si se aparta más que en 95 de cada 100 de esos sorteos, tomando en cuenta que se miran 11 a la vez.

El efecto de cada operador sale de una recta ajustada a las cien mezclas: cuánto cambia el nivel si ese operador recibe 10 hijos más de cada cien y los demás bajan parejo.

## Se puede escribir
- Las 10 peores mezclas del doble péndulo y de Hopper le dan a borrar conexión {{diezp.idp.del_conn|v}} y {{diezp.hopper.del_conn|v}} de cada cien hijos; la uniforme, {{diezp.uniforme|v}}.
- De las cien mezclas, {{diezp.doble.mezclas|v}} le dan a borrar conexión más del doble que la uniforme. En el doble péndulo rinden {{diezp.idp.doble}} {{diezp.idp.doble|ic}} y las otras {{diezp.resto.mezclas|v}}, {{diezp.idp.resto}} {{diezp.idp.resto|ic}}. En Hopper, {{diezp.hopper.doble}} {{diezp.hopper.doble|ic}} contra {{diezp.hopper.resto}} {{diezp.hopper.resto|ic}}. En Walker2d la diferencia es chica: {{diezp.walker.doble}} {{diezp.walker.doble|ic}} contra {{diezp.walker.resto}} {{diezp.walker.resto|ic}}.
- En Walker2d, {{diezp.walker.una_u_otra|v}} de las 10 peores hacen al menos una de dos cosas: borrar conexiones más del doble que la uniforme ({{diezp.walker.borran|v}} mezclas) o agregar, por cada cien hijos, al menos 10 neuronas más de las que borran ({{diezp.walker.agregan|v}}). De las otras 90 lo hacen {{diezp.walker.otras_una_u_otra|v}}.
- Entre las cien mezclas, dar 10 hijos más de cada cien a agregar neurona va junto con un nivel más bajo en los tres robots: {{diezp.efecto.idp.add_node}} {{diezp.efecto.idp.add_node|ic}}, {{diezp.efecto.hopper.add_node}} {{diezp.efecto.hopper.add_node|ic}} y {{diezp.efecto.walker.add_node}} {{diezp.efecto.walker.add_node|ic}}.
- El doble péndulo y Hopper comparten {{cien.comparten.idp_hopper|v}} de sus 10 peores mezclas; por azar compartirían 1. Hay {{cien.comparten.tres|v}} que están entre las 10 peores de los tres robots.

## No se puede escribir
- Que esas mezclas fallan porque borran conexiones. Es lo que tienen en común, mirado después. La prueba de causa se hizo aparte y sólo se terminó en el doble péndulo.
- Que borrar muchas conexiones arruina la corrida en cualquier robot. En Walker2d, de las {{diezp.doble.mezclas|v}} mezclas que borran más del doble que la uniforme, {{diezp.walker.otras_borran|v}} no están entre las 10 peores.
- Que los demás operadores no importan. Con 10 mezclas sólo se alcanzan a ver diferencias grandes.

## Ojo
- Es una descripción: no tenía una regla escrita antes, y los límites de «el doble» y «10 más» se eligieron mirando estas mismas mezclas.
- Lo que una mezcla le da de más a un operador se lo quita a los otros. Las peores del doble péndulo también agregan pocas conexiones, {{diezp.idp.add_conn|v}} de cada cien contra {{diezp.idp.add_conn.otras|v}} de las otras 90, pero esa diferencia no pasa la prueba del azar.
- En Walker2d el promedio de borrar conexión lo cargan {{diezp.walker.borran|v}} mezclas; en las demás ese operador recibe poco. Por eso conviene mirar los puntos además de la barra.
