---
id: mezclas
tipo: tabla
orden: 60
titulo: ¿Qué contiene cada mezcla fija?
corto: Las mezclas fijas
respuesta: Cuántos de cada 100 hijos pide cada mezcla con cada operador. La estándar le da la mitad a perturbar pesos, la uniforme reparte parejo y las de Optuna cambian de un robot a otro.
estado: listo
tabla: mezclas
grafico:
seccion: 8, 15, 34, 35
datos: src/operators.cpp, data/rates/azar100.txt, data/rates/idp_optuna20.txt, data/rates/hopper_optuna20.txt, data/rates/walker_optuna20.txt, data/rates/idp_optuna2.txt, data/rates/hopper_optuna2.txt, data/rates/walker_optuna2.txt
etiquetas: mezcla, tasas estándar, uniforme, Optuna, operadores, invertir signo, perturbar pesos
relacionados: optuna, op_mapa, op_reparto, cien_mezclas, metodos_parametros
ver: casilla 2 0 2 hopper | Ver a Hopper con la mezcla de Optuna
a_mano: 0.5, 1, 3, 5, 11, 20, 25, 30, 36, 38, 60, 85, 96, 100, 150
---
## Pie
De cada 100 hijos, cuántos pide cada mezcla con cada operador. Una mezcla fija no cambia durante la corrida. Las de Optuna se buscaron aparte para cada robot, con 20 redes y con 150. En Walker2d con 20 redes la elegida fue la uniforme.

## Qué muestra
Una mezcla dice cuánto se usa cada operador. Son 11 porcentajes, y mientras no cambien se habla de una mezcla fija.

La estándar carga los pesos: 60 de cada 100 hijos cambian los suyos, y el resto toca la forma de la red o la dinámica de las neuronas. La uniforme no prefiere a ninguno.

Sin contar a la uniforme, Optuna eligió cuatro mezclas distintas. Se parecen poco entre sí, pero coinciden en dos cosas. Piden invertir signo mucho más que la estándar, entre {{tasa.idp_amplios.flip_polarity|v}} y {{tasa.hopper_limitados.flip_polarity}} contra {{tasa.estandar.flip_polarity}}. Y perturbar pesos mucho menos, a lo más {{tasa.idp_amplios.perturb_w}} contra {{tasa.estandar.perturb_w}}.

## Cómo se hizo
Las tasas estándar son las que trae el programa desde el comienzo, y no se afinaron. No hay una sola mezcla estándar de NEAT. Los programas que siguen a {{ref.stanley2002}} ponen en los pesos entre 85 y 96 de cada 100 hijos, y las bibliotecas más nuevas, entre 36 y 38. La nuestra queda en medio.

Cada mezcla de Optuna es la mejor de 30 que se probaron en ese robot y con esa cantidad de redes. Ningún operador podía bajar de 0.5 %.

Con 150 redes el doble péndulo y Hopper tienen la misma. No es un error: ahí se probaron las mismas 30 mezclas en los dos, y en los dos ganó la número 25.

Las cien mezclas al azar del capítulo siguiente también son fijas. Se sortearon una vez y son las mismas en los tres robots. El sorteo es una distribución de Dirichlet con sus 11 parámetros en 1, que hace igual de probable cualquier reparto. A cada operador se le dejó un mínimo de 0.5 %.

## Se puede escribir
- Como NEAT estándar se usa una mezcla con {{tasa.estandar.perturb_w}} de los hijos para perturbar pesos, {{tasa.estandar.add_conn}} para agregar conexión y {{tasa.estandar.reassign_w}} para reasignar un peso. Los otros ocho operadores reciben entre 1 y 5 % cada uno.
- La mezcla uniforme le da a cada uno de los 11 operadores la misma parte de los hijos, {{tasa.uniforme.add_conn}}.
- La mezcla de Optuna para el doble péndulo con 20 redes pide sobre todo cambiar la constante de tiempo ({{tasa.idp_limitados.tau}}), agregar conexión ({{tasa.idp_limitados.add_conn}}) e invertir signo ({{tasa.idp_limitados.flip_polarity}}). La de Hopper, invertir signo ({{tasa.hopper_limitados.flip_polarity}}), agregar conexión ({{tasa.hopper_limitados.add_conn}}) y cambiar la corriente base ({{tasa.hopper_limitados.i_offset}}).

## No se puede escribir
- Que las tasas estándar son «las de NEAT». Son una elección dentro de lo que se usa, y hay que decir cuál.
- Que un operador es mejor porque Optuna le dio más hijos. Se eligió la mezcla entera, la mejor de 30, con 3 corridas cada una.

## Ojo
- Lo que se pide no siempre es lo que ocurre. Si un operador no se puede aplicar a un hijo, se sortea otro. En una red sin neuronas ocultas, por ejemplo, no hay cuál borrar.
- En los gráficos el nombre «NEAT con las tasas estándar» se refiere siempre a esta mezcla.
