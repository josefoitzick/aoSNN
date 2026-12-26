# Todo lo que se ha probado (octubre a 25 de diciembre de 2026)

Resumen de una página. La lista completa está en `neat-snn/results/todo_lo_probado.csv`: 421 filas, una por prueba, con qué se comparó, cuántas semillas, el resultado con su intervalo y de dónde sale. La armaron cuatro revisiones por separado, otras dos comprobaron cada fila contra las corridas o las notas, y una última buscó lo que faltaba.

## Cuántas cosas son

| | Variantes corridas |
|---|---|
| AOS sin estado | 71: 65 de nueve métodos conocidos (MW, AP, PM, UCB, FRRMAB, RecPM, AUC-MAB, F-AUC-MAB y DYTS) y 6 ideas propias. 19 son de octubre, 43 de la fase 1, 8 de la fase 2 y 1 de diciembre |
| AOS con estado | 19 (2 en octubre, 7 en noviembre que deciden durante la corrida, 4 de árboles y 6 simples en diciembre) |
| Corridas guardadas hasta el 22 de diciembre | 32 652 |

Ese conteo llega hasta el 23 de diciembre. Después corrieron 7 variantes más de AOS sin estado (AP con el tamaño en el premio, con dos pesos; los dos gemelos de una sola fila; AP con el premio que mira la red, y AP con la máscara de operadores, con la regla de empates del NEAT original y sin ella) y 6 de AOS con estado, todas Q-learning tabular.

**Esto hay que decirlo en la tesis:** el AOS con estado final (Q-learning tabular) se eligió después de 19 variantes, mirando estos mismos tres robots. Por eso se repite con 10 semillas nuevas por mezcla antes de escribir nada a su favor. El AOS con estado simple que cuidaba el tamaño se descartó el 23 de diciembre, y su prueba en otras seis tareas se retiró sin leer.

## Agregado el 24 de diciembre (20:44)

El autor decidió el 23 en la noche que el AOS con estado de la tesis es aprendizaje por refuerzo clásico, no los árboles ni el que cuidaba el tamaño. Lo que sigue va después de las 19 variantes de arriba.

| Qué se probó | Qué salió |
|---|---|
| **Q-learning tabular entrenado antes,** 10 peores mezclas del péndulo, desde el inicio | 38.6 s; AOS sin estado (AP) 36.9, repartir parejo 16.5, Optuna 36.0. Pide siempre el mismo operador: ahí no usó el estado. La primera versión, que premiaba sólo el tramo mismo, se detuvo por mala |
| **Q-learning tabular entrenado antes,** rescate a mitad de corrida, péndulo, 120 redes dañadas | **20.5 s; AOS sin estado (AP) 4.0;** seguir igual 1.8. Sin mirar la red 24.9 y la mezcla escrita a mano 27.3 |
| **El mismo, en corridas normales de NEAT** que se llenaron de neuronas, péndulo, 40 corridas | **29.8 s; AOS sin estado (AP) 20.0;** seguir igual 15.7; repartir parejo 25.3. Con dos semillas: Q-learning 31.2, sin mirar la red 24.7, escrita a mano 30.0 y mezcla fija que borra lo mismo 34.2 |
| Q-learning que aprende dentro de la corrida con el premio de AP, péndulo | 36.9 s, igual que AP |
| AP con el tamaño de la red dentro del premio (dos pesos), péndulo | 34.1 y 34.3 s, igual o algo menos que AP |
| Q-learning tabular entrenado antes, 10 peores mezclas de Hopper | **13.3 m;** mezcla mala 6.0, AOS sin estado (AP) 12.3, repartir parejo 13.4, Optuna 13.5. Contra AP, +1.0 m [−0.1, +2.1]: puede ser azar |
| SARSA y PPO | No llegaron a la prueba. Alcanzaron a entrenar una tanda de 40 medias corridas cada uno en el péndulo (25.0 y 14.9 s) y se retiraron el 24 de diciembre |
| Q-learning, su gemelo y AP con un premio que mira la red, 120 redes dañadas del péndulo | AP 28.8 s (con el premio de siempre, 5.6); Q-learning 31.0; una sola fila 30.9; escrita a mano 33.1. Desde las 10 peores mezclas, en la cola de xi |

