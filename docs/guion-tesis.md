# Guion de la tesis (27 de diciembre de 2026)

Reemplaza al del 24 de diciembre. De dónde sale cada número está en `docs/guion-fuentes.md`. **Pendiente** quiere decir que está corriendo o en la cola de xi. Las figuras definitivas, con su pie y su tabla, están en la pestaña Tesis de `evoviz`, y listas para pegar en `~/Escritorio/aoSNN/informe_tesis/`. Las que se nombran aquí con su archivo son las primeras versiones, en `neat-snn/results/figs_azar100/`.

## La tesis en cinco frases

1. NEAT mejora de a poco la red de neuronas que controla a un robot. Cada red nueva recibe a lo más uno de once cambios, los *operadores*: agregar una neurona, borrar una conexión, cambiar pesos y otros. Alguien decide cuánto se usa cada uno. A ese reparto le decimos *mezcla*. Una mala mezcla hunde al péndulo doble; a Hopper y a Walker2d los daña menos.
2. Las mezclas malas dejan la red deformada: llena de neuronas o casi sin conexiones. En el péndulo se probó que eso es una causa. En los otros dos sólo se sabe que van juntas.
3. Un *AOS sin estado* cambia la mezcla solo, según cómo salen los hijos. El de la tesis es *Adaptive Pursuit* (AP). Sube el promedio de 10 de las peores mezclas en los tres robots. Pero sólo en el péndulo rinde más que repartir parejo entre los once operadores.
4. Un *AOS con estado* mira además cómo está la red. El de la tesis es un Q-learning tabular, puesto desde el comienzo. También sube esas mezclas en los tres robots, en la primera prueba: 38.6 s en el péndulo, 13.3 m en Hopper y 12.8 m en Walker2d. En Walker2d rinde más que AP, y falta repetirlo. Ahí no se demostró que rinda más que repartir parejo. En los otros dos todavía no se puede decir que rinda más que AP.
5. Lo mejor que se logra es más o menos el nivel de una buena mezcla fija. En Walker2d el Q-learning quedó más arriba que eso, y todavía puede ser azar. Otros métodos publicados llegan más lejos. En Hopper y Walker2d, casi nada de esa distancia está en qué operador se usa.

*Faltan dos respuestas:* si lo del AOS con estado se repite con semillas nuevas, y si el AOS sin estado mejora al cambiarle el premio.

**Cómo se midió.** Las redes son de neuronas de pulsos (Izhikevich). Cada corrida lleva 20 redes por 7500 generaciones (*corrida entera*) o por 3750 (*media corrida*). El examen son 100 episodios nuevos: segundos en pie en el péndulo (tope, 50) y metros recorridos en los otros dos. Otra *semilla* es la misma corrida con otro azar. *Fracasar* es no llegar a la mitad de lo que da la mezcla que encontró Optuna en 30 trials. Una red está *llena* si pasa de 32 neuronas ocultas. Entre corchetes va el intervalo de 95 % (de 97.5 % cuando el Q-learning se compara con AP): si incluye el cero, la diferencia todavía puede ser azar.

## El hilo

### 1. ¿Importa la mezcla? (`cien_mezclas.png`)

Cien mezclas al azar por robot, a media corrida, con dos semillas cada una.

| | Péndulo | Hopper | Walker2d |
|---|---|---|---|
| la peor, el promedio y la mejor | 2.0, 18.4 y 39.3 s | 3.9, 11.8 y 15.7 m | 3.2, 8.7 y 15.7 m |
| repartir parejo; mezcla de Optuna | 15.4; 36.4 s | 12.6; 11.5 m | 10.8 m; eligió repartir parejo |
| cuánto cambia entre mezclas; entre semillas | 10.1; 9.4 s | 1.6; 2.8 m | 0.9; 3.5 m |
| mezclas que fracasan, de 100, descontado el azar | 51 | 0 | 0 |

En el péndulo importa mucho. En Hopper casi cualquiera sirve: unas 91 de 100 llegan al 80 % de la de Optuna (en el péndulo, unas 20). En Walker2d no se puede contar cuántas sirven, porque la suerte de la semilla pesa más que la mezcla. Sí se sabe que, en promedio, las cien dan menos que repartir parejo.

### 2. ¿Qué arruina a una mezcla? (`tamano.png`, `tres_sensores.png`)

*En las cien mezclas, a media corrida.* Las que conservan la forma de la red dan 30.6 s, 13.2 m y 9.6 m; las que la deforman, 12.9 s, 10.9 m y 8.0 m. Operador por operador, sólo agregar neuronas baja el nivel en los tres.

