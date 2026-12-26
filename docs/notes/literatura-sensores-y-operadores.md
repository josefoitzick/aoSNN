# Literatura: qué se sabe y qué no sobre sensores, neuronas ocultas y operadores

24 de diciembre de 2026. Tarea «literatura». Busqué en internet, leí los textos antes de citarlos y rehíce por mi cuenta las cuentas que se podían rehacer.

**Cómo leer este informe**

- **[Leído]**: abrí el texto y comprobé la frase o la tabla que cito. **[Partes]**: leí sólo la sección que cito. **[Sólo resumen]**: no pude abrir el texto; no usarlo para afirmar nada. **[Código]**: leí el programa.
- «No encontramos» quiere decir eso. No quiere decir «no existe».
- Las comprobaciones propias van aparte, en la sección 5. No son literatura. Sus programas están en `comprobaciones/`.
- Hay dos sesiones más que miraron lo mismo: `../replica/informe.md` y `../golpe/informe.md`. Cuando un número es de ellas, lo digo.
- Los intervalos son de 95 %. «Brazo» es un grupo de corridas con la misma configuración.

---

## 0. En pocas líneas

1. **Hopper y Walker2d se pueden resolver sin neuronas ocultas. Eso está publicado** (Rajeswaran et al. 2017; Mania et al. 2018). En Walker2d cuesta más: sólo 20 de cada 100 semillas llegan.
2. **El doble péndulo no está en esos dos trabajos.** No encontramos una política lineal publicada para el de MuJoCo. La hicimos: una regla lineal con **4 de los 9 sensores** aguanta los 50 s en 100 de 100 comienzos.
3. **En Hopper y Walker2d se puede quitar 90 % o más de las conexiones, si se elige cuáles quedan.** Si se sortean, no: en Walker2d, con 3 % de las conexiones, elegidas conservan 98 % y sorteadas 43 %. Del doble péndulo no encontramos ningún estudio así.
4. **El doble péndulo es el que más cae cuando hay que aprender sin velocidades.** Lo muestra otro grupo, en otro simulador (Meng et al. 2021): conserva 0.22, Hopper 0.47 y Walker2D 0.99. Con otro algoritmo, 0.14, 0.42 y 0.83.
5. **La afirmación A hay que decirla de otra forma.** Nuestras redes del péndulo sí rinden menos bajo 70 % de los sensores. Pero la tarea no pide esa cantidad. Pide *ciertos* sensores. Con las mismas 17 conexiones la red aguanta 28 s o 10 s, según cuáles tenga.
6. **Una red ya hecha se cae en los tres robots si le cortan conexiones.** Pasa en nuestras redes y también en las de otro grupo. Lo que cambia es si la evolución encuentra otra red que no las use.
7. **Partir una conexión para agregar una neurona se pensó para cambiar poco, no para no cambiar nada.** Con neuronas de pulsos cambia bastante. No encontramos a nadie que lo diga para NEAT con pulsos.
8. **La frase «dispara 7 a 9 veces reciba lo que reciba» vale para un tipo de neurona de los seis.**
9. **No encontramos a nadie que explique cuándo ayuda un AOS, sin estado o con estado, por lo que la tarea aguanta.** Lo más cercano dice otra cosa: adaptar aporta poco en promedio, y más cuando un mismo método enfrenta problemas distintos.
10. **Para el AOS con estado, lo más importante:** en una red inflada «agregar conexión» casi nunca une un sensor con un motor. Ese problema ya se conocía en 1994 y se puede arreglar *sin mirar el estado*: decidir primero si la conexión parte en un sensor o en otra neurona, y si llega a un motor o a una oculta, y sortear después. En nuestras redes del péndulo con 33 a 100 ocultas, hoy une 0.4 de cada 100; sorteando por clase serían unas 25. Hay que citarlo y conviene ponerlo como rival.

---

## 1. Veredictos

| | robot | veredicto | números | por qué |
|---|---|---|---|---|
| **A** | Doble péndulo | **a medias** | Con 0.2 a 0.3 de los sensores conserva 0.33 [0.23, 0.44] de lo que rinde con 0.7 o más (42 redes, 24 brazos); con 0.5 a 0.7, 0.89 [0.83, 0.95] (217, 83). *Pero* con 15 a 19 conexiones de 36: 28.2 s si llegan tres señales (70 redes) y 10.5 si falta una (12), +17.7 [+11.4, +22.7]; en las cien mezclas, +17.1 [+11.8, +23.9] (22 y 11). Y una regla lineal con 4 de 9 sensores aguanta 50 s en 100 de 100 | Sí necesita más sensores que los otros. Pero «70 a 80 %» no es algo de la tarea. Es la parte que hay que dejar *al azar* para que no se pierda ninguna de las que hacen falta. `replica` da 0.62 [0.52, 0.68] con 20 redes y 0.44 [0.40, 0.50] con 150 |
| **A** | Hopper | **a medias** | Con 0.2 a 0.3 de los sensores conserva 0.98 [0.89, 1.07] (71 redes, 39 brazos). Dentro de un brazo, −0.08 m por cada 0.1 más [−0.27, +0.13] (101 brazos, 939 redes). Ninguna de sus 11 variables hace caer el examen a 0.6 en los tres grupos de corridas | En corridas enteras viejas basta con poco. En las cien mezclas algo se paga: 0.81 [0.65, 0.97] (sección 60.1). Afuera también cae sin velocidades: 0.47 (Meng 2021) |
| **A** | Walker2d | **se sostiene** | Con 0.2 a 0.3 de los sensores conserva 1.25 [1.09, 1.43] (64 redes, 34 brazos). Dentro de un brazo, +0.15 m por cada 0.1 más [−0.10, +0.40] (95 brazos, 633 redes). Sin cada una de sus 17 variables queda 0.84 a 1.17 (12 a 37 redes) | Lo apoyan Vischer 2022 (11 de 22 sensores) y Meng 2021 (0.83 a 0.99 sin velocidades). Vale para lo que la búsqueda *encuentra*, no para cortar una red hecha |
| **B** | Doble péndulo | **se sostiene** | Mejor 10 % de las redes (205): mediana 1 oculta útil; 35 % sin ninguna y 2 % con más de 32. Con las tres señales, más de 32 ocultas baja de 33.7, 28.6 y 32.2 a 24.2, 18.8 y 28.3 s (142, 51 y 39 redes) | Una regla lineal lo resuelve entero. «Más de 32 dañan» se apoya sólo en datos propios |
| **B** | Hopper | **se sostiene** | Mejor 10 % (197): mediana 0; la mitad sin ninguna. Dentro de un brazo, sin ocultas rinde +0.70 m [+0.29, +1.11] (118 brazos) | Lo apoyan Rajeswaran 2017 y Mania 2018 |
| **B** | Walker2d | **a medias** | Mejor 10 % (183): mediana 4. Sin ocultas −0.27 m [−0.94, +0.46] (64 brazos) | No hacen falta para llegar alto, pero no se ve que sobren. Con política lineal sólo 20 de cada 100 semillas llegan (Mania 2018) |
| **C** | Doble péndulo | **se sostiene** | Desde las 10 peores, tienen las tres señales: repartir parejo 56 de cada 100 [42, 69] y AOS sin estado (AP) 96 [87, 99]. Fracasan 56 [42, 69] y 4 [1, 13] (50 corridas cada uno) | Con dos correcciones: repartir parejo deja cerca de un *tercio*, no la mitad; y el AOS sin estado (AP) *conserva* la red del comienzo, no la empuja hacia una mejor |
| **C** | Hopper y Walker2d | **a medias** | Con la parte de los sensores que deja repartir parejo (0.2 a 0.5) conservan 0.98 a 1.01 en Hopper (177 redes) y 1.23 a 1.25 en Walker2d (349), comparando brazos | Es compatible con lo publicado, pero no encontramos a nadie que lo haya mostrado. «De sobra» es mucho decir en Hopper |
| **D** | Walker2d | **no se puede decir** | Entre brazos, con 0.3 a 0.5 de los sensores: 12.2 m contra 9.9 con 0.7 o más, 1.23 [1.10, 1.38] (285 redes, 82 brazos). Dentro de un brazo, sobre la mitad: −0.48 m por cada 0.1 más [−1.13, +0.15] (47 brazos, 215 redes) | Las corridas viejas apuntan a que sí, pero comparando brazos distintos. Dentro de un brazo el intervalo incluye 0, y en las cien mezclas no aparece: 0.96 [0.80, 1.13] (sección 60.1). Afuera, quitar la mitad *eligiendo* sube 20 % en un trabajo (Sokar 2022, 5 semillas) y *sorteando* no sube |
| **E** | Los tres | **a medias** | Tipo RS, peso 10: error de 3.0 a 5.0 disparos del motor sobre 7 a 11. Tipos FS, LTS y RZ: 0.0 a 0.9 hasta 76 entradas por segundo. RS es 16 de cada 100 ocultas | No es neutro: cierto. «7 a 9 veces» y «6 a 9 ms» valen para RS, no para todas. Y el NEAT original era *casi* neutro |
| **F** (mía) | Doble péndulo | **se sostiene** | De cada 100 corridas que fracasan, a 63 [56, 69], 75 [66, 82] y 78 [64, 90] les falta una de tres señales (310, 221 y 90 corridas). De las que no fracasan, a 3, 2 y 2 | Son el seno del segundo ángulo y las dos velocidades de giro. Se pierde casi siempre la velocidad de giro de la primera barra |
| **G** (mía) | Los tres | **no se sostiene** «el péndulo es el que menos aguanta que le corten una red hecha» | Redes de otro grupo, 10 % de las conexiones apagadas: queda 0.20, 0.15 y 0.05 (péndulo, Hopper, Walker2d; 11, 12 y 8 redes, una sola evolución por robot) | En las nuestras, `golpe` da 0.19, 0.25 y 0.26. No hay un orden que se repita |
| **H** (mía) | Los tres | **se sostiene** «el péndulo es el que más cae si debe *aprender* sin sensores» | Cuenta mía con la tabla de Meng 2021, sin velocidades: 0.22 [0.13, 0.30], 0.47 [0.36, 0.58] (SAC, 4 semillas); 0.14, 0.42 y 0.83 (TD3) | Es otro simulador, otro algoritmo y otra red. Coincide con nuestro piloto P0P: 0.04, 0.60 y 1.15 (el autor decidió no reportarlo). *Al lado:* en Gangwani 2019 (MuJoCo, aprendiendo de un experto) caen los tres, 0.01, 0.05 y 0.08; el orden es el mismo |

