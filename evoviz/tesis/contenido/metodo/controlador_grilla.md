---
id: controlador_grilla
tipo: figura
orden: 30
titulo: ¿Cómo se eligió el controlador?
corto: La elección del controlador
respuesta: Probando 15 formas de conectar la red con el robot, cada una con 10 ganancias. Una sola rinde bien en todos: llega en promedio a {{grilla.puntaje.current.trace50}} de lo mejor que se vio en cada robot, y la que le sigue, a {{grilla.puntaje.current.count}}.
estado: listo
figura: controlador_grilla
tabla: controlador_grilla
grafico: controlador
corridas: 20 por número (10 060 en total, con Ant) y 240 en la repetición; 150 redes × 150 generaciones, tasas estándar de NEAT
seccion: fenotipo 4, 6 y 12
datos: results/p0_runs_xi.csv, results/p0_runs_mullo.csv, results/p0v2_runs_mullo.csv, analysis/p0_decision.py
etiquetas: codificador, lector, ganancia, controlador, corriente, pulsos al azar, voltaje, disparos
relacionados: controlador, controlador_parametros, robots, campanas
ver: carpeta mullo/P0v2_hopper_current_trace50_g40 mjhopper_h0 static | Ver a Hopper con el controlador elegido
a_mano: 3, 5, 10, 15, 20, 50, 95, 150, 2500
---
## Pie
Cómo se eligió el controlador. Arriba, cada forma de meter los sensores en la red (columnas) con cada forma de leer la orden (filas), con la mejor de sus diez ganancias. El azul es más intenso mientras más cerca está de lo mejor de ese robot. El recuadro marca el par elegido, el único con buen nivel en los tres. Abajo, ese par con cada ganancia: en gris, la primera búsqueda; en azul, tres ganancias repetidas con la escala de sensores definitiva y su intervalo de 95 %. Cada valor es el promedio de 20 corridas de NEAT con las tasas estándar. En la elección también contó Ant, que está en la tabla.

## Qué muestra
Una red de pulsos no recibe números ni los entrega. Hay que decidir cómo entra cada sensor y cómo se lee la orden de cada motor. Se probaron 3 entradas y 5 lecturas, cada par con 10 ganancias.

Una sola combinación queda entre las dos mejores en los tres robots: meter el sensor como corriente y contar los disparos olvidándolos de a poco, en 50 ms. Es la mejor en Hopper y en Walker2d y la segunda en el doble péndulo.

Mirar el voltaje rinde más en el doble péndulo, {{grilla.idp.current.membrane}} contra {{grilla.idp.current.trace50}}, pero deja casi quietos a los otros dos: {{grilla.hopper.current.membrane}} y {{grilla.walker.current.membrane}}.

## Cómo se hizo
Se quería un solo controlador para todos los robots, elegido sin mirar a los métodos que se iban a comparar. Por eso se usó NEAT con tasas fijas, las estándar, con 150 redes y 150 generaciones.

La regla se escribió antes de la búsqueda. En cada robot, el nivel de un par con su mejor ganancia se divide por el nivel del mejor par. Gana el par con el promedio más alto entre los cuatro robots, porque aquí también entró Ant. En Ant se corrieron las 5 lecturas con corriente directa y sólo una muestra de las otras dos entradas.

Después se midió otra vez la escala de los sensores, con los campeones del par elegido, y se repitieron tres ganancias por robot. De ahí salen las ganancias definitivas.

Las otras entradas eran pulsos al azar, más frecuentes mientras mayor es el valor del sensor, y 5 neuronas por sensor, cada una atenta a un tramo de sus valores. Las otras lecturas eran contar sólo los disparos desde la última orden, olvidarlos en 20 ms, mirar el voltaje y mirar cuánto tarda el primer disparo.

## Se puede escribir
- El controlador se eligió antes de las comparaciones, con {{grilla.corridas}} de NEAT con las tasas estándar: 3 formas de entrada, 5 de lectura y 10 ganancias.
- El par elegido alcanza en promedio {{grilla.puntaje.current.trace50}} {{grilla.puntaje.current.trace50|ic}} de lo mejor de cada robot. El segundo llega a {{grilla.puntaje.current.count}} {{grilla.puntaje.current.count|ic}}, y la diferencia es {{grilla.diferencia}} {{grilla.diferencia|ic}}.
- Usar un solo controlador le cuesta {{grilla.cuesta}} al doble péndulo, donde leer el voltaje rinde más. En Hopper, en Walker2d y en Ant el par elegido es el mejor.
- Con la lectura elegida, los pulsos al azar y las 5 neuronas por sensor rinden menos que la corriente directa en los tres robots. En el doble péndulo dan {{grilla.idp.poisson.trace50}} y {{grilla.idp.population.trace50}}, contra {{grilla.idp.current.trace50}}.

## No se puede escribir
- Que leer el voltaje, o la demora del primer disparo, es peor en general. Vale para estos robots, con las tasas estándar y 150 generaciones.
- Que la ganancia elegida es mejor que sus vecinas. Al repetirlas no se distinguen: en Hopper dan {{gana2.hopper.20|v}}, {{gana2.hopper.28|v}} y {{gana2.hopper.40}}.
- Que estos niveles se comparan con los del resto de la tesis. Son corridas mucho más cortas.

## Ojo
- La comisión puede preguntar por qué no se usó el mejor controlador de cada robot. Se decidió de antes que fuera uno solo: así lo único propio de cada robot es una ganancia, y no hay un robot más ajustado que otro.
- La escala definitiva subió al doble péndulo, de {{gana1.idp.40}} a {{gana2.idp.40}} con la misma ganancia, y los otros dos quedaron algo más abajo: Hopper pasó de {{gana1.hopper.28}} a {{gana2.hopper.28}}. Se usó igual, porque la regla pedía la misma receta en todos.
- En Hopper y en Walker2d quedó la mayor de las tres ganancias repetidas. Una más alta podría rendir algo más; se anotó y no se siguió buscando.
- Las corridas de Walker2d y de Ant se repartieron entre dos servidores. En los dos el par elegido sale primero.
- Antes hubo un piloto de unas 2500 corridas, que no se informa. De ahí salieron la primera escala de los sensores, las diez ganancias, la idea de olvidar los disparos en 50 ms y la decisión de probar en Ant sólo una muestra de las otras dos entradas.
