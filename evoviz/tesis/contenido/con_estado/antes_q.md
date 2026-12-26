---
id: antes_q
tipo: tabla
orden: 90
titulo: ¿Qué se probó antes como AOS con estado?
corto: Lo que se probó antes
respuesta: Reglas escritas a mano, tablas que aprendían dentro de la corrida, una versión anterior con árboles y otras formas de aprendizaje por refuerzo. Ninguna quedó. Las de noviembre rendían menos que el AOS sin estado. La de árboles llegó a {{antesq.arboles}} en el doble péndulo, pero pedía {{antesq.arboles.gasto}} previas.
estado: listo
tabla: antes_q
grafico: enlinea
seccion: 18, 19, 23, 35.2, 56, 57.1, 58.2, 62
datos: results/todo_lo_probado.csv, results/rl_episodios.csv, results/peores10_mullo.csv, results/piloto.csv
etiquetas: versiones anteriores, árboles, SARSA, PPO, MW, Q-learning
relacionados: q_esquema, no_funciono, familias, preg_versiones, preg_ppo_sarsa
ver: carpeta mullo/F2P20_idp mjidp crit_a1,fija_a1 | Ver al doble péndulo con la versión de árboles y con la mezcla fija
a_mano: 23, 10, 50, 40, 500, 20, 30, 100
---
## Pie
Lo que se probó como AOS con estado antes de llegar al Q-learning tabular de la tesis: cuánto dio en el doble péndulo y por qué se dejó. Cada fila se compara con su propia referencia, porque no todas parten de la misma mezcla ni duran lo mismo.

## Qué muestra
Las primeras, de octubre y noviembre, le agregaban un dato al AOS sin estado de entonces: qué tan bueno es el padre, cuánto creció la red o si la búsqueda sigue mejorando. Unas lo usaban con reglas escritas a mano y otras aprendían dentro de la corrida. En el doble péndulo todas rindieron menos que él.

Después vino una versión anterior que, con árboles, predecía cuánto avanzaría el robot con cada mezcla. Quedó cerca de Optuna, pero para entrenarla hacían falta {{antesq.arboles.gasto}} enteras. Era otro afinado, y más caro.

Las últimas son de aprendizaje por refuerzo. Dos aprendían dentro de la corrida: una no se distingue de AP y la otra rindió menos que una mezcla fija corregida a mano. La primera que se entrenó antes premiaba lo que sube en el momento y apenas pasaba de decidir al azar: {{antesq.corto|v}} contra {{qent.idp.azar}}. La que quedó mira diez tramos hacia adelante, y en su primera tanda dio {{qent.idp.t1}}.

## Cómo se hizo
Cada fila sale del inventario de todo lo probado. Hasta el 23 de diciembre son {{def.versiones.con}} versiones de AOS con estado. Después se probaron {{def.versiones.con.despues}} más, contando la de la tesis. La tabla junta las que se parecen.

Los niveles de noviembre son promedios de a lo más 10 semillas. Los que parten de las 10 peores mezclas son de 50 corridas y los de entrenamiento, de 40.

## Se puede escribir
- Antes del Q-learning tabular de la tesis se probaron {{def.versiones.con}} AOS con estado, y ninguno quedó.
- Una versión anterior, con árboles, llegó a {{antesq.arboles}} en el doble péndulo y a {{antesq.arboles.hopper}} en Hopper desde las 10 peores mezclas. Pedía más de 500 corridas enteras previas por robot; Optuna gasta {{gasto.optuna}}.
- Premiar sólo lo que sube el robot en el mismo tramo no sirvió: en el entrenamiento esa versión dio {{antesq.corto}} y decidir al azar, {{qent.idp.azar}}.

## No se puede escribir
- Que SARSA y PPO no sirven aquí. Corrieron una sola tanda de entrenamiento y no llegaron a la prueba.
- Que todas se compararon en igualdad de condiciones. Cambian la partida, el plazo y las semillas.

## Ojo
- Con tantas versiones, alguna puede quedar arriba por suerte. Por eso la que quede se confirma con semillas nuevas.
- Entre las dos versiones del Q-learning entrenado no cambió sólo el premio. La segunda aprendió con 40 medias corridas más y sorteaba menos decisiones, 20 de cada 100 en vez de 30.
- La tabla muestra sólo el doble péndulo, que es donde la mezcla más importa.
- La regla que cuida el tamaño de la red sirvió después como instrumento, para probar si el tamaño es una causa.
