---
id: idea
tipo: diagrama
orden: 10
titulo: ¿De qué trata la tesis?
corto: La idea de la tesis
respuesta: Aquí cada red nueva de NEAT nace con un cambio. Hay {{marco.ops|v}} clases de cambio, los operadores, y la tesis compara tres maneras de elegir cuál toca: una mezcla fija, un AOS sin estado y un AOS con estado.
estado: listo
figura: idea
tabla:
grafico:
seccion: 14, 26, 56, 58.4
datos: evoviz/tesis/datos/idea_ap.csv, data/politica/rl/qn_hopper.txt, src/population.cpp
etiquetas: NEAT, operador, mezcla, selección adaptativa, generación, hijo, ciclo
relacionados: neat, familias, op_mapa, op_tiempo, pregunta
ver: explicar hopper 1 | Ver cómo aprende un robot
a_mano: 701, 3750
---
## Pie
La idea de la tesis. Arriba, una vuelta de NEAT: las redes controlan al robot, las de mejor puntaje tienen hijos y cada hijo recibe a lo más un cambio. Abajo, las tres maneras de elegir ese cambio. Las barras dicen cuántos hijos recibe cada uno de los {{marco.ops|v}} operadores al comienzo, a la mitad y al final. La mezcla fija del ejemplo son las tasas estándar de NEAT. El reparto del AOS sin estado es de una corrida de Hopper, elegida porque cambia de favorito. El del AOS con estado sale de la tabla que aprendió en ese robot, para una secuencia de redes puesta de ejemplo. Las redes y los hijos son dibujos.

## Qué muestra
NEAT evoluciona redes de neuronas. Prueba una población de redes en el robot, deja que las mejores tengan hijos y repite miles de veces. Nadie le dice a la red cómo moverse. Lo único que recibe es un puntaje.

Cada hijo nace con un cambio en su red: una neurona más, una conexión menos, otros pesos. Esas clases de cambio son los operadores. Cuántos hijos le tocan a cada una es la mezcla, y alguien tiene que decidirla.

En el NEAT original se decide antes de empezar y no se toca más. La selección adaptativa de operadores (AOS) la va cambiando sola, mientras la corrida avanza. Un AOS sin estado se guía por cómo salieron los últimos hijos. Un AOS con estado mira cómo está la red en ese momento.

## Cómo se hizo
Los tres repartos son datos. El de la mezcla fija son las tasas estándar. El del AOS sin estado (AP) se leyó de una corrida de Hopper, la de semilla 701, al principio, en la generación 3750 y al final.

El del AOS con estado (Q-learning tabular) sale de dos filas de su tabla de Hopper. Si la red está como al comienzo pide invertir el signo de una conexión; si tiene más de {{marco.q.n2|v}} veces las neuronas del comienzo pide borrar una. La secuencia de redes del dibujo es un ejemplo.

## Se puede escribir
- El NEAT de esta tesis crea cada red nueva con un cambio elegido entre {{marco.ops}}. A cuántos hijos recibe cada operador se le llama aquí mezcla de operadores.
- La selección adaptativa de operadores (AOS) cambia esa mezcla durante la corrida. Un AOS sin estado usa lo que pasó con los hijos de cada operador. Un AOS con estado usa cómo está la búsqueda en ese momento, que en esta tesis es el tamaño de la red.
- La tesis compara las dos familias entre sí y con mezclas fijas, en tres robots simulados que se controlan con redes de neuronas de pulsos.

## No se puede escribir
- Que en NEAT cada hijo recibe a lo más un cambio. Así se programó aquí, para saber a qué operador se debe cada hijo. En {{ref.stanley2002}} cada clase de cambio tiene su propia probabilidad.
- Que el AOS con estado aprende mientras corre. Su tabla se aprende antes, con otras corridas del mismo robot.
- Que una mezcla que cambia sola rinde más que una fija. Es lo que se quiere averiguar.

## Ojo
- La corrida del AOS sin estado se eligió porque deja ver el cambio: de las diez que hay, es la única con un favorito distinto en los tres momentos. Lo que más pide en Hopper es borrar neurona, en {{op.hopper.ap.primero}} de las generaciones.
- El dibujo de los padres simplifica. NEAT reparte las redes en grupos de redes parecidas, las especies, y cada una compite con las de la suya.
