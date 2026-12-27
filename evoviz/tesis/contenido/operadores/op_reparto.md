---
id: op_reparto
tipo: figura
orden: 20
titulo: ¿Cuánto usa cada método cada operador?
corto: Reparto de operadores
respuesta: El AOS sin estado pide sobre todo borrar neurona en los tres robots. El AOS con estado cambia de un robot a otro: pide agregar conexión en el doble péndulo, sobre todo borrar neurona en Hopper y, en Walker2d, siempre invertir signo.
estado: listo
figura: op_reparto
tabla: op_reparto
grafico:
corridas: 20 por mezcla fija, 10 por robot con el AOS sin estado y 50 en Hopper con el AOS con estado; 20 redes × 7500 generaciones
seccion: 14, 26, 35.2, 58.3, 58.4
datos: evoviz/tesis/datos/op_reparto.csv, data/politica/rl/qn_idp.txt, data/politica/rl/qn_hopper.txt, data/politica/rl/qn_walker.txt
etiquetas: operadores, mezcla, tasas, AP, Q-learning, Optuna, borrar neurona, agregar conexión, invertir signo
relacionados: op_mapa, op_tiempo, op_efecto, ap_operadores, q_operadores
ver: carpeta mullo/F1P20_hopper mjhopper_h0 ref_uniforme,ap_ranklin_b08 | Ver cómo cambia la mezcla durante la corrida
a_mano: 100, 150, 75, 10, 5, 20, 50
---
## Pie
De cada 100 hijos, cuántos pide cada método con cada operador, en promedio durante la corrida. Las mezclas fijas piden siempre lo mismo; en Walker2d la de Optuna es la uniforme. El AOS sin estado (AP) parte aquí de la mezcla uniforme y el AOS con estado (Q-learning tabular), de las 10 peores mezclas. Son 20 corridas por mezcla fija, 10 con el AOS sin estado y 50 en Hopper con el AOS con estado. En los otros dos robots su tabla pide siempre lo mismo.

## Qué muestra
A cada hijo le toca un solo operador, y el método decide cuál. Aparte de eso, cerca de la mitad nace de un cruce de dos redes. Una mezcla fija pide siempre lo mismo. El AOS sin estado y el AOS con estado van cambiando lo que piden.

El AOS sin estado llega a la misma preferencia en los tres robots: borrar neurona. La pide para {{op.idp.ap.del_node|v}} de cada 100 hijos en el doble péndulo, {{op.hopper.ap.del_node|v}} en Hopper y {{op.walker.ap.del_node|v}} en Walker2d. Ningún otro operador pasa de {{op.walker.ap.segundo|v}}.

El AOS con estado no pide lo mismo en todos los robots. En el doble péndulo pide siempre agregar conexión. En Hopper alterna entre borrar neurona e invertir signo, según cómo esté la red. En Walker2d pide siempre invertir signo.

## Cómo se hizo
Cada corrida anota su mezcla cada 150 generaciones. La figura promedia esas anotaciones y después, las corridas.

El AOS con estado elige un operador cada 75 generaciones, le da la mitad de los hijos y a cada uno de los otros diez, 5 de cada 100. En el doble péndulo y en Walker2d su tabla elige el mismo en todas las casillas. En Hopper se contó cuántas veces eligió cada uno en sus {{op.hopper.rlqn.del_node|n}} corridas.

## Se puede escribir
- El AOS sin estado (AP) pide el mismo operador en los tres robots: borrar neurona, con {{op.idp.ap.del_node}} de los hijos en el doble péndulo, {{op.hopper.ap.del_node}} en Hopper y {{op.walker.ap.del_node}} en Walker2d.
- En el doble péndulo, borrar neurona es lo más pedido en {{op.idp.ap.primero}} de las generaciones; en Hopper, en {{op.hopper.ap.primero}}, y en Walker2d, en {{op.walker.ap.primero}}.
- El AOS con estado (Q-learning tabular) no pide lo mismo en los tres robots: {{op.idp.rlqn.add_conn}} para agregar conexión en el doble péndulo; {{op.hopper.rlqn.del_node}} para borrar neurona y {{op.hopper.rlqn.flip_polarity}} para invertir signo en Hopper; {{op.walker.rlqn.flip_polarity}} para invertir signo en Walker2d.
- Las dos mezclas de Optuna cargan agregar conexión e invertir signo: juntos suman la mitad de los hijos o cerca de ella.

## No se puede escribir
- Que el AOS con estado aprendió qué operador conviene en Hopper. Su entrenamiento ahí no alcanza a distinguir invertir signo de borrar neurona. En Walker2d no se ha revisado.
- Que lo más pedido es lo más útil para el robot. Al AOS sin estado lo guía cuánto cambió el puntaje de un hijo, no hasta dónde llega la corrida.
- Que en el doble péndulo {{op.idp.ap.del_node|v}} de cada 100 hijos pierden una neurona. Eso es lo que se pide, y muchas veces no hay qué borrar.

## Ojo
- Pedir no es recibir. Con el AOS sin estado, cerca de {{op.idp.ap.ninguno|v}} de cada 100 hijos del doble péndulo nacen sin ningún cambio, {{op.hopper.ap.ninguno|v}} en Hopper y {{op.walker.ap.ninguno|v}} en Walker2d: el operador que les toca no se les puede aplicar. Se probó corregirlo y no rindió más.
- En Hopper el AOS con estado elige borrar neurona en {{op.hopper.rlqn.primero|v}} de cada 100 decisiones, y aquí aparece con {{op.hopper.rlqn.del_node|v}} de cada 100 hijos. Es lo mismo: el operador elegido se lleva la mitad de los hijos y no todos.
- El AOS con estado sortea sólo entre los operadores que se pueden aplicar. Si la red no tiene neuronas ocultas, la parte de borrar neurona se reparte entre los demás.
- Aquí no parten de la misma mezcla. Se midió aparte que, desde cinco mezclas al azar, el AOS sin estado llega a mezclas parecidas.
