# La pestaña «Tesis»: diseño y contrato

Escrito el 25 de diciembre de 2026, a pedido del autor: que evoviz sea «un muestrario directo de mi tesis», que se pueda «desarrollar el escrito
con sólo revisar la app», con gráficos de lo consolidado, gráficos de operadores y lo necesario para explicar la tesis a fondo, más intuitiva, con
un diseño unificado, y que sea «un repositorio vivo de elementos necesarios cuando escriba el informe final».

Este archivo es la referencia de quien programe la interfaz, de quien arme los datos y de quien escriba contenidos. Si algo cambia, se cambia aquí.

## 1. La idea

La unidad es el **elemento**: una figura, una tabla, un diagrama, una fórmula, un texto, una pregunta de defensa. Cada elemento pertenece a un
capítulo del informe y trae todo lo que hace falta para escribirlo o explicarlo: la figura lista para pegar, su pie, qué muestra, cómo se hizo, los
números con su intervalo, qué se puede escribir y qué no, y de dónde sale. Los números nunca se escriben a mano: salen de un banco que lee los CSV
de resultados. Por eso, cuando llega un resultado nuevo, cambian a la vez la figura, la tabla y los textos.

## 2. La interfaz

**Arriba**, tres pestañas: **Tesis** (abre aquí), **Explicar** (los robots, como hoy) y **Corridas** (lo que hoy son Biblioteca, Estudio y Visor, con
un selector chico al lado de las pestañas: Tabla · Campañas · Estudio · Visor). A la derecha: el buscador, claro / oscuro, ajustes y pantalla
completa. La pestaña Gráficos desaparece: sus gráficos se ven dentro de los elementos que los usan, con el botón «Explorar los datos».

**Tesis** tiene un índice fijo a la izquierda (capítulos que se abren y muestran sus elementos, con un punto de estado) y tres pantallas:

1. **Inicio.** El título, la tesis en cuatro frases, la figura principal, qué falta y cuándo llega, el avance de la escritura por capítulo y lo último
   que cambió. Si cambió algo que el autor ya se llevó, eso va primero, y con la lista a la vista «Ya los puse al día» quita todos los avisos de una vez (con
   «Deshacer»). Arriba, «Ver todo en una página» abre `todo.html` en el navegador, «Word» y «Overleaf» sirven para llevarse la tesis entera y «Actualizar» lo
   vuelve a armar todo.
2. **Capítulo.** Una frase con lo que tiene que quedar claro al terminarlo y sus elementos como tarjetas con miniatura. Arriba, «Llevar el capítulo a Word».
   El filtro muestra sólo las clases que hay en ese capítulo (Todo, Figuras, Tablas, Diagramas, Fórmulas, Textos, Operadores, Preguntas). Si un elemento no
   tiene figura ni tabla, su tarjeta muestra cómo empieza el texto. Las preguntas van sin miniatura: la pregunta y su respuesta completa. Al final dice
   cuántos de los previstos faltan. Es el muestrario.
3. **Ficha** de un elemento, en dos columnas.
   - Principal: título (una pregunta o una afirmación corta), respuesta en una línea, una fila de botones con lo que se puede hacer con la figura
     («Presentar», «Explorar los datos», «Ver los robots», «Ver como en el informe»), la figura grande, el pie, la tabla, los bloques de texto (qué
     muestra, cómo se hizo), las listas «Se puede escribir», «No se puede escribir» y «Ojo», y los números. Un clic en la figura la presenta. En una
     pregunta de defensa van primero los textos y las listas, que es lo que se contesta, y después la figura que la apoya.
   - Lateral: estado del elemento; «Mi avance» (sin usar, en borrador, escrito) y un cuadro de notas; «Llevar al informe» (abrir PDF, PNG, SVG o su
     carpeta; abrir la tabla en el navegador para pasarla a Word; copiar el pie, el texto, las fórmulas o la tabla para Excel, LaTeX o Markdown);
     «De dónde sale»; elementos relacionados.

**Llevarse un capítulo o la tesis entera.** «Word» abre el documento con el programa de siempre. Si el equipo no tiene uno, abre su carpeta y un aviso dice qué
hacer; con el zip de Overleaf es siempre así. Si el autor escribió en el documento, se abre el «(nuevo)», que trae lo de ahora. Lo que se llevó queda anotado:
si después cambia, la app lo avisa (`mis_usos.json`, en el punto 6).

**Presentar** (`P`): desde una ficha, la figura o la tabla sola a pantalla completa con su título arriba y la respuesta abajo; `←` `→` pasan a la siguiente.
Una tabla que no cabe se mueve con `↑` `↓`. Ahí y en la ficha, los títulos de sus columnas se quedan arriba mientras se baja, y el borde se desvanece donde
la tabla sigue.