---

## 2. Frases que la tesis puede escribir

Entre corchetes, lo que hay que decir al lado.

1. «En Hopper y Walker2d, políticas lineales, sin neuronas ocultas, llegan a puntajes comparables a los de redes grandes (Rajeswaran et al. 2017, tabla 1; Mania et al. 2018, tabla 2).» [La tabla de Mania es lo *mejor* que vieron, no el promedio. En Walker2d sólo 20 de cada 100 semillas llegan; en los otros robots, unas 70: su sección 4.]
2. «No encontramos una política lineal publicada para el doble péndulo de MuJoCo. Comprobamos que existe: con cuatro de sus nueve sensores mantiene las barras en pie los 50 segundos en 100 de 100 comienzos.» [La comprobación es nuestra. En la versión de PyBullet, que decide tres veces más seguido, basta un sensor: Landajuela et al. 2021.]
3. «En Hopper y Walker2d se puede quitar 90 % o más de las conexiones sin perder nivel, si se elige cuáles quedan (Graesser et al. 2022; Tan et al. 2023). Si se sortean, no.» [Las redes de Tan tienen dos capas de 256. Con 2 a 3 % de las conexiones les quedan 5 a 10 veces más que a la nuestra completa.]
4. «Cuando hay que aprender sin las velocidades, el doble péndulo es el que más cae (Meng et al. 2021, tabla II del suplemento).» [PyBullet, 4 semillas.]
5. «En tareas de equilibrio hacen falta señales precisas: en el carro con un poste bastan el ángulo y su velocidad (Vischer et al. 2022, figura 8).»
6. «Desde 1994 las mutaciones de estructura se diseñan para no cambiar de golpe lo que hace la red (Angeline et al. 1994, sección 3.1.3). NEAT busca "minimizar el efecto inicial" al agregar una neurona (Stanley y Miikkulainen 2002, p. 108). Con neuronas de pulsos eso no está garantizado.» [Lo más cercano publicado: Fang et al. 2021, sección 3.2, en aprendizaje profundo. La medida en NEAT es nuestra.]
7. «Adaptar la elección de operadores aporta poco en promedio: 0.14 % [0.07, 0.22] en 25 implementaciones de un mismo tipo de método. Aporta más cuando el mismo método enfrenta problemas distintos (Turkeš et al. 2021).»
8. «Un mecanismo que aprende paso a paso puede rendir igual que elegir al azar cuando los aciertos son raros. Si mide durante un periodo, aprende (Lissovoi et al. 2020).» [Es un teorema en un problema de juguete. En lo nuestro se ve lo mismo: 17.8 s midiendo un tramo, 33.6 midiendo diez y 15.8 al azar.]
9. «Una red ya hecha se cae en los tres robots si pierde un sensor que usa. En Hopper y Walker2d la evolución suele encontrar otra que no lo usa; en el péndulo no, si es uno de los que hacen falta.» [Es resultado nuestro. En robots blandos se vio la misma idea: las redes que evolucionan mientras las podan superan a las podadas al final (Nadizar et al. 2022, sección 5.2.3).]
10. «Con muchas neuronas ocultas, una conexión nueva sorteada casi nunca une una entrada con una salida. Angeline et al. (1994) ya sesgaban ese sorteo por eso.»
11. «En otro trabajo, una red fija de 2 × 50 neuronas ocultas no resolvió el doble péndulo con poblaciones de 32 a 128 y sí con 256. Una red que evoluciona su forma lo resolvió con 32. En Walker2d las dos dieron lo mismo (Le Clei y Bellec 2022 y sus datos publicados).» [Una sola corrida por casilla, y ellos avisan que no afinaron la red fija.]
12. «No encontramos un trabajo que mida cuántas conexiones se pueden quitar en el doble péndulo, ni uno que corrija el operador de agregar neurona para redes de pulsos, ni uno que explique el éxito de un AOS, sin estado o con estado, por lo que la tarea aguanta.»

## 3. Frases que la tesis no puede escribir

- «El doble péndulo necesita 70 a 80 % de sus sensores.» Una regla lineal con 4 de 9 lo resuelve.
- «Rajeswaran o Mania resolvieron el doble péndulo.» No lo incluyen.
- «Se sabe que el doble péndulo de MuJoCo se resuelve con un sensor.» Ese es el de PyBullet.
- «Hopper y Walker2d aguantan perder conexiones», sin decir que es la *evolución* la que encuentra otra red.
- «La literatura muestra que más de 32 neuronas ocultas dañan.» No lo muestra. Es dato nuestro.
- «En Walker2d la red completa rinde menos.» No está mostrado, ni aquí ni afuera.
- «Agregar una neurona es neutro en el NEAT original.» El artículo dice «cambia la función un poco».
- «La neurona nueva dispara 7 a 9 veces por segundo reciba lo que reciba.» Vale para el tipo RS.
- «Nadie notó que partir una conexión con pulsos no es neutro.» Sólo «no encontramos».
- «Otros trabajos explican el AOS por lo que la tarea aguanta.» No encontramos ninguno.
- «Sinapsis de conductancia», para nuestro simulador (ver la sección 6, punto 8).
- «Un AOS que mira el largo plazo es idea nuestra.» Whitacre et al. (2006) premian por descendientes que siguen vivos, y Lissovoi et al. (2020) miden por periodos.

---

## 4. Pregunta por pregunta

### 4.1 ¿Bastan políticas lineales o casi sin capa oculta?

**Sí en Hopper y Walker2d. El doble péndulo de MuJoCo casi no aparece.**

| trabajo | qué usa | Hopper | Walker2d | ¿doble péndulo? |
|---|---|---|---|---|
| Rajeswaran et al. 2017, tabla 1 **[Leído]** | Lineal, con gradiente; 3 semillas | 3651 (red: 3668) | 5234 (red: 5594) | No |
| Mania et al. 2018 (ARS), tabla 2 **[Leído]** | Lineal, búsqueda al azar; *lo mejor* entre todas sus configuraciones y tres semillas | 3909 | 11389 | No |
| Wong et al. 2024, tabla II **[Leído]** | Lineal, evolución | 2594 a 2913 (red con PPO: 2938) | 1924 a 2545 (PPO: 4003) | No |
| Raffin et al. 2024, tabla 6 **[Leído]** | Osciladores, *sin mirar sensores* | 1241 ± 30 (SAC: 4039) | 1508 ± 261 (SAC: 3192) | No |
| Hegde y Sukhatme 2023, tabla I **[Leído]** | Red de 187 y 658 parámetros | 3468 ± 179 (69 635 parámetros: 3360 ± 342) | 3656 ± 537 (4517 ± 608) | No |
| Dai et al. 2018, tabla 1 **[Leído]** | Lineal sobre 100 funciones fijas sorteadas; 5 corridas | 2984 | 4104 | **Sí, el de MuJoCo: 8599** (máximo cerca de 9350; PPO 1776, TRPO 3071) |
| Le Clei y Bellec 2022 **[Leído, código y datos]** | Red que evoluciona desde cero conexiones | sí, 147 parámetros | sí, 176 | **Sí, el de MuJoCo: 9360** con 87 parámetros |
| Landajuela et al. 2021 **[Leído]** | Una fórmula | 2090 (TD3: 2742) | — | Sí, el de **PyBullet**: 9148 con *un* sensor (TD3: 9358) |

*Lo que hay que saber al citarlos*

- Rajeswaran dice que la política lineal «is competitive on most tasks» (sección 3). También avisa, en la sección 4, que con comienzos variados la lineal «is unable to learn as efficient a walking gait» en Walker.
- Mania dice que las políticas lineales «are perfectly adequate for the MuJoCo locomotion tasks» (sección 4). Pero su tabla 2 muestra máximos. En la prueba con 100 semillas llegan unas 70, «with the exception of Walker2d-v1 for which it succeeds only 20% of the time». Para comparar promedios sirve mejor la tabla 3 de la versión de arXiv: Hopper 3306 con 2 millones de pasos y Walker2d 4205 con 5.
- Mania quita el bono por mantenerse en pie al entrenar. Es lo mismo que nuestro `_h0`.
- La versión lineal de Dai no es lineal en los sensores: pasa antes por 100 funciones fijas. Es lo más parecido que encontramos a «sin capa oculta aprendida» en el doble péndulo de MuJoCo.
- El doble péndulo de PyBullet decide cada 0.0165 s; el de MuJoCo, cada 0.05. No son la misma dificultad.
- neat-python trae un ejemplo con este mismo doble péndulo **[Código]**. Parte sin ocultas y aconseja menos de 10 nodos. No publica resultados.

*Sólo resumen:* Videau et al. 2022 (fórmulas evolucionadas; no sé si incluyen el doble péndulo de MuJoCo) y Mastikhina et al. 2025.

**No encontramos** (cinco búsquedas) una política lineal pura en el doble péndulo de MuJoCo.

### 4.2 ¿Cuántas conexiones se pueden quitar?

**Muchas en Hopper y Walker2d, si se eligen. Nada sobre el doble péndulo.**

| trabajo | robot | qué quitan | qué queda |
|---|---|---|---|
| Graesser et al. 2022 **[Leído]** | Hopper, Walker2d y tres más; 10 semillas o más | hasta 90 % | «maintain performance up to 90% sparsity» con SAC, en promedio |
| Tan et al. 2023, tablas 2 y 7 **[Leído]** | Hopper, quitan 98 % de la red que manda; 8 semillas | elegidas / sorteadas y fijas | 97 ± 18 % / 68 ± 26 % |
| Tan et al. 2023 | Walker2d, quitan 97 % | elegidas / sorteadas y fijas | **98 ± 15 % / 43 ± 28 %** |
| Sokar et al. 2022 **[Leído]** | Walker2d, la mitad; 5 semillas | elegidas / sorteadas | 4042 ± 577 → 4871 ± 525 / 3951 ± 444 |
| Sokar et al. 2022 | Hopper, la mitad | elegidas / sorteadas | 2185 ± 1224 → 3587 ± 71 / 3571 ± 44 |
| Arnob et al. 2021 **[Leído]** | Hopper, con datos ya grabados | 95 % | «consistent even with 95% sparse networks» |
| Vischer et al. 2022 **[Leído]** | Walker2D y Ant de PyBullet; 10 corridas | sensores | basta con 11 de 22 y 22 de 28 |
| Yu et al. 2020 **[Leído]** | Carro con poste, LunarLander, Atari | — | No tiene robots de MuJoCo: no sirve aquí |

