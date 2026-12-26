---
id: relacionados
tipo: tabla
orden: 70
titulo: ¿Qué se había hecho ya y en qué se diferencia esta tesis?
corto: Trabajos relacionados
respuesta: Ya había un AOS sin estado en NEAT, Q-learning para elegir operadores y reglas que miran el tamaño. No encontramos un trabajo que parta de las peores mezclas de un sorteo y mida cuánto protege cada método.
estado: listo
figura:
tabla: relacionados
grafico:
seccion:
datos: evoviz/tesis/referencias.json, docs/notes/trabajos-relacionados-tamano.md, docs/notes/literatura-sensores-y-operadores.md, docs/notes/literatura-rescate.md, reports/AOS con estado para NEAT.md
etiquetas: literatura, trabajos relacionados, estado del arte, citas, novedad, SNAP-NEAT, RENAS
relacionados: aportes, familias, ap, qlearning, preg_nuevo, cota
ver:
a_mano: 24, 1996, 2004, 2025, 2026
---
## Pie
Trabajos cercanos a esta tesis: qué hicieron, qué encontraron y en qué se diferencia este trabajo. Van primero los de NEAT y selección de operadores sin estado, después los que usan aprendizaje por refuerzo y al final los que miran el tamaño.

## Qué muestra
Ninguna de las piezas de esta tesis es nueva por separado. Ya se había puesto un AOS sin estado dentro de NEAT, ya se había usado Q-learning para elegir operadores, y ya se habían elegido operadores según el tamaño de lo que evoluciona.

Los resultados publicados son mixtos. Ajustar durante la corrida le gana en promedio a mezclas sorteadas. Contra algo bien afinado pierde o empata en unos trabajos y gana en otros. Repartir parejo resulta a menudo tan bueno como un método que aprende.

Lo que no encontramos es a alguien que parta a propósito de las peores mezclas y mida cuánto protege cada familia. Es lo que se hace aquí.

## Cómo se hizo
La lista sale de tres revisiones hechas en diciembre. En la tabla están los trabajos que más se parecen, y cada dato se comparó con el texto de su artículo.

Se leyeron enteros, o casi, los de Loyola-Jara, Francesca, Niehaus, Buzdalova, Handoko, Jovanović, Glickman, Kennedy y Green. De los de Thierens, Kohl, Igel, Fialho, Sharma y Chen se leyeron las partes que se citan.

## Se puede escribir
- En programación genética, {{ref.niehaus2001}} encontraron que ajustar los operadores durante la corrida les gana en promedio a mezclas sorteadas. Contra algo afinado antes, {{ref.francesca2011}} encontraron en otro problema que en general gana lo afinado.
- En NEAT, {{ref.kohl2009}} encontró que AP sin cambios no alcanza cuando hay que elegir entre tres maneras de agregar estructura.
- En 24 funciones de prueba, {{ref.fialho2010}} ya había visto que repartir parejo rinde parecido a tres métodos que aprenden, entre ellos AP. El método que él propone sí lo superó.
- No encontramos otro trabajo que parta de las peores mezclas de un sorteo y mida desde ahí un AOS sin estado y un AOS con estado.

## No se puede escribir
- «Nadie ha hecho» o «por primera vez». La búsqueda no prueba que no exista.
- Que los trabajos de la tabla son comparables en números. Usan otras tareas, otras redes y otros gastos.
- Que Green (2004) demuestra que su regla funciona. Es una página web con tres corridas en un problema; vale por la idea.

## Ojo
- El trabajo de {{ref.handoko2014}} es lo más cercano a la tercera pregunta de la tesis, y es un póster de dos páginas en un problema de asignación. El de {{ref.glickman2000}} va en contra: ahí dejar que la tasa cambiara sola detuvo la búsqueda.
- La comisión puede preguntar por {{ref.kohl2009}}. En otro doble péndulo AP sin cambios no le alcanzó, y en el de esta tesis llega al nivel de la mezcla afinada. Allá elegía entre tres formas de agregar estructura; aquí hay once operadores, también los que borran. Por qué cambia el resultado no se probó.
- Falta leer a Tuson y Ross (1996), que al parecer miden cuánto importan las probabilidades iniciales de los operadores, y entera la revisión de Pei y otros (2025).
- El artículo de Jovanović es de noviembre de 2026 y su comparación no trae una prueba estadística. En él los operadores fijos llegan más alto que el Q-learning.
- La lista se armó con lo que se pudo abrir. Algunos trabajos que podrían ir aquí se vieron sólo en resumen y no se citan.