**Buscar** (`/` o `Ctrl+K`): encuentra elementos, capítulos, operadores, términos del glosario, referencias, campañas y gráficos con selectores mientras
se escribe. Un elemento también sale por su número o su clase («figura 6.4», «diagrama»). `↑` `↓` eligen y `Enter` abre.

**Todos los gráficos:** mientras haya algún gráfico con selectores que ninguna ficha use en `grafico`, un enlace al pie del índice los abre todos. Cuando
todos estén en una ficha, el enlace desaparece solo.

**Vivo:** la app mira cada dos segundos la fecha de `tesis.json`; si cambió, vuelve a leerlo sin perder dónde se estaba y avisa qué cambió. El botón
«Actualizar» de Inicio corre `construye.py` en segundo plano y muestra su última línea; se puede cancelar. Abierta desde su icono, la app no ve el Python
de la terminal y al del sistema le faltan módulos: por eso prueba el de `PATH`, el de pyenv y otros lugares conocidos hasta dar con uno que los tenga
(`EVOVIZ_PYTHON=<programa>` lo elige a mano). Si `tesis.json` falta, está a medio escribir o no se entiende, la app sigue con lo último que leyó y vuelve a
probar a los dos segundos.

**Volver.** Dentro de Tesis, «Volver», las migas y `Esc` retroceden por donde se vino. Si desde una ficha se fue a Explicar o a Corridas, bajo la barra queda
una franja con «Volver a la ficha», que lleva directo a ella desde donde se esté. `Esc` cierra primero lo que esté encima (el buscador, un menú, el cuadro
de notas, la presentación), después retrocede un paso y, si ya no hay a dónde, sale de la pantalla completa. Las pestañas de arriba parten de cero.

**Intuitiva** quiere decir, en concreto: una sola forma de volver (`Esc` y las migas de pan de arriba, también desde Corridas cuando se llegó por un
enlace); nada importante detrás de un icono sin texto; el mismo botón se ve igual en toda la app; el tamaño de letra se elige en Ajustes; ningún
texto cortado a 1366 × 768 ni en pantalla completa.

**Claro y oscuro** para toda la app. En oscuro se muestra la variante de pantalla de cada figura y en claro la de papel, que es la que va al
informe; «Ver como en el informe» muestra la de papel sin cambiar de tema.

**Para probarla:** `evoviz --probar` la recorre entera en un minuto, también Tesis en los dos temas, y dice qué falla; `evoviz_shot` hace lo mismo y saca
capturas sin abrir ninguna ventana (`evoviz/tests/shot.cpp`).

## 3. Archivos

```
evoviz/tesis/
  LEEME.md                      cómo se agrega un elemento, en una página
  capitulos.json                orden, nombre, frase e ids previstos de cada capítulo; título de la tesis; las cuatro frases; figura principal
  calendario.json               qué falta y cuándo llega
  ajustes.json                  {"decimal": "."}; con "," cambian a la vez los textos, las tablas, las fórmulas y las figuras
  contenido/<capitulo>/<id>.md  un archivo por elemento (se escribe a mano); los que empiezan con «_» no se leen
  datos/                        lo que una figura necesita y no es un CSV de resultados: la postura de un robot, un trozo de un episodio
  glosario.md, referencias.bib, referencias.json
  tesis.json                    GENERADO: lo que lee la app
  figuras/                      GENERADO: <id>.png (papel), <id>_osc.png (pantalla), mini/<id>.png, mini/<id>_osc.png
  mis_notas.json                lo escribe la app: avance y notas del autor, por id. Ningún programa lo borra
  mis_usos.json                 lo escribe la app: cómo era cada elemento cuando el autor se lo llevó al informe. Ningún programa lo borra
evoviz/tools/tesis/
  construye.py                  números → figuras → tablas → tesis.json → carpeta del informe; `--solo <id o capítulo>`, `--rapido`, `--todo`
  estilo.py                     el estilo único de las figuras (papel y pantalla), colores, nombres, formato de números y la clase Tabla
  banco.py                      el banco de números y la estadística; solo, los muestra todos
  contenido.py                  lee lo que se escribe a mano y dice qué línea no se entiende
  informe.py                    las tablas en sus cuatro formatos, los textos y todo.html
  word.py, overleaf.py          los documentos para escribir: uno de Word por capítulo y uno con todo, y el proyecto de Overleaf
  revisa.py                     comprobaciones del punto 9
  numeros_<capitulo>.py, fig_<capitulo>.py    un par por capítulo: así varios pueden trabajar sin pisarse
  extrae_<capitulo>.py          saca de datos_tesis o del simulador lo que va en evoviz/tesis/datos; se corre a mano, una vez
  robots.py, senales.cpp        los robots de perfil y un trozo de un episodio real, para el capítulo «Cómo se hizo»
../informe_tesis/               GENERADO, fuera del repositorio, al lado de datos_tesis
  word/                         Capítulo 6 - AOS con estado.docx y los demás, Anexo - Operadores.docx, Defensa - Preguntas.docx, Tesis completa.docx
  tesis_overleaf.zip            lo mismo en LaTeX, para subirlo a Overleaf
  .evoviz.json                  la huella de cada .docx y del zip que se entregó
  figuras/<capitulo>/<id>.pdf .svg .png      tablas/<capitulo>/<id>.html .tex .csv .md      textos/<capitulo>.md      referencias.bib      LEEME.txt
  textos/<capitulo>/<id>.tex    las fórmulas de ese elemento
  letras/                       Barlow, para que los .html se vean igual en cualquier computador
  todo.html                     todo junto en una página, para leerlo o copiar tablas a Word desde el navegador
```

