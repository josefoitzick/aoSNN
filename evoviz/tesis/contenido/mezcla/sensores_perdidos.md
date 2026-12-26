---
id: sensores_perdidos
tipo: figura
orden: 110
titulo: ¿Por qué el doble péndulo es más frágil?
corto: Sensores perdidos
respuesta: Pierde sensores con más facilidad: cada uno llega a {{senper.idp.motores|v}} neuronas de motor, contra {{senper.hopper.motores|v}} en Hopper y {{senper.walker.motores|v}} en Walker2d. Con una mezcla mala quedan sin conexión directa {{senper.idp.mala}}, {{senper.hopper.mala}} y {{senper.walker.mala}} de ellos. Va junto con el fracaso; no se probó que sea la causa.
estado: listo
figura: sensores_perdidos
tabla: sensores_perdidos
grafico:
corridas: 50 por barra, desde las 10 peores mezclas; 20 redes × 7500 generaciones
seccion: 60.5, 60.7, 61
datos: results/sensores_perdidos.csv, evoviz/tesis/datos/redes_medidas.csv
etiquetas: sensores, conexiones, motores, doble péndulo, mezcla mala, AP
relacionados: tres_sensores, tamano_causa, redes_finales, robots, ap_peores10
ver:
a_mano: 1, 3, 6, 10, 27, 50, 100
---
## Pie
Arriba, a cuántas neuronas de motor llega cada sensor en la red inicial. Al medio, una cuenta: qué parte de los sensores quedaría suelta si se borrara al azar la mitad de las conexiones. Abajo, lo que se midió: sensores que terminan sin ninguna conexión directa a un motor, partiendo de las 10 peores mezclas, con 50 corridas por barra. Cada sensor entra a la red por dos neuronas, una por sentido, y lo que se cuenta son esas entradas.

## Qué muestra
Al partir, cada sensor está conectado con todas las neuronas de motor. El doble péndulo tiene un solo motor, que usa dos neuronas. Hopper tiene 3 motores y Walker2d, 6, también con dos neuronas cada uno. Mientras más conexiones tiene un sensor, más difícil es que las pierda todas.

Se puede calcular. Si se borra al azar la mitad de las conexiones, queda suelto 1 de cada {{senper.idp.mitad|v}} sensores en el doble péndulo, 1 de cada {{senper.hopper.mitad|v}} en Hopper y 1 de cada {{senper.walker.mitad|v}} en Walker2d.

Las corridas siguen esa cuenta. En el doble péndulo, una mezcla mala deja en promedio {{senper.idp.mala.quedan|v}} de las {{robot.idp.conexiones|v}} conexiones que unen sensores con motores. Con esa pérdida la cuenta da {{senper.idp.mala.cuenta}} de sensores sueltos, y se midió {{senper.idp.mala}}.

La mezcla uniforme lo muestra mejor. Deja casi la misma parte de esas conexiones en el doble péndulo ({{senper.idp.uniforme.parte}}) y en Walker2d ({{senper.walker.uniforme.parte}}), pero en uno se sueltan {{senper.idp.uniforme}} de los sensores y en el otro, {{senper.walker.uniforme}}. El AOS sin estado (AP) casi no suelta sensores en ninguno de los tres robots.

## Cómo se hizo
Se midió la red que entregó cada corrida. Un sensor está suelto si no le queda ninguna conexión directa, encendida y con peso, a una neurona de motor.

La cuenta supone que las conexiones se borran al azar. Si queda una parte f de las que unen sensores con motores, un sensor queda suelto con probabilidad (1 − f) elevado al número de neuronas de motor. La f se mide en cada red, y lo que se da es el promedio de las 50 cuentas.

## Se puede escribir
- En el doble péndulo cada sensor llega a {{senper.idp.motores}}; en Hopper, a {{senper.hopper.motores|v}}, y en Walker2d, a {{senper.walker.motores|v}}. Con una mezcla mala quedan sin conexión directa {{senper.idp.mala}} {{senper.idp.mala|ic}}, {{senper.hopper.mala}} {{senper.hopper.mala|ic}} y {{senper.walker.mala}} {{senper.walker.mala|ic}} de las entradas.
- Esa diferencia es la que sale de borrar conexiones al azar: la cuenta da {{senper.idp.mala.cuenta}}, {{senper.hopper.mala.cuenta}} y {{senper.walker.mala.cuenta}}.
- Con la mezcla uniforme quedan sueltas {{senper.idp.uniforme}} de las entradas en el doble péndulo, {{senper.hopper.uniforme}} en Hopper y {{senper.walker.uniforme}} en Walker2d. Entre el primero y el último la diferencia no viene de cuánto se borra: queda {{senper.idp.uniforme.parte}} de las conexiones entre sensores y motores en el doble péndulo y {{senper.walker.uniforme.parte}} en Walker2d.
- Con el AOS sin estado (AP) casi no se suelta ninguna: {{senper.idp.ap}}, {{senper.hopper.ap}} y {{senper.walker.ap}}.

## No se puede escribir
- Que ésta es la causa de que el doble péndulo fracase más. Va junto. La prueba que lo decidía, el mismo robot con más neuronas de motor, quedó escrita y no se corrió.
- Que a Hopper y a Walker2d les sobran conexiones. Una red ya hecha se cae en los tres robots si se le corta la mitad. Lo que cambia es que, en esos dos, la evolución encuentra otra red que no las usa.
- Que perder sensores lo explica todo. En Walker2d las mezclas malas pierden pocos, y {{redfin.walker.mala.llena|v}} de cada 100 corridas terminan llenas de neuronas.

## Ojo
- Es una descripción de corridas ya hechas, sin regla previa.
- Lo que se ve con la mezcla mala no es sólo cosa de los motores. En Walker2d esa mezcla también borra menos: queda {{senper.walker.mala.parte}} de las conexiones entre sensores y motores, contra {{senper.idp.mala.parte}} en el doble péndulo y {{senper.hopper.mala.parte}} en Hopper. Por eso conviene comparar los robots con la mezcla uniforme.
- Hay entradas que llegan al motor pasando por neuronas ocultas. Contando también esos caminos, con la mezcla mala quedan sueltas {{senper.idp.mala.camino}}, {{senper.hopper.mala.camino}} y {{senper.walker.mala.camino}}.
- El doble péndulo además necesita más a sus sensores: tres de sus señales no tienen reemplazo (figura: Tres señales sin reemplazo).
- Conservar los sensores no asegura caminar más. En Hopper el AOS sin estado (AP) deja sueltos {{senper.hopper.ap}} y avanza {{p10.hopper.ap}}; la uniforme deja {{senper.hopper.uniforme}} y avanza {{p10.hopper.uniforme}}.
- El AOS con estado (Q-learning tabular) no está en la figura porque falta Walker2d, que llega el 27 de diciembre. En el doble péndulo deja sin conexión directa {{senper.idp.rlqn}} de las entradas, y en Hopper, {{senper.hopper.rlqn}}.
