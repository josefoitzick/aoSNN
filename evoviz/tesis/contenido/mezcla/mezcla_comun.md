---
id: mezcla_comun
tipo: figura
orden: 20
titulo: ¿Hay mezclas que sirvan en los tres robots a la vez?
corto: Una mezcla para los tres robots
respuesta: Sí, pero pocas: {{comun.tres}} {{comun.tres|ic}}. Robot por robot, en Hopper sirven {{comun.hopper|v}} de cada cien y en el doble péndulo, {{comun.idp|v}}.
estado: listo
figura: mezcla_comun
tabla: mezcla_comun
grafico:
corridas: 2 por mezcla y robot (600 medias corridas); 20 redes × 3750 generaciones
seccion: 34, 34.3, 34.4
datos: results/azar100_examenes.csv
etiquetas: mezcla común, mezcla al azar, afinar, Optuna, costo
relacionados: cien_mezclas, forma_red, costo, tabla_casos
ver:
a_mano: 2, 4, 5, 10, 20, 25, 80, 95, 20 000
---
## Pie
De cada cien mezclas sorteadas, cuántas sirven en cada robot y cuántas sirven en los tres a la vez, con su intervalo de 95 %. Una mezcla sirve si llega al 80 % de la mejor referencia de ese robot, que es la mezcla de Optuna en el doble péndulo y la uniforme en los otros dos. Cada mezcla se corrió 2 veces en cada robot y la cuenta descuenta la suerte de esas corridas. En Walker2d la suerte pesa más que la mezcla y no se puede contar.

## Qué muestra
Si casi cualquier mezcla sirviera en los tres robots, bastaría con tomar una y dejarla fija. No haría falta afinarla ni ir cambiándola durante la corrida.

De las cien, sirven en los tres a la vez unas {{comun.tres|v}}. El robot que las descarta es el doble péndulo, donde sólo sirven {{comun.idp|v}}. En Hopper sirven {{comun.hopper|v}}.

O sea que existen, pero hay que correr antes para encontrar una, y se puede errar. Un modo barato es sortear 20, correrlas una vez en cada robot y quedarse con la mejor. Son {{comun.veinte.busqueda}}. La elegida rinde en promedio {{comun.veinte.idp}} de la referencia en el doble péndulo, {{comun.veinte.hopper}} en Hopper y {{comun.veinte.walker}} en Walker2d. Pero sirve en los tres a la vez sólo en {{comun.veinte.acierta}} intentos.

Afinar con Optuna una mezcla para cada robot cuesta {{comun.optuna.busqueda}}.

## Cómo se hizo
Son las mismas cien mezclas de «Las cien mezclas al azar», con las mismas 2 semillas en los tres robots. Contar directamente cuántas pasan el 80 % engaña, porque con 2 corridas algunas pasan o quedan abajo por suerte. Se mide primero cuánto cambia el nivel entre las 2 corridas de una misma mezcla y se le resta ese azar.

Para los tres robots a la vez se supone que los niveles se reparten como una campana. También se toma en cuenta que una mezcla mala en un robot tiende a serlo en los otros. La regla quedó escrita antes de leer las corridas.

Para saber cuánto cuesta encontrar una se usaron las mismas corridas. Se toman 20 de las cien, con una semilla se elige la que sale mejor en su peor robot y con la otra se mide cuánto rinde. El número es el promedio de todas las formas de tomar 20. Cuántas veces la elegida sirve en los tres se calculó simulando 20 000 búsquedas así, con la misma campana y el mismo azar.

## Se puede escribir
- De cada cien mezclas sorteadas, unas {{comun.tres|v}} {{comun.tres|ic}} llegan al 80 % de la mejor referencia en los tres robots a la vez.
- Con {{comun.veinte.busqueda}} se puede buscar una sola mezcla fija para los tres robots: se sortean 20, cada una corre una vez en cada robot y queda la mejor. En promedio rinde {{comun.veinte.idp}} {{comun.veinte.idp|ic}} de la referencia en el doble péndulo, {{comun.veinte.hopper}} {{comun.veinte.hopper|ic}} en Hopper y {{comun.veinte.walker}} {{comun.veinte.walker|ic}} en Walker2d.
- Esa búsqueda no es segura: la mezcla elegida llega al 80 % en los tres robots en {{comun.veinte.acierta}} intentos {{comun.veinte.acierta|ic}}.
- Buscar entre las cien cuesta {{comun.mejores.busqueda}}. Las 5 mejores, elegidas con una semilla y medidas con la otra, rinden {{comun.mejores.idp}} en el doble péndulo, {{comun.mejores.hopper}} en Hopper y {{comun.mejores.walker}} en Walker2d.
- Una mezcla mala en un robot tiende a serlo en los otros: la correlación del orden de las cien es {{comun.parecido.idp_hopper}} entre el doble péndulo y Hopper, {{comun.parecido.hopper_walker}} entre Hopper y Walker2d, y {{comun.parecido.idp_walker}} entre el doble péndulo y Walker2d.

## No se puede escribir
- Que ninguna mezcla fija sirve en los tres robots. Alrededor de {{comun.tres|v}} de cada cien sirven.
- Que casi ninguna sirve, ni que son muchas. La regla pedía que el intervalo no pasara de 10 para lo primero y no bajara de 25 para lo segundo, y queda entre medio.
- Cuántas sirven en Walker2d. El intervalo es {{comun.walker|ic}}: con 2 corridas por mezcla no se sabe.
- Que encontrar una mezcla común sale más caro que afinar con Optuna, ni que sale más barato. Depende de cuánta seguridad se pida. Probar las cien cuesta {{comun.mejores.busqueda}} y Optuna, {{comun.optuna.busqueda|v}}. Probar 20 cuesta {{comun.veinte.busqueda|v}}, pero cerca de la mitad de las veces la elegida no sirve en alguno de los tres.

## Ojo
- La predicción escrita antes falló: decía 4 de cada cien.
- La cuenta de las 20 mezclas se hizo después de leer las corridas. No tenía una regla escrita antes.
- En Walker2d elegir no ayuda: una mezcla cualquiera ya rinde en promedio {{comun.cualquiera.walker}} de la referencia. Con una corrida por mezcla no se alcanza a ver cuál es mejor.
- En Hopper la mejor referencia es la uniforme. Contra la mezcla de Optuna, que ahí rinde algo menos, servirían {{comun.hopper.contra_optuna|v}} {{comun.hopper.contra_optuna|ic}}.
- El número de los tres a la vez incluye a Walker2d, que por sí solo no se puede contar. Es una estimación y depende de suponer la campana. Lo mismo pasa con cuántos intentos aciertan.
- Son medias corridas con recursos limitados. A corrida entera la red de las mezclas malas sigue cambiando y podrían servir menos.