*Ojo con el tamaño.* Tan usa dos capas de 256. Con 2 % de las conexiones, su Hopper tiene unas 1380. La nuestra completa tiene 132 (cuenta mía, `ralas_ajenas.txt`). Allá cada sensor tiene 256 salidas posibles, y sorteando casi nunca se pierde uno (0.6 de cada 100). En nuestro péndulo tiene dos, y si queda un tercio se pierden 44 de cada 100. **Por eso «se puede quitar 90 %» no se traslada a nuestras redes.**

*Los que dicen qué sensores importan*

- **Meng et al. 2021 [Leído]**, suplemento, tabla II. PyBullet, 4 semillas, sin memoria. Parte del puntaje que conservan (cuenta mía):

| | doble péndulo | Hopper | Walker2D | Ant |
|---|---|---|---|---|
| sin velocidades, SAC | **0.22** | 0.47 | 0.99 | 0.82 |
| sin velocidades, TD3 | **0.14** | 0.42 | 0.83 | 0.73 |
| cada sensor en cero 1 de cada 10 veces, SAC | **0.12** | 0.37 | 0.68 | 0.67 |
| lo mismo, TD3 | **0.12** | 0.40 | 0.29 | 0.31 |

  Si a la red se le da memoria de lo anterior, el doble péndulo se recupera (9359; con todos los sensores, 9357). O sea que lo que le falta es esa información. Aviso: con SAC, su Walker2D parte de 930, un nivel bajo.
- **Gangwani et al. 2019 [Leído]**. MuJoCo, sin velocidades, aprendiendo de un experto. El doble péndulo queda en 109 de 9300, Hopper en 157 de 3200 y Walker2d en 357 de 4500. Aquí caen los tres, con el péndulo más abajo.
- **Kim y Ha 2021 [Leído]**. Incluyen el doble péndulo de MuJoCo. Con siete conjuntos de sensores, *todos con velocidades*, «all configurations learn reasonably well». En Hopper, desordenar un solo sensor de velocidad en una red ya hecha la baja de 3385 a entre 219 y 765.
- **Vischer et al. 2022 [Leído]**, figura 8. El carro con un poste necesita sólo el ángulo y su velocidad. El Acrobot, sólo las dos velocidades de giro.
- **Whiteson et al. 2005 [Leído]**. NEAT que parte con una conexión y elige sensores supera al que parte completo (+17.5 % en la generación 65, con 162 entradas).

*Los que sirven para explicar el daño*

- **Nadizar et al. 2022 [Partes]**, sección 5.2.3. Robots blandos que caminan. Las redes que evolucionaron mientras las podaban «visibly outperform» a las podadas al final.
- **Redes de pulsos chicas: Schuman et al. 2020 [Leído]**. Tareas de clasificar. Con 19 a 67 sinapsis, perder 30 % baja el acierto de 94.0 a 62.4. Una de 860 baja de 98.3 a 93.2. Puede ser por el tamaño, pero también se entrenaron de otra forma.
- **Capas chicas: Mocanu et al. 2018 y Evci et al. 2020 [Partes]**. En el entrenamiento ralo las capas chicas se dejan más densas. Evci deja entera la primera porque ralearla daña mucho y ahorra poco (sección 3).

**No encontramos** un trabajo que mida cuántas conexiones se pueden quitar en el doble péndulo. Tampoco uno que diga que un sensor se pierde con probabilidad (1 − *f*) elevado al número de motores. Es una cuenta elemental; se puede usar sin cita, diciendo que es nuestra.

### 4.3 ¿Es neutro agregar una neurona?

**Se buscó que cambiara poco. Con pulsos no se cumple, y no encontramos a nadie que lo diga.**

*Lo que dicen los originales*

- **Angeline et al. 1994 (GNARL) [Partes]**, sección 3.1.3. «To avoid radical jumps in fitness from parent to offspring, structural mutations attempt to preserve the behavior of a network.» Las conexiones nuevas parten con peso cero y las neuronas nuevas, sin conexiones. **Es ocho años anterior a NEAT.**
- **Stanley y Miikkulainen 2002 [Leído]**, sección 3.1, pp. 107–108. La conexión que entra recibe peso 1 y la que sale, el peso viejo. Se eligió «in order to minimize the initial effect of the mutation». Y agrega: «The new nonlinearity in the connection changes the function slightly». *Dice «poco», no «nada».*
- **Stanley y Miikkulainen 2004 [Leído]**, pp. 69–70. La función cambia «only slightly».
- **neat-python [Código]**. «Make the new node as neutral as possible». Pero usa peso 1 también con neuronas de Izhikevich. Lo probé: con peso 1 la neurona RS no dispara nunca (`neat_python_partir.txt`).
- **Yao y Liu 1997 (EPNet)**, sólo resumen; sus operadores los leí en Riessen et al. 1997 **[Partes]**. Prueban primero los que borran y después los que agregan.

*Lo más cercano sobre pulsos*

- **Fang et al. 2021 [Leído]**, sección 3.2. En redes profundas de pulsos cuesta que una capa nueva deje pasar todo igual: «when considering some spiking neuron models with complex neuronal dynamics, it is hard to achieve SN(S)=S».
- **Benda y Herz 2003 [Partes]**. La adaptación «turns a neuron into a high-pass filter»: deja pasar los cambios, no el nivel. Explica por qué una RS con una entrada no transmite la frecuencia.
- **Izhikevich 2003 [Leído]**. La RS «never becomes too fast». La FS dispara muy rápido «practically without any adaptation».
- **Chen et al. 2016 (Net2Net) [Partes]**. Con funciones en forma de S tampoco se puede insertar una capa que no cambie nada. O sea que no es sólo cosa de pulsos.
- **Evci et al. 2022 (GradMax) [Partes]**. La red debe dar «the same outputs before and after growth». Lo logran con un lado de la neurona nueva en peso cero.

*NEAT y evolución de topología con pulsos: ¿alguien cambió el operador?*

| trabajo | cómo agrega una neurona | ¿lo comenta? |
|---|---|---|
| Loyola-Jara et al. 2026 **[Leído y código]** | parte la conexión; la entrada con peso y signo *al azar*; la salida con el peso viejo | no |
| Qiu et al. 2018 **[Leído]** | como NEAT, tasa 0.03 | no |
| Pontes-Filho et al. 2022 (NAGI) **[Leído y código]** | parte la conexión, sin conservar el peso; pone el máximo tan alto que un pulso siempre provoca otro (sección 4.1) | sólo que un pulso pasa |
| Schuman et al. 2020 (EONS) **[Leído]** | agrega un nodo; no dice cómo lo conecta | no |
| Howard et al. 2014 **[Partes]** | agrega o quita en una capa, sin partir conexiones | no |
| Elbrecht y Schuman 2020 **[Leído]** | NEAT sobre una red sin pulsos que genera la de pulsos | no aplica |
| Le Clei y Bellec 2022 **[Código]**, sin pulsos | dos entradas y una salida con pesos sorteados | no |

*Sólo resumen:* Slade y Zhang 2018; Vandesompele et al. 2016.

**No encontramos** (unas doce búsquedas) a nadie que diga que partir una conexión en una red de pulsos no es neutro. Tampoco un NEAT de pulsos que corrija ese operador, ni un NEAT que deje encendida la conexión vieja.

*La conexión nueva.* GNARL trae además una idea para otro problema nuestro. Primero elige la *clase* del extremo de la conexión (entrada, salida) y después el nodo. Dice que es necesario «when there is a large differential between the number of hidden nodes and the number of input or output nodes». Es lo que nos pasa en una red inflada. *Ojo con el valor:* ellos usan 0.2. Si las dos elecciones son independientes (el artículo no lo aclara), eso une entrada con salida sólo 4 de cada 100 veces. Habría que subirlo (sección 5.8).

### 4.4 ¿Alguien explicó cuándo ayuda un AOS?

**No por lo que la tarea aguanta. Sí hay cuatro explicaciones cercanas.** Las tres primeras son sobre AOS sin estado; la cuarta usa medidas del estado.

1. **Depende de cuán distintos son los problemas. Turkeš et al. 2021 [Leído, versión de trabajo].** Meta-análisis de 134 estudios. En 25 implementaciones, adaptar mejora 0.14 % [0.07, 0.22]. El caso que se sale de la nube (+15.46 %) enfrentaba diez problemas distintos. Con un solo problema «the adaptive layer is expected not to matter, or matter very little». También: adaptar «cannot effectively compensate for a poor offline selection of heuristics», y que las probabilidades se separen no prueba que adaptar sirva.
2. **Depende de cuánto se mide. Lissovoi et al. 2020 [Leído].** Aprender tras cada paso «show no signs of learning»: rinde igual que elegir al azar, porque «the mechanism does not have enough time to appreciate whether the selected heuristic is a good choice». Medir durante un periodo llega al óptimo. Un periodo demasiado largo vuelve a dañar.
3. **Depende de si hay especialistas. Kohl 2009 [Leído, capítulos 6 a 8].** Un AOS sin estado (persecución adaptativa) entre tres formas *muy distintas* de agregar estructura. En el doble péndulo clásico gana NEAT solo. En tareas «fracturadas» gana otra forma. El AOS sin estado queda cerca en las dos clases.
4. **Depende de cuán neutro es el terreno. Consoli et al. 2014 [Leído].** Premiar por el puntaje del hijo «may not be sufficient to assess the optimality of an operator (e.g., in a landscape with an high degree of neutrality)». Mirar medidas del estado supera a mirar sólo el premio en 36 de 42 casos. Contra un bandido queda en 18 a favor, 2 empates y 20 en contra.

*Otros que ayudan*

