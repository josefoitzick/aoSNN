---
id: hilo_operadores
tipo: texto
orden: 1
titulo: Dónde va cada figura de los operadores
corto: Dónde va cada figura
respuesta: Los operadores no necesitan un capítulo propio. Las cinco figuras generales van repartidas en otros capítulos, y las once fichas, en un anexo.
estado: borrador
figura:
tabla:
grafico:
corridas:
seccion:
datos:
etiquetas: hilo, guion, capítulo, operadores, anexo
relacionados: op_mapa, op_reparto, op_tiempo, op_efecto, op_hijo
ver:
a_mano: 10, 11, 100
---
## El orden
- Qué es un operador y cuáles son los 11 va en «Lo que hay que saber», después de contar NEAT (figura: Los 11 operadores).
- Que agregar neurona es lo único que baja el nivel en los tres robots va en «¿Importa la mezcla?», después de lo que comparten las 10 peores (figura: Efecto de cada operador).
- Que los hijos recién nacidos dan una señal parecida en los tres robots va en el capítulo del AOS sin estado. Ayuda a entender por qué AP pide lo mismo en todos (figura: El hijo recién nacido).
- Ahí mismo va cómo cambia su mezcla durante la corrida, si alguien pregunta si de verdad se adapta (figura: La mezcla en el tiempo).
- Lo que pide cada método, lado a lado, va en el capítulo del AOS con estado, cuando llegue Walker2d (figura: Reparto de operadores).
- Las fichas son material de consulta. Cada una trae qué hace el operador, cuánto se usa y qué se sabe de él.

## Cómo empieza
Este anexo describe los 11 operadores que puede recibir una red al nacer. Son los mismos en los tres robots y para todos los métodos. Cada ficha dice qué cambia, cuántas veces lo pide cada método y qué le pasa al hijo recién nacido.

## Ojo
- «Efecto de cada operador» y el lado derecho de «Lo que AP pide y lo que sirve» salen de la misma cuenta. En el cuerpo del informe basta una de las dos.
- Lo que AP pide de borrar neurona aparece con tres cuentas distintas. Conviene usar una y decir cuál. En la corrida entera, partiendo de la uniforme, son {{op.idp.ap.del_node|v}}, {{op.hopper.ap.del_node|v}} y {{op.walker.ap.del_node|v}} de cada 100 hijos. Hasta la mitad de esas mismas corridas, {{appremio.idp.del_node.pide|v}}, {{appremio.hopper.del_node.pide|v}} y {{appremio.walker.del_node.pide|v}}. Al final de corridas que parten de cinco mezclas al azar, {{apfin.idp.del_node|v}}, {{apfin.hopper.del_node|v}} y {{apfin.walker.del_node|v}}.
- La mezcla uniforme da {{opf.sin.ninguno}}, {{def.idp.limitados.uniforme}} o {{p10.idp.uniforme}} en el doble péndulo según la figura. No es un error: son otras semillas, y ahí la suerte pesa mucho.
