---
id: crecen_juntas
tipo: figura
orden: 90
titulo: ¿Por qué la selección no frena el crecimiento?
corto: Las 20 redes crecen juntas
respuesta: Porque las 20 redes de una población crecen a la vez. En el doble péndulo cada una suma {{crecen.idp.crece}} en la corrida, y entre la más chica y la más grande hay {{crecen.idp.difieren|v}}.
estado: listo
figura: crecen_juntas
tabla: crecen_juntas
grafico:
corridas: 5 por robot en la figura, con las tasas estándar de NEAT, 20 redes × 7500 generaciones; 3469 medidas en total, con muchas mezclas
seccion: 11, 14, 34
datos: results/crecen_juntas.csv, results/quien_mueve/limitados_idp.csv, results/quien_mueve/limitados_hopper.csv, results/quien_mueve/limitados_walker.csv, results/quien_mueve/amplios_idp.csv, results/quien_mueve/amplios_hopper.csv, results/quien_mueve/amplios_walker.csv, results/quien_mueve/filtro_pendulo.csv
etiquetas: selección, tamaño, neuronas, ecuación de Price, tasas estándar
relacionados: cuenta_tamano, forma_red, tamano_causa, se_estanca, amplios_limitados
ver: carpeta mullo/F1P20_idp mjidp ref_defecto | Ver cómo crece la red
a_mano: 5, 20, 25, 150, 1000
---
## Pie
Izquierda: neuronas de la red más chica y de la más grande de las 20 de una población, en una corrida del doble péndulo con las tasas estándar de NEAT. Las dos líneas casi se tapan; el recuadro agranda un tramo. Derecha: cuántas neuronas suma cada red durante la corrida y cuántas hay entre la más chica y la más grande, con 5 corridas por robot.

## Qué muestra
NEAT elige como padres a las redes con mejor puntaje. Para que eso frenara el crecimiento, en la población tendría que haber redes chicas y grandes al mismo tiempo. No las hay: las 20 crecen juntas.

Con las tasas estándar, una red del doble péndulo termina con {{crecen.idp.crece|v}} neuronas más de las que tenía al partir. En un momento cualquiera de la corrida, entre la más chica y la más grande de las 20 hay {{crecen.idp.difieren|v}}. En Hopper y en Walker2d pasa lo mismo.

Dentro de una población, además, el tamaño casi no tiene relación con el puntaje. Si sobran neuronas, les sobran a todas, y eso no se nota comparando unas con otras. El tamaño final lo deciden sobre todo los operadores y el cruce.

## Cómo se hizo
Se anotó el tamaño de cada hijo y el de su padre en {{crecen.corridas}} con mezclas muy distintas. Con la ecuación de Price, el cambio del tamaño promedio en cada generación se separa en dos partes que suman justo el total. Una la pone la selección: cuánto más grandes que el promedio son los padres. La otra la ponen los operadores y el cruce: cuánto más grande es el hijo que su padre.

En la figura, la población se mira cada 25 generaciones. Lo que suma una red es el promedio de las 5 corridas; la diferencia entre la más chica y la más grande, la mediana de toda la corrida.

## Se puede escribir
- Con las tasas estándar de NEAT la red suma {{crecen.idp.crece|v}} neuronas en el doble péndulo, {{crecen.hopper.crece|v}} en Hopper y {{crecen.walker.crece|v}} en Walker2d. Entre la más chica y la más grande de las 20 redes hay {{crecen.idp.difieren|v}}, {{crecen.hopper.difieren|v}} y {{crecen.walker.difieren|v}}.
- Dentro de una población, el tamaño y el puntaje casi no van juntos. Con las tasas estándar la correlación es {{crecen.idp.puntaje_estandar|v}}, {{crecen.hopper.puntaje_estandar|v}} y {{crecen.walker.puntaje_estandar|v}}; con todas las mezclas medidas, {{crecen.idp.puntaje|v}}, {{crecen.hopper.puntaje|v}} y {{crecen.walker.puntaje|v}} (medianas).
- Lo que crece una red en la corrida va junto con lo que ponen los operadores y el cruce: correlación de {{crecen.idp.operadores|v}}, {{crecen.hopper.operadores|v}} y {{crecen.walker.operadores|v}}.
- Con recursos amplios, que son 150 redes y 1000 generaciones, esas mismas tasas suman {{crecen.idp.amplios_estandar|v}}, {{crecen.hopper.amplios_estandar|v}} y {{crecen.walker.amplios_estandar|v}} neuronas.

## No se puede escribir
- Que el tamaño no importa. No se nota dentro de una población, pero en el doble péndulo se probó que es una causa del nivel (figura: La prueba de tamaño).
- Que la selección no hace nada. En las mezclas que inflan la red del doble péndulo quita {{crecen.inflan.quita}}. Es poco al lado de las {{crecen.inflan.ponen|v}} que ponen los operadores y el cruce.
- Que se había predicho. Se midió en corridas ya hechas, sin una regla escrita antes.
- Que pasa en cualquier versión de NEAT. Se midió con este programa, con estas redes y en estos tres robots.

## Ojo
- Las mezclas que inflan la red la inflan también sin robot. Si el puntaje se sortea al azar, el tamaño final de las cien mezclas del doble péndulo va junto con el que tienen con el robot de verdad: correlación de {{crecen.azar|v}} {{crecen.azar|ic}}. Con el robot terminan algo más grandes: {{crecen.azar.robot}} en promedio, contra {{crecen.azar.sorteo|v}}.
- Con las tasas estándar la selección ni siquiera frena. En las 20 corridas que hay de cada robot suma {{crecen.idp.seleccion|v}}, {{crecen.hopper.seleccion|v}} y {{crecen.walker.seleccion|v}} neuronas a las {{crecen.idp.ponen|v}}, {{crecen.hopper.ponen|v}} y {{crecen.walker.ponen|v}} que ponen los operadores y el cruce.
- La figura usa 5 de las 20 corridas que hay por robot. En ellas, lo más que llegaron a separarse la red más chica y la más grande es {{crecen.idp.a_lo_mas|v}}, {{crecen.hopper.a_lo_mas|v}} y {{crecen.walker.a_lo_mas|v}} neuronas. Con las 20, cada red suma {{crecen.idp.crece20|v}}, {{crecen.hopper.crece20|v}} y {{crecen.walker.crece20|v}}.