- **Goëffon et al. 2016 [Leído]**. La ruleta adaptativa y la persecución adaptativa quedan «close to a uniform choice, but restricted to the most efficient operators». O sea: aprenden a descartar los malos, no a afinar entre los buenos.
- **Smith et al. 2002 [Leído]**, en robots simulados: que una mutación no cambie la conducta es «crucially dependent on the details of the task at hand». O sea, depende de la tarea. No lo unen a elegir operadores.
- **Doerr y Doerr 2020 [Partes]**. Teoría de cambiar parámetros en la corrida. Ganancias chicas en problemas de juguete (11.7 % en uno). Dicen que ninguna técnica se volvió estándar.
- **Whitacre et al. 2006 [Leído]**. Premian al operador por los descendientes que siguen vivos. Funciona en sus problemas. *Aquí ya se probó y no sirvió:* la genealogía se parece 0.96 a 0.97 al premio inmediato en Hopper y Walker2d (`CLAUDE.md`, entrada del 29 nov, 12:10). No conviene proponerlo otra vez.
- **Ni y Spector 2024** (ya en `docs/notes/trabajos-relacionados-tamano.md`): con premio inmediato, «the lower the mutation rate the better».

*Sólo resumen:* Karafotias et al. 2013 y 2015; Aleti y Moser 2016; Pei et al. 2025; Yuan et al. 2014; Francesca et al. 2011; Thierens 2005; Soria-Alcaraz et al. 2014; Niehaus y Banzhaf 2001; Consoli et al. 2016. **La revisión de Pei et al. (2025) es donde más probablemente aparezca una explicación que se nos escapó.** Conviene pedirla en la biblioteca antes de imprimir el «no encontramos».

**No encontramos** a nadie que explique el éxito de un AOS, sin estado o con estado, por cuánto daño de estructura aguanta la tarea. Tampoco a nadie que describa, en neuroevolución, que el premio por hijo favorece a los operadores que casi no cambian la red. Si la tesis lo muestra bien, es un aporte suyo.

### 4.5 ¿Dónde sí importa la estructura?

**Que haga falta una capa oculta**, en tareas de librería y con observación completa:

- *Levantar el péndulo simple* (`Pendulum`). Lineal −668 a −964, contra −125 con red (Wong et al. 2024 **[Leído]**). Con pesos al azar, el mejor promedio sube de −812 sin ocultas a −635 con dos capas de 4 (Oller et al. 2020, tabla 3 **[Leído]**).
- *Levantar el carro con poste.* No sale con una política lineal: «it cannot be solved with a linear controller» (Gaier y Ha 2019 **[Leído]**).
- *Carro en la montaña, continuo.* 0, 44 y 96 con cero, una y dos capas de 4 (Oller et al. 2020).
- *Caminar partiendo de posturas variadas* (Rajeswaran et al. 2017, sección 4).

**Que evolucionar la forma le gane a una red fija:**

- La mejor fuente es **Le Clei y Bellec 2022 [Leído, código y datos]**. Mismo algoritmo, 19 tareas de Gym. La fija tiene dos capas de 50 (unos 8000 parámetros). Puntaje del mejor, última generación (`puntajes_ajenos.txt`):

| tarea | red fija (población) | red que evoluciona (población) |
|---|---|---|
| Doble péndulo de MuJoCo | 152, 179, 199, **9360** (32, 64, 128, 256) | 8543, 6570, **9360** (8, 16, 32) |
| Ant | −17, −15, −7 (128, 256, 512) | 1600, 1850, 2757 |
| Reacher | −14.3, −12.9, −11.1 (32, 64, 128) | −6.4, −6.2, −5.1 |
| Humanoid | 562, 753, 950 (128, 256, 512) | 745, 1024, 1344 |
| Hopper | 2009, 3410, 1910 (64, 128, 256) | 3371, 2031, 3713 |
| Walker2d | 1274, 2796, 4005 (64, 128, 256) | 1062, 2845, 4026: **empate** |
| Péndulo simple | −188, −162, −152 (64, 128, 256) | −676, −240, −158: *gana la fija* |

  *Límites:* una sola corrida por casilla. Ellos mismos dicen que con otros parámetros la red fija podría rendir más. Y la fija es enorme al lado de la otra: no separa «la forma» de «el tamaño».
- **Gaier y Ha 2019 [Leído]**, tabla 1. Con un mismo peso sorteado para todas las conexiones, la forma evolucionada vale 515 ± 58 y la fija 7 ± 2 al levantar el carro con poste. Con los pesos afinados casi empatan (932 y 918; en BipedalWalker, 332 y 347). O sea: la forma importa mucho si no se afinan los pesos, y poco si se afinan.
- **Franke et al. 2019 [Leído]**. Evolucionar el tamaño de las capas en los robots de MuJoCo queda «on par with or better than TD3», con 2 semillas.
- **Wang et al. 2025 (TensorNEAT) [Partes]**, tabla 6. En Hopper de Brax, NEAT 2354 ± 308 contra 983 a 1294. No dan el tamaño de las redes.
- **Nisioti et al. 2025 [Partes]**, sección 6. NEAT queda «in general on par» con una red fija entrenada por evolución.

*Qué nos dice.* El doble péndulo aparece aquí también como la tarea más sensible a cómo es la red: de 199 a 9360 según la población o la forma. Y Walker2d, como una en que da lo mismo. Es otro controlador, sin pulsos, sin especies y sin AOS. Va en la dirección de la explicación de la tesis. No la prueba.

---

## 5. Comprobaciones propias

No son literatura. Todo está en `comprobaciones/` (programa `.py` y salida `.txt`). Usan las redes finales guardadas y MuJoCo 4.2.0 (la tesis usa 3.17).

### 5.1 ¿Cuántos sensores necesita el doble péndulo? (`regla_lineal`, `regla_lineal_larga`)

Una regla lineal exacta, sin neuronas. Probé los 63 subconjuntos de seis sensores: posición y velocidad del carro, los dos senos y las dos velocidades de giro.

| sensores | en pie | llegan a 50 s |
|---|---|---|
| los seis | 49.5 s | 99 de 100 |
| **seno del 2.º ángulo, velocidad del carro y las dos velocidades de giro** | **50.0 s** | **100 de 100** |
| lo mismo, con otras ganancias | 49.3 s | 98 de cada 100 (200 comienzos) |
| sin el seno del 2.º ángulo | 2.5 s a lo más | 0 |
| sin la velocidad de giro de la 2.ª barra | 4.6 s a lo más | 0 |
| sin la velocidad de giro de la 1.ª barra | 14.6 s con los otros cinco; 29.3 s con cuatro | 46 de cada 100 a lo más |
| sin ninguna velocidad | 1.3 s a lo más | 0 |

El último número calza con nuestro piloto sin velocidades (1.0 s). *Límites:* es una regla exacta, no una red de pulsos, y mi búsqueda de ganancias puede no encontrar la mejor.

### 5.2 Las tres señales en nuestras redes (`tres_senales`, `cual_se_pierde`, `un_sentido_o_ninguno`)

«Tiene la señal» quiere decir que sus dos sentidos (más y menos) llegan directo a algún motor. «Fracasa» es bajo 18.2 s. Tres grupos de corridas: viejas, cien mezclas y 10 peores.

| | viejas | cien mezclas | 10 peores |
|---|---|---|---|
| redes (brazos) | 1180 (105) | 380 (102) | 230 (32) |
| con las tres señales | 32.3 s; fracasan 12 de cada 100 | 26.3 s; 26 | 31.2 s; 13 |
| sin alguna | 7.9 s; fracasan 90 | 4.9 s; 98 | 5.0 s; 96 |
| de cada 100 que fracasan, les falta alguna | 63 [56, 69] | 75 [66, 82] | 78 [64, 90] |
| de cada 100 que no | 3 | 2 | 2 |

- *Con el mismo número de conexiones* (15 a 19 de 36, pocas ocultas): 28.2 contra 10.5 s, +17.7 [+11.4, +22.7]. Cien mezclas: 23.1 contra 6.0, +17.1 [+11.8, +23.9].
- *Casi siempre se pierde la velocidad de giro de la primera barra:* en 61, 74 y 76 de cada 100 que fracasan.
- *Por método, desde las 10 peores* (tienen las tres / fracasan, de cada 100): mezcla mala 10 / 100; repartir parejo 56 / 56; NEAT estándar 90 / 25; AOS sin estado (AP) 96 / 4; Optuna 100 / 0.
- *La selección las cuida.* Con 14 a 18 conexiones las tienen 84 de cada 100 redes. Al azar serían 9.
- *Dos causas distintas.* Sin ninguno de los dos daños: 33.7, 28.6 y 32.2 s. Sólo perdió una señal: 7.3, 4.1 y 4.4. Sólo tiene más de 32 ocultas: 24.2, 18.8 y 28.3.

*¿Un sentido o los dos?* Los tres programas de hoy contaban cosas distintas y parecían contradecirse. Juntando 1118 redes:

| variable | llega en los dos sentidos | en uno | en ninguno |
|---|---|---|---|
| velocidad de giro, 1.ª barra | 33.3 s (938) | **6.3 [5.3, 7.5] (128)** | 2.5 (52) |
| velocidad de giro, 2.ª barra | 29.8 (1074) | **3.2 [2.6, 4.0] (44)** | sin casos |
| seno del 2.º ángulo | 29.3 (1094) | **4.2 [2.4, 6.9] (22)** | 2 redes |
| posición del carro | 34.7 (768) | 21.2 (224) | 6.3 (126) |
| seno del 1.er ángulo | 33.7 (838) | 19.4 (177) | 5.2 (103) |
| velocidad del carro | 34.9 (702) | 24.8 (282) | 5.2 (134) |
| cosenos y fuerza | 34 | 24 a 29 | 12 a 14 |

O sea: **seis variables hacen falta. De tres hacen falta los dos sentidos. De las otras tres casi basta uno** (con la misma cantidad de sensores queda 0.83 a 0.85 del examen; con ninguno, 0.30 a 0.53). Los cosenos y la fuerza no importan si se compara con la misma cantidad de sensores.

*Límites.* Son redes finales de corridas hechas para otra cosa. No es un experimento. **Y una regla mía escrita antes no pasó entera:** con *cuatro* señales (agregando la velocidad del carro) la ventaja fue +9.6 s [+1.0, +17.6] en las cien mezclas, pero +6.1 [−11.1, +24.2] en las 10 peores, con sólo 5 redes de un lado (`cuales_sensores_nuevas`). La versión con tres la elegí después de mirar.

