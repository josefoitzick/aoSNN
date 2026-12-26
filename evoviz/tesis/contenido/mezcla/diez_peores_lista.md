---
id: diez_peores_lista
tipo: tabla
orden: 45
titulo: ¿Cuáles son las 10 peores mezclas de cada robot?
corto: Las 10 peores, una por una
respuesta: Son {{diezp.distintas}} en total, porque varias se repiten: {{cien.comparten.tres|v}} están entre las 10 peores de los tres robots. De ellas parte la prueba principal de la tesis.
estado: listo
figura:
tabla: diez_peores_lista
grafico:
corridas: 5 por mezcla y robot, con semillas nuevas; 20 redes × 7500 generaciones
seccion: 34, 34.1, 34.2, 34.4, 35
datos: data/rates/azar100.txt, data/rates/azar100_idp_peores10.txt, data/rates/azar100_hopper_peores10.txt, data/rates/azar100_walker_peores10.txt, results/peores10_mullo.csv
etiquetas: anexo, mezcla mala, 10 peores, operadores, reproducir
relacionados: diez_peores, cien_mezclas, ap_peores10, peores10, reproducir
ver:
a_mano: 2, 4, 10, 25, 100
---
## Pie
Las 10 peores mezclas de cada robot: de cada 100 hijos, cuántos le dan a cada operador, y lo que rinden si se dejan fijas. El número de la mezcla es su lugar en la lista sorteada.

## Qué muestra
Es una tabla para el anexo. En el capítulo basta con lo que estas mezclas tienen en común (figura: Qué comparten las 10 peores).

## Cómo se hizo
En cada robot se corrieron las cien mezclas con 2 semillas a media corrida. Las 25 de peor promedio se repitieron con 4 semillas más, y quedaron las 10 peores. El nivel que da la tabla no es el que sirvió para elegirlas: sale de corridas enteras con otras semillas.

## Se puede escribir
- La prueba principal parte de {{diezp.distintas}}, 10 por robot. El doble péndulo y Hopper comparten {{cien.comparten.idp_hopper|v}}, y {{cien.comparten.tres|v}} están en los tres.

## No se puede escribir
- Que son las peores mezclas posibles. Son las peores de cien sorteadas.

## Ojo
- Para repetir una corrida hacen falta las partes exactas. Están en data/rates/azar100.txt, una mezcla por línea.
