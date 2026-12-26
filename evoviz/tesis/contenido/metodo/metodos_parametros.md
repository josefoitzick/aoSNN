---
id: metodos_parametros
tipo: tabla
orden: 80
titulo: ¿Qué parámetros tiene cada método?
corto: Parámetros de los métodos
respuesta: Las mezclas fijas son 11 porcentajes que no cambian. El AOS sin estado (AP) tiene unos pocos números, los mismos en todos los robots. El AOS con estado (Q-learning tabular) usa una tabla que aprende antes, en cada robot.
estado: en_curso
llega: 27 de diciembre (el AOS con estado en Walker2d)
tabla: metodos_parametros
grafico: costo
seccion: 14, 26, 35, 56, 58.2
datos: analysis/peores10.py, analysis/rl_pasos.py, analysis/rl_aos.py, data/politica/rl/qn_idp.txt, data/politica/rl/qn_hopper.txt, data/rates/azar100.txt
etiquetas: AP, Q-learning, Optuna, uniforme, mezcla mala, tasas estándar, parámetros, corridas previas
relacionados: ap, qlearning, mezclas, optuna, peores10, costo
ver:
a_mano: 9, 10, 11, 20, 27, 30, 37, 100, 7500
---
## Pie
Los métodos que se comparan desde las 10 peores mezclas y sus parámetros. Todos usan el mismo NEAT, el mismo controlador y 20 redes durante 7500 generaciones.

## Qué muestra
Los seis métodos hacen lo mismo salvo una cosa: con qué operador nace cada hijo.

Cuatro son mezclas fijas y no cambian en toda la corrida. Los otros dos la van cambiando. El AOS sin estado (AP) mira qué operadores han dado mejores hijos y les da más. No mira la red. El AOS con estado (Q-learning tabular) mira cuántas neuronas y conexiones tiene la red, busca esa situación en una tabla y le da la mitad de los hijos al operador que dice ahí.

La última columna es lo que cada uno gasta en cada robot antes de empezar.

## Cómo se hizo
Los números de AP salieron de comparar 37 variantes en los tres robots, partiendo de la mezcla uniforme. Se eligió una sola, con otras semillas, y no se volvió a tocar.

El AOS con estado divide cada número por el de la red inicial. Las neuronas pueden ser hasta {{metq.n1|v}} veces las iniciales, hasta {{metq.n2|v}} o más; las conexiones, hasta {{metq.c1|v}}, hasta {{metq.c2|v}} o más. Son 9 situaciones, con los mismos límites en todos los robots.

Su tabla se llena antes, con medias corridas en el mismo robot. Las primeras 100 deciden al azar; las tandas siguientes usan lo aprendido y todavía deciden al azar en 30 a 10 de cada 100 veces. En la comparación ya no decide nada al azar y la tabla no cambia.

## Se puede escribir
- El AOS sin estado (AP) usa los mismos parámetros en los tres robots y no necesita corridas previas en un robot nuevo.
- El AOS con estado (Q-learning tabular) se entrena antes en el mismo robot, con {{gasto.idp.rlqn}} en el doble péndulo y {{gasto.hopper.rlqn}} en Hopper. La búsqueda de Optuna usa {{gasto.optuna|v}}.
- Los dos parten de la misma mezcla mala y con las mismas semillas que la corrida que la deja fija.

## No se puede escribir
- Que el AOS con estado aprende durante la corrida que se informa. Aprende antes.
- Que AP salió gratis. No pide nada en un robot nuevo, pero elegir sus parámetros tomó 37 variantes en los tres robots.
- Nada sobre el AOS con estado en Walker2d hasta el 27 de diciembre.

## Ojo
- Las 37 variantes se probaron en los mismos tres robots en que después se compara. Las semillas y la mezcla de partida son otras, pero los robots no.
- Hay una diferencia de trato. El AOS con estado sortea sólo entre los operadores que se le pueden aplicar a ese hijo, y AP entre todos, así que con AP algunos hijos nacen sin ningún cambio. Se probó corregirlo y no rindió más.
- En Walker2d la mezcla de Optuna es la uniforme. Ahí hay un método menos que comparar.
