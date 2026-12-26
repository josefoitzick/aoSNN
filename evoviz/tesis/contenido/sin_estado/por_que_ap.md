---
id: por_que_ap
tipo: figura
orden: 20
titulo: ¿Por qué se eligió AP?
corto: Elección de AP
respuesta: Porque desde cinco mezclas muy distintas llega a una parecida, y MW, el que se usaba antes, no. En su peor caso AP da {{ancla.lim.ap.peor}} de lo que da la mezcla de Optuna; MW, {{ancla.lim.mw.peor}}.
estado: listo
figura: por_que_ap
tabla: por_que_ap
grafico: ancla
corridas: 10 por línea y por punto; 20 redes × 7500 generaciones
seccion: 14, 17, 26
datos: evoviz/tesis/datos/ap_borrar.csv, evoviz/tesis/datos/ap_partidas.csv, evoviz/tesis/datos/ap_casos.csv
etiquetas: AP, MW, partida, mezcla al azar, recursos limitados
relacionados: ap, busqueda37, tabla_casos, ap_operadores, preg_por_que_ap
ver: carpeta xi/F1N_idp mjidp a1__ap,a3__ap | Ver qué pide AP desde dos mezclas al azar
a_mano: 10, 15, 100, 5000
---
## Pie
A la izquierda y al centro, para cuántos de cada 100 hijos piden borrar neurona AP y MW, dos AOS sin estado, en el doble péndulo. Cada línea parte de una de cinco mezclas al azar y es el promedio de 10 corridas con recursos limitados. A la derecha, lo que se logra desde esas cinco mezclas en los tres robots, en % de la mezcla de Optuna (la raya azul): con la mezcla fija, con MW y con AP. Cada punto es una mezcla en un robot, también con 10 corridas. En Walker2d la mezcla de Optuna es la uniforme.

## Qué muestra
Un AOS sin estado parte de una mezcla y la va corrigiendo. Si al final su mezcla depende de la de partida, arrastra la mala elección que tenía que arreglar.

Se sortearon cinco mezclas muy distintas entre sí: si se cambia una por otra, {{ancla.partida.difieren}} de cada 100 hijos recibirían otro operador. Al final de la corrida, con AP ese número baja a {{ancla.lim.idp.ap.difieren}}, {{ancla.lim.hopper.ap.difieren}} y {{ancla.lim.walker.ap.difieren}} en los tres robots. Con MW sigue en {{ancla.lim.idp.mw.difieren}}, {{ancla.lim.hopper.mw.difieren}} y {{ancla.lim.walker.mw.difieren}}: no olvidó la partida.

Eso se nota en el peor caso. Hay 15 casos, cinco mezclas en tres robots. El peor con la mezcla fija da {{ancla.lim.fija.peor}} de lo que da Optuna; con MW, {{ancla.lim.mw.peor}}, y con AP, {{ancla.lim.ap.peor}}.

## Cómo se hizo
MW, el método de pesos multiplicativos, es el AOS sin estado que se usó hasta noviembre. En cada generación multiplica la mezcla de partida por un factor que crece con el premio, así que la partida nunca sale de la cuenta. AP avanza en cada generación una parte del camino (β = {{ap.beta}}) hacia la mezcla que le da casi todo al operador con mejor premio, y la partida se borra pronto.

Las cinco mezclas se sortearon una sola vez y son las mismas en los tres robots. Cada una se corrió fija, con MW y con AP, con las mismas 10 semillas y en la misma máquina. Las mezclas finales son el promedio desde la generación 5000 y se comparan de a dos.

## Se puede escribir
- Desde cinco mezclas al azar, AP termina con mezclas parecidas: al cambiar la partida, sólo {{ancla.lim.idp.ap.difieren}}, {{ancla.lim.hopper.ap.difieren}} y {{ancla.lim.walker.ap.difieren}} de cada 100 hijos pedirían otro operador. Con MW serían {{ancla.lim.idp.mw.difieren}}, {{ancla.lim.hopper.mw.difieren}} y {{ancla.lim.walker.mw.difieren}}.
- En el peor de 15 casos (cinco mezclas en tres robots), AP da {{ancla.lim.ap.peor}} de lo que da la mezcla de Optuna; MW, {{ancla.lim.mw.peor}}, y la mezcla fija, {{ancla.lim.fija.peor}}.
- Con recursos amplios también se olvida la partida: con AP cambiarían {{ancla.amp.idp.ap.difieren}}, {{ancla.amp.hopper.ap.difieren}} y {{ancla.amp.walker.ap.difieren}} de cada 100 hijos, y con MW, {{ancla.amp.idp.mw.difieren}}, {{ancla.amp.hopper.mw.difieren}} y {{ancla.amp.walker.mw.difieren}}.

## No se puede escribir
- Que AP encuentra la mezcla que le conviene a cada robot. Con recursos limitados llega a una parecida en los tres. Con amplios, en Hopper y en Walker2d casi no prefiere a ningún operador.
- Que AP es el mejor AOS sin estado. Se eligió entre nueve métodos, sobre todo porque olvida la partida.
- Que se eligió sin mirar los datos. El cambio se decidió el primero de diciembre, al ver que MW arrastraba la partida. Las corridas de AP desde estas cinco mezclas son posteriores y lo confirman.

## Ojo
- El peor de 15 promedios depende mucho de la suerte. Con recursos limitados, la distancia entre AP y MW es de {{ancla.lim.ap_mw.peor}} {{ancla.lim.ap_mw.peor|ic}}. Con recursos amplios es de {{ancla.amp.ap_mw.peor}} {{ancla.amp.ap_mw.peor|ic}}, e incluye el cero.
- Olvidar la partida tiene un costo cuando la partida era buena. En Walker2d, partiendo de la uniforme, AP rinde menos que dejarla fija: la diferencia es de {{casos.lim.walker.uniforme.mas}} {{casos.lim.walker.uniforme.mas|ic}}.
- El peor caso de AP está en Walker2d. Ahí las cinco mezclas fijas dan en promedio {{casos.lim.walker.cinco.fija}} y AP, {{casos.lim.walker.cinco.ap}}, una diferencia que incluye el cero.
- PM, otro de los nueve, tampoco arrastra la partida, pero casi no se aparta de repartir parejo. AP sí toma partido por un operador.