### 5.3 ¿Y en Hopper y Walker2d? (`senales_por_robot`)

Con la misma cantidad de sensores, ¿cuánto baja el examen si falta cada variable? En las corridas viejas queda 0.92 a 1.09 en Hopper y 0.84 a 1.17 en Walker2d. Ninguna baja a 0.6 en los tres grupos. En el péndulo, la velocidad de giro de la primera barra deja 0.40, 0.24 y 0.16. *Al lado:* `golpe` encontró en Hopper dos entradas que sí pesan (altura y velocidad de avance, en su sentido negativo): sin ellas queda 0.50 [0.39, 0.61].

### 5.4 Redes de otro grupo (`redes_ajenas`)

Bajé las redes que publicaron Le Clei y Bellec y les hice el mismo daño. Regla escrita antes de medir (`redes_ajenas_regla.txt`, 15:41). Neuronas comunes, sin pulsos ni AOS. Una sola evolución por robot.

| | doble péndulo (11 redes) | Hopper (12) | Walker2d (8) |
|---|---|---|---|
| apagar 1 conexión | 0.72 | 0.82 | 0.82 |
| apagar 10 % | 0.20 | 0.15 | 0.05 |
| apagar 25 % | 0.03 | 0.04 | −0.01 |
| sensores que, fijos, dejan menos de un cuarto | 5 de 11 | 6 de 11 | 9 de 17 |

- *Pasa:* las tres señales del péndulo tampoco pueden faltar en esas redes (0.01, 0.01 y 0.00) y los cosenos sí (0.94).
- *No pasa:* que el péndulo sea el que menos aguanta los cortes, ni que tenga más sensores vitales.
- Yo esperaba que pasaran las tres con 0.8, 0.5 y 0.7. Fallaron dos.

### 5.5 La neurona nueva (`neurona_nueva`, `neutro_por_tipo`, `neutro_frecuencias_reales`)

Disparos de la neurona nueva por cada uno que recibe, con peso de entrada 10:

| tipo | le llegan 13 por segundo | 25 | 43 | 65 | primer disparo |
|---|---|---|---|---|---|
| RS | 0.54 | 0.32 | 0.21 | 0.11 | 6 a 9 ms |
| IB | 0.77 | 0.40 | 0.23 | 0.14 | 6 a 80 ms |
| CH | 1.31 | 0.72 | 0.40 | 0.08 | 3 ms |
| FS | 1.00 | 0.92 | 0.70 | 0.49 | 6 a 9 ms |
| LTS | 1.00 | 0.96 | 0.58 | 0.48 | 4 ms |
| RZ | 1.00 | 0.96 | 0.98 | 0.77 | 3 a 4 ms |

- La frase «7 a 9 veces por segundo reciba lo que reciba» es la fila RS. En las redes finales, RS son 16 de cada 100 ocultas.
- *La manera de partir que menos cambia:* tipo FS con peso de entrada 20. Se equivoca en 0.0 a 0.6 disparos del motor. Con lo de hoy, una RS se equivoca en 3.0 a 5.0. *Es una sola neurona con una entrada, fuera del robot.* No se probó en una red.
- `golpe` midió en el robot: agregar una neurona deja 0.65, 0.87 y 0.95 del examen. Con la conexión vieja encendida y peso de salida 1, treinta neuronas dejan 0.99, 0.99 y 0.97.

### 5.6 Capas chicas (`capas_chicas`; es una cuenta, no una medida)

La regla usual de las redes ralas da más densidad a las capas chicas (Mocanu et al. 2018, ecuación 1). Si se aplica a nuestra red inicial, quedan 56, 21 y 11 de cada 100 conexiones en el péndulo, Hopper y Walker2d. Así, los tres pierden casi los mismos sensores: 20, 24 y 24 de cada 100. Con la *misma* parte en los tres (un tercio), pierden 45, 9 y 1.

Esas partes se parecen a las que `replica` encontró necesarias (0.62; 0.06 a 0.24; 0.14 a 0.18). Son tres robots: puede ser casualidad.

### 5.7 ¿Y si el AOS con estado viera los sensores? (`estado_que_llega`, `estado_tres_senales`)

¿Cuánto mejor se anticipa el examen final si, en vez de contar conexiones, se cuentan variables que llegan completas a los motores?

- *Cuenta general, que vale en cualquier robot:* péndulo +0.05 [−0.00, +0.11], −0.00 [−0.12, +0.15] y +0.12 [−0.05, +0.34]. En Hopper y Walker2d tampoco separa. **No hay una mejora clara.**
- *Sabiendo cuáles son las tres señales (es una cota):* +0.13 [+0.07, +0.20], +0.14 [−0.01, +0.34] y +0.18 [−0.05, +0.47].

### 5.8 ¿Serviría aquí sortear la conexión por clase? (`sorteo_por_clase`)

De cada 100 conexiones nuevas, cuántas unirían un sensor con un motor. Redes finales de 7500 generaciones: 1422, 1396 y 1301 (121, 120 y 111 brazos).

| ocultas | hoy: péndulo / Hopper / Walker2d | por clase, con el 0.2 de 1994 | por clase, con un medio |
|---|---|---|---|
| ninguna | 93 / 78 / 66 | 50 / 28 / 20 | 58 / 49 / 49 |
| 1 a 10 | 17 / 30 / 41 | 4 | 23 a 25 |
| 11 a 32 | 3 / 8 / 14 | 4 | 24 a 25 |
| 33 a 100 | 0.4 / 1.6 / 3.9 | 4 | 25 |
| más de 100 | 0.0 / 0.1 / 0.3 | 4 | 24 a 25 |

- Hay dónde poner la conexión: de los sensores que perdieron la suya, 94 a 100 de cada 100 tienen una pareja libre cuando la red tiene ocultas.
- Con pocas ocultas no se gana nada. Lo que aporta el sorteo por clase es que *no depende de cuán inflada esté la red*.
- *Límites:* es una cuenta sobre redes finales. No dice que el examen vaya a subir. Una red inflada tiene además otros daños.

### 5.9 A y D, contando sólo sensores (`parte_sensores`)

Redes viejas de 20 por 7500 generaciones, con 4 ocultas útiles o menos. Cada brazo pesa lo mismo. Examen partido por el de las redes con 0.7 o más de los sensores en cada motor (35.7 s, 12.2 m y 9.9 m).

| parte de los sensores | doble péndulo (1025 redes, 109 brazos) | Hopper (942, 104) | Walker2d (635, 97) |
|---|---|---|---|
| 0.1 a 0.2 | 0.12 [0.08, 0.16] | 1.05 [0.96, 1.14] | 1.18 [0.98, 1.39] |
| 0.2 a 0.3 | **0.33 [0.23, 0.44]** | **0.98 [0.89, 1.07]** | **1.25 [1.09, 1.43]** |
| 0.3 a 0.5 | 0.63 [0.54, 0.72] | 1.01 [0.92, 1.10] | 1.23 [1.10, 1.38] |
| 0.5 a 0.7 | 0.89 [0.83, 0.95] | 1.07 [1.01, 1.14] | 1.14 [1.02, 1.29] |
| 0.9 a 1 | 1.03 [0.99, 1.08] | 1.04 [0.95, 1.12] | 0.86 [0.61, 1.09] |
| dentro de un brazo, por cada 0.1 más | +2.36 s [+1.78, +2.96] | −0.08 m [−0.27, +0.13] | +0.15 m [−0.10, +0.40] |

- *Para A:* el péndulo deja de mejorar cerca de 0.7. Hopper y Walker2d no pierden con 0.2 a 0.3.
- *Para D:* entre brazos, en Walker2d rinde más la red con menos sensores. Dentro de un brazo no se confirma.
- *Límite:* son corridas viejas, sin regla previa. En las cien mezclas Hopper sí pierde algo (0.81 [0.65, 0.97], sección 60.1).

---

## 6. Errores encontrados

1. **E dice de todas las neuronas lo que vale para una de seis** (RS). Además, en las redes de verdad el retraso es de 2 a 5 ms, no de 6 a 9 (`golpe`).
2. **«Neutro como en el NEAT original».** El original dice que el efecto es chico, no nulo. Y la idea es de 1994, no de NEAT.
3. **A da por propio de la tarea un número que no lo es.** «70 a 80 %» sale de quitar al azar. Lo mismo pasa con el «seis de cada diez» de la sección 60.
4. **«Aguantar perder conexiones» junta dos cosas.** Cortar una red hecha daña a los tres. Que la evolución encuentre otra es lo que distingue a Hopper y Walker2d. La lectura 1 de la sección 60 usa la frase corta. Conviene escribirla larga.
5. **C dice «cerca de la mitad».** Contando sólo sensores es cerca de un tercio (0.32, 0.21 y 0.34; ya corregido en la 60.4).
6. **D se apoyaba en un AOS sin estado que no funciona** (UCB, 6.3 m) y en una tabla que no mostraba la última casilla. Ya corregido en la 60.4.
7. **No se puede apoyar «el doble péndulo es lineal» en Rajeswaran ni en Mania.** Tampoco en Landajuela, que usa otro simulador.
8. **«Sinapsis de conductancia» es el nombre equivocado.** El simulador suma *g* directo como corriente (`snn-simulator/src/core/neuron.cpp`, `step()`), sin potencial de reversión. En Brette et al. 2007 (apéndice 2) lo de conductancia multiplica por (V − E). Lo nuestro es «sinapsis de corriente con decaimiento exponencial». Aparece en `CLAUDE.md`, línea 11, y en `neat-snn/README.md`, línea 4.
9. **Tres programas de hoy contaban distinto «sensor perdido»** (un sentido, los dos, ninguno). Por eso uno daba tres señales y otro seis. Están reconciliados en 5.2.
10. **Míos:** la regla de cuatro señales no pasó en las 10 peores. Fallaron dos de mis tres predicciones con las redes ajenas. Y mi primera respuesta a la pregunta 5 («nadie muestra que evolucionar la forma importe») era falsa: la corrige Le Clei y Bellec 2022.

---

## 7. Lo nuevo que importa para el AOS con estado

