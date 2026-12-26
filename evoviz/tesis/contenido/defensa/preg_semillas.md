---
id: preg_semillas
tipo: pregunta
orden: 16
titulo: ¿Bastan 5 semillas por mezcla?
corto: Si bastan las semillas
respuesta: Para una diferencia grande, como los {{def.idp.ap_uniforme}} entre el AOS sin estado (AP) y repartir parejo en el doble péndulo, sí: son 50 corridas por método. Para una de cerca de un metro, no. Si el AOS con estado rindiera de verdad {{conf.hopper.supuesta}} más que AP en Hopper, esta prueba lo vería {{conf.hopper.se_ve.5|v}} de cada 100 veces.
estado: en_curso
llega: Cerca del 3 de enero (la repetición)
figura: confirmacion
seccion: 17, 35, 62.4, 62.6
etiquetas: semillas, intervalo, confirmación, azar
relacionados: estadistica, confirmacion, busqueda37, preg_con_sin, preg_versiones
a_mano: 5, 50, 10, 20, 37, 100
---
## Si preguntan más
- Por eso se repite con 10 semillas nuevas por mezcla, la línea gruesa de la figura. Ahí esa ventaja se vería {{conf.hopper.se_ve.10|v}} de cada 100 veces, y una de {{conf.walker.supuesta}} en Walker2d, {{conf.walker.se_ve.10|v}}. La regla escrita acepta cualquiera de los dos robots o la cuenta de ambos juntos, y así son {{conf.regla.se_ve.10|v}} de cada 100. Puede ser cierta y no salir.
- La figura va en porcentaje: {{conf.hopper.supuesta}} en Hopper es una ventaja de {{def.hopper.supuesta.parte}} sobre AP, y {{conf.walker.supuesta}} en Walker2d, de {{def.walker.supuesta.parte}}.
- Una ventaja de 20 % sí se vería casi siempre en esa repetición: {{conf.hopper.veinte|v}} de cada 100 veces en Hopper y {{conf.walker.veinte|v}} en Walker2d.
- El intervalo se saca con las 10 mezclas, no con las 50 corridas como si fueran independientes.
- Un ejemplo de noviembre muestra por qué se repite. La variante que quedó primera entre 37 daba en Walker2d lo mismo que repartir parejo, {{def.elegida.antes.mw}}. Corrida de nuevo con otras 10 semillas dio {{def.elegida.despues.mw}}, contra {{def.elegida.despues.uniforme}} de repartir parejo.

## No se puede escribir
- Que dos métodos rinden lo mismo porque el intervalo incluye el cero. Se escribe la diferencia con su intervalo.
- Que el AOS con estado rinde más que el AOS sin estado, hasta leer la repetición.
