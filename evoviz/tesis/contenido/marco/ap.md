---
id: ap
tipo: formula
orden: 50
titulo: ¿Cómo elige el AOS sin estado (AP)?
corto: AP, el AOS sin estado
respuesta: Le pone una nota a cada operador según cómo salen sus hijos. Al de mejor nota le da hasta {{ap.pmax|v}} de cada 100 hijos, y a cada uno de los otros diez le deja {{ap.pmin|v}}.
estado: listo
figura:
tabla: ap
grafico:
seccion: 11, 14, 19, 26
datos: src/selector.cpp, src/population.cpp, include/neat/config.hpp, scripts_mullo_f1b.sh
etiquetas: AP, Adaptive Pursuit, persecución, premio, crédito, nota, linaje, beta, algoritmo
relacionados: familias, qlearning, op_reparto, por_que_ap, ap_premio, ap_senal
ver:
a_mano: 0, 1, 4, 5, 9, 37, 100, 0.5
---
## Pie
Cómo elige operadores el AOS sin estado (AP). Se repite al final de cada generación. La mezcla que sale del paso 5 es la que usan los hijos de la generación siguiente.

## Qué muestra
AP viene de «Adaptive Pursuit», persecución adaptativa. Cuando termina una generación, le pone una nota a cada operador y mueve la mezcla hacia el que tiene la mejor.

La nota sale de los hijos. Los de una generación se ordenan por cuánto mejoraron a su padre, y a un operador le va bien si los suyos quedan arriba. Importa el lugar y no cuánto subió el puntaje, así que da lo mismo si el robot se mide en segundos o en metros.

La persecución es rápida. Partiendo de la mezcla uniforme, al operador con mejor nota le bastan dos generaciones para pasar de 9 a {{ap.sube2|v}} de cada 100 hijos. Los demás nunca bajan de {{ap.pmin|v}}. Eso le permite cambiar de favorito más adelante.

AP no mira la red. Sólo sabe qué operador viene dando mejores hijos, y por eso es un AOS sin estado.

## Cómo se hizo
La regla de los pasos 4 y 5 es la de {{ref.thierens2005}}. Él la probó en un problema artificial de cinco operadores. Aquí los hijos de una generación se evalúan todos juntos, así que la mezcla se mueve una vez por generación.

Lo que se agregó es el premio. En vez de lo que subió el puntaje se usa el lugar entre los hermanos de generación, y una parte llega a los operadores que crearon a los antepasados.

Esta versión salió de comparar 37 variantes de 9 métodos en los tres robots, antes de las pruebas finales.

## Se puede escribir
- El AOS sin estado sigue la regla de persecución de {{ref.thierens2005}}: después de cada generación acerca al operador de mejor nota a {{ap.pmax}} de los hijos y a los demás a {{ap.pmin}}, con β = {{ap.beta}}.
- El premio es el lugar del hijo entre los de su generación, ordenados por cuánto mejoraron a su padre. No depende de la unidad del puntaje y sirve con los mismos valores en los tres robots.
- Aprende dentro de la misma corrida. No necesita corridas previas.

## No se puede escribir
- Que es el algoritmo original sin cambios. La regla de persecución es la misma; el premio y la forma de promediar la nota, no.
- Que mira cuántas neuronas o conexiones tiene la red. Eso lo hace el AOS con estado.
- Que descubre lo que pide cada robot. En los tres termina pidiendo sobre todo borrar neurona.

## Ojo
- Mira un solo paso: premia al operador por el hijo que acaba de crear, no por hasta dónde llega la corrida.
- El premio que reciben los antepasados nunca pasa de 0.5, y el premio promedio es 0.5. Se pensó para reconocerles algo, pero casi siempre le baja la nota a su operador.
- La primera generación usa la mezcla de partida. Un operador que todavía no tiene premios lleva nota 0.
- Si el operador que sale no se puede aplicar, se sortea otro. Al tercer intento fallido el hijo nace sin cambio, y con AP pasa seguido: {{op.idp.ap.ninguno|v}} de cada 100 hijos en el doble péndulo.

## LaTeX
1. Cuánto mejoró el hijo. Su puntaje menos el de su padre. Si tuvo dos, se compara con el mejor.
$$ \Delta_j = f_j - \max_{p\,\in\,\mathrm{padres}(j)} f_p $$
2. El premio. Los N hijos de la generación se ordenan por esa mejora. El premio es el lugar en la fila: 0 para el último, 1 para el primero. Los que empatan reciben el lugar promedio.
$$ r_j = \dfrac{\#\{\,m : \Delta_m < \Delta_j\,\}}{N - 1} $$
3. Una parte para los antepasados. Si el hijo quedó en la mitad de arriba, también cobran los operadores que crearon a sus {{ap.linaje}} más cercanos, cada vez menos.
$$ r_j^{(k)} = {{ap.gamma}}^{\,k}\; r_j \qquad k = 1, \ldots, {{ap.linaje}} $$
4. La nota. El promedio de los últimos {{ap.ventana}} de ese operador.
$$ q_i = \dfrac{1}{|V_i|}\,\sum_{r\,\in\,V_i} r $$
5. La persecución. El de mejor nota se acerca al máximo y los demás, al mínimo. En cada generación recorren una parte β = {{ap.beta}} de lo que les falta.
$$ i^{\star} = \arg\max_i\; q_i $$
$$ p_{i^{\star}} \leftarrow p_{i^{\star}} + \beta\,(p_{\max} - p_{i^{\star}}) $$
$$ p_i \leftarrow p_i + \beta\,(p_{\min} - p_i) \qquad i \neq i^{\star} $$
$$ p_{\max} = 1 - (n - 1)\,p_{\min} $$
