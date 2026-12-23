# Reunión del 22 de diciembre: preguntas difíciles y ruta corta

Presentación: https://claude.ai/artifact/LajwfcSUGxvaVpkPXm6kWT (25 láminas, con lo que conviene decir en las notas de cada una).

## Ruta corta (unos 20 minutos)

Pregunta, robots, diseño, recursos amplios, recursos limitados, cómo funciona AP, partiendo de la uniforme, partiendo al azar (amplios y limitados), por qué AP no siempre llega, cómo funciona el crítico, crítico con recursos limitados, lectura crítica, ramas, peor caso, resumen y conclusiones. Son 17 láminas, sin contar la portada. Las demás quedan para cuando pregunte.

## Cuándo abrir evoviz

Abrirlo antes de partir (desde su icono, o `cd neat-snn && ./build/evoviz/evoviz`) y dejarlo listo al lado de la presentación. Cada momento dura menos de un minuto; con los tres primeros basta si hay poco tiempo.

La app abre en la pestaña **Explicar**. Ahí, las teclas `1` a `5` eligen la pregunta y `↑` `↓` el robot; `espacio` pausa, `R` parte de nuevo, `+` y `−` cambian la velocidad; `F11` pone pantalla completa y `Esc` vuelve. En la escena, «Uniforme» es 1/11 y cada robot lleva escrito cuál es: «Fija», «Afinada», «AOS sin estado» (siempre AP) o «AOS con estado» (el crítico de 4 variables).

| Después de la lámina | Escena | Qué se ve | Qué decir |
|---|---|---|---|
| Los robots | Hopper, 1 «Así aprende» | Una misma corrida en cinco momentos: la generación 0 cae antes de 1 s y la 1000 avanza 15 m | Nadie le enseña a saltar: sale de cambiar redes y quedarse con las mejores |
| Recursos limitados | Doble péndulo, 3 «Recursos limitados», a 4× | La uniforme cae a los 15 s; la afinada y el AOS sin estado llegan a los 50 s | Aquí la mezcla decide |
| AP partiendo al azar, recursos limitados | Doble péndulo, 4 «Mezcla aleatoria», a 4× | La mezcla fija cae antes de los 3 s; con el AOS sin estado aguanta los 50 s | El AOS sin estado protege de una mala partida |
| AP partiendo de la uniforme | Walker2d, 3 «Recursos limitados» | La uniforme avanza 14 m antes de caer; el AOS sin estado no cae, pero llega sólo a 10 m | Aquí el AOS sin estado pierde: la uniforme ya era lo mejor que encontró Optuna |
| Crítico con recursos limitados | Walker2d, 5 «AOS con estado» | Los tres terminan cayendo: la fija con 6.6 m, el AOS sin estado con 10 m y el AOS con estado con 11 m | Es el único robot donde el AOS con estado ayuda con claridad: 30 % más que el AOS sin estado. Pero el modelo se entrenó antes con 531 corridas de este robot |

Si pregunta algo que no está en las láminas, las otras pestañas lo responden:

| Si pregunta… | Abrir |
|---|---|
| «¿Y en tal robot, partiendo de tal mezcla?» | **Biblioteca** y un clic en esa casilla: abre su **Estudio**, con los robots, el examen de cada corrida y la razón con su intervalo |
| «¿Cómo aprende?» o «¿qué hace el AOS sin estado (o con estado) con los operadores?» | En ese Estudio, las pestañas **Aprendizaje** y **Operadores** (la mezcla con que parte y con la que termina) |
| «¿Cómo es la red?» | En ese Estudio, la pestaña **Red**: neuronas, conexiones y disparos mientras el robot se mueve |
| «¿Dónde está la evidencia?» | **Gráficos**: 9 esenciales; con «Todos», 18. Los que más responden: ¿algún AOS supera a la mezcla afinada?, ¿conviene cambiar la mezcla? y el peor caso de cada método |
| «¿Qué más probaste?», «¿qué hiciste en octubre y noviembre?» | **Biblioteca** → Todas las corridas: 40 campañas en orden, cada una con qué se probó y qué mostró |
| «¿Por qué AP y no MW?», «¿cuántos probaste?», «¿por qué falla el péndulo?» | **Gráficos** → Todos: «¿Por qué AP y no MW?», «37 AOS sin estado», «El culpable en el péndulo» |