Todo corre con el `python3` de la terminal, que en este equipo es el de pyenv y trae matplotlib, numpy, pandas, scipy y Pillow (al del sistema le faltan; la app busca sola el que sirve), sin red y con menos de 2 GB de memoria; `construye.py` se pone solo un
tope y prioridad baja.

**Rehacer sólo lo que cambió.** Una figura se vuelve a dibujar si cambió su función, lo que la rodea en su archivo, el estilo, un número que usa o un
archivo que lee. Lo ya hecho queda en `~/.cache/evoviz_tesis`, que se puede borrar cuando se quiera. Con todo al día tarda unos 7 segundos. `--solo`
ignora los errores de los demás capítulos; `--rapido` deja al día sólo lo que lee la app; `--todo` rehace entero. Si dos se cruzan, el segundo espera.
La última línea que escribe es siempre el resumen, y es la que muestra la app al pulsar «Actualizar».

**Lo que el autor escribió no se pisa.** Los .docx y el zip son los únicos archivos en que puede haber trabajado. `construye.py` anota en `.evoviz.json` la huella
(sha256) de cada uno que entrega. Si el que está en la carpeta no tiene una huella anotada, el autor lo cambió: no se toca, lo nuevo queda al lado como
«… (nuevo).docx», y la última línea lo dice. Lo mismo si está abierto en Word o en LibreOffice. Cada versión se deja una sola vez: si el autor borra el «(nuevo)», no
vuelve hasta que cambie algo. De cada documento queda anotado sólo el que trae lo de ahora, y así sabe la app cuál abrir. Con la anotación perdida, lo que no sea
idéntico se trata como cambiado por el autor. Cuando un capítulo cambia de nombre, su documento anterior se borra sólo si nadie lo cambió.
Los documentos se arman de nuevo sólo si cambió algo de lo que llevan, y `--rapido` no los toca. `tesis.json` se escribe al final y nombra sólo los que traen lo de
ahora: si uno no se pudo armar o escribir, sigue la versión anterior, la app no muestra su botón y la última línea dice por qué.

**Los documentos de Word** llevan sólo los estilos de fábrica (Normal, heading 1, caption, List Bullet…), para que un trozo copiado a otra plantilla tome la
forma de allá. Lo que no es para el informe (el hilo del capítulo, qué está en curso, «No se puede escribir», «Ojo», de dónde sale, las fórmulas en LaTeX) va en
comentarios al margen, firmados «evoviz»; en el proyecto de Overleaf, en líneas que empiezan con %. «Tesis completa» lleva los capítulos del informe, los
operadores, el glosario y las referencias, sin las preguntas de defensa. El número de una figura es un campo que Word cuenta de nuevo en cada capítulo.
LibreOffice no sabe hacerlo y en «Tesis completa» cuenta de corrido; no se arregla con un campo oculto en los títulos, porque Word los pondría en su índice de
figuras. Los anchos de las columnas no son los de `tabla.anchos`, que valen para Barlow y aquí cortarían números en dos líneas: Word y LaTeX los miden de nuevo
con su letra y los reparten para que la tabla salga lo más baja posible (`anchos_bajos`, en `informe.py`).

**Probar sin tocar lo de verdad.** `EVOVIZ_TESIS=<carpeta>` y `EVOVIZ_INFORME=<carpeta>` cambian las dos carpetas, para la app y para `construye.py`.

## 4. Formato de un elemento

`contenido/con_estado/peores10.md`:

