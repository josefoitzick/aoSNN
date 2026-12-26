---
id: hilo_mezcla
tipo: texto
orden: 1
titulo: Cómo se cuenta este capítulo
corto: El hilo del capítulo
respuesta: Primero cuánto cambia el resultado según la mezcla, después qué tienen en común las malas y al final qué le hacen a la red.
estado: borrador
figura:
tabla:
grafico:
corridas:
seccion: 34, 34.1, 34.4, 40.1, 60.5
datos:
etiquetas: hilo, guion, capítulo, mezcla
relacionados: cien_mezclas, mezcla_comun, amplios_limitados, diez_peores, diez_peores_lista, forma_red, cuenta_tamano, tamano_causa, crecen_juntas, tres_sensores, sensores_perdidos, se_estanca, redes_finales
ver:
a_mano: 10, 20, 37, 100, 150
---
## El orden
- Se sortearon cien mezclas y se corrieron las mismas cien en los tres robots. En el doble péndulo la mezcla decide el resultado: van de {{cien.idp.peor|v}} a {{cien.idp.mejor}}, y {{cien.idp.fracasan}} no llegan a la mitad de la de Optuna (figura: Las cien mezclas al azar).
- En Hopper sirve casi cualquiera. En Walker2d la suerte de cada corrida pesa más que la mezcla, aunque en promedio las cien rinden menos que la uniforme: {{cien.walker.promedio}} contra {{cien.walker.uniforme}} (la misma figura).
- Hay mezclas que sirven en los tres robots a la vez, pero son pocas, {{comun.tres}}. Hay que correr antes para encontrar una, y se puede errar (figura: Una mezcla para los tres robots).
- Todo esto es con pocas redes y corridas largas. En el doble péndulo la uniforme y la de Optuna dan {{amplim.limitados.idp.uniforme|v}} y {{amplim.limitados.idp.optuna}} con 20 redes, y {{amplim.amplios.idp.uniforme|v}} y {{amplim.amplios.idp.optuna}} con 150 (figura: Con 150 redes y con 20).
- Las 10 peores se parecen. En el doble péndulo y en Hopper borran demasiadas conexiones; en Walker2d unas hacen eso y otras agregan neuronas de más (figura: Qué comparten las 10 peores). La lista completa va al anexo (tabla: Las 10 peores, una por una).
- Con esas mezclas la red termina deformada. En el doble péndulo las que la conservan dan {{formared.idp.conserva}} y las otras, {{formared.idp.fuera}} (figura: Cómo queda la red).
- Cuánto crecerá la red se puede calcular antes de correr, si la mezcla agrega más neuronas de las que borra: lo medido es {{cuentat.mediana|v}} veces la cuenta (figura: La cuenta del tamaño).
- En el doble péndulo el tamaño es una causa. Con la misma mezcla de partida, la red de tamaño normal aguanta {{tamcausa.normal}} y la que tiene cuatro veces las neuronas, {{tamcausa.n4}}. En los otros dos robots esa prueba no se terminó (figura: La prueba de tamaño).
- La selección no frena el crecimiento porque las 20 redes de una población crecen juntas. En el doble péndulo cada una suma {{crecen.idp.crece}} y entre la más chica y la más grande hay {{crecen.idp.difieren|v}} (figura: Las 20 redes crecen juntas).
- A {{tresen.fracasan.parte|v}} de cada 100 redes del doble péndulo que fracasan les falta una de tres señales que ningún otro sensor reemplaza (figura: Tres señales sin reemplazo).
- Ese robot pierde sensores con más facilidad: cada uno llega a {{senper.idp.motores|v}} neuronas de motor, contra {{senper.hopper.motores|v}} en Hopper y {{senper.walker.motores|v}} en Walker2d (figura: Sensores perdidos). Ahí aparece por primera vez el AOS sin estado (AP), que es el tema del capítulo siguiente.
- No hace falta una mezcla rara para llenar la red. Pasa con las tasas estándar de NEAT, y en la segunda mitad de la corrida el nivel casi no mejora (figura: NEAT estándar se estanca).
- Cierra con redes de verdad, una por método. La de la mezcla mala casi no tiene conexiones y la de NEAT estándar está llena de neuronas. Las del AOS sin estado y del AOS con estado se explican en los capítulos que siguen (figura: Las redes, dibujadas).

## Cómo empieza
Para usar NEAT hay que decidir cuántos hijos recibe cada operador. Esa mezcla se elige antes de correr, sin saber si es buena. Este capítulo mide cuánto importa acertar.

Se sortearon cien mezclas al azar y se corrieron las mismas cien en el doble péndulo, en Hopper y en Walker2d, con 20 redes por población. La respuesta depende del robot. En el doble péndulo la peor de las cien lo deja en pie {{cien.idp.peor}} y la mejor, {{cien.idp.mejor}}. En Hopper sirve casi cualquiera, y en Walker2d la suerte de cada corrida pesa más que la mezcla.

## Cómo termina
Una mala mezcla deforma la red, y en el doble péndulo eso basta para hundirla. Elegir bien la mezcla lo evita, pero pide corridas previas. Afinar con Optuna una para cada robot cuesta {{comun.optuna.busqueda}}. Sortear 20 y quedarse con la mejor cuesta {{comun.veinte.busqueda|v}}, pero cerca de la mitad de las veces la elegida no sirve en alguno de los tres.

El capítulo siguiente prueba otra salida: un método que reparte los operadores durante la misma corrida, según cómo les va a los hijos de cada uno, sin corridas previas para cada robot. Es el AOS sin estado.

## Ojo
- Que la mezcla cambia el resultado está probado: se corrieron mezclas distintas y todo lo demás quedó igual. Por qué lo cambia está probado a medias. En el doble péndulo se probó que una red deformada basta para hundir la corrida. En Hopper y en Walker2d sólo se vio que las dos cosas van juntas. Que la culpa sea de las señales que se pierden no está probado en ninguno.
- La comisión puede preguntar por qué no basta con elegir una mezcla que conserve la red, si el crecimiento se calcula de antemano. En el doble péndulo ayuda mucho: la mezcla cargada a los pesos no llena la red y llega a {{estanca.idp.pesos.examen}}, contra {{estanca.idp.uniforme.examen}} de la uniforme, que sí la llena. En Hopper y en Walker2d no alcanza: en la corrida típica ninguna de las dos la llena, y la cargada a los pesos se queda en {{estanca.hopper.pesos.examen}} y {{estanca.walker.pesos.examen}}, contra {{estanca.hopper.uniforme.examen}} y {{estanca.walker.uniforme.examen}} (figura: NEAT estándar se estanca).
- También puede preguntar por qué no buscar una sola mezcla fija que sirva en los tres robots. Se puede, pero cuesta corridas y no es seguro. Con {{comun.veinte.busqueda}} se elige una que rinde en promedio {{comun.veinte.idp}} de la mejor referencia en el doble péndulo, {{comun.veinte.hopper}} en Hopper y {{comun.veinte.walker}} en Walker2d, y sirve en los tres en {{comun.veinte.acierta}} intentos. El AOS sin estado no pide corridas previas en un robot nuevo, aunque su versión se eligió una vez entre {{b37.variantes}} variantes, probadas en estos mismos tres robots (figuras: Una mezcla para los tres robots y Las 37 variantes).
- La uniforme del doble péndulo aparece con varios números: {{cien.idp.uniforme}} a media corrida, {{amplim.limitados.idp.uniforme}} en la comparación con 150 redes y {{p10.idp.uniforme}} al lado de las 10 peores. Son tandas distintas, y cada número se compara sólo con los de su figura. Para el resumen sirve el de las 10 peores.
