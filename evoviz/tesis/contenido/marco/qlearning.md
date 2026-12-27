---
id: qlearning
tipo: formula
orden: 60
titulo: ¿Cómo aprende y elige el AOS con estado (Q-learning tabular)?
corto: Q-learning, el AOS con estado
respuesta: Con una tabla de {{marco.q.casillas|v}} situaciones por {{marco.ops}}. Cada {{marco.q.cada}} mira cuántas neuronas y conexiones tiene la red y le da la mitad de los hijos al operador con mejor nota en esa fila. La tabla se aprende antes, con otras corridas del robot.
estado: listo
figura:
tabla: qlearning
grafico:
seccion: 56, 58.2, 58.3, 58.4
datos: analysis/rl_pasos.py, analysis/rl_aos.py, src/population.cpp, data/politica/rl/qn_idp.txt, data/politica/rl/qn_hopper.txt, data/politica/rl/qn_walker.txt
etiquetas: Q-learning, tabla, aprendizaje por refuerzo, estado, acción, premio, tramo, gamma, epsilon, entrenamiento, algoritmo
relacionados: familias, ap, q_esquema, q_tabla, q_entrenamiento, peores10, metodos_parametros, preg_ppo_sarsa
ver:
a_mano: 1, 2, 3, 5, 9, 10, 100
---
## Pie
Cómo decide y cómo aprende el AOS con estado (Q-learning tabular). Los pasos 1 y 2 se repiten durante toda la corrida. Los pasos 3 a 5 se hacen antes, con otras corridas del mismo robot; en la prueba la tabla ya no cambia.

## Qué muestra
El método es una tabla. Cada fila es una situación en que puede estar la red: con pocas conexiones, como al comienzo, llena de neuronas. Cada columna es un operador. La casilla dice cuánto se espera que suba el robot si se usa ese operador con una red así.

Usarla es fácil. Cada {{marco.q.cada}} se mide la red, se busca su fila y se elige el operador con la nota más alta. Ese recibe la mitad de los hijos hasta la decisión siguiente, y cada uno de los otros diez, 5 de cada 100.

Lo difícil es llenarla. Un operador puede ayudar enseguida y costar caro después. Por eso el premio cuenta lo que sube el robot en los {{marco.q.tramos}} siguientes. Un tramo son las {{marco.q.cada}} que pasan entre una decisión y otra.

## Cómo se hizo
Es el Q-learning de {{ref.watkins1992}} con cuatro cambios. Mira {{marco.q.tramos}} hacia adelante en vez de uno; cerca del final de la corrida, los que queden. Aprende de todas las corridas guardadas a la vez. Cada fila parte de lo aprendido sin mirar la red.

El cuarto está en el premio: se le resta lo que subían las corridas al azar desde ese mismo nivel. El nivel es el puntaje de la mejor red, promediado en las últimas {{marco.q.media}}. Sin esa resta, cualquier decisión tomada al comienzo parecería buena, porque al comienzo todo sube rápido.

Cada corrida de entrenamiento parte de otra mezcla sorteada, ninguna de las cien. Las primeras son {{marco.q.azar}} que deciden al azar. Siguen tandas de {{marco.q.tanda|v}} que obedecen a la tabla, salvo una parte de las veces en que prueban otra cosa. Después de cada tanda la tabla se calcula de nuevo con todo lo que hay.

Una primera versión premiaba sólo el tramo siguiente. Su primera tanda dio {{def.tanda.corto}} en el doble péndulo, contra {{qent.idp.azar}} de decidir al azar. Con {{marco.q.tramos}} dio {{qent.idp.t1}}, en una tanda con menos decisiones al azar: 2 de cada 10 en vez de 3.

## Se puede escribir
- El AOS con estado es un Q-learning tabular. Cada {{marco.q.cada}} mide cuántas neuronas y conexiones tienen las redes, en veces las iniciales, y le da el {{marco.q.parte}} de los hijos al operador con mejor nota en esa situación.
- El premio de una decisión es cuánto sube el robot en las {{marco.q.plazo}} siguientes, comparado con lo que subían desde ese nivel las corridas que deciden al azar.
- La tabla se aprende antes, con {{gasto.idp.rlqn}} en el doble péndulo y {{gasto.hopper.rlqn|v}} en cada uno de los otros dos. En la prueba queda fija y nada se decide al azar.
- En el doble péndulo la tabla pide agregar conexión en {{qtab.idp.pide.add_conn}} situaciones. En Hopper pide borrar neurona en {{qtab.hopper.pide.del_node}} e invertir signo en {{qtab.hopper.pide.flip_polarity}}. En Walker2d pide invertir signo en {{qtab.walker.pide.flip_polarity}}.

