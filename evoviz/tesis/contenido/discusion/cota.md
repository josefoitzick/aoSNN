---
id: cota
tipo: figura
orden: 10
titulo: ¿Hasta dónde se llega, y qué falta para llegar más lejos?
corto: Hasta dónde se llega
respuesta: Con 20 redes se llega a {{cota.idp.mejor.20}}, {{cota.hopper.mejor.20|v}} y {{cota.walker.mejor.20}}, más abajo que lo publicado. En Hopper y en Walker2d, elegir siempre el mejor operador sumaría de {{cota.hopper.operador.desde|v}} a {{cota.walker.operador.hasta}}; que el robot no se cayera, a lo más {{cota.hopper.sin_caer|v}} y {{cota.walker.sin_caer}}.
estado: listo
figura: cota
tabla: cota
corridas: 40 o 50 por barra con 20 redes y 20 por barra con 150; 40 por robot en las cuentas de abajo
seccion: 15, 17, 26, 35.2, 35.3, 58.3
datos: results/peores10_mullo.csv, evoviz/tesis/datos/cierre_examenes.csv, evoviz/tesis/datos/cierre_situaciones.csv, evoviz/tesis/datos/cierre_sorteada.csv, docs/notes/autoresearch-aos.md, evoviz/tesis/datos/ap_busqueda37.csv, results/peores10_xi_walker.csv
etiquetas: cota, publicado, estrategias evolutivas, caídas, límite
relacionados: limites, futuro, amplios_limitados, peores10, preg_lejos
ver: carpeta mullo/F1P20_walker mjwalker_h0 ref_uniforme | Ver cómo camina y cómo se cae Walker2d
a_mano: 10, 20, 150, 40, 95, 50, 100, 187, 125, 1000
---
## Pie
Arriba, hasta dónde llega cada robot. Con 20 redes, lo más alto de la comparación desde las 10 peores mezclas (40 o 50 corridas por barra). Con 150 redes y las mismas evaluaciones, lo más alto entre repartir parejo, la mezcla de Optuna y el AOS sin estado (20 corridas). La raya fina es el intervalo de 95 %. En negro, promedios publicados de estrategias evolutivas con redes sin pulsos: un punto es un método y una raya gruesa junta varios. El Walker2d de esos trabajos es una versión anterior del robot. Abajo, cuánto subiría el promedio en cuatro casos supuestos, cada uno por separado, con 40 corridas por robot. El último es una estimación con corridas anteriores.

## Qué muestra
Con 20 redes lo más alto es {{cota.idp.mejor.20}} en el doble péndulo, {{cota.hopper.mejor.20}} en Hopper y {{cota.walker.mejor.20}} en Walker2d. Con 150 redes se llega algo más arriba: {{cota.idp.mejor.150}}, {{cota.hopper.mejor.150|v}} y {{cota.walker.mejor.150}}.

Otros métodos publicados llegan más lejos. Son estrategias evolutivas que sólo ajustan los pesos de una red de forma fija, con neuronas corrientes. En Hopper dan de {{cota.hopper.cma|v}} a {{cota.hopper.openai}}. En Walker2d, de {{cota.walker.snes|v}} a {{cota.walker.xnes}}, y una de ellas, OpenAI-ES, {{cota.walker.openai}}.

Abajo se ve de qué está hecha la distancia. En el doble péndulo y en Hopper lo que más pesa es que el robot se cae antes del final. En Walker2d pesan parecido caerse y andar lento. Elegir siempre el mejor operador sumaría menos de un metro en Hopper y en Walker2d.

Eso calza con las mezclas fijas. En Hopper, repartir parejo da {{p10.hopper.uniforme}} y la mezcla de Optuna, {{p10.hopper.optuna}}. En Walker2d, la mejor mezcla que encontró Optuna fue repartir parejo. El AOS con estado, en la primera prueba, llegó más arriba de lo que dice esa estimación: {{p10.walker.rlqn}}, contra {{p10.walker.uniforme}} de repartir parejo. La diferencia, {{dif.walker.rlqn_uniforme|vic}} metros, todavía puede ser azar.

## Cómo se hizo
En el doble péndulo, 187 puntos son un segundo en pie. En Hopper y en Walker2d se restan los 1000 puntos por no caerse, y 125 de los que quedan son un metro. Los resultados publicados se pasaron con la misma cuenta.

Las cuentas de abajo usan el examen de 40 corridas con la mezcla de Optuna. «Si nunca se cayera» supone que los 100 episodios salen como el mejor de esa red. «Si fuera siempre rápido» lleva el avance de cada red al de la décima parte más rápida, y deja las caídas como están. «Con la mejor de dos corridas» es correr dos veces y quedarse con la mejor.

