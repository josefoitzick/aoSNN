# ¿Ajustar los operadores durante la corrida protege de una mala configuración? Lo publicado

*25 dic 2026. La revisó otro programa, que abrió los trabajos y comparó cada cita con su texto. **[L]** leído entero o casi; **[P]** leídas las partes que uso; **[R]** sólo resumen o conclusiones; † ya estaba en las notas del repositorio. Cada cita se comparó con el texto de su trabajo, o con el resumen en los [R].*

**En corto.** (1) La idea general ya está publicada: ajustar los operadores durante la corrida le ganó en promedio a mezclas sorteadas, y a veces ayudó a un algoritmo mal configurado, aunque ahí lo malo era otra parte, no la mezcla. No es una regla: hay casos en que no corrigió un mal comienzo y casos en que hizo daño. Contra algo bien afinado los resultados se reparten. (2) No encontramos a nadie que parta a propósito de las peores mezclas de operadores y mida cuánto protege un AOS sin estado o un AOS con estado; en NEAT tampoco. Con Q-learning hay dos trabajos cercanos que hay que citar: Buzdalova 2014 y Jovanović 2026. (3) Que repartir parejo empate con un método que aprende es conocido. (4) Entrenar antes suele costar más que afinar.

## (a) Cómo se mide si un método aguanta una mala configuración