1. **Hay un arreglo de «agregar conexión» que no mira el estado, y la idea es de 1994.** GNARL elige primero la *clase* del nodo y después el nodo. Nuestro operador sortea entre todas las parejas libres. Por eso en una red inflada casi nunca une un sensor con un motor: 3, 8 y 14 de cada 100 con 11 a 32 ocultas (péndulo, Hopper, Walker2d), y casi ninguna con más de 100. Sorteando por clase, con un medio en cada extremo, serían 24 a 25 siempre (sección 5.8). Hoy esa dificultad es la razón concreta para que el AOS con estado borre neuronas primero y agregue conexiones después. **Si el operador se arregla, esa ventaja puede achicarse.** Hay que citarlo y conviene correrlo como rival, con y sin AOS.
2. **Una regla publicada con estado, muy simple.** EANT (Kassahun y Sommer 2005, sección 2.4) cambia la estructura sólo cuando el mejor puntaje deja de subir. Y baja la probabilidad cuando la red crece: la inicial por (neuronas del comienzo / neuronas de ahora). Mira estancamiento y tamaño. Hay que citarla junto a Kennedy y a Green.
3. **Comparar robots por conexiones por sensor, no por parte de las conexiones.** Es lo que hace la práctica de redes ralas. Con cerca de una conexión por sensor los tres robots pierden casi lo mismo. Serviría como estado, o como tamaño pedido, sin afinar por robot. Es una idea: no está probada. La prueba con seis motores en el péndulo que se está preparando (será la sección 61 de la metodología) es la que puede decir si manda eso.
4. **El tamaño no ve lo que hunde al péndulo.** Con 17 conexiones la red aguanta 28 o 10 s. Una cuenta general de sensores no lo arregló con claridad. Habría que saber *cuáles* faltan. *Prueba barata, sin programar:* apagar cada sensor de la mejor red una vez por decisión. Costaría 0.6 a 1.1 % más de evaluaciones.
5. **Medir por periodos tiene respaldo teórico** (Lissovoi et al. 2020). Paso a paso es igual que al azar cuando los aciertos son raros. Es lo que nos pasó con la primera versión del Q-learning (17.8 s; al azar, 15.8) y con la segunda (33.6).
6. **El premio tiene que mirar lejos.** En el momento del daño los tres robots se caen parecido. Lo que cambia es si después aparece otra red. Un premio por hijo no puede verlo. Ayuda a entender por qué el AOS sin estado (AP) hace casi lo mismo en los tres.
7. **Antes de elegir otro robot, una prueba barata:** evolucionar desde el comienzo sin un sensor, uno cada vez. Si nada lo hunde, es como Walker2d y lo más probable es que ningún AOS ayude.

---

## 8. Cómo se buscó y qué quedó fuera

- Buscador web, con términos generales. Sin nombres del proyecto ni datos de la tesis.
- Las citas textuales las busqué con dos programas dentro de los textos bajados (`comprobaciones/citas_textuales.py` y `revisa_citas.py`), y a mano las que tenían cortes de línea. Títulos, autores y páginas los comparé hoy con Crossref y arXiv.
- *No pude abrir* (pedían comprobar que no era un robot, o el sitio no respondía): Videau 2022, Yuan 2014, Yao y Liu 1997, Francesca 2011, Thierens 2005, Soria-Alcaraz 2014, Niehaus y Banzhaf 2001, y las versiones largas de EANT. No me salté ninguna de esas barreras.
- Turkeš et al. 2021 lo leí en su versión de trabajo, que tiene más autores que la publicada. Antes de citar un número, compararlo con la de la revista.
- De EANT leí el artículo corto de 2005 en una copia archivada. **No dice con qué peso parte la estructura nueva:** no afirmar que es cero.
- No usé los clusters. No abrí ninguno de los resultados que todavía no toca leer.

---

## 9. Referencias

### Pregunta 1: políticas lineales y redes chicas

- **[Leído]** Dai B., Shaw A., He N., Li L., Song L. (2018). *Boosting the Actor with Dual Critic.* ICLR 2018. https://arxiv.org/abs/1712.10282. Tabla 1.
- **[Partes]** Dai B., Shaw A., Li L., Xiao L., He N., Liu Z., Chen J., Song L. (2018). *SBEED: Convergent Reinforcement Learning with Nonlinear Function Approximation.* ICML 2018. https://arxiv.org/abs/1712.10285. Sólo curvas, figura 2.
- **[Leído]** Hegde S., Sukhatme G. S. (2023). *Efficiently Learning Small Policies for Locomotion and Manipulation.* ICRA 2023, pp. 5909–5915. https://doi.org/10.1109/icra48891.2023.10160791; https://arxiv.org/abs/2210.00140. Tabla I.
- **[Leído]** Landajuela M., Petersen B. K., Kim S., Santiago C. P., Glatt R., Mundhenk T. N., Pettit J. F., Faissol D. M. (2021). *Discovering symbolic policies with deep reinforcement learning.* ICML 2021, PMLR 139:5979–5989. https://proceedings.mlr.press/v139/landajuela21a.html
- **[Leído, código y datos]** Le Clei M., Bellec P. (2022). *Neuroevolution of recurrent architectures on control tasks.* GECCO 2022 Companion, pp. 651–654. https://doi.org/10.1145/3520304.3529052. Versión larga: https://arxiv.org/abs/2304.12431 (figuras 7 y 8, tabla 1). Código: https://github.com/MaximilienLC/nra
- **[Leído]** Mania H., Guy A., Recht B. (2018). *Simple random search of static linear policies is competitive for reinforcement learning.* NeurIPS 2018. https://papers.nips.cc/paper/2018/hash/7634ea65a4e6d9041cfd3f7de18e334a-Abstract.html; versión de arXiv con otro título: https://arxiv.org/abs/1803.07055. Tabla 2 y sección 4; bono de vida, sección 4.2 de arXiv.
- **[Partes]** Mysore S., Mabsout B., Mancuso R., Saenko K. (2021). *Honey, I Shrunk The Actor: A Case Study on Preserving Performance with Smaller Actors in Actor-Critic RL.* IEEE CoG 2021. https://doi.org/10.1109/COG52621.2021.9619008; https://arxiv.org/abs/2102.11893. Ninguno de nuestros tres robots.
- **[Código]** neat-python, ejemplo `inverted-double-pendulum` y función `mutate_add_node`. https://github.com/CodeReclaimers/neat-python (versión 7d9acae).
- **[Leído]** Raffin A., Sigaud O., Kober J., Albu-Schäffer A., Silvério J., Stulp F. (2024). *An Open-Loop Baseline for Reinforcement Learning Locomotion Tasks.* RLC 2024. https://arxiv.org/abs/2310.05808. Tabla 6.
- **[Leído]** Rajeswaran A., Lowrey K., Todorov E., Kakade S. (2017). *Towards Generalization and Simplicity in Continuous Control.* NIPS 2017. https://arxiv.org/abs/1703.02660. Tabla 1, secciones 3 y 4.
- **[Leído]** Wong A., de Nobel J., Bäck T., Plaat A., Kononova A. V. (2024). *Solving Deep Reinforcement Learning Tasks with Evolution Strategies and Linear Policy Networks.* https://arxiv.org/abs/2402.06912. Tabla II.
- **[Sólo resumen]** Mastikhina O., Sreenivas D., Castro P. S. (2025). *Optimistic critics can empower small actors.* RLC 2025. https://arxiv.org/abs/2506.01016
- **[Sólo resumen]** Videau M., Leite A., Teytaud O., Schoenauer M. (2022). *Multi-objective Genetic Programming for Explainable Reinforcement Learning.* EuroGP 2022, LNCS 13223, pp. 278–293. https://doi.org/10.1007/978-3-031-02056-8_18

### Pregunta 2: redes ralas y sensores que faltan

