---
id: cuenta_tamano
tipo: figura
orden: 60
titulo: ¿Se puede saber de antemano cuánto crecerá la red?
corto: La cuenta del tamaño
respuesta: Sí, si la mezcla agrega más neuronas de las que borra: se multiplica esa diferencia por el número de generaciones. En {{cuentat.corridas}} lo medido es {{cuentat.mediana}} veces la cuenta.
estado: listo
figura: cuenta_tamano
grafico:
corridas: 3 o más por grupo; 229 grupos con redes de 30 conexiones o más y 32 con redes más chicas
seccion: 14, 38.1, 40
datos: results/ley_tamano.csv, results/ley_tamano_sin_tarea.csv, evoviz/tesis/datos/mezcla_tamano.csv
etiquetas: tamaño de la red, neuronas ocultas, agregar neurona, borrar neurona, fórmula, tasas estándar
relacionados: forma_red, tamano_causa, crecen_juntas, se_estanca, neat_parametros
ver: carpeta mullo/F1P20_hopper mjhopper_h0 ref_defecto | Ver a Hopper con las tasas estándar
a_mano: 0, 1.5, 3, 30, 80, 100, 7500
---
## Pie
Neuronas ocultas que tienen las redes al final de la corrida, contra lo que dice la cuenta: la parte de los hijos que agrega una neurona, menos la parte que la borra, por el número de generaciones. Cada punto es un grupo de corridas que sólo cambian en la semilla. Los llenos son redes que parten con 30 conexiones o más ({{cuentat.corridas}}, {{cuentat.tareas}} tareas); los huecos, redes más chicas. Los rótulos nombran los tres grupos que más crecen por sobre la cuenta. Las dos escalas son logarítmicas. A la izquierda, la mezcla uniforme, que agrega lo mismo que borra: la cuenta da 0 y no sirve.

## Qué muestra
Un operador le agrega una neurona al hijo y otro se la borra. Si la mezcla agrega más de lo que borra, la red crece un poco en cada generación. La pregunta es si se puede calcular cuánto sin correr nada.

Casi siempre alcanza con una resta y una multiplicación. En {{cuentat.tareas}} tareas distintas las redes terminan cerca de la raya: lo medido es {{cuentat.mediana}} veces lo que dice la cuenta. No hace falta saber qué robot es ni qué tan bien le va.

Por eso las tasas estándar llenan la red en una corrida larga aunque parezcan suaves. En 30 generaciones agregan {{cuentat.estandar.corta}} neuronas y en 7500, {{cuentat.estandar.larga}}.

## Cómo se hizo
Se juntaron corridas ya hechas con una mezcla fija que agrega neuronas claramente más de lo que las borra: al menos un hijo más de cada 100. Se promedian las neuronas ocultas de toda la población en la última generación.

Para saber si la tarea influye se repitió sin ninguna: el puntaje de cada red se sortea al azar. En redes grandes la cuenta se cumple casi igual, {{cuentat.sin_tarea.grandes}} veces. Con neat-python, otro programa de NEAT, da {{cuentat.sin_tarea.otro}}.

## LaTeX
1. La cuenta. H son las neuronas ocultas de la red después de G generaciones. Los dos números de la resta son la parte de los hijos que agrega una neurona y la parte que la borra.
$$ H \approx (p_{\mathrm{agregar}} - p_{\mathrm{borrar}}) \times G $$
2. Las tasas estándar en una corrida corta, de 30 generaciones. Casi no se nota.
$$ ({{cuentat.estandar.mas}} - {{cuentat.estandar.menos}}) \times 30 = {{cuentat.estandar.corta}} $$
3. Las mismas tasas en una corrida de 7500 generaciones. Se midieron {{cuentat.estandar.idp|v}} en el doble péndulo, {{cuentat.estandar.hopper|v}} en Hopper y {{cuentat.estandar.walker|v}} en Walker2d.
$$ ({{cuentat.estandar.mas}} - {{cuentat.estandar.menos}}) \times 7500 = {{cuentat.estandar.larga}} $$

## Se puede escribir
- Si la mezcla agrega más neuronas de las que borra, cuántas ocultas tendrá la red se puede calcular antes de correr: la parte de los hijos que agrega una neurona, menos la parte que la borra, por el número de generaciones. En {{cuentat.corridas}} de {{cuentat.tareas}} tareas, con redes que parten con 30 conexiones o más, lo medido es {{cuentat.mediana}} veces la cuenta, y en 80 de cada 100 grupos está entre {{cuentat.bajo}} y {{cuentat.alto}}.
- Con las tasas estándar la red gana una neurona cada {{cuentat.estandar.cada}}. En 7500 la cuenta da {{cuentat.estandar.larga}}, y se midieron {{cuentat.estandar.idp|v}} en el doble péndulo, {{cuentat.estandar.hopper|v}} en Hopper y {{cuentat.estandar.walker|v}} en Walker2d.
- La cuenta también avisa cuándo se llenará la red. En las cien mezclas al azar, que se corrieron después, dice bien si la red terminará con más de 1.5 veces sus neuronas en {{cuentat.cien.idp|v}} de las cien en el doble péndulo, {{cuentat.cien.hopper|v}} en Hopper y {{cuentat.cien.walker|v}} en Walker2d.
- El tamaño lo pone la mezcla más que la tarea: con el puntaje sorteado al azar, las redes grandes crecen {{cuentat.sin_tarea.grandes}} veces lo que dice la cuenta.

## No se puede escribir
- Que la cuenta vale para cualquier mezcla. Si agrega casi lo mismo que borra no sirve: con la uniforme da 0, y la red del doble péndulo termina con {{cuentat.uniforme.idp}} ocultas.
- Que vale para redes muy chicas. Las que parten con menos de 30 conexiones crecen {{cuentat.chicas.mediana}} veces lo que dice la cuenta cuando los episodios son nuevos en cada generación.
- Que el NEAT original infla las redes. En {{ref.stanley2002}} las corridas eran cortas y las redes quedaron chicas. Lo que no se sostiene es esperar lo mismo en corridas largas.
- Que una red rinde mal porque la cuenta da un número alto. La cuenta dice el tamaño, no el nivel.

## Ojo
- La uniforme se infla en el doble péndulo por los empates. Cuando los dos padres tienen el mismo puntaje, nuestro cruce le pasa al hijo los genes de los dos. Con la regla del programa original termina con {{cuentat.empates.neuronas|v}} neuronas y no con {{cuentat.empates.nuestra|v}}, contando las de entrada y las de motor, pero no rinde claramente distinto: {{cuentat.empates.razon}} {{cuentat.empates.razon|ic}}.
- En las redes chicas frenan las especies: un gen de más las separa enseguida. Sin tarea y con una sola especie la cuenta vuelve a cumplirse ({{cuentat.sin_tarea.una}} veces).
- Tres grupos crecen mucho más de lo que dice la cuenta y van rotulados. Dos son de una tarea de embocar una pelota («ball in cup», de la librería dm_control), donde muchas redes empatan. El otro es de Hopper, con una mezcla que borra muchas conexiones, y son sólo 3 corridas.
- La cuenta se encontró mirando estas mismas corridas. No tenía una regla escrita antes. Las cien mezclas se corrieron después.
- Cuando la cuenta falla en las cien, casi siempre es para el mismo lado: dice que la red no crecerá y crece. Son {{cuentat.cien.idp.calla|v}} mezclas en el doble péndulo, {{cuentat.cien.hopper.calla|v}} en Hopper y {{cuentat.cien.walker.calla|v}} en Walker2d, y casi todas borran más neuronas de las que agregan.