*En el péndulo la forma es una causa (corridas enteras).* Con la misma mezcla, la red normal da 37.1 s; con un cuarto de las conexiones, 17.0; con cuatro veces las neuronas, 3.0. El tamaño lo mantuvo un programa aparte, que no es un método de la tesis. En los otros dos robots esa prueba no se terminó.

*Por qué el péndulo es más frágil (media corrida).* A 67 de cada 100 redes que fracasan les falta una de tres señales: el ángulo entre las barras y la velocidad de giro de cada una. De las que no fracasan, a ninguna. En el péndulo cada sensor llega a sólo 2 neuronas de motor; en Hopper, a 6, y en Walker2d, a 12. Perder una señal explica cerca de un tercio de lo que le falta ahí a repartir parejo para llegar a Optuna. No está probado que sea la causa.

### 3 y 4. Desde 10 de las peores mezclas (figura principal, `peores10_tres.png`)

Corridas enteras con semillas nuevas. Las 10 se eligieron con 6 semillas a media corrida; puede haber otras igual de malas. Cada casilla son 50 corridas; las tasas estándar y la mezcla de Optuna, 40. Las tres filas de referencia no parten de la mezcla mala: son otras corridas.

| | Péndulo (s) | Hopper (m) | Walker2d (m) |
|---|---|---|---|
| seguir con la mezcla mala | 2.8 | 6.0 | 8.0 |
| *referencia:* repartir parejo | 16.5 | 13.4 | 11.7 |
| *referencia:* NEAT con las tasas estándar (60 % a los pesos) | 25.4 | 10.8 | **pendiente** |
| *referencia:* mezcla de Optuna | 36.0 | 13.5 | es repartir parejo |
| AOS sin estado (AP) | 36.9 | 12.3 | 10.4 |
| AOS con estado (Q-learning tabular) | 38.6 | 13.3 | 12.8 |

(En la figura de la app, la línea de arriba es la mezcla de Optuna y la de abajo, seguir con la mezcla mala.)

**3. AOS sin estado (AP).** Reparte según cuánto mejora cada hijo a su padre, sin mirar la red. Contra repartir parejo da 20.3 s más en el péndulo [13.8, 26.8], 1.1 m menos en Hopper [−2.3, +0.2] y 1.3 m menos en Walker2d [−2.9, +0.2]. Las dos últimas todavía pueden ser azar. En corridas anteriores de Walker2d, desde otras seis mezclas, da 2.9 m menos [−4.0, −1.7]; esa cuenta no tenía regla escrita antes y junta dos máquinas. Desde las 10 mezclas malas, su promedio es al menos el 89 % del de Optuna en los tres robots. El de repartir parejo baja al 46 % en el péndulo.

Por qué AP no rinde más es todavía una sospecha: su premio (`que_empuja.png`).

- Favorece al operador que menos hijos estropea, casi en el mismo orden en los tres robots. En otras 10 corridas por robot, que partieron de repartir parejo, lo que más pide es siempre borrar neurona: 75, 60 y 29 de cada 100 veces. Pedir no es recibir: muchas veces no hay ninguna que borrar y el hijo nace sin operador.
- En el péndulo eso le sirve, y parece una coincidencia: pide lo mismo en los tres robots, y el péndulo es el que lo necesita. Ahí, desde las 10 mezclas malas, la red termina llena en 10 de cada 100 corridas, contra 96 repartiendo parejo. En Walker2d pasa al revés, 40 contra 6. En Hopper son 26 y 30; ahí, aun entre las redes sanas (ni llenas ni sin una señal clave), AP rinde 1.5 m menos [−2.8, −0.3]. Esto último se miró sin regla previa.
- En las cien mezclas, lo que más sube al péndulo es agregar conexión, y a Walker2d, cambiar el signo de una conexión. AP casi no los pide: 3 y 6 de cada 100 veces. En Hopper, en cambio, borrar neurona es de lo que más sube: ahí el premio no basta como explicación.
- Ponerle al premio el tamaño de la red no lo mejoró en el péndulo: 34.1 y 34.3 s.
- **Pendiente** en los tres robots: AP con un premio nuevo, que además mira si el operador le arregló o le dañó la red al hijo (sensores sueltos y neuronas de más). Esas corridas llevan también dos arreglos del programa: la regla de empates del NEAT original y no sortear operadores que no se pueden usar. Por eso se comparan con AP con los mismos arreglos y el premio de siempre.

**4. AOS con estado (Q-learning tabular).** Es una tabla: según cuántas neuronas y conexiones tiene la red, dice qué operador recibe la mitad de los hijos. Decide cada 75 generaciones. Aprende de un premio, que es cuánto sube el robot en las 750 siguientes. Ese avance cambia mucho por azar: con lo que sube en 75 generaciones, distinguir al mejor operador del peor pide al menos 18, 61 y 25 corridas (`senales.png`). Por eso la tabla se entrena antes, con otras corridas.