- **[Leído]** Arnob S. Y., Ohib R., Plis S., Precup D. (2021). *Single-Shot Pruning for Offline Reinforcement Learning.* https://arxiv.org/abs/2112.15579
- **[Partes]** Evci U., Gale T., Menick J., Castro P. S., Elsen E. (2020). *Rigging the Lottery: Making All Tickets Winners.* ICML 2020. https://arxiv.org/abs/1911.11134. Sección 3.
- **[Leído]** Gangwani T., Lehman J., Liu Q., Peng J. (2019). *Learning Belief Representations for Imitation Learning in POMDPs.* UAI 2019, PMLR 115:1061–1071. https://proceedings.mlr.press/v115/gangwani20a.html; https://arxiv.org/abs/1906.09510
- **[Leído]** Graesser L., Evci U., Elsen E., Castro P. S. (2022). *The State of Sparse Training in Deep Reinforcement Learning.* ICML 2022, PMLR 162:7766–7792. https://proceedings.mlr.press/v162/graesser22a.html. Secciones 4 y 5.
- **[Leído]** Grooten B., Sokar G., Dohare S., Mocanu E., Taylor M. E., Pechenizkiy M., Mocanu D. C. (2023). *Automatic Noise Filtering with Dynamic Sparse Training in Deep Reinforcement Learning.* AAMAS 2023. https://arxiv.org/abs/2302.06548
- **[Leído]** Documentación de Gymnasium, *Inverted Double Pendulum.* https://gymnasium.farama.org/environments/mujoco/inverted_double_pendulum/
- **[Leído]** Kim J. T., Ha S. (2021). *Observation Space Matters: Benchmark and Optimization Algorithm.* ICRA 2021, pp. 1527–1534. https://doi.org/10.1109/ICRA48506.2021.9561019; https://arxiv.org/abs/2011.00756. Sección III-C, figura 3.
- **[Partes]** Lange R. T., Sprekeler H. (2023). *Lottery Tickets in Evolutionary Optimization: On Sparse Backpropagation-Free Trainability.* ICML 2023. https://arxiv.org/abs/2306.00045
- **[Leído]** Meng L., Gorbet R., Kulić D. (2021). *Memory-based Deep Reinforcement Learning for POMDPs.* IROS 2021, pp. 5619–5626. https://doi.org/10.1109/IROS51168.2021.9636140; https://arxiv.org/abs/2102.12344. Suplemento, tabla II.
- **[Partes]** Mocanu D. C., Mocanu E., Stone P., Nguyen P. H., Gibescu M., Liotta A. (2018). *Scalable training of artificial neural networks with adaptive sparse connectivity inspired by network science.* Nature Communications 9:2383. https://doi.org/10.1038/s41467-018-04316-3. Ecuación 1.
- **[Partes]** Nadizar G., Medvet E., Huse Ramstad H., Nichele S., Pellegrino F. A., Zullich M. (2022). *Merging pruning and neuroevolution: towards robust and efficient controllers for modular soft robots.* The Knowledge Engineering Review 37, e3. https://doi.org/10.1017/S0269888921000151. Secciones 5.1, 5.2 y 6.
- **[Leído]** Schuman C. D., Mitchell J. P., Johnston J. T., Parsa M., Kay B., Date P., Patton R. M. (2020). *Resilience and Robustness of Spiking Neural Networks for Neuromorphic Systems.* IJCNN 2020. https://doi.org/10.1109/ijcnn48605.2020.9207560; https://www.osti.gov/servlets/purl/1671419
- **[Leído]** Sokar G., Mocanu E., Mocanu D. C., Pechenizkiy M., Stone P. (2022). *Dynamic Sparse Training for Deep Reinforcement Learning.* IJCAI 2022, pp. 3437–3443. https://doi.org/10.24963/ijcai.2022/477; https://arxiv.org/abs/2106.04217
- **[Leído]** Tan Y., Hu P., Pan L., Huang J., Huang L. (2023). *RLx2: Training a Sparse Deep Reinforcement Learning Model from Scratch.* ICLR 2023. https://arxiv.org/abs/2205.15043. Tablas 2, 4 y 7.
- **[Leído]** Vischer M. A., Lange R. T., Sprekeler H. (2022). *On Lottery Tickets and Minimal Task Representations in Deep Reinforcement Learning.* ICLR 2022. https://arxiv.org/abs/2105.01648. Sección 4.2, figuras 7 y 8.
- **[Partes]** Vysogorets A., Kempe J. (2023). *Connectivity Matters: Neural Network Pruning Through the Lens of Effective Sparsity.* JMLR 24, pp. 1–23. https://arxiv.org/abs/2107.02306. Secciones 1 y 3: hay que contar también las conexiones que quedaron sin camino.
- **[Leído]** Whiteson S., Stone P., Stanley K. O., Miikkulainen R., Kohl N. (2005). *Automatic Feature Selection in Neuroevolution.* GECCO 2005, pp. 1225–1232. https://doi.org/10.1145/1068009.1068210; https://www.cs.utexas.edu/~pstone/Papers/bib2html-links/GECCO05-fsneat.pdf
- **[Leído]** Yu H., Edunov S., Tian Y., Morcos A. S. (2020). *Playing the lottery with rewards and multiple languages: lottery tickets in RL and NLP.* ICLR 2020. https://arxiv.org/abs/1906.02768
- **[Sólo resumen]** Tan M., Hartley M., Bister M., Deklerck R. (2009). *Automated feature selection in neuroevolution.* Evolutionary Intelligence 1(4):271–292. https://doi.org/10.1007/s12065-009-0018-z
- **[Sólo búsqueda de palabras en el texto]** Reda D., Tao T., van de Panne M. (2020). *Learning to Locomote: Understanding How Environment Design Matters for Deep Reinforcement Learning.* MIG 2020. https://doi.org/10.1145/3424636.3426907

### Pregunta 3: agregar una neurona, neutralidad y pulsos

- **[Partes]** Angeline P. J., Saunders G. M., Pollack J. B. (1994). *An evolutionary algorithm that constructs recurrent neural networks* (GNARL). IEEE Transactions on Neural Networks 5(1):54–65. https://doi.org/10.1109/72.265960; http://demo.cs.brandeis.edu/papers/ieeenn.pdf. Sección 3.1.
- **[Partes]** Benda J., Herz A. V. M. (2003). *A Universal Model for Spike-Frequency Adaptation.* Neural Computation 15(11):2523–2564. https://doi.org/10.1162/089976603322385063; https://epub.ub.uni-muenchen.de/14824/1/10.1.1.94.8054.pdf. Resumen, sección 5.3 y discusión.
- **[Partes]** Brette R., Rudolph M., Carnevale T., Hines M., Beeman D., Bower J. M. y otros (2007). *Simulation of networks of spiking neurons: A review of tools and strategies.* Journal of Computational Neuroscience 23(3):349–398. https://doi.org/10.1007/s10827-007-0038-6; https://arxiv.org/abs/q-bio/0611089. Apéndice 2, ecuaciones 7 y 8.
- **[Partes]** Chen T., Goodfellow I., Shlens J. (2016). *Net2Net: Accelerating Learning via Knowledge Transfer.* ICLR 2016. https://arxiv.org/abs/1511.05641
- **[Leído]** Elbrecht D., Schuman C. D. (2020). *Neuroevolution of Spiking Neural Networks Using Compositional Pattern Producing Networks.* ICONS 2020. https://doi.org/10.1145/3407197.3407198; https://www.osti.gov/servlets/purl/1649077
- **[Partes]** Evci U., van Merriënboer B., Unterthiner T., Vladymyrov M., Pedregosa F. (2022). *GradMax: Growing Neural Networks using Gradient Information.* ICLR 2022. https://arxiv.org/abs/2201.05125. Secciones 2 y 3.
- **[Leído]** Fang W., Yu Z., Chen Y., Huang T., Masquelier T., Tian Y. (2021). *Deep Residual Learning in Spiking Neural Networks.* NeurIPS 2021. https://arxiv.org/abs/2102.04159. Sección 3.2.
- **[Leído]** Franke J. K. H., Köhler G., Awad N., Hutter F. (2019). *Neural Architecture Evolution in Deep Reinforcement Learning for Continuous Control.* Taller MetaLearn, NeurIPS 2019. https://arxiv.org/abs/1910.12824
- **[Partes]** Howard G. D., Bull L., de Lacy Costello B., Gale E., Adamatzky A. (2014). *Evolving Spiking Networks with Variable Resistive Memories.* Evolutionary Computation 22(1):79–103. https://doi.org/10.1162/EVCO_a_00103; https://arxiv.org/abs/1505.04357
- **[Leído]** Izhikevich E. M. (2003). *Simple model of spiking neurons.* IEEE Transactions on Neural Networks 14(6):1569–1572. https://doi.org/10.1109/TNN.2003.820440; https://www.izhikevich.org/publications/spikes.pdf
- **[Leído, copia archivada]** Kassahun Y., Sommer G. (2005). *Efficient Reinforcement Learning Through Evolutionary Acquisition of Neural Topologies* (EANT). ESANN 2005. https://web.archive.org/web/20070613093500/http://www.ks.informatik.uni-kiel.de/~yk/ESANN2005EANT.pdf. Secciones 2.3 y 2.4. Prueba el doble péndulo clásico, no el de MuJoCo.
- **[Leído y código]** Loyola-Jara B., Fernández-Rodríguez G., Baladron J. (2026). *Evolving spiking neural networks: the role of neuron models and encoding schemes in neuromorphic learning.* Frontiers in Neuroscience 20:1697163. https://doi.org/10.3389/fnins.2026.1697163. Código: https://github.com/bastianloyola/ANNarchy-NEAT (versión b6b1b6d, `NEAT/src/genome.cpp`, `createNode`).
- **[Leído y código]** Pontes-Filho S., Olsen K., Yazidi A., Riegler M. A., Halvorsen P., Nichele S. (2022). *Towards the Neuroevolution of Low-level Artificial General Intelligence.* Frontiers in Robotics and AI 9:1007547. https://doi.org/10.3389/frobt.2022.1007547; https://arxiv.org/abs/2207.13583. Secciones 4.1 y 6. Código: https://github.com/krolse/neat-nagi-python
- **[Leído]** Qiu H., Garratt M., Howard D., Anavatti S. (2018). *Evolving Spiking Neural Networks for Nonlinear Control Problems.* IEEE SSCI 2018, pp. 1367–1373. https://doi.org/10.1109/SSCI.2018.8628848; https://arxiv.org/abs/1903.01180
- **[Partes]** Riessen G. A., Williams G. J., Yao X. (1997). *PEPNet: Parallel evolutionary programming for constructing artificial neural networks.* Evolutionary Programming VI, LNCS, pp. 35–45. https://doi.org/10.1007/bfb0014799; https://www.togaware.com/papers/pepnet.pdf. Sección 2.
- **[Leído]** Schuman C. D., Mitchell J. P., Patton R. M., Potok T. E., Plank J. S. (2020). *Evolutionary Optimization for Neuromorphic Systems* (EONS). NICE 2020. https://doi.org/10.1145/3381755.3381758; https://www.osti.gov/servlets/purl/1649325
- **[Leído]** Stanley K. O., Miikkulainen R. (2002). *Evolving Neural Networks through Augmenting Topologies.* Evolutionary Computation 10(2):99–127. https://doi.org/10.1162/106365602320169811; https://nn.cs.utexas.edu/downloads/papers/stanley.ec02.pdf. Sección 3.1, pp. 107–108.
- **[Leído]** Stanley K. O., Miikkulainen R. (2004). *Competitive Coevolution through Evolutionary Complexification.* JAIR 21:63–100. https://doi.org/10.1613/jair.1338; https://arxiv.org/abs/1107.0037. Páginas 69 y 70.
- **[Sólo resumen]** Slade S., Zhang L. (2018). *Topological Evolution of Spiking Neural Networks.* IJCNN 2018. https://doi.org/10.1109/ijcnn.2018.8489375; https://nrl.northumbria.ac.uk/id/eprint/35221 (hoy el sitio no respondió)
- **[Sólo resumen]** Vandesompele A., Walter F., Röhrbein F. (2016). *Neuro-evolution of spiking neural networks on SpiNNaker neuromorphic hardware.* IEEE SSCI 2016. https://doi.org/10.1109/SSCI.2016.7850250
- **[Sólo resumen]** Yao X., Liu Y. (1997). *A new evolutionary system for evolving artificial neural networks* (EPNet). IEEE Transactions on Neural Networks 8(3):694–713. https://doi.org/10.1109/72.572107
- **[Partes, sólo el pasaje de agregar un nodo]** Ghazi-Zahedi K. (2017), *NMODE*, https://arxiv.org/abs/1701.05121. Schmidgall S. (2021), *Self-Constructing Neural Networks Through Random Mutation*, https://arxiv.org/abs/2103.15692. Rodriquez C., Ghawaly J. (2026), https://arxiv.org/abs/2611.37661. Ninguno comenta el efecto.

