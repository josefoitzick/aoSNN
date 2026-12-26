---
id: preg_nuevo
tipo: pregunta
orden: 2
titulo: ¿Qué es nuevo en esta tesis?
corto: Qué es nuevo
respuesta: Partir a propósito de las peores mezclas de operadores y medir cuánto protegen un AOS sin estado y un AOS con estado. No encontramos otro trabajo que lo haga, ni uno que junte NEAT, neuronas de pulsos y robots de MuJoCo. Las piezas por separado ya existían y se citan.
estado: listo
datos: evoviz/tesis/referencias.json, docs/notes/trabajos-relacionados-tamano.md, docs/notes/literatura-sensores-y-operadores.md, docs/notes/literatura-rescate.md
etiquetas: novedad, literatura, trabajos relacionados
relacionados: relacionados, aportes, idea
a_mano: 1996
---
## Qué ya existía
- Un AOS sin estado dentro de NEAT: {{ref.kohl2009}}.
- Elegir los cambios de una red con aprendizaje por refuerzo que mira la red: {{ref.chen2019}}.
- Elegir operadores según el tamaño de lo que evoluciona: {{ref.kennedy1999}}, y {{ref.green2004}} en NEAT.
- Cambiar las tasas de los operadores durante la corrida: {{ref.behjat2019}} en NEAT y {{ref.howard2014}} en redes de pulsos.
- Que el tamaño de la red depende de cuánto se agrega y cuánto se borra: {{ref.hadjiivanov2016}}.

## Lo más cercano
- {{ref.niehaus2001}} comparan su método con mezclas sorteadas, pero como rival. No parten de una mala.
- {{ref.buzdalova2014}} agregan a propósito un operador dañino y miran si un Q-learning lo evita. {{ref.handoko2014}} agregan uno muy distinto de los demás: AP y otros dos AOS sin estado empeoran, y su aprendizaje por refuerzo aguanta. Ahí cambia la lista de operadores; aquí, la mezcla con que se parte.
- {{ref.jovanovic2026}} usan un Q-learning tabular cuyo resultado cambia menos de una configuración a otra. Ninguna es mala a propósito.
- {{ref.loyola2026}} usan NEAT con neuronas de pulsos en tareas de control más simples, con las tasas fijas.

## No se puede escribir
- «Por primera vez» o «nadie lo ha hecho». Se escribe «no encontramos».
- Que es el primer AOS sin estado en NEAT, ni el primer aprendizaje por refuerzo que elige los cambios de una red.

## Ojo
- Antes de imprimir falta leer a Tuson y Ross (1996), que al parecer miden cuánto importan las tasas con que parten los operadores. Puede tocar la idea de partir mal.