- En la generación 75 deja la mezcla mala. Lo que se mide es casi empezar de nuevo, no reparar una red dañada.
- En Hopper el robot sube antes: en promedio durante la corrida va en 12.0 m, contra 10.0 de AP (×1.20 [1.07, 1.35], con 97.5 %), y va más arriba en 9 de las 10 mezclas. No aprende más rápido: su tabla ya viene aprendida. Se vio al mirar las curvas, sin regla escrita antes. En Walker2d, con la regla ya escrita (metodología, 62.7), también sube antes: 9.4 m contra 7.8 (×1.23 [1.06, 1.42], con 97.5 %). En el péndulo, con la regla ya escrita, no se puede decir: 31.0 s contra 27.7 (×1.13 [0.96, 1.33]).
- Mejora las 10 mezclas en los tres robots. AP mejora 10, 10 y 9.
- De 50 corridas por robot (péndulo, Hopper y Walker2d) fracasan 0, 0 y 4; con AP, 2, 3 y 8; repartiendo parejo, 28, 2 y 3; con la mezcla mala, 50, 29 y 15. Entregan una red llena 0, 0 y 4.
- Contra AP rinde más en Walker2d, en la primera prueba: 2.4 m [1.3, 3.5], con 97.5 %. En Hopper queda arriba, pero no con la seguridad que pide la regla: 1.0 m [−0.1, +2.1]. En el péndulo no se puede decir: 1.8 s [−1.3, +4.8].
- Contra repartir parejo da 22.1 s más en el péndulo [16.9, 27.3]. En Hopper no se puede decir que rinda más ni menos: 0.1 m menos [−1.5, +1.3]. En Walker2d tampoco: ×1.09 [0.90, 1.33], con 99 %.
- En el péndulo pide siempre agregar conexión. Es una mezcla fija elegida para ese robot, y mirar la red no hizo falta. En Hopper pide borrar neurona o cambiar el signo de una conexión, según cuántas conexiones hay; no se sabe si hizo falta mirarlas. En Walker2d pide siempre invertir signo: es otra mezcla fija.
- **Pendiente:** la repetición con semillas nuevas, y una versión con el premio nuevo que aprende dentro de la corrida, sin entrenarse antes.

### 5. ¿Qué tan lejos está la cota superior?

Hay dos cotas y no hay que confundirlas. En la figura principal, la de arriba es la mezcla de Optuna, o sea, una buena mezcla fija. En esta sección es lo que logran otros métodos publicados.

| | Péndulo | Hopper | Walker2d |
|---|---|---|---|
| lo mejor de la tabla anterior | 38.6 s | 13.5 m | 12.8 m |
| estrategias evolutivas publicadas, redes sin pulsos | al menos 48.7 s | 16.7 a 18.3 m | 15.9 a 18.0 m; OpenAI-ES, 32.7 |

En el péndulo Optuna, AP y el Q-learning quedan entre 36 y 39 s; en Hopper, esos tres y repartir parejo, entre 12 y 14 m. En Hopper y Walker2d, elegir siempre el mejor operador sumaría poco a repartir parejo: 0.1 a 0.25 m en Hopper y 0.3 a 0.7 m en Walker2d. Es una cuenta con corridas anteriores. En Walker2d el Q-learning quedó más arriba que eso, 1.1 m [−0.6, +2.8] sobre repartir parejo, y todavía puede ser azar. Lo que falta está en que el robot se cae (a lo más 13 s, 3.3 m y 4.1 m), en que no siempre va rápido (1.8 m en Hopper y 2.8 m en Walker2d) y en la suerte de la corrida. Estas partes no se suman.

Hay dos ayudas que no son elegir operadores. Una es elegir la red final con 30 episodios en vez de 4: en Hopper da 0.6 a 1.1 m más. La otra es usar 150 redes en vez de 20, con las mismas evaluaciones. Sube el promedio de 39 métodos en 10 s, 3.1 m y 2.9 m, pero no a todos por igual: en el péndulo da 22 s más a repartir parejo y sólo 1 s a AP.

### 6. Qué falta y para cuándo (fechas estimadas)

| Fecha | Qué termina |
|---|---|
| 29 de diciembre | Q-learning y AP con el premio nuevo, tres robots, y líneas de referencia de Walker2d |
| 30 de diciembre | control del premio nuevo |
| cerca del 3 de enero | confirmación: 10 semillas nuevas por mezcla, tres robots. Falta elegir cuál Q-learning se confirma; si es el entrenado antes, hay que lanzar sus corridas. La de AP con el premio nuevo va aparte y se lanza sólo si en la primera mirada vale la pena (metodología, 62.5) |
| 6 de enero | se cierran los datos y se escribe |