```
---
id: peores10
tipo: figura
orden: 40
titulo: ¿Qué método recupera las 10 peores mezclas?
corto: Las 10 peores mezclas
respuesta: El AOS con estado (Q-learning tabular) llega a {{p10.idp.rlqn}} en el doble péndulo y a {{p10.hopper.rlqn}} en Hopper, el nivel de Optuna.
estado: en_curso
llega: 28 de diciembre (Walker2d)
figura: peores10
tabla: peores10
grafico:
corridas: 50 por casilla (10 mezclas × 5 semillas), 20 redes × 7500 generaciones
seccion: 35.3, 58.3, 58.5
datos: results/peores10_mullo.csv, results/peores10_xi_hopper.csv
etiquetas: operadores, Q-learning, AP, Optuna, mezcla mala
relacionados: diez_peores, ap_peores10
ver: explicar hopper 5 | Ver los robots
a_mano: 10, 50, 20, 7500
---
## Pie
...
## Qué muestra
...
## Cómo se hizo
...
## Se puede escribir
- ...
## No se puede escribir
- ...
## Ojo
- ...
```

- `tipo`: `figura`, `tabla`, `diagrama`, `formula`, `texto`, `operador` o `pregunta`. `figura` muestra un resultado; lo dibujado que no es un resultado es
  un `diagrama`. `estado`: `listo`, `en_curso` (con `llega`), `falta` (con `llega`) o `borrador` (textos que el autor tiene que hacer suyos).
- `orden` ordena dentro del capítulo. El número que se ve (6.4) lo pone el programa contando los elementos ya escritos, así que cambia al agregar otro: en
  los textos un elemento se nombra por su título, nunca por su número.
- `{{clave}}` escribe el valor con su unidad; `{{clave|v}}` sin unidad; `{{clave|ic}}` el intervalo; `{{clave|vic}}` los dos; `{{clave|n}}` las corridas;
  `{{ref.stanley2002}}` la cita, «Stanley y Miikkulainen (2002)».
- `a_mano`: los números del texto que no salen del banco (constantes del montaje), con punto decimal. Cualquier otro número suelto hace fallar la revisión.
- `figura` y `tabla`: el nombre que llevan en `@figura("…")` y `@tabla("…")`. Dos elementos pueden usar la misma figura: cada uno queda con su copia, con su
  propio id, y el que no trae pie toma el del otro.
- `seccion`: secciones de `docs/metodologia-aos.md` («35.3, 58.3») o, con «fenotipo» delante, de `docs/metodologia-fenotipo.md` («fenotipo 2 y 12»).
- `datos`: rutas desde `neat-snn/` (`results/…`), desde el repositorio (`docs/…`, `evoviz/…`) o desde la carpeta de arriba (`datos_tesis/…`).
- `ver`: `casilla <camino> <fase> <caso> <robot> [mezcla]`, `explicar <robot> <pregunta>`, `carpeta <ruta> <entorno> <brazo,brazo>` o nada; después
  de `|`, el texto del botón.
- Un campo largo puede seguir en la línea de abajo, con sangría. Un campo vacío se puede omitir.
- Los bloques son párrafos y listas con `- `. Sin tablas ni formato dentro del texto. Se puede agregar un bloque con otro título: sale en el orden en
  que está.
- Las fórmulas van en un bloque `## LaTeX`: líneas de texto, que explican, y una fórmula por línea entre `$$` y `$$`; ahí `{{ap.beta}}` pone el valor sin
  unidad. Si el elemento no tiene `figura`, se dibujan; siempre salen además en `.tex`.

**Los otros archivos que se escriben a mano:**

- `capitulos.json`: `titulo`; `frases`, que pueden llevar `{{claves}}`; `principal`; `a_mano`; y `capitulos`, cada uno con `id`, `nombre`, `grupo`, `detalle` (la
  frase) y `previstos` (los ids del punto 10, para que un enlace a uno que todavía no se escribe no sea un error).
- `calendario.json`: una lista de `que`, `cuando`, `estado` (`corriendo`, `en_cola`, `listo` o `plan`) y `elementos`.
- `glosario.md`: `## término`, su definición y, si ayuda, una línea `elementos: id, id`. El orden alfabético lo pone el programa.
- `referencias.json`: por clave, `corta` (como se cita), `texto`, `para_que`, `enlace` y `leida` (`completa` o `sólo el resumen`; no se muestra, es para quien
  escribe). La misma clave tiene que estar en `referencias.bib`.

## 5. Números, figuras y tablas