Dos cuidados:

- En la pregunta 3, evoviz usa las 10 semillas de xi (péndulo: 17.4 → 34.2 s) y la lámina, las 20 de mullo (14.1 → 38.3 s). La conclusión es la misma.
- La escena de Explicar muestra un episodio de 100, no el promedio. En el péndulo es el del medio: por eso un robot puede aguantar los 50 s aunque su promedio sea 36.

## Preguntas probables

**1. Si no le gana a Optuna, ¿cuál es el aporte?**
Saber cuándo conviene un AOS, con o sin estado, y por qué. Con recursos amplios, el AOS sin estado (AP) llega a 0.86–1.01 de la mezcla afinada en los tres robots sin afinar ninguno. Además mostré por qué ninguno de los dos puede superarla: cambiar la mezcla a mitad de corrida casi nunca ayuda (2 de 19 cambios confirmados, y la misma mezcla fija rinde parecido).

**2. ¿Cuánto cuesta cada alternativa?**
Optuna, unas 45 corridas completas por robot (30 pruebas × 3 semillas a media duración). El AOS con estado, entre 500 y 700 corridas previas por robot. El AOS sin estado, ninguna.

**3. ¿Entonces para qué sirve el AOS con estado?**
Para no hundirse con pocos recursos: su peor caso es 0.90 de la afinada, contra 0.65 del AOS sin estado (AP) y 0.09 de la mezcla fija. La diferencia entre los dos sale de Walker2d (×1.30); en el péndulo y en Hopper no se distinguen entre sí. Y la mezcla que recomienda un modelo así, usada fija, rinde parecido: no puedo afirmar que mirar el estado sea lo que aporta. El modelo se entrenó con las corridas que ya tenía de ese robot y ese camino en mullo (mezclas fijas, los AOS sin estado que probé y otras ideas), sin las semillas con que después lo medí.

**4. ¿Por qué el péndulo es distinto?**
Se resuelve con 0 a 2 neuronas ocultas y la mezcla uniforme agrega neuronas sin parar. Sacando sólo ese operador, con las mismas 10 semillas, pasa de 13.5 a 34.1 s de 50. No tengo demostrado por qué Hopper y Walker2d lo toleran; lo que sé es que Walker2d sí usa neuronas ocultas (8).

**5. ¿Por qué el AOS sin estado pierde en Walker2d con pocos recursos?**
Ahí 1/11 fue la mejor de las 30 mezclas que probó Optuna, así que adaptar sólo podía alejarse de ella. Desde 1/11, el AOS sin estado (AP) queda en ×0.72 [0.56, 0.87].

**6. ¿No está mal implementado el AOS sin estado?**
Se revisó: las tasas pedidas son las aplicadas, los selectores pasan una prueba sintética y las corridas se reproducen bit a bit. Y en el péndulo el mismo código rescata mezclas malas (×2.66).

**7. ¿Por qué cambiaste de MW a AP?**
MW multiplica la mezcla de partida por un ajuste, así que no se aleja de una mala. AP no. El cambio se decidió después de ver los datos de MW, y hay que decirlo. Con AP se repitió toda la fase 1. Los gráficos del AOS con estado y del peor caso también usan AP como AOS sin estado, aunque corrió con otras semillas y en otro cluster. Con AP el peor caso es 0.90 con recursos amplios (0.86 si se cuentan las siete partidas de la fase 1) y 0.65 con limitados.

**8. ¿Bastan 10 semillas?**
Para elegir, no: el mejor de 37 parecía llegar a 0.96 y al confirmar bajó a 0.71–0.78. Los casos con recursos amplios y las ramas tienen 20 (en evoviz se ven 10 de recursos amplios: las que también tienen el AOS sin estado). Muchas celdas de los dos AOS, sin y con estado, tienen 10: por eso muestro los intervalos y no afirmo diferencias que incluyan el 1.

**9. ¿La mezcla de Optuna es la mejor posible?**
No siempre. En Hopper con pocos recursos dos variantes fijas la superan (×1.18 y ×1.19). Por eso digo «mezcla afinada» y no «la mejor».

