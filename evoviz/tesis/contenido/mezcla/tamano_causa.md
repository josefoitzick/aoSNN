---
id: tamano_causa
tipo: figura
orden: 80
titulo: ¿El tamaño de la red es una causa?
corto: La prueba de tamaño
respuesta: En el doble péndulo, sí. Con la misma mezcla de partida, la red de tamaño normal aguanta {{tamcausa.normal}}; con un cuarto de las conexiones, {{tamcausa.c025}}, y con cuatro veces las neuronas, {{tamcausa.n4}}.
estado: listo
figura: tamano_causa
tabla: tamano_causa
grafico:
corridas: 20 por fila, con las mismas semillas; 20 redes × 7500 generaciones
seccion: 16.3, 38.1, 40, 40.1, 60.5
datos: results/tamano.csv, evoviz/tesis/datos/tamano_sensores.csv, evoviz/tesis/datos/tope_neuronas.csv
etiquetas: tamaño, neuronas, conexiones, causa, red llena, mezcla mala
relacionados: forma_red, cuenta_tamano, crecen_juntas, tres_sensores, sensores_perdidos
ver:
a_mano: 10, 15, 16, 20, 95, 98.3, 100
---
## Pie
Segundos que el doble péndulo sigue en pie según el tamaño de red que se pide. La mezcla de partida es siempre la uniforme. Cada punto es una corrida, 20 por fila con las mismas semillas, y la barra es su promedio. En rojo, las corridas que fracasan: no llegan a la mitad de lo que da la mezcla de Optuna. Las rayas cortadas son las dos cotas: seguir con una de las 10 peores mezclas y usar la de Optuna.

## Qué muestra
Las mezclas malas suelen terminar con la red deformada: casi sin conexiones o llena de neuronas. Eso no basta para culpar al tamaño, porque una mezcla distinta cambia muchas cosas a la vez. En esta prueba la mezcla de partida es siempre la misma y lo que cambia es el tamaño que se le pide a la red.

Con una red de tamaño normal, que es el de la red inicial, el doble péndulo aguanta {{tamcausa.normal}}. Con un cuarto de las conexiones baja a {{tamcausa.c025}}. Con cuatro veces las neuronas, y sin conexiones de más, cae a {{tamcausa.n4}}, casi lo mismo que da seguir con una de las 10 peores mezclas ({{p10.idp.mala}}).

Si las conexiones crecen junto con las neuronas, el daño es menor: {{tamcausa.n4c4}}. Importan las dos cosas, el tamaño de la red y cuántas conexiones hay por neurona.

## Cómo se hizo
Un programa aparte mantiene la red en el tamaño pedido. A cada hijo le sortea el operador con la mezcla más parecida a la uniforme que acerque la red a ese tamaño. No es un método de la tesis: aquí sirve para medir.

Se probaron nueve redes distintas, cada una con las mismas 20 semillas. En tres de ellas las conexiones se sortean al partir y nadie las cambia. El nivel es el promedio de 100 episodios nuevos de la mejor red de cada corrida.

La regla se escribió antes de correr. Se toma el tamaño normal menos el promedio de los dos extremos, que son un octavo de las conexiones y cuatro veces las neuronas, y el intervalo tiene que quedar entero sobre cero. Contada en partes del nivel de Optuna, la diferencia es {{tamcausa.regla}}, con un intervalo de 98.3 % de {{tamcausa.regla|ic}}. Es más exigente que el de 95 % porque la regla se escribió para los tres robots.

## Se puede escribir
- En el doble péndulo el tamaño de la red es una causa del nivel. Con la misma mezcla de partida, pasar a cuatro veces las neuronas cuesta {{tamcausa.menos.n4}} {{tamcausa.menos.n4|ic}} de los {{tamcausa.normal}} que da el tamaño normal.
- Quedarse con un cuarto de las conexiones cuesta {{tamcausa.menos.c025}} {{tamcausa.menos.c025|ic}} y fracasan {{tamcausa.c025.fracasos}} corridas. Con el tamaño normal no fracasa ninguna.
- También importa cuáles conexiones quedan. Con la mitad, la red aguanta {{tamcausa.c050}} si la evolución elige cuáles conservar y {{tamcausa.q050}} si se sortean al partir y no se tocan.

## No se puede escribir
- Que el tamaño es la causa en Hopper o en Walker2d. Allí la prueba se detuvo sin terminar y no se leyó.
- Que una red más chica rinde igual. Con la mitad de las conexiones pierde {{tamcausa.menos.c050}} {{tamcausa.menos.c050|ic}}: el intervalo incluye el cero, pero también una pérdida grande.
- Que toda mezcla mala fracasa por el tamaño. La prueba dice que el tamaño basta para hundir a la red, no que sea lo único que la hunde.
- Que el AOS con estado de la tesis es el que mantuvo el tamaño. Lo mantuvo el programa aparte.

## Ojo
- La fila de un octavo de las conexiones está sólo en la tabla. Ahí el programa no cumple del todo: la red estuvo a menos de 15 % de lo pedido en {{tamcausa.c012.obedece}} de la corrida. Esa fila entra en la regla.
- ¿Por qué daña el tamaño? Hay una pista. Con pocas conexiones y con neuronas de más pasa lo mismo: quedan entradas sin conexión directa a un motor. Son {{tamcausa.c012.sueltas}} con un octavo de las conexiones y {{tamcausa.n4.sueltas}} con cuatro veces las neuronas, contra {{tamcausa.normal.sueltas}} en la red normal. Se midió después, sin regla previa.
- Arreglar sólo las neuronas no alcanza. En noviembre se le puso a la mezcla uniforme un tope de 16 neuronas ocultas y dio {{tamcausa.tope}}, contra {{tamcausa.tope.sin}} sin tope, con las mismas 10 semillas. En diciembre se cambió la regla del cruce por la del NEAT original: la red terminó con {{cuentat.empates.neuronas|v}} neuronas y no con {{cuentat.empates.nuestra|v}}, y dio {{cuentat.empates.nivel}} contra {{estanca.idp.uniforme.examen}}.
- Esas dos pruebas no contradicen a ésta, que mantiene las neuronas y también las conexiones. En ellas las conexiones se siguieron borrando: con el tope quedaron sueltas {{tamcausa.tope.sueltas}} de las entradas, contra {{tamcausa.tope.sin.sueltas}} sin él, y con la otra regla quedaron {{tamcausa.empates.conexiones|v}} conexiones de {{robot.idp.conexiones|v}}.
- Para mantener otro tamaño, el programa cambia también qué operadores reciben los hijos. La mezcla de partida es la misma; el reparto final, no.
- Estas corridas se hicieron en un cluster (xi) y las de la mezcla de Optuna, en otro (mullo). Con la misma semilla, las dos máquinas no dan corridas idénticas. Además, cuando dos padres empatan, aquí el hijo hereda la red del más chico, como en el NEAT original. En las demás corridas de este capítulo hereda de los dos.