```python
# numeros_con_estado.py
from banco import control, numeros
@numeros
def peores10(N):
    t = N.csv("results/peores10_mullo.csv")                   # cada archivo se lee una sola vez; de ahí sale solo el campo «fuente»
    N.media("p10.idp.rlqn", {mezcla: examenes, ...}, "s", completa=50, seccion="58.3", nombre="AOS con estado, doble péndulo")
    N.pon("p10.casillas", 9, "casillas")                      # un valor ya calculado; con None queda pendiente
control("58.3", "p10.idp.rlqn", 38.6, 37.3, 39.8)             # lo que dice la metodología: si el banco da otra cosa, la revisión falla

# fig_con_estado.py
from estilo import figura, tabla, Tabla
@figura("peores10", alto=8.5)           # ancho fijo de 16 cm: el texto queda igual de grande en todas al pegarlas en el informe
def peores10(fig, T, N): ...            # fig: Figure con el estilo puesto; T: tema (T.tinta, T.met["rlqn"], ...); N: el banco
@tabla("peores10")
def t_peores10(N): return Tabla(columnas=["Método", "Doble péndulo (s)"], filas=[...], alinea="lr", nota="...")
```

- **Pendiente.** Con `completa=50`, mientras haya menos de 50 corridas el número dice «pendiente»; se llena solo cuando llegan.
- **Intervalo de un promedio** (`N.media`): de 95 %, sorteando mezclas y, dentro de cada una, semillas; 50 000 sorteos con semilla fija. **Comparación entre
  dos métodos** (`N.razon`, `N.resta`): mezcla por mezcla, con la distribución t, como en `neat-snn/analysis/peores10.py`. `N.cuenta` escribe «2 de 50».
- **Un número sin `nombre`** se puede usar, pero no sale en la lista de números de la ficha.
- **Una tabla** se escribe a 9 puntos y tiene que caber en 16 cm; si no cabe, el programa dice cuántos centímetros sobran.
- **`figura_de_grafico(id, clave)`** (en `estilo.py`) dibuja con este estilo un gráfico que la app ya tiene en `evoviz/numeros/graficos.json`. Sirve de
  función de una figura: `figura("mi_id")(figura_de_grafico("metodos"))`.

`construye.py` llama a cada figura dos veces (papel y pantalla). Los PNG se guardan a 300 puntos por pulgada, con paleta de 256 colores (salvo
`foto=True`) y sin fecha adentro, para que una figura que no cambió dé el mismo archivo. `actualizado` cambia sólo si cambió el contenido.

## 6. `tesis.json`

```json
{"version": 1, "fecha": "2026-12-25 22:40", "titulo": "…", "frases": ["…"], "principal": "peores10",
 "archivos": {"pagina": "todo.html", "word": "word/Tesis completa.docx", "overleaf": "tesis_overleaf.zip"},
 "capitulos": [{"id": "con_estado", "numero": "6", "nombre": "AOS con estado", "detalle": "…", "grupo": "informe", "previstos": ["q_esquema", "peores10"],
   "archivos": {"word": "word/Capítulo 6 - AOS con estado.docx"}}],
 "elementos": [{"id": "peores10", "capitulo": "con_estado", "tipo": "figura", "numero": "6.4", "titulo": "…", "corto": "…", "respuesta": "…",
   "estado": "en_curso", "llega": "28 de diciembre (Walker2d)", "actualizado": "2026-12-25",
   "figura": {"ancho": 1890, "alto": 1004}, "grafico": "", "pie": "…",
   "bloques": [{"titulo": "Qué muestra", "texto": "…\n\n…"}], "si": ["…"], "no": ["…"], "ojo": ["…"], "latex": "…",
   "tabla": {"columnas": ["…"], "alinea": "lrrr", "filas": [["…"]], "destaca": [5], "nota": "…", "latex": "…", "markdown": "…"},
   "numeros": [{"clave": "p10.idp.rlqn", "nombre": "…", "valor": "38.6 s", "ic": "[37.3, 39.8]", "n": 50, "llega": "", "fuente": "…", "seccion": "58.3"}],
   "corridas": "…", "seccion": "…", "datos": ["…"], "etiquetas": ["…"], "relacionados": ["…"],
   "ver": {"tipo": "explicar", "robot": "hopper", "pregunta": 5, "texto": "Ver los robots"},
   "archivos": {"pdf": "figuras/con_estado/peores10.pdf", "svg": "…", "png": "…", "html": "…", "tex": "…", "csv": "…", "md": "…"}}],
 "calendario": [{"que": "…", "cuando": "28 de diciembre", "estado": "corriendo", "elementos": ["peores10"]}],
 "glosario": [{"termino": "…", "definicion": "…", "elementos": ["…"]}],
 "referencias": [{"clave": "stanley2002", "corta": "Stanley y Miikkulainen (2002)", "texto": "…", "para_que": "…", "bib": "@article{…}", "enlace": "…"}]}
```

