---
id: preg_ap_aprende
tipo: pregunta
orden: 13
titulo: ¿El AOS sin estado aprende lo que pide cada robot?
corto: Si AP aprende del robot
respuesta: No. Con 20 redes ordena los operadores casi igual en los tres robots, y lo que más pide es borrar neurona: {{appremio.idp.del_node.pide|v}}, {{appremio.hopper.del_node.pide|v}} y {{appremio.walker.del_node.pide|v}} de cada 100 hijos. Su premio favorece a los operadores que menos estropean al hijo, y ése es uno de ellos. En el doble péndulo eso mantiene chica la red, y ahí conviene.
estado: listo
figura: ap_premio
seccion: 34.4, 57.1, 62.5
etiquetas: AP, premio, borrar neurona, operadores
relacionados: ap_coincidencia, op_reparto, ap_operadores, ap_premio, op_efecto, ap_mejorar
a_mano: 100, 29, 20
---
## Si preguntan más
- En las cien mezclas, lo que más sube al doble péndulo es agregar conexión, y a Walker2d, invertir el signo de una conexión. AP los pide para {{appremio.idp.add_conn.pide|v}} y {{appremio.walker.flip_polarity.pide|v}} de cada 100 hijos.
- En Hopper borrar neurona sí es de lo que más sube. Ahí el premio no alcanza como explicación.
- Se está probando un premio que además mira si al hijo le quedaron sensores sueltos o neuronas de más. Se lee desde el 29 de diciembre.

## No se puede escribir
- Que AP descubre lo que necesita cada robot.
- Que esos hijos pierden una neurona. En el doble péndulo, {{op.idp.ap.ninguno|v}} de cada 100 nacen sin ningún cambio, porque no había qué borrar.
- Que el premio es la causa de que rinda menos en Walker2d. Es la sospecha principal y falta probarla.

## Ojo
- Son los pedidos hasta la mitad de la corrida, partiendo de la mezcla uniforme. En la corrida entera son {{op.idp.ap.del_node|v}}, {{op.hopper.ap.del_node|v}} y {{op.walker.ap.del_node|v}}. En el informe conviene usar una sola de las dos cuentas.