En lo que leímos, casi nadie parte mal a propósito, y quien lo hace cambia un solo valor, como la tasa de mutación, no la mezcla de operadores. Lo usual es comparar con repartir parejo y con la mejor mezcla fija ([Fialho 2010](https://groups.csail.mit.edu/EVO-DesignOpt/pb/uploads/Site/FialhoThesisDraft.pdf), tesis, U. Paris-Sud [P]).

**Contra configuraciones sorteadas, o contra el promedio de muchas.** Es lo más parecido a nuestras cien mezclas.

- [Niehaus y Banzhaf 2001†](https://doi.org/10.1007/3-540-45355-5_26), EuroGP [L] ([texto](https://neo.lcc.uma.es/EAWebSite/SKELETON/GPROG/eurogp01-2.ps.gz)). Programación genética sobre grafos, con operadores que agregan, borran y cambian nodos. Compara tres métodos que ajustan la mezcla (uno de ellos según el puntaje del padre, o sea con estado) con una mezcla sorteada en cada corrida y con otra elegida por experiencia. Los tres «were better than randomly chosen parameter sets and could compete with parameter sets chosen with empirical knowledge». Dos cuidados: eso es en promedio, y sus pruebas estadísticas lo apoyan sólo en parte; y la mezcla sorteada es el rival, no el punto de partida.
- [Semenkina et al. 2017](https://elib.sfu-kras.ru/bitstream/2311/34758/1/semenkina.pdf), *J. Siberian Federal Univ., Math. & Phys.* 10 [P]. Un método sin estado ajusta la selección y la mutación en el problema del viajante. Queda mejor que el promedio de 24 configuraciones fijas y peor que la mejor de ellas. No trae prueba estadística.
- [di Tollo et al. 2015†](https://arxiv.org/abs/1409.1715), *Applied Soft Computing* 35 [P]. Repite la prueba con 20 juegos de 20 operadores, 18 de ellos sorteados: «robust results with regards to the different sets of operators». Ahí se sortean los operadores, no sus probabilidades.

**Con un algoritmo flojo o un mal comienzo, a veces ayuda.** En los dos primeros trabajos lo malo no es el punto de partida de lo que se ajusta: es el resto del algoritmo.

- [Pellegrini, Stützle y Birattari 2012](https://doi.org/10.1007/s11721-011-0061-0), *Swarm Intelligence* 6 [L] ([informe técnico](http://web.archive.org/web/20170921213117/http://iridia.ulb.ac.be/IridiaTrSeries/rev/IridiaTr2011-018r001.pdf) y [página de los autores](https://web.archive.org/web/20240418191828/https://iridia.ulb.ac.be/supp/IridiaSupp2010-013/index.html), copias archivadas). Cinco métodos en colonias de hormigas: «applying an adaptation method worsens the results unless the setting of non-adapted parameters is performing poorly». Ayudó en uno de dos problemas, en corridas cortas y con los demás valores sin afinar. En el otro problema ajustar fue siempre peor. Al caso en que ayuda le dan poca importancia: ahí casi cualquier arreglo mejora.
- [Francesca et al. 2011†](https://doi.org/10.1007/978-3-642-20364-0_18), EvoCOP [L] ([texto](https://web.archive.org/web/20240415232218/https://iridia.ulb.ac.be/~gfrancesca/Gianpiero_Francesca/Publications_files/Evocop2011.pdf)). Compara valores por defecto, afinados, un operador al azar fijo, repartir parejo y tres AOS sin estado, uno de ellos AP. Afinar antes gana en general, pero «for a low quality algorithm, on-line tuning may achieve better results than off-line tuning». Ese algoritmo flojo es el más simple de sus tres, sin búsqueda local. Es una tendencia, en corridas cortas; avisan que no alcanza para una conclusión clara.
- [Clune et al. 2005](https://gpbib.pmacs.upenn.edu/gecco2005wks/papers/0235.pdf), taller de GECCO [L]. Los operadores parten al azar, no mal a propósito, y evolucionan. Pierde contra lo afinado para ese problema y le gana a lo afinado para otro, que «performs poorly relative to the meta-GA».
- [Thierens 2002](https://dynamics.org/Altenberg/UH_ICS/EC_REFS/GP_REFS/CEC/2002/GP_WCCI_2002/7315.PDF), CEC [L]. Cambia el valor inicial de la mutación: el resultado «is much more sensitive to the choice of the (initial) mutation probability for a fixed mutation rate scheme». En uno de sus dos problemas ninguno de sus métodos superó a la mejor tasa fija; en el otro, la tasa fija recomendada fue la peor.
- [Thierens 2005†](https://gpbib.pmacs.upenn.edu/gecco2005/docs/p1539.pdf), GECCO [P]. Es el trabajo que presenta AP, que ahí parte de repartir parejo. En una prueba artificial cambia de golpe cuál es el mejor operador: AP cae, pero «It does not take long though for the strategy to correct itself».
- [Doerr y Wagner 2018](https://cs.adelaide.edu.au/~markus/pub/2018ppsn-init.pdf), PPSN [L]. Un valor inicial extremo cuesta poco en dos de sus tres algoritmos y hasta 69 % en el tercero.

**A veces no ayuda, o hace daño.** En los tres primeros la tasa de mutación se hereda de padre a hijo; no hay un premio por operador, como en AP.

- [Glickman y Sycara 2000](https://www.ri.cmu.edu/publications/reasons-for-premature-convergence-of-self-adapting-mutation-rates/), CEC [L]. Evolucionan los pesos de una red neuronal recurrente. Dejar que la tasa cambie sola «had a very negative impact on performance». Partió cerca de 0.2, la misma tasa que fija sí funcionó, bajó casi a cero y la búsqueda se detuvo. Partir de una más alta no lo arregló.
- [Clune et al. 2008](https://doi.org/10.1371/journal.pcbi.1000187), *PLoS Computational Biology* 4 [P]. Parten a propósito de una tasa muy alta o muy baja. Termina «far below the long-term Uopt, regardless of the starting value» y rinde menos que la mejor tasa fija. Les pasa cuando hay que empeorar antes de mejorar; si no, encuentra una tasa buena.
- [Kumar et al. 2022](https://arxiv.org/abs/2204.04817), GECCO [P]. Dicen lo mismo de las tasas que se heredan: «Sometimes they decay the MR to zero, thus halting evolution». Lo arreglan mirando el mejor cambio de un grupo y no el promedio.
- [Tuson y Ross 1998](https://pubmed.ncbi.nlm.nih.gov/10021745/), *Evolutionary Computation* 6 [R]. Que ajustar sirva «is dependent upon three basic assumptions being satisfied by the problem being tackled».

**Contra algo bien afinado, se reparte.**

- *Pierde o empata:* Pellegrini 2012, Francesca 2011 y [Yuan et al. 2014†](http://web.archive.org/web/20240417202007/https://epub.sub.uni-hamburg.de/epub/volltexte/2020/100602/pdf/802936849.pdf), LION [L], donde AP, PM y MAB «cannot outperform the fine-tuned mixed operator strategy».
- *Gana:* di Tollo 2015, salvo en un grupo de problemas; [Karafotias, Smit y Eiben 2012](http://www.few.vu.nl/~gks290/papers/ParameterControl2012.pdf), EvoApplications [L], en 5 de 6 funciones; [Reijnen et al. 2024](https://arxiv.org/abs/2211.00759), ICAPS [P], en rutas. Los dos últimos se entrenan antes.
- *Iguala o gana:* [Serpell y Smith 2010](https://pubmed.ncbi.nlm.nih.gov/20560757/), *Evolutionary Computation* 18 [R]. Cada individuo hereda su operador y su tasa. Necesita corridas más largas.

## (b) Q-learning y SARSA para elegir operadores o tasas

| trabajo | elige | estado | premio | contra qué |
|---|---|---|---|---|
| [Kee et al. 2001†](https://gpbib.pmacs.upenn.edu/gecco2001/d03a.pdf), GECCO [L]; tabla propia | tasas | 27 casillas | mejora del puntaje | las mismas tasas fijas, ya afinadas por otro estudio |
| [Pettinger y Everson 2002†](https://gpbib.pmacs.upenn.edu/gecco2002/gecco-2002-13.pdf), GECCO, póster [L]; entrena antes | operador y tipo de padres | rasgos de la población | hijo contra padres | sin ajustar |
| [Eiben et al. 2007](http://www.few.vu.nl/~schut/pubs/Eiben/2007.pdf), LNAI 4335 [L]; mezcla Q-learning y SARSA | población, torneo, mutación y cruce | 7 rasgos y última acción | mejora del mejor | valores usuales |
| [Karafotias et al. 2014](http://www.cmap.polytechnique.fr/~nikolaus.hansen/proceedings/2014/GECCO/proceedings/p1319.pdf), GECCO [L]; SARSA | tasas | árbol que crece solo | mejora del mejor | por defecto y al azar |
| [Buzdalova et al. 2014†](https://is.ifmo.ru/articles_en/2014/buzdalova-gecco-2014.pdf), GECCO Companion [L] | operador | etapa y puntaje | mejora del mejor | operador al azar |
| [Handoko et al. 2014](http://www.cmap.polytechnique.fr/~nikolaus.hansen/proceedings/2014/GECCO/companion/posters/p193.pdf), GECCO Companion, póster [L] | operador | 12 casillas | mejora sobre padres | AP, PM, MAB, parejo |
| [Rost et al. 2016](https://arxiv.org/abs/1603.06788), GECCO Companion, póster [P] | tamaño de la mutación | uno solo | mejora del mejor | otros controladores |
| [Buzdalova et al. 2020](https://arxiv.org/abs/2006.11026), PPSN [L] | tasas | hijos que mejoran | mejora relativa | tasa fija y regla 1/5 |
| [Jovanović et al. 2026](https://zenodo.org/records/24786018), SYM-OP-IS [L] | operador | 3 etapas y si hubo mejora | cambio del puntaje | el mismo algoritmo con operadores fijos; los dos afinados |

**¿Alguno recupera una mala configuración?** No encontramos ninguno que parta de una mala mezcla. Lo más cercano:

- **Jovanović 2026**, publicado el 27 de noviembre. Dicen que su Q-learning tabular «delivers reliably good solutions regardless of operator initialization»: de una configuración a otra sus resultados varían 45 % menos. Al lado: esas configuraciones salen de un afinado, ninguna es mala a propósito; hay una corrida de 5 segundos por cada una (en otra parte dicen que repiten 10 veces) y ninguna prueba estadística; y en los 16 casos el algoritmo con operadores fijos llega más alto, 6.5 % en promedio.
- **Buzdalova 2014** agrega a propósito un operador que hace daño. El Q-learning pasa de 802 a 864 generaciones para llegar a la meta, y elegir al azar, de 1296 a 1654 (101 corridas). No lo compara con un AOS sin estado.
- Handoko 2014 agrega un operador muy distinto de los demás (no dice que haga daño): AP, PM y MAB empeoran y «the performance of RL is rather robust». Es lo más parecido a que el AOS con estado proteja donde el AOS sin estado no.
- [Kallestad et al. 2023†](https://ideas.repec.org/a/eee/ejores/v309y2023i1p446-468.html), EJOR 309 [R]. Con muchos operadores, un método sin estado se complica y el aprendizaje por refuerzo profundo «is not negatively affected by increasing the number of heuristics».
- Karafotias 2014: ayuda «when the EA has not been fully tailored towards the particular problem at hand».
- Rost 2016: mirar más estados no ayudó, «there was no significant improvement of the EA efficiency when high number of states was used».

En contra:

- [Karimi-Mamaghan et al. 2024†](https://arxiv.org/abs/2408.14864) [P]: el Q-learning solo siguió eligiendo operadores que ya no servían («cycling over inefficient operators»). Lo arreglan dejando esos operadores en pausa por un rato.
- Buzdalova 2020: con el límite inferior de la tasa mal puesto, el rendimiento «drops significantly».
- [Müller et al. 2002](https://doi.org/10.1109/CEC.2002.1006225), CEC [P]: con SARSA todo «depends strongly on the choice of the reward function». Con un premio llegó a la meta en apenas la mitad de las corridas en el peor caso; con otro, en todas.

## (c) ¿Repartir parejo o elegir al azar iguala a los métodos que aprenden? Varias veces, sí

- Fialho 2010, 24 funciones: tres AOS sin estado, entre ellos AP, «performed rather equivalently to the Naive uniform strategy». Dos avisos suyos: ahí repartir parejo parte con ventaja, porque son pocos operadores, «most of which performing well», y su AP casi no podía alejarse de repartir parejo (dejaba al menos 0.20 a cada operador; parejo es 0.25). Se parece a nuestro Hopper, donde a media corrida 91 [81, 100] de cien mezclas llegan al 80 % de la de Optuna. Su propio método sí supera a repartir parejo, y en sus problemas de bits sus mejores AOS sin estado también.
- Francesca 2011: «the difference between them and the naive version is surprisingly small», aunque AP «often outperforms the naive version».
- Karafotias 2014: SARSA y variar al azar superan cada uno a los valores por defecto en 8 de 15 casos; en esos, SARSA supera al azar sólo en 3 (los autores concluyen que en general es mejor).
- [Karafotias et al. 2013†](http://www.few.vu.nl/~gks290/papers/CEC-ParameterVariation.pdf), CEC [L]: alguna forma de cambiar al azar un valor ya afinado mejora en 4 de 7 problemas. Por eso piden comparar siempre contra el azar.
- [Sipper et al. 2018†](https://arxiv.org/abs/1706.04119), *BioData Mining* [P]: con parámetros sorteados en 25 problemas, «parameter space tends to be rife with viable parameters». Donde casi todo sirve hay poco de qué proteger.
- [Hanna et al. 2025](https://arxiv.org/abs/2306.05792), *Automated Software Engineering* 32 [P]: cuatro AOS sin estado, en 353 errores de programas, no reparan claramente más que elegir al azar.
- Fuera de la evolución. Planificación, 600 problemas: la mejor opción fija resuelve 425, elegir al azar 488 y el aprendizaje por refuerzo 505 ([Speck et al. 2021](https://arxiv.org/abs/2006.08246), ICAPS [P]). Búsqueda local, 25 programas: aprender mejora 0.14 % ([Turkeš et al. 2021†](https://repository.uantwerpen.be/docman/irua/d9a052/163609.pdf), EJOR 292 [P]; el enlace es la versión de trabajo de 2019).
- En contra: elegir al azar pierde con diferencia significativa en [Sharma et al. 2019†](https://arxiv.org/abs/1905.08006), GECCO [P]. En [Li et al. 2023](https://figshare.com/articles/journal_contribution/A_generality_analysis_of_multiobjective_hyper-heuristics/22761572), *Information Sciences* 627 [P], pierde contra dos métodos que aprenden y le gana a un tercero.

## (d) NEAT y neuroevolución: ayuda a veces; ninguno de estos parte de malas probabilidades de operadores

- [Kohl 2009†](https://nn.cs.utexas.edu/downloads/papers/kohl.dissertation09.pdf), tesis, U. de Texas en Austin [P, cap. 7]. Lo más cercano en NEAT: SNAP-NEAT, un AP modificado que elige entre tres formas de agregar estructura y, según él, queda cerca de la mejor en cada tarea. **AP sin modificar no alcanzó:** en el doble péndulo «do not learn to avoid the add-cascade-node mutation», un operador que ahí conviene usar poco. SNAP-NEAT rindió cerca de 1.5 veces lo de AP en su figura 7.19 (él escribe «almost double»). Avisa que AP, si aprende lento, tarda en corregir un error del comienzo: «it can take a while to recover from initial errors in probability estimation». Por eso reparte parejo en el primer quinto de la corrida; ese cambio solo, sin el otro que le hizo al premio, empeoró el resultado.
- [Igel y Kreutz 2003†](https://christian-igel.github.io/paper/OAiECaiAtSOoNN.pdf), *Neurocomputing* 55 [P]. 20 redes que cambian de estructura, 64 corridas, dos tareas de clasificación. Un AOS sin estado que parte de repartir parejo «performs statistically significantly better than optimization without operator adaptation», o sea que seguir parejo.
- [Chen et al. 2019](https://arxiv.org/abs/1808.00193) (RENAS), CVPR [P]. Aprendizaje por refuerzo que mira la red y decide su mutación, en redes para clasificar imágenes; no es NEAT. Es entre 1.5 y 2 veces más rápido que mutar al azar.
- [Kogan et al. 2022](https://www.se.rit.edu/~travis/papers/2022_evostar_fala.pdf), EvoStar [P]. Aprendizaje por refuerzo sin estado en EXAMM, una extensión de NEAT; ajusta los operadores y otras dos cosas a la vez. Mejora «when the learning is configured correctly» (un conjunto de datos, 10 corridas; p = 0.035 si aprende lento, 0.28 si aprende rápido).
- Glickman y Sycara 2000, en (a): con redes neuronales, la tasa que se hereda hizo daño.
- Cambiar las tasas durante la corrida en NEAT y en redes de pulsos ya se había hecho: ver `docs/notes/trabajos-relacionados-tamano.md`.

## (e) Cuánto cuesta entrenar antes y cómo lo justifican

- [Adriaensen et al. 2022](https://arxiv.org/abs/2205.13881), JAIR 75 [P]. Aprender una política «sometimes required less, but usually more (up to 10×) computational budget than a state-of-the-art static AC method». Con todo el gasto rindió igual o más que lo fijo; con poco, en algunos casos ganó lo fijo.
- Karafotias, Smit y Eiben 2012: con el mismo gasto, el controlador entrenado antes le ganó al valor fijo afinado en 5 de 6 funciones. Es un solo parámetro.
- Sharma 2019: 60 480 corridas, y no se distingue de los AOS sin estado ya afinados. Lo justifica porque se paga «one time on known benchmark functions before solving any unseen function».
- [Shala et al. 2020†](https://ml.informatik.uni-freiburg.de/wp-content/uploads/papers/20-PPSN-LTO-CMA.pdf), PPSN [P]: 900 corridas, «comparably cheap», porque aprende de una regla conocida.
- *Nosotros:* 260 medias corridas por robot contra 90 de Optuna (30 trials de 3 semillas). La razón de Sharma no nos sirve: nuestra tabla se usa en el mismo robot en que se entrenó.

## Frases que la tesis puede escribir

1. «En otros problemas, ajustar durante la corrida le ganó en promedio a mezclas de operadores sorteadas (Niehaus y Banzhaf 2001) y a veces ayudó a un algoritmo que tenía sus otros valores mal puestos (Pellegrini 2012, en uno de dos problemas y en corridas cortas). No siempre: con redes neuronales, una tasa de mutación que se hereda bajó casi a cero y detuvo la búsqueda (Glickman y Sycara 2000). Contra algo bien afinado perdió o empató en unos trabajos (Francesca 2011; Yuan 2014) y ganó en otros (di Tollo 2015).»
2. «Aquí se mide a propósito, en NEAT: se sortean cien mezclas y se parte de las 10 peores. No encontramos otro trabajo que parta de las peores. Lo más cercano es comparar con mezclas sorteadas (Niehaus y Banzhaf 2001), agregarle a un Q-learning un operador dañino (Buzdalova 2014), un Q-learning que depende menos de la configuración (Jovanović 2026) y partir de una mala tasa de mutación (Thierens 2002; Doerr y Wagner 2018; Clune 2008).» Antes de imprimirla hay que leer Tuson y Ross 1996 (abajo).
3. «En el péndulo y en Hopper, el AOS con estado protege: 38.6 s contra 2.8 y 13.3 m contra 6.0 de la mezcla mala, cerca de la mezcla de Optuna (36.0 s y 13.5 m). El AOS sin estado también protege (36.9 s y 12.3 m).» En Hopper el AOS con estado corrió en xi y sus rivales en mullo. Walker2d, cuando se lea.
4. «En el péndulo los dos superan a repartir parejo (16.5 s); en Hopper, ninguno (13.4 m), y en Walker2d el AOS sin estado tampoco (10.4 contra 11.7 m). Las dos cosas ya se habían visto en otros problemas, con un AOS sin estado (Igel y Kreutz 2003; Fialho 2010).»
5. «El AOS con estado gastó más que el afinado, 260 medias corridas contra 90, como suele pasar (Adriaensen 2022).»

## Frases que no puede escribir

1. «Es la primera vez que se muestra que adaptar protege»; «el primer Q-learning que protege de una mala elección de operadores» (Buzdalova 2014; Jovanović 2026); «el primero que compara con mezclas sorteadas» (Niehaus y Banzhaf 2001); «el primer AOS sin estado en NEAT» (Kohl 2009); ni «el primer aprendizaje por refuerzo para operadores en neuroevolución» (RENAS 2019; Kogan 2022).
2. «El AOS con estado supera al AOS sin estado»: ×1.05 [0.98, 1.13] en el péndulo (95 %) y ×1.08 [0.99, 1.18] en Hopper (97.5 %) (metodología, 58.3 y 58.5). Tampoco «iguala a Optuna»: se escribe «queda cerca».
3. «Hace falta mirar el estado»: en el péndulo la tabla pide lo mismo en todas las casillas, o sea que actúa como una mezcla fija.
4. «Evita el afinado», «sale gratis» o «no existe otro trabajo» (se escribe «no encontramos»). Estos métodos también traen valores que hay que afinar ([Pacula et al. 2012](https://commit.csail.mit.edu/papers/2012/pacula-evoapps12-banditext.pdf), EvoApplications [P]).
5. «Sirve aunque los operadores sean malos»: partimos de malas probabilidades, con los mismos operadores. Un estudio (Turkeš 2021) sugiere que «adaptiveness cannot effectively compensate for a poor offline selection of heuristics».
6. «Un AOS sin estado siempre protege en NEAT»: en el doble péndulo de Kohl 2009, AP solo no aprendió a evitar un operador que ahí conviene usar poco. Ni «ajustar nunca le gana a lo afinado»: di Tollo 2015 y Karafotias 2012 muestran lo contrario.

## Lo que falta leer (pedirlo en la biblioteca antes de imprimir «no encontramos»)

- **Primero, Tuson y Ross 1996** (PPSN IV, 461–469, doi 10.1007/3-540-61723-X_1010). Al parecer midió cuánto importan las probabilidades iniciales de los operadores: [Whitacre et al. 2006](https://arxiv.org/abs/0907.0595) escriben «We expect little sensitivity to the initial probability settings as was observed in [22]», y ese [22] es Tuson y Ross 1996.
- *Vistos sólo en resumen:* Karafotias 2015, Serpell y Smith 2010, Tuson y Ross 1998, Aleti y Moser 2016, Kallestad 2023 y la revisión de Pei 2025.
- *Sin abrir:* Zhang y Lu 2008 (cada individuo aprende su operador con refuerzo), Teng 2016, Spears 1995, Alanazi y Lehre 2016, Maturana 2010, Davis 1989, Rudolph 2001 y Chen 2005 (SARSA, ya citado en la metodología).

## Datos para citar los agregados

| trabajo | dónde se publicó | doi |
|---|---|---|
| Tuson y Ross 1998 | *Evol. Comput.* 6(2), 161–184 | 10.1162/evco.1998.6.2.161 |
| Glickman y Sycara 2000 | CEC, 62–69 | 10.1109/CEC.2000.870276 |
| Niehaus y Banzhaf 2001 | EuroGP, LNCS 2038, 325–336 | 10.1007/3-540-45355-5_26 |
| Müller, Schraudolph y Koumoutsakos 2002 | CEC, 151–156 | 10.1109/CEC.2002.1006225 |
| Thierens 2005 (el trabajo que presenta AP) | GECCO, 1539–1546 | 10.1145/1068009.1068251 |
| Whitacre, Pham y Sarker 2006 | GECCO, 1345–1352 | 10.1145/1143997.1144205 |
| Clune y otros 2008 | *PLoS Comput. Biol.* 4(9), e1000187 | 10.1371/journal.pcbi.1000187 |
| Serpell y Smith 2010 | *Evol. Comput.* 18(3), 491–514 | 10.1162/EVCO_a_00006 |
| Karafotias, Smit y Eiben 2012 | EvoApplications, 366–375 | 10.1007/978-3-642-29178-4_37 |
| Pacula y otros 2012 | EvoApplications, 73–82 | 10.1007/978-3-642-29178-4_8 |
| Karafotias, Hoogendoorn y Eiben 2013 | CEC, 349–355 | 10.1109/CEC.2013.6557590 |
| Yuan, Handoko, Nguyen y Lau 2014 | LION 8, LNCS 8426, 62–76 | 10.1007/978-3-319-09584-4_7 |
| di Tollo y otros 2015 | *Applied Soft Computing* 35, 359–372 | 10.1016/j.asoc.2015.06.016 |
| Semenkina, Popov y Semenkina 2017 | *J. Siberian Federal Univ., Math. & Phys.* 10(4), 463–473 | 10.17516/1997-1397-2017-10-4-463-473 |
| Sipper y otros 2018 | *BioData Mining* 11(1), 2 | 10.1186/s13040-018-0164-x |
| Chen y otros 2019 (RENAS) | CVPR, 4782–4791 | 10.1109/CVPR.2019.00492 |
| Kumar y otros 2022 | GECCO, 721–729 | 10.1145/3512290.3528706 |
| Kallestad y otros 2023 | *EJOR* 309(1), 446–468 | 10.1016/j.ejor.2023.01.017 |
| Li, Özcan, Drake y Maashi 2023 | *Information Sciences* 627, 34–51 | 10.1016/j.ins.2023.01.047 |
| Karimi-Mamaghan y otros 2024 | arXiv 2408.14864 | — |
| Reijnen, Zhang, Lau y Bukhsh 2024 | ICAPS 34, 475–483 | 10.1609/icaps.v34i1.31507 |
| Hanna, Blot y Petke 2025 | *Automated Software Engineering* 32(2), 31 | 10.1007/s10515-025-00501-z |
| Jovanović, Gavrilović y Matijević 2026 | SYM-OP-IS 2026, 177–182 | 10.37528/FTTE/9788673955254/symopis.2026.en.28 |

## De paso, para la pregunta de cambiarle el premio al AOS sin estado

- Kim y otros 2011 (EuroGP, 10.1007/978-3-642-20407-4_19; sólo el resumen): AP rinde mejor si se premia el cambio de los mejores de la población, «though not uniformly on all problems».
- Niehaus y Banzhaf 2001 dan una razón: la mayoría de las mutaciones que mejoran al padre no dan un nuevo mejor de la población.
- Kumar 2022, y Ni y Spector 2024 (GECCO, 10.1145/3638529.3654135): premiar el mejor cambio, y no el promedio, evita que la tasa se vaya a cero.

*Conviene repetir la búsqueda justo antes de imprimir: el trabajo más cercano con Q-learning salió hace un mes.*