`grupo`: `informe` (los capítulos) o `apoyo` (Operadores, Defensa, Glosario, Referencias). Las rutas de `archivos` son relativas a `informe_tesis/`, y un capítulo sin elementos no lo trae;
las imágenes que dibuja la app salen de `evoviz/tesis/figuras/<id>*.png`. Con `EVOVIZ_TESIS=<carpeta>` la app lee otra carpeta en vez de `evoviz/tesis`. Un campo vacío o ausente es válido: la app no muestra ese bloque. Lo que la app no conoce lo ignora.

Lo que hace con algunos campos: `previstos` (los `id` que tendrá el capítulo) cuenta en el avance y en «faltan por armar»; `latex` del elemento es lo que copia
«Las fórmulas»; `destaca` son las filas de la tabla que van en seminegrita, contadas desde 0; un número sin `valor` y con `llega` se muestra como «llega: …»;
`corta` es el nombre de la referencia en la lista y en el buscador. `estado` en el calendario: `corriendo`, `en_cola`, `listo` o `plan`.

Lo que hace cuando algo falta: un elemento sin `estado`, o con uno que no conoce, se muestra como borrador, nunca como listo; en un elemento `listo` no se
muestra `llega`; un capítulo sin elementos ni previstos no sale en el avance; una figura que no está, está dañada o pasa de 60 millones de píxeles se avisa en
su lugar, y el resto de la ficha se ve igual; el botón de un archivo que todavía no está en `informe_tesis/` queda en gris.

En `pie` y en `bloques[].texto`, una línea en blanco separa párrafos, y una lista son líneas seguidas que empiezan con `- `. Las líneas vacías del comienzo y
los espacios del final no cuentan. Los capítulos de apoyo y sus elementos van con `numero` vacío. En los otros capítulos las figuras y los
diagramas se cuentan juntos («Figura 6.4») y las tablas aparte («Tabla 6.2»), como en un informe; una fórmula o un texto no lleva número. Un número pendiente del que no se sabe cuándo llega trae
`"valor": "pendiente"`. `figura.huella` cambia si cambia la imagen. La app no usa `figura.origen` (de qué dibujo salió) ni
`tabla.anchos` (cm de cada columna).

**`ver`**, con estas claves según el tipo (son las mismas de `graficos.json`) y siempre con `texto`, el del botón:

```json
{"tipo": "explicar", "robot": "hopper", "pregunta": 5, "texto": "Ver los robots"}
{"tipo": "casilla", "camino": 2, "fase": 1, "caso": 1, "robot": "idp", "mezcla": 0, "texto": "…"}
{"tipo": "carpeta", "carpeta": "mullo/F2P20_hopper", "env": "mjhopper_h0", "brazos": ["fija_a1", "crit4_a1"], "texto": "…"}
```

`pregunta` va de 1 a 5, como se ven en Explicar. En `casilla`, `camino` es 1 (recursos amplios) o 2 (limitados); `fase`, 0 a 2; `caso`, 1 a 3; `mezcla`
sólo en el caso 3 (0 = todas). `carpeta` es relativa a `datos_tesis/corridas/`. Si lo que se pide no está en este equipo, la app lo avisa y no abre nada.

**`mis_notas.json`** lo escribe sólo la app, y ningún programa lo borra:

```json
{"version": 1, "elementos": {"peores10": {"avance": "borrador", "nota": "…", "fecha": "2026-12-25 22:40"}}}
```

`avance`: `sin_usar`, `borrador` o `escrito`. La app escribe en un archivo temporal y lo renombra; antes de escribir vuelve a leer el archivo y sólo
cambia los elementos que se tocaron, así que las notas de un `id` que ya no existe se conservan. Si no lo puede leer, guarda una copia al lado
(`mis_notas_ilegible_<fecha>.json`) antes de escribir uno nuevo, y si el archivo desaparece con la app abierta, lo vuelve a escribir entero. Dos ventanas abiertas
a la vez escriben por turnos y ninguna pisa a la otra: si en las dos se escribió en la misma nota, quedan los dos textos.

**`mis_usos.json`** también lo escribe sólo la app, con el mismo cuidado. Guarda cómo era un elemento cuando el autor se lo llevó al informe:

```json
{"version": 1, "elementos": {"peores10": {"fecha": "2026-12-26 10:15", "respuesta": "…", "pie": "…", "bloques": [{"titulo": "…", "texto": "…"}],
  "si": ["…"], "tabla": {"columnas": ["…"], "filas": [["…"]], "nota": "…"}, "latex": "…", "figura": "53c16d9e01c6"}}}
```