## No se puede escribir
- Que aprende mientras evoluciona la red que se informa. Aprende antes, y en la prueba la tabla no cambia.
- Que hizo falta mirar la red. En el doble péndulo y en Walker2d pide el mismo operador en todas las situaciones. En los dos equivale a una mezcla fija. En Hopper no se sabe.
- Que en Hopper la tabla muestra qué operador conviene. Con sólo las corridas al azar pedía invertir signo en {{marco.q.hopper.primera}} situaciones, y al final, borrar neurona en {{qtab.hopper.pide.del_node}}. La mejor nota le saca a la segunda, a lo más, {{marco.q.hopper.margen}}; en el doble péndulo, al menos {{marco.q.idp.margen}}.

## Ojo
- La mezcla de partida dura un solo tramo. A las {{marco.q.cada}} el reparto lo pone la tabla, y desde ahí esa mezcla no se usa más. Una mala mezcla no se corrige: se reemplaza.
- La cuenta de {{marco.q.tramos}} hacia adelante tiene una trampa conocida. Los nueve tramos que siguen a una decisión dependen de lo que decidió esa tanda, y no de lo que pediría la tabla final. El programa no lo corrige.
- Hay filas con pocos datos. Por eso cada fila parte de lo aprendido sin mirar la red, con el peso de {{marco.q.peso}}, y se aparta sólo si sus propios datos lo piden.
- En el doble péndulo una tanda de entrenamiento se gastó con la primera versión y no se usó. Por eso son {{gasto.idp.rlqn|v}} medias corridas y no {{gasto.hopper.rlqn|v}}.

## LaTeX
1. Lo que mira. El promedio de neuronas y de conexiones de las redes, dividido por el de las redes iniciales. Tres tamaños de cada uno: 9 situaciones s.
$$ \mathrm{neuronas}\,/\,\mathrm{neuronas}_0: \quad \leq {{marco.q.n1}}, \quad \leq {{marco.q.n2}}, \quad > {{marco.q.n2}} $$
$$ \mathrm{conexiones}\,/\,\mathrm{conexiones}_0: \quad \leq {{marco.q.c1}}, \quad \leq {{marco.q.c2}}, \quad > {{marco.q.c2}} $$
2. Lo que elige. El operador con mejor nota en esa situación recibe la mitad de los hijos. Los otros diez, 5 de cada 100 cada uno.
$$ a^{*} = \arg\max_{a}\; Q\,(s, a) $$
$$ p_{a^{*}} = 0.50 \qquad p_a = 0.05 \quad (a \neq a^{*}) $$
3. El premio. Lo que sube el nivel L del robot en los 10 tramos siguientes, cada vez con menos peso, menos lo que subían desde ese nivel las corridas al azar.
$$ G_k = \sum_{j=0}^{9} \gamma^{\,j}\,(L_{k+j+1} - L_{k+j}) \;-\; b_k\,(L_k) \qquad \gamma = {{marco.q.gamma}} $$
4. La nota. El promedio de los n premios que hubo en esa casilla, más lo que la tabla espera después. La nota aprendida sin mirar la red pesa como w = {{marco.q.peso|v}} decisiones más.
$$ m_k = G_k + \gamma^{10}\,\max_{a}\; Q\,(s_{k+10}, a) $$
$$ Q\,(s, a) \leftarrow \dfrac{\sum_k \, m_k \;+\; w\,Q_{\,0}\,(a)}{n + w} $$
5. El entrenamiento. Primero todo al azar. Después, hasta cuatro tandas en que una parte de las decisiones, épsilon, es al azar. En la prueba, ninguna.
$$ \varepsilon = 0.3,\;\; 0.2,\;\; 0.1,\;\; 0.1 \qquad \mathrm{prueba:}\;\; \varepsilon = 0 $$
