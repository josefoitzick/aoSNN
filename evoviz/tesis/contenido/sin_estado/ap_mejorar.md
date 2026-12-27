---
id: ap_mejorar
tipo: figura
orden: 80
titulo: ¿Se puede mejorar AP?
corto: Qué se probó para mejorar AP
respuesta: Hasta ahora, no. Se probaron siete cambios, algunos en otros AOS sin estado, y ninguno rinde más con seguridad en ningún robot. Falta leer el que cambia el premio de fondo.
estado: en_curso
llega: 29 de diciembre
figura: ap_mejorar
tabla: ap_mejorar
corridas: entre 10 y 60 por robot a cada lado, según el cambio (están en la tabla); 20 redes × 7500 generaciones
seccion: 14, 19, 57, 57.1, 62.1, 62.5
datos: evoviz/tesis/datos/ap_busqueda37.csv, results/peores10_mullo.csv, docs/notes/autoresearch-aos.md
etiquetas: AP, premio, mejora, premio nuevo, pendiente
relacionados: ap, ap_premio, ap_senal, q_premio_nuevo, confirmacion, no_funciono
a_mano: 100, 95, 97.5, 10, 19, 50, 29, 0.3, 0.8, 5, 2, 300, 150, 1.05
---
## Pie
Cuánto rinde un AOS sin estado con cada cambio, en % de lo que rinde sin él, con recursos limitados. El punto es el promedio y la raya, su intervalo de 95 % (de 97.5 % en «Contar el tamaño de la red»). A la derecha de 100, el cambio ayuda; a la izquierda, estorba. Bajo cada cambio va el método en que se probó. Las cinco primeras filas salen de la búsqueda de variantes, y la última está pendiente.

## Qué muestra
Se cambió una cosa a la vez, en AP o en métodos parecidos. Dejarles más hijos a los operadores que van perdiendo o recordar más premios no mejora con seguridad ningún robot. Aprender más lento tampoco, y en Walker2d rinde menos. Premiar el mejor salto en vez del promedio es peor en el doble péndulo y en Hopper.

El AP de la tesis lleva una pieza agregada: también premia a los operadores que crearon a los antepasados del hijo. Quitarla no hace una diferencia que se vea en el doble péndulo ni en Hopper, y en Walker2d rinde menos.

También se corrigió un defecto. AP pide a menudo un operador que no se puede aplicar, y ese hijo puede nacer sin ningún cambio. Con la corrección casi todos los hijos reciben el suyo, y el robot no rinde más.

Contar en el premio cuánto creció la red no ayudó en el doble péndulo. Queda el cambio de fondo, que apunta a la sospecha principal: un premio que además mira si el operador le arregló o le dañó la red al hijo.

## Cómo se hizo
Las cinco primeras filas comparan variantes iguales en todo menos en una cosa, con las mismas 10 semillas. Aprender más lento es avanzar en cada generación 0.3 del camino hacia la mezcla nueva y no 0.8, en AP. Dejar más es un mínimo de 5 % por operador y no de 2 %, en PM. Recordar más es guardar 300 premios y no 150, en FRRMAB. El mejor salto se probó en PM y en MW; quitar el premio a los antepasados, en AP, en PM y en MW.

La sexta es AP con y sin la corrección, partiendo de la mezcla uniforme, con 10 semillas. La séptima parte de las 10 peores mezclas, 50 corridas, y sólo se corrió en el doble péndulo.

## Lo que falta
- La prueba es AP con el premio nuevo desde las 10 peores mezclas, 50 corridas por robot. Se compara con AP y con un control que lleva los mismos arreglos del programa y el premio de siempre.
- Se lee una sola vez, con los tres robots completos, desde el 29 de diciembre. Manda la cuenta de Hopper y Walker2d juntos, con intervalo de 97.5 %. En el doble péndulo AP ya rinde lo que Optuna, y sólo se pide que no pierda.
- Si ahí no llega a 1.05 veces lo de AP, o queda entero bajo él en algún robot, se escribe: «Con un premio que también mira la red, el AOS sin estado (AP) no mejora desde las 10 peores mezclas». Va con el intervalo y con el tope: «si hay ventaja, es menor que tanto».
- Si llega, se repite con semillas nuevas antes de escribir a favor. Hasta entonces la frase es: «Se vio una vez; falta repetirlo».

## Se puede escribir
- Ninguno de los siete cambios, probados de a uno, hizo rendir más con seguridad a un AOS sin estado. Seis se probaron en los tres robots, y contar el tamaño de la red, sólo en el doble péndulo.
- Premiar el mejor salto y no el promedio baja el nivel a {{apmejora.salto.idp}} {{apmejora.salto.idp|ic}} en el doble péndulo y a {{apmejora.salto.hopper}} {{apmejora.salto.hopper|ic}} en Hopper, respecto del mismo método sin ese cambio.
- Premiar también a los antepasados no se distingue de no hacerlo en el doble péndulo ni en Hopper. En Walker2d, quitar esa pieza baja el nivel a {{apmejora.antepasados.walker}} {{apmejora.antepasados.walker|ic}}.
- Contar el tamaño de la red en el premio de AP no lo mejora en el doble péndulo: {{apmejora.tamano10.idp.nivel}} y {{apmejora.tamano100.idp.nivel}} con dos pesos distintos, contra {{p10.idp.ap}}.

## No se puede escribir
- Que AP ya no se puede mejorar. Falta la prueba del premio, y con estas corridas una mejora chica no se vería.
- Que el tamaño de la red en el premio no sirve en Hopper ni en Walker2d. Ahí no se corrió.
- Nada sobre el premio nuevo hasta leerlo completo.

## Ojo
- El premio nuevo se diseñó después de ver cómo fallan estos mismos robots. Si sale a favor, hay que decirlo al lado.
- Ese brazo cambia tres cosas a la vez: el premio, la regla de empates del cruce y no sortear operadores que no se pueden usar. Por eso lleva su propio control.
- La figura tiene 19 comparaciones y no se corrigió por mirar tantas. Las dos de Walker2d que quedan justo bajo 100 pueden ser azar.
- Hubo más intentos, en otros AOS sin estado: corregir el premio a los antepasados, comparar al hijo con su padre en los mismos episodios, premiar más tarde y premiar sólo lo que supera al campeón. Ninguno mejoró. No están en la figura porque casi todos cambian más de una cosa a la vez.
- En Hopper y en Walker2d el espacio es poco. Elegir siempre el mejor operador sumaría entre {{def.operador.desde}} y {{def.operador.hasta}} a repartir parejo.
- La regla de empates cambia qué genes recibe un hijo cuando sus dos padres rinden igual. La tesis la acepta sólo en las versiones con el premio nuevo, y lo declara.