## Qué salió, por pregunta

El intervalo entre corchetes es de 95 %. «×1.20» quiere decir 20 % más que aquello con que se compara.

| Pregunta | Qué se probó | Qué salió |
|---|---|---|
| **¿En qué tareas gana un AOS sin estado?** (octubre, variante MW contra las tasas estándar, 150 redes) | Doble péndulo clásico y CartPole con ruido | +61 % y +24 % en el entrenamiento, pero las redes memorizaban los episodios. Con episodios nuevos, +30 % [7, 57] en una máquina y +19 % [−12, 62] en la otra; CartPole, +3 % [−3, 8] |
| | Doble péndulo de MuJoCo con un controlador flojo (aguanta de 1 a 6 s de 50) | Con ventana de 100 o 200 ms gana, de +14 a +100 %. Con 50 ms queda abajo (−11 % [−19, −2] y −5 % [−16, 9]) y decidiendo cada 20 ms empata |
| | El mismo robot con un controlador mejor (24 a 46 s) | +34 % [7, 70] a 600 generaciones y +1 % [−3, 5] a 1500, cuando los dos llegan a 46 s. Con más ganancia, +4 % [−12, 24] |
| | Walker2d y HalfCheetah sin velocidades, LunarLander, Reacher, CartPole viendo sólo velocidades, péndulos, memoria | Walker2d −33 % [−47, −17]; CartPole con velocidades −14 y −18 %; el resto empata |
| **¿Qué controlador usar?** (fase 0) | 3 codificadores × 5 lectores × 10 ganancias en cuatro robots | Corriente con traza de 50 ms: 0.97 de lo mejor en los cuatro. El siguiente, 0.64 |
| **¿Importa la mezcla de operadores?** | Uniforme contra la afinada con Optuna, 150 redes | Poco: péndulo ×1.10, Hopper ×1.03, Walker2d ×1.08 |
| | Lo mismo con 20 redes y 7500 generaciones | Péndulo ×2.71 [1.99, 4.06]; Hopper ×1.02 en una máquina y ×1.19 en la otra; en Walker2d la mejor de 30 fue la uniforme |
| | Cien mezclas al azar, 20 redes | Péndulo de 2.0 a 39.3 s; Hopper de 3.9 a 15.7 m; Walker2d de 3.2 a 15.7 m. En Walker2d pesa más la semilla que la mezcla |
| **¿Qué AOS sin estado es mejor?** (fase 1) | 37 variantes, 150 redes | Ninguna supera a repartir parejo. UCB pierde en los tres robots |
| | Las mismas, 20 redes, desde la uniforme | Promedio de las 27 de MW, PM, AP, FRRMAB y RecPM contra repartir parejo: péndulo +16.2 s [10.1, 22.0], Hopper −1.5 m [−3.0, 0.0], Walker2d −2.1 m [−3.7, −0.6]. Las de UCB y AUC-MAB pierden en los tres |
| | AP, el elegido, desde cinco mezclas al azar, 20 redes | Contra la misma mezcla fija: péndulo ×2.66 [2.12, 3.54], Hopper ×1.11 [0.94, 1.29], Walker2d ×0.93 [0.82, 1.06] |
| **¿Y con otra manera de premiar?** | Comparar al hijo con su padre en los mismos episodios, premio retrasado, premio a los abuelos, premiar sólo lo que supera al campeón, dos poblaciones que compiten, cada red con su mezcla | Ninguna mejora. Todas aprenden casi la misma mezcla en los tres robots |
| **¿Y mirando el estado durante la corrida?** | Una mezcla según el nivel del padre (octubre); Q-learning tabular con premio por avance, frenos al crecimiento, compuerta, mezcla heredada (noviembre) | Ninguna de las nueve le gana con claridad al AOS sin estado |
| **¿Y aprendiendo el estado antes, con corridas pasadas?** | Cuatro versiones con árboles | Llegan al nivel de Optuna desde casi todas las partidas. Contra AP con 20 redes: péndulo ×1.05, Hopper ×1.10, Walker2d ×1.30 [1.14, 1.47]. Piden más de 500 corridas previas por robot |
| **¿Conviene cambiar la mezcla a mitad de la corrida?** | 19 cambios, confirmados con 20 semillas | Sólo 2 mejoran (×1.06 y ×1.09), y esa mezcla puesta desde el inicio rinde lo mismo |
| | Cambiar la tarea a mitad de camino: motor invertido, caminar hacia atrás, otra gravedad | 0 de 96 cambios de mezcla mejoran cuando se invierte el motor o el sentido. La prueba de gravedad se cortó a la mitad |
| **¿Son los operadores?** | Seis operadores nuevos en vez de once | Rinden bastante menos, con y sin AOS sin estado |
| **¿Qué arruina a una mezcla?** (diciembre) | Forma de la red en 2132 corridas viejas y en las cien mezclas | La que saca a la red de su tamaño rinde menos: 12.9 contra 30.6 s en el péndulo, 10.9 contra 13.2 m en Hopper |
| | Quitarle «agregar neurona» a la uniforme en el péndulo | De 13.5 a 34.1 s |
| **¿Sirve un AOS con estado que cuide el tamaño?** | Seis versiones; quedó la que hace el cambio más chico posible a la mezcla | Péndulo, 10 peores mezclas: 2.8 → 35.8 s (AP 36.9, Optuna 36.0). Sin operadores que borren: 35.0 s contra 6.3 de AP. Hopper y Walker2d, en la cola |

