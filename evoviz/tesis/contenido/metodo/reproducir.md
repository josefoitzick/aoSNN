---
id: reproducir
tipo: texto
orden: 100
titulo: ¿Cómo se repite una corrida?
corto: Repetir una corrida
respuesta: Con un solo programa y cuatro datos: el robot, los recursos, el método y la semilla. La misma orden vuelve a dar los mismos números.
estado: listo
grafico:
seccion: 34, 41, 41.1
datos: scripts_cluster_setup.sh, fenotipo_congelado.sh, scripts_ciclo.sh, analysis/peores10.py, analysis/rl_pasos.py, analysis/optuna_rates.py, data/rates/azar100.txt, data/rates/idp_optuna20_r3.txt, data/politica/rl/qn_idp.txt, datos_tesis/indice.csv
etiquetas: reproducir, semilla, programa, versión, órdenes, datos, servidores, compilar, cuánto demora
relacionados: metodos_parametros, campanas, estadistica, controlador_parametros
a_mano: 0.02, 0.75, 0.8, 1.1, 1.4.0, 2, 2.3, 2.9, 3, 3.17.0, 4.5, 5, 6.3, 10, 10.7, 11, 17, 20, 22, 23, 25, 75, 128, 150, 288, 300, 375, 851, 1000, 1001, 7500
---
## Qué muestra
Todas las corridas salen del mismo programa, neat_snn, escrito en C++. Entre un método y otro cambian unas pocas opciones de la orden.

El controlador de cada robot está en un archivo que se carga antes, fenotipo_congelado.sh. Con eso, repetir una corrida es escribir una línea. Si se corta, la misma línea la sigue donde iba.

Las comparaciones grandes no se escriben a mano. Una lista dice qué métodos, qué robots y qué semillas, y otro programa arma las órdenes.

## Las órdenes
- Todo se corre desde la carpeta neat-snn. La primera vez hay que compilar: ROOT=$PWD bash scripts_cluster_setup.sh. Pide Linux, CMake y un compilador de C++17. Baja lo que falta, entre eso MuJoCo 3.17.0, y comprueba el doble péndulo contra la librería.
- Cargar el controlador: source fenotipo_congelado.sh
- La parte que comparten todos los métodos, con recursos limitados: C="$(fenotipo idp | sed 's/--pop 150/--pop 20/') --target-species 2 --crossover 0.75 --gens 7500 --threads 2 --quiet"
- Una mezcla fija: ./build/neat_snn $C --test-every 375 --checkpoint-every 375 --selector static --probs $(cat data/rates/idp_optuna20_r3.txt) --seed 851 --out runs/optuna
- El AOS sin estado (AP): ./build/neat_snn $C --test-every 375 --checkpoint-every 375 --selector ap --pmin 0.02 --beta 0.8 --aos-window 300 --credit rank --lineage 3 --probs MEZCLA --seed 1001 --out runs/ap
- El AOS con estado (Q-learning tabular): ./build/neat_snn $C --test-every 75 --checkpoint-every 75 --selector static --probs MEZCLA --policy data/politica/rl/qn_idp.txt --op-mask --seed 1001 --out runs/ql
- En lugar de MEZCLA van las 11 tasas de partida, separadas por comas. Las cien mezclas al azar están en data/rates/azar100.txt, una por línea y con su nombre adelante.
- El AOS con estado decide en cada una de las pausas de test-every, así que ese 75 no se puede cambiar. En los otros dos sólo dice cada cuánto se mide la curva.
- Con recursos amplios, la parte común es: C="$(fenotipo idp) --gens 1000 --threads 2 --quiet"
- La comparación de las 10 peores: python3 analysis/peores10.py prueba hopper escribe la lista, scripts_ciclo.sh la corre y python3 analysis/peores10.py leer hopper la lee

## Cómo se hizo
El 25 de diciembre se repitió en el computador de trabajo el comienzo de una corrida de noviembre, hecha en un servidor con una versión anterior del programa. Hasta la generación 150 todo lo que quedó anotado es igual: los puntajes, el tamaño de las redes y cuántos hijos hizo cada operador. Al día siguiente se probaron las tres órdenes de arriba con pocas generaciones. Las tres corren, y la del AOS sin estado (AP) repite otra corrida de noviembre, también hasta la generación 150.

El programa tuvo varias versiones, unas para correr más rápido y otras para agregar opciones. Antes de usar cada una se comprobó que daba los mismos números que la anterior, en los tres robots. El número de hebras tampoco cambia el resultado.

Las comparaciones principales se corrieron en dos servidores: mullo, de 288 núcleos, y xi, de dos nodos con 128 cada uno. Con la primera versión, media corrida de Hopper tardaba 2.9 horas en mullo y 6.3 en xi; una de Walker2d, 4.5 y 10.7. La del 23 de diciembre es de 1.1 a 2.3 veces más rápida en esos dos robots, y de 2 a 10 en el doble péndulo.

Las corridas copiadas hasta el 22 de diciembre están en la carpeta datos_tesis, al lado del repositorio, con un índice de una fila por corrida. Cada una guarda cómo se lanzó, la red final, su examen, la curva y los operadores. En la subcarpeta procedencia está con qué versión del programa se hizo cada campaña. De las posteriores están los exámenes, en neat-snn/results.

## Se puede escribir
- El programa es determinista: la misma orden, en el mismo tipo de procesador, da los mismos números.
- Los tres robots son de Gymnasium 1.4.0, en la versión 5 de cada tarea, y se simulan con MuJoCo 3.17.0. Los dos son programas públicos.
- El controlador y las mezclas fijas están en el repositorio, y cada corrida guarda su semilla y los ajustes con que se lanzó.

## No se puede escribir
- Que cualquier computador da los mismos números. Las corridas de un servidor salen iguales en el computador de trabajo; algunas del otro cambian un poco, por el procesador. Por eso los métodos se comparan dentro de un mismo servidor.
- Que con la red guardada en best_genome.txt se repite su examen. Ese archivo está redondeado. La que sirve es campeon.txt, que guarda 17 decimales.

## Ojo
- El repositorio está guardado hasta el 23 de diciembre. Faltan el código con que se corrió desde esa tarde, los programas que entrenan al AOS con estado, sus tablas y las listas de corridas de las 10 peores mezclas. Hay que guardarlos con un nombre de versión, para que la tesis pueda decir con qué se hicieron sus resultados principales.
- La última línea del archivo de ajustes de cada corrida, config.txt, anota siempre las tasas estándar. Las usadas de verdad están en ops.csv.
- El entrenamiento del AOS con estado no se repite con una orden. Son varias tandas, y cada una usa lo que aprendió la anterior; las hace analysis/rl_pasos.py.