Se anota la primera vez que el autor marca «En borrador» o «Escrito», copia algo, abre un archivo de la ficha, o se lleva su capítulo o la tesis entera (ésta
va sin las preguntas de defensa). «Sin usar» lo borra. Cada vez que lee `tesis.json`, la app compara: si algo cambió lo avisa en la ficha, en el índice y en
Inicio, y muestra el antes y el ahora. El aviso queda hasta que el autor pulsa «Ya lo puse al día». La fecha, el número, el estado y los enlaces no se
comparan, porque no obligan a corregir el informe; `numeros` tampoco. `figura` es `figura.huella`.

## 7. Estilo único

**Tipografía:** Barlow (`evoviz/assets/fonts`) en la app y en las figuras. En las figuras: 9 puntos el texto, 10.5 seminegrita el título de panel. Sin
título general dentro de la figura: va en la ficha y en el pie. Fondo blanco en papel y transparente en pantalla.

**Colores por método**, iguales en la app, las figuras de papel y las de pantalla:

| Método | clave | papel | pantalla |
|---|---|---|---|
| Mezcla mala | `mala` | #b4bdc7 | #55616f |
| NEAT con las tasas estándar | `estandar` | #8793a1 | #7f8da0 |
| Mezcla uniforme | `uniforme` | #55606e | #b7c2cf |
| Mezcla de Optuna | `optuna` | #2368c4 | #4f9bff |
| AOS sin estado (AP) | `ap` | #d4610f | #ff8a3d |
| AOS con estado (Q-learning tabular) | `rlqn` | #12845a | #2fdc9b |