### Pregunta 4: cuándo ayuda un AOS, neutralidad y robustez

- **[Leído]** Consoli P. A., Minku L. L., Yao X. (2014). *Dynamic Selection of Evolutionary Algorithm Operators Based on Online Learning and Fitness Landscape Metrics.* SEAL 2014, LNCS, pp. 359–370. https://doi.org/10.1007/978-3-319-13563-2_31; https://minkull.github.io/publications/ConsoliSEAL14.pdf
- **[Partes]** Covini G., Antipov D., Doerr C. (2025). *Enhancing Parameter Control Policies with State Information.* FOGA 2025, pp. 37–48. https://doi.org/10.1145/3729878.3746633; https://arxiv.org/abs/2507.08368. Introducción.
- **[Partes]** Doerr B., Doerr C. (2020). *Theory of Parameter Control for Discrete Black-Box Optimization: Provable Performance Gains Through Dynamic Parameter Choices.* En *Theory of Evolutionary Computation*, Springer, pp. 271–321. https://doi.org/10.1007/978-3-030-29414-4_6; https://arxiv.org/abs/1804.05650
- **[Leído]** Goëffon A., Lardeux F., Saubion F. (2016). *Simulating non-stationary operators in search algorithms.* Applied Soft Computing 38:257–268. https://doi.org/10.1016/j.asoc.2015.09.024; https://arxiv.org/abs/1409.1686
- **[Leído, capítulos 6 a 8]** Kohl N. F. (2009). *Learning in Fractured Problems with Constructive Neural Network Algorithms.* Tesis doctoral, UT Austin. https://nn.cs.utexas.edu/downloads/papers/kohl.dissertation09.pdf. Figuras 6.11, 6.12, 8.4 y 8.9.
- **[Partes]** Lehman J., Chen J., Clune J., Stanley K. O. (2018). *Safe Mutations for Deep and Recurrent Neural Networks through Output Gradients.* GECCO 2018, pp. 117–124. https://doi.org/10.1145/3205455.3205473; https://arxiv.org/abs/1712.06563. Resumen e introducción.
- **[Leído]** Lissovoi A., Oliveto P. S., Warwicker J. A. (2020). *Simple Hyper-Heuristics Control the Neighbourhood Size of Randomised Local Search Optimally for LeadingOnes.* Evolutionary Computation 28(3):437–461. https://doi.org/10.1162/evco_a_00258; https://arxiv.org/abs/1801.07546
- **[Partes]** Ochoa G., Harvey I., Buxton H. (2000). *Optimal Mutation Rates and Selection Pressure in Genetic Algorithms.* GECCO 2000. https://gpbib.pmacs.upenn.edu/gecco2000/GA049.pdf
- **[Leído]** Smith T., Philippides A., Husbands P., O'Shea M. (2002). *Neutrality and ruggedness in robot landscapes.* CEC 2002, pp. 1348–1353. https://doi.org/10.1109/cec.2002.1004439; https://users.sussex.ac.uk/~philh/pubs/Smith_CEC2002.pdf
- **[Partes]** Smith T., Husbands P., O'Shea M. (2001). *Not measuring evolvability: initial investigation of an evolutionary robotics search space.* CEC 2001, pp. 9–16. https://doi.org/10.1109/cec.2001.934364
- **[Leído, versión de trabajo]** Turkeš R., Sörensen K., Hvattum L. M. (2021). *Meta-analysis of metaheuristics: Quantifying the effect of adaptiveness in adaptive large neighborhood search.* European Journal of Operational Research 292(2):423–442. https://doi.org/10.1016/j.ejor.2020.10.045; https://repository.uantwerpen.be/docman/irua/d9a052/163609.pdf
- **[Partes]** van Nimwegen E., Crutchfield J. P., Huynen M. (1999). *Neutral evolution of mutational robustness.* PNAS 96(17):9716–9720. https://doi.org/10.1073/pnas.96.17.9716; https://arxiv.org/abs/adap-org/9903006
- **[Leído]** Whitacre J. M., Pham T. Q., Sarker R. A. (2006). *Credit Assignment in Adaptive Evolutionary Algorithms.* GECCO 2006, pp. 1353–1360. https://doi.org/10.1145/1143997.1144206; https://arxiv.org/abs/0907.0592
- **[Sólo resumen]** Aleti A., Moser I. (2016). *A Systematic Literature Review of Adaptive Parameter Control Methods for Evolutionary Algorithms.* ACM Computing Surveys 49(3). https://doi.org/10.1145/2996355
- **[Sólo resumen]** Consoli P. A., Mei Y., Minku L. L., Yao X. (2016). *Dynamic selection of evolutionary operators based on online learning and fitness landscape analysis.* Soft Computing 20(10):3889–3914. https://doi.org/10.1007/s00500-016-2126-x
- **[Sólo resumen]** Francesca G., Pellegrini P., Stützle T., Birattari M. (2011). *Off-line and On-line Tuning: A Study on Operator Selection for a Memetic Algorithm Applied to the QAP.* EvoCOP 2011, LNCS, pp. 203–214. https://doi.org/10.1007/978-3-642-20364-0_18
- **[Sólo resumen]** Karafotias G., Hoogendoorn M., Eiben A. E. (2013). *Why parameter control mechanisms should be benchmarked against random variation.* CEC 2013, pp. 349–355. https://doi.org/10.1109/cec.2013.6557590. *Vale la pena conseguirlo: pide comparar contra variar al azar, como hace la tesis.*
- **[Sólo resumen]** Karafotias G., Hoogendoorn M., Eiben A. E. (2015). *Parameter Control in Evolutionary Algorithms: Trends and Challenges.* IEEE TEVC 19(2):167–187. https://doi.org/10.1109/TEVC.2014.2308294
- **[Sólo resumen]** Niehaus J., Banzhaf W. (2001). *Adaption of Operator Probabilities in Genetic Programming.* EuroGP 2001. No comprobé sus páginas.
- **[Sólo resumen]** Pei J., Mei Y., Liu J., Zhang M., Yao X. (2025). *Adaptive Operator Selection for Meta-Heuristics: A Survey.* IEEE Transactions on Artificial Intelligence 6(8):1991–2012. https://doi.org/10.1109/tai.2025.3545792
- **[Sólo resumen]** Soria Alcaraz J. A., Ochoa G., Carpio M., Puga H. (2014). *Evolvability metrics in adaptive operator selection.* GECCO 2014, pp. 1327–1334. https://doi.org/10.1145/2576768.2598220
- **[Sólo resumen]** Thierens D. (2005). *An adaptive pursuit strategy for allocating operator probabilities.* GECCO 2005, pp. 1539–1546. https://doi.org/10.1145/1068009.1068251. *Es el artículo original del AOS sin estado (AP): conviene tenerlo.*
- **[Sólo resumen]** Yuan Z., Handoko S. D., Nguyen D. T., Lau H. C. (2014). *An Empirical Study of Off-Line Configuration and On-Line Adaptation in Operator Selection.* LION 8, LNCS 8426, pp. 62–76. https://doi.org/10.1007/978-3-319-09584-4_7

### Pregunta 5: dónde importa la estructura

(Además de Le Clei y Bellec 2022, Wong et al. 2024, Rajeswaran et al. 2017 y Franke et al. 2019, ya listados.)

- **[Leído]** Gaier A., Ha D. (2019). *Weight Agnostic Neural Networks.* NeurIPS 2019. https://arxiv.org/abs/1906.04358. Tabla 1.
- **[Partes]** Nasir M. U., Beukman M., James S., Cleghorn C. W. (2023). *Augmentative Topology Agents For Open-Ended Learning.* GECCO 2023 Companion, pp. 671–674. https://doi.org/10.1145/3583133.3590576; https://arxiv.org/abs/2210.11442. Terrenos generados, no la tarea de librería; 2 semillas.
- **[Partes]** Nisioti E., Pedersen J. W., Plantec E., Montero M. L., Risi S. (2025). *When Does Neuroevolution Outcompete Reinforcement Learning in Transfer Learning Tasks?* GECCO 2025. https://arxiv.org/abs/2505.22696. Sección 6.
- **[Leído]** Oller D., Glasmachers T., Cuccu G. (2020). *Analyzing Reinforcement Learning Benchmarks with Random Weight Guessing.* AAMAS 2020, pp. 975–982. https://arxiv.org/abs/2004.07707. Tabla 3.
- **[Partes]** Pagliuca P., Milano N., Nolfi S. (2020). *Efficacy of Modern Neuro-Evolutionary Strategies for Continuous Control Optimization.* Frontiers in Robotics and AI 7:98. https://doi.org/10.3389/frobt.2020.00098; https://arxiv.org/abs/1912.05239. Sólo métodos y tabla 1.
- **[Partes]** Wang L., Zhao M., Liu E., Sun K., Cheng R. (2025). *TensorNEAT: A GPU-accelerated Library for NeuroEvolution of Augmenting Topologies.* ACM TELO. https://arxiv.org/abs/2504.08339. Tabla 6.

### Vistos sólo en la lista de resultados o buscando palabras (no usar)

Furuta et al. 2021 (https://arxiv.org/abs/2103.12726); Howard et al. (arXiv 1509.00105, 1201.3249 y 1508.07700); Siebel, Bötel y Sommer 2009 (https://doi.org/10.1109/IJCNN.2009.5179035); Inden y Jost 2019 (https://doi.org/10.1016/j.neunet.2019.04.013, sólo el comienzo).

*Ya comprobados antes en `docs/notes/trabajos-relacionados-tamano.md`, no los repetí:* Kennedy y Giraud-Carrier 1999; Green 2004; James y Tucker 2004; Hadjiivanov y Blair 2016; Igel y Kreutz 2003; Kohl y Miikkulainen 2012; Ni y Spector 2024.

*Agregado el 25 de diciembre: Yuan 2014, Francesca 2011, Thierens 2005 y Niehaus y Banzhaf 2001, que aquí figuran como no abiertos o sólo en resumen, ya se leyeron; los enlaces y lo que dicen están en `docs/notes/literatura-rescate.md`.*