«Si usara siempre el mejor operador» es una estimación. Se miró qué operador dio cada salto grande de nivel en corridas anteriores, se eligió el mejor con la mitad de ellas y se midió en la otra mitad. La búsqueda sale entre {{cota.operador.veces.desde|v}} y {{cota.operador.veces.hasta}} más eficiente que repartiendo parejo. Eso se pasó a metros con la curva de cuánto sube cada robot cuando se le dan más evaluaciones.

## Se puede escribir
- Con 20 redes, lo más alto que se alcanza es {{cota.idp.mejor.20}} en el doble péndulo, {{cota.hopper.mejor.20}} en Hopper y {{cota.walker.mejor.20}} en Walker2d.
- Estrategias evolutivas publicadas, con redes sin pulsos, llegan más lejos. En el doble péndulo dan al menos {{cota.idp.salimans}}, según {{ref.salimans2017}}. En Hopper llegan a {{cota.hopper.openai}} y en una versión anterior de Walker2d, a {{cota.walker.openai}}, según {{ref.pagliuca2020}}.
- En Hopper y en Walker2d, elegir siempre el mejor operador sumaría a repartir parejo entre {{cota.hopper.operador.desde}} y {{cota.walker.operador.hasta}}, según una estimación con corridas anteriores.
- Si el robot no se cayera nunca, el promedio subiría a lo más {{cota.idp.sin_caer|vic}} segundos en el doble péndulo, {{cota.hopper.sin_caer|vic}} metros en Hopper y {{cota.walker.sin_caer|vic}} en Walker2d.

## No se puede escribir
- Que la distancia se debe a las neuronas de pulsos. No se midió con neuronas corrientes.
- Que falta simular más. Una corrida de la tesis usa hasta {{cota.pasos.nuestros}}; las publicadas de Hopper y Walker2d, {{cota.pasos.publicados}}.
- Que las partes se suman. Un robot que no se cae también anda más lejos, así que se pisan entre ellas.
- Que en Walker2d lo que más pesa es caerse. Los {{cota.walker.sin_caer}} son un máximo. A su velocidad de siempre, no caerse sumaría {{cota.walker.sin_caer.prudente}}, y andar siempre rápido, {{cota.walker.rapido}}.
- Que en el doble péndulo tampoco importa el operador. Ahí esa cuenta no se hizo, y la mezcla mala deja al robot en {{p10.idp.mala}}.

## Ojo
- «Lo más alto» es el mejor de varios métodos, y eso lo favorece un poco. En el doble péndulo y en Walker2d es el AOS con estado. En el doble péndulo no se distingue del AOS sin estado ({{p10.idp.ap}}). En Walker2d, no se distingue de repartir parejo ({{p10.walker.uniforme}}).
- Con 150 redes se comparan sólo tres. En Walker2d, MW, otra variante de AOS sin estado que se usó hasta noviembre, dio {{casos.amp.walker.uniforme.mw}} en 10 corridas; con esas semillas la mezcla de Optuna dio {{casos.amp.walker.optuna.fija}}.
- La comparación con lo publicado no es pareja. El Walker2d de esos artículos es una versión anterior, con otro roce en los pies. Sus metros son un mínimo, porque se supone que el robot nunca se cayó.
- En el doble péndulo el número publicado es el puntaje de otro método, que la estrategia evolutiva igualó. Por eso va con «al menos».
- La cuenta de las caídas supone que la red anda siempre como en su mejor episodio. Si no se cayera y siguiera a su velocidad de siempre, sumaría {{cota.hopper.sin_caer.prudente|v}} y {{cota.walker.sin_caer.prudente}} en Hopper y en Walker2d.
- La estimación del mejor operador no es un tope, y en la primera prueba de Walker2d el AOS con estado la pasó. Mira sólo el salto que da un hijo, y no lo que un operador prepara para más adelante. Una mezcla fija, la mejor de cinco sorteadas, ya dio {{cota.fija.mas|vic}} metros más que repartir parejo en Hopper y Walker2d, con 20 y con 150 redes. Al ser la mejor de cinco, parte de eso es suerte.
- Las cuentas de abajo parten de {{cota.idp.nivel}}, {{cota.hopper.nivel|v}} y {{cota.walker.nivel}}. En Walker2d esa misma mezcla dio {{p10.walker.uniforme}} en la comparación principal: así cambia de una tanda de semillas a otra.
- Con redes corrientes, {{ref.leclei2022}} resuelven el doble péndulo evolucionando la forma de la red. Conviene citarlo si preguntan si se puede.