**10. ¿Se compara con la literatura?**
Todavía no directamente. Hopper y Walker2d se entrenan y miden sin el bono por mantenerse en pie. Falta reevaluar los campeones con la recompensa estándar.

**11. ¿Y Ant?**
Está corriendo con la misma receta y se reporta salga como salga. Con recursos amplios ya hay un adelanto, con 9 de 10 semillas (la décima termina el 22 cerca de las 12:30): el AOS sin estado (AP) queda entre 0.83 y 1.02 de la mezcla afinada según la partida, parecido a los otros tres robots. En conjunto no rescata: desde las cinco mezclas aleatorias, AOS sin estado / fija ×1.00 [0.93, 1.08] (45 pares; en el péndulo ×1.23 [1.12, 1.37]). Dos mezclas se mueven en sentidos opuestos, la aleatoria 3 sube (55 → 68 m) y la aleatoria 1 baja (75 → 60 m), pero son los dos extremos de siete comparaciones y ninguna se sostiene al corregir por eso. Con recursos limitados hay 4 de 10 semillas: todavía no se puede decir nada. Presentarlo como preliminar. Ojo con la unidad: en Ant los «metros» son el puntaje, que descuenta el gasto de los motores; el robot recorre entre 6 y 9 m más (en evoviz se ve la distancia real).

**12. ¿Qué pasó con las ganancias grandes de octubre y noviembre?**
En control clásico eran memorización: con estados nuevos, 65 contra 67 pasos. La que sí se replicó en el péndulo de MuJoCo (+32 %) ocurría a 1.9 s de 50, con un controlador que no resolvía la tarea.

**13. ¿Y el AOS con estado contra el AOS sin estado (AP), que no necesita entrenarse?**
No los corrí juntos. El que mira el estado se lanzó un día antes de elegir AP y por eso corrió al lado de MW; AP tiene otras semillas y corrió en otro cluster. Como indicio, con recursos limitados con estado / AP da ×1.05 [0.97, 1.14] en el péndulo, ×1.10 [1.00, 1.21] en Hopper y ×1.30 [1.14, 1.47] en Walker2d (evoviz muestra sólo las tres mezclas al azar: ×1.04, ×1.10 y ×1.30). En los dos primeros AP llega casi al mismo nivel sin entrenar nada. En Walker2d queda mejor el que mira el estado, pero ahí basta con dejar la mezcla uniforme. Con recursos amplios nunca supera a AP. Lo comparé de dos maneras, uno contra otro y cada uno contra la mezcla afinada de su propia tanda, y sólo digo que hay diferencia cuando las dos coinciden. Contra MW, con las mismas semillas, ganaba con claridad en 7 de 14 comparaciones. Falta correr AP con esas semillas: 140 corridas.

**14. ¿AP aprende lo que pide cada robot?**
No. Con recursos limitados, el operador que más probabilidad recibe es «borrar neurona» en los tres robots (68, 46 y 34 %); la mezcla afinada le da 2, 1 y 9 %. Con recursos amplios sólo lo carga en el péndulo (66 %); en los demás cambia de favorito casi en cada generación y en promedio queda cerca de la uniforme (evoviz: «¿El AOS sin estado aprende lo que pide cada robot?»).

**15. ¿Con recursos amplios da lo mismo cualquier mezcla?**
Entre la uniforme y la afinada, casi: 3 a 10 %. Con una mezcla al azar depende del robot: en Hopper ninguna de las cinco se separa de la afinada, en Walker2d la peor da el 78 % y en el péndulo, el 56 %. Por eso digo que con recursos amplios la uniforme es una buena partida, no que la mezcla dé lo mismo.

## Frases que conviene evitar

- «AOS» a secas: decir siempre cuál, sin estado (AP) o con estado (el crítico).
- «El AOS mejora a NEAT», sin decir cuál AOS, con qué recursos, qué robot y desde qué mezcla.
- «La mejor mezcla fija», cuando se habla de la de Optuna.
- «El estado es lo que hace la diferencia»: la mezcla fija que recomienda el modelo rinde igual.