## Qué se corrige con esta revisión

- La versión del AOS con estado de árboles que da el paso completo se descartó con 7 semillas. Con las 10, la diferencia que la descartaba ya no es clara (×0.94 [0.87, 1.01]) y su peor caso es mejor: 0.90 contra 0.79. Por la regla de entonces habría reemplazado a la de 11 datos. No cambia la versión de 4 datos, que es la que quedó.
- «¿Conviene otra mezcla al principio?» se da por no concluida, no por cerrada: el intervalo llega hasta 31 % en el péndulo y 12 % en Hopper, y la regla pedía menos de 10 %.
- En noviembre se escribió que el daño de la uniforme en el péndulo «no es el tamaño de la red». Lo de diciembre lo contradice: no usar esa frase.
- Los resultados de las secciones 20, 22, 23 y 24 de la metodología estaban sólo en `CLAUDE.md`. Ya están en la metodología (20.1, 22.1, 23.1 y 24.1), recalculados con todas las semillas.
- Las corridas viejas se miraron con muchas medidas distintas entre el 22 y el 23 de diciembre. Lo que salió de ahí se presenta como pista, y vale como resultado sólo lo que después se confirmó con corridas nuevas y una regla escrita antes.

## Qué falta correr (todo en xi; fechas estimadas)

| Qué | Cuándo |
|---|---|
| Q-learning entrenado antes, 10 peores mezclas de Walker2d | 28 de diciembre |
| Q-learning y AOS sin estado (AP) con el premio nuevo, tres robots | corren del 26 al 28; se leen desde el 29 |
| Líneas de referencia de Walker2d, y AP con los mismos arreglos y el premio de siempre | 29 de diciembre |
| Confirmación con 10 semillas nuevas por mezcla | 3 de enero |

Sin lectura encontrada: AP y el AOS con estado simple en Ant, y la mezcla de Optuna de Ant (parte está en mullo).