Rojo (#b3261e papel, #e0526a pantalla) sólo para lo que fracasa. La versión anterior del AOS con estado (árboles), donde haga falta, va en verde apagado,
clave `arboles`: #6f8f80 en papel y #6fa38d en pantalla.

**Colores por grupo de operadores**, siempre con el nombre escrito al lado. El color nunca es la única pista:

| Grupo | papel | pantalla |
|---|---|---|
| pesos | #6a5cd6 | #a99df6 |
| conexiones | #9c5a10 | #f2b93b |
| neuronas | #0f8ea6 | #219cb9 |
| signo | #d1477a | #e0578a |
| dinámica | #7a9524 | #6f9130 |

`python3 evoviz/tools/tesis/estilo.py --comprobar` mide el contraste con el fondo y la separación entre los cinco, también para quien no distingue rojo de
verde o azul de amarillo. Si se cambia un color, hay que volver a pasarla.

**Orden fijo.** Robots: Doble péndulo, Hopper, Walker2d, Ant. Métodos: el de la tabla. **Unidades:** segundos en pie (de 50) y metros; el eje parte en
cero y, si cabe, muestra el máximo. **Intervalos:** raya fina, siempre de 95 % salvo que se diga otra cosa.

**Los 11 operadores**, con estos nombres en todas partes:

| código | nombre | grupo |
|---|---|---|
| `perturb_w` | perturbar pesos | pesos |
| `reassign_w` | reasignar un peso | pesos |
| `add_conn` | agregar conexión | conexiones |
| `del_conn` | borrar conexión | conexiones |
| `toggle` | apagar o prender conexión | conexiones |
| `add_node` | agregar neurona | neuronas |
| `del_node` | borrar neurona | neuronas |
| `flip_polarity` | invertir signo | signo |
| `neuron_type` | cambiar tipo de neurona | dinámica |
| `i_offset` | corriente base | dinámica |
| `tau` | constante de tiempo | dinámica |

En la app esta lista está escrita una sola vez (`src/operadores.hpp`) y la usan el Estudio, el Visor y los gráficos, en este mismo orden. Los archivos de
números de noviembre y diciembre (`numeros/graficos.json`, `numeros/tabla.json`, `historia/historia.json`) traen otros nombres y otros colores: no se tocan,
se corrigen al leerlos, en un solo lugar (`asInThesis`, en `src/nombres.hpp`). Ahí «AOS con estado», a secas, pasa a «AOS con estado (versión anterior)» y su
verde al apagado, salvo que el archivo ya hable del Q-learning tabular. Entre las 37 variantes de AOS sin estado que se probaron, la que usa la tesis lo dice en
su nombre («AP, el de la tesis») y lleva el naranjo del AOS sin estado. También se cambian ahí las pocas frases que decían «AOS» a secas.

## 8. Reglas de contenido

1. Siempre «AOS sin estado» o «AOS con estado», nunca «AOS» a secas. El AOS sin estado de la tesis es AP. El AOS con estado es el Q-learning tabular.
   El modelo de árboles de noviembre y diciembre es «una versión anterior», no el AOS con estado de la tesis.
2. La mezcla uniforme es un nivel de referencia: no «rescata» ni «protege».
3. Lo pendiente se dice pendiente y no se adelanta su resultado. Lo que la regla escrita antes no permite afirmar va en «No se puede escribir».
4. Segundos y metros, no cocientes, salvo en los intervalos de una comparación.
5. Frases cortas y palabras corrientes: lo tiene que entender alguien que no conoce el proyecto. Un término técnico se explica la primera vez.
6. Lo que debilita la historia va en la ficha misma, en «Ojo».
7. Los rescates a mitad de corrida van sólo en un anexo: el autor los sacó del hilo el 25 de diciembre.

## 9. Lo que revisa `revisa.py`

Que cada `{{clave}}` exista; que no haya números sueltos fuera de `a_mano`; que toda `figura` tenga pie, corridas, sección y datos, y exista en papel y en
pantalla; que una tabla, un diagrama o una fórmula digan de dónde salen (`datos` o `seccion`); que esos archivos y esas secciones existan; que «AOS» lleve
siempre «sin estado» o «con estado»; que la uniforme no «rescate»; que `relacionados`, `grafico` y `ver` apunten a algo que existe; que no quede un elemento sin
capítulo; que lo que está en curso diga cuándo llega; que las tablas tengan las mismas columnas en todas las filas y quepan en 16 cm; que en una figura no haya
textos cortados, encimados ni más chicos que 7 puntos; y que el banco dé lo mismo que la metodología. Cada mensaje dice el archivo y la línea.

Hay tres niveles. **Falla grave:** algo no existe, no se entiende o no se pudo dibujar; `construye.py` no reemplaza `tesis.json` y termina con 2. **Por arreglar:**
se construye igual, pero `revisa.py` no dice «LISTO» y termina con 1. **Para saber:** no detiene nada (una frase muy larga, un elemento relacionado que todavía no
se escribe). Lo que ningún programa revisa es si la figura se entiende: hay que abrirla.

## 10. Los elementos

**1. Introducción** (`introduccion`): `idea` (diagrama: dónde entra el AOS en NEAT) · `pregunta` (pregunta, hipótesis y objetivos, borrador) · `aportes` ·
`recorrido` (línea de tiempo del trabajo).

**2. Lo que hay que saber** (`marco`): `neat` (diagrama) · `neurona` (ecuaciones y trazas de la neurona de Izhikevich) · `sinapsis` (corriente con caída
exponencial) · `familias` (AOS sin estado y con estado) · `ap` (fórmulas de AP) · `qlearning` (fórmulas) · `relacionados` (trabajos anteriores).

**3. Cómo se hizo** (`metodo`): `robots` · `controlador` (diagrama de sensor a motor) · `controlador_parametros` · `controlador_grilla` ·
`neat_parametros` · `recursos` (amplios y limitados) · `mezclas` (qué contiene cada una) · `optuna` · `medida` (el examen) · `estadistica` ·
`metodos_parametros` · `reproducir` · `campanas`.

**4. ¿Importa la mezcla?** (`mezcla`): `cien_mezclas` · `amplios_limitados` · `diez_peores` · `forma_red` · `cuenta_tamano` · `crecen_juntas` ·
`tres_sensores` · `sensores_perdidos` · `se_estanca` · `redes_finales`.

**5. AOS sin estado** (`sin_estado`): `busqueda37` · `por_que_ap` · `tabla_casos` · `ap_peores10` · `ap_operadores` · `ap_premio` · `ap_senal` ·
`ap_mejorar`.

**6. AOS con estado** (`con_estado`): `q_esquema` · `q_tabla` · `q_entrenamiento` · `peores10` (la figura principal) · `peores10_detalle` · `q_operadores` ·
`q_premio_nuevo` (pendiente) · `confirmacion` (pendiente) · `antes_q` · `rescate_anexo`.

**7. Discusión** (`discusion`): `cota` · `costo` · `donde_sirve` · `limites` · `no_funciono`.

**8. Conclusiones** (`conclusiones`): `conclusiones` · `futuro`.

**Operadores** (`operadores`, apoyo): `op_mapa` · `op_reparto` (cuánto usa cada método cada operador) · `op_tiempo` · `op_efecto` · `op_hijo` · y una ficha
por operador, `op_<código>`.

**Defensa** (`defensa`, apoyo): `preg_*`, las preguntas difíciles con su respuesta y la figura que la apoya. **Glosario** y **Referencias**.