*Decidido por el autor (26 dic):* la tesis puede usar la regla de empates del NEAT original en las versiones con el premio nuevo: si los dos padres rinden igual, el hijo hereda la forma del más chico. Las demás corridas usan la otra, y se declara.

## Capítulos

| Capítulo | Estado |
|---|---|
| 1. Introducción; 2. Lo que ya existe | por escribir; material listo |
| 3. Cómo se midió | listo |
| 4. La mezcla (pasos 1 y 2) | datos listos |
| 5. AOS sin estado: 37 variantes, AP y paso 3 | falta el premio nuevo |
| 6. AOS con estado: paso 4 y lo descartado | falta el premio nuevo y la confirmación |
| 7. Límites (paso 5) y conclusiones | por escribir |

## Lo que hay que decir siempre

- En Hopper y Walker2d repartir parejo llega a lo mismo que Optuna (en Walker2d es la misma mezcla): parece quedar poco espacio para ganar. En Walker2d el Q-learning dio 12.8 m contra 11.7, y esa diferencia todavía puede ser azar.
- Los números del Q-learning son de la primera prueba. Hasta repetirla con 10 semillas nuevas por mezcla, lo de Walker2d frente a AP se cuenta como algo visto una vez, y a su favor no se escribe nada más.
- Su ventaja sobre AP se vio en Walker2d, una vez; en los otros dos todavía puede ser azar. Si de verdad es de 1.0 m en Hopper y 1.3 m en Walker2d, esa repetición la vería unas 3 de cada 4 veces, contando cada robot y los dos juntos.
- En el péndulo queda 2.6 s sobre Optuna, pero esa comparación no tenía regla escrita antes: no se afirma que la supere.
- El Q-learning gasta antes 220 medias corridas en el péndulo y 260 en cada uno de los otros dos; Optuna, 90 por robot. AP no se entrena antes.
- En Hopper y en Walker2d el Q-learning corrió en xi y sus rivales, en mullo, que es otra máquina. Lo mismo, corrido en las dos, da en xi 0.98 [0.92, 1.04] veces lo de mullo en Hopper y 0.99 [0.92, 1.06] en Walker2d.
- AP protege de una mala mezcla, no de cualquier mala configuración. En el péndulo, a media corrida, fracasan 9 de 10 corridas si no hay operadores que borren (6.3 s) y 8 de 10 si la red parte casi sin conexiones (11.6 s). Este Q-learning no se ha probado ahí.
- En el péndulo, no tocar la estructura de la red también basta si parte con todas sus conexiones: 32 a 36 s, a media corrida.
- El premio nuevo se diseñó después de ver cómo fallan estos mismos robots. AP con ese premio se mide una sola vez: si mejora, se dice que falta repetirlo.
- Elegir operadores según el tamaño de la red no es una idea nueva (Kennedy y Giraud-Carrier, 1999; Green, 2004).
- Las estrategias publicadas usan menos simulación: hasta 50 millones de pasos; nosotros, hasta 600. El Walker2d de esos artículos es una versión anterior: cambia el roce de los pies.
- Con 150 redes y 1000 generaciones casi no hay problema: en el péndulo repartir parejo da 35.8 s y Optuna, 39.5.
- Antes de este Q-learning se probaron 71 AOS sin estado y 19 AOS con estado (`docs/notes/todo-lo-probado.md`).

## Anexo: a mitad de corrida (sólo el péndulo; ya no es parte del hilo)

Con su premio de siempre, AP no repara una red ya dañada; el Q-learning sí. Una mezcla fija escrita a mano también: en la primera fila rinde más que el Q-learning, y en las otras dos no se distinguen.

| Segundos en pie | seguir igual | repartir parejo | AP | Q-learning | escrita a mano |
|---|---|---|---|---|---|
| 120 redes dañadas, media corrida más | 1.8 | 2.2 | 4.0 | 20.5 | 27.3 |
| las mismas, con el premio nuevo | 1.7 | 2.6 | 28.8 | 31.0 | 33.1 |
| 40 corridas normales llenas de neuronas, un cuarto de corrida más | 15.7 | 25.3 | 20.0 | 29.8 | 31.6 |

En la segunda fila el Q-learning es otro: aprende dentro de la corrida, sin entrenarse antes. Ahí, AP con los mismos arreglos del programa y el premio de siempre da 5.6. En la tercera, con el promedio de dos semillas, el Q-learning da 31.2 y la escrita a mano, 30.0. En ninguna de las tres se demostró que hiciera falta mirar la red.

Empezar de nuevo con una buena mezcla, media corrida, da 36.4 s. En Hopper y Walker2d no se probó, y el entrenamiento no iba bien.
