# Cómo se agrega un elemento

Un elemento es una figura, una tabla, un diagrama, una fórmula, un texto o una pregunta de defensa. Tiene hasta tres partes:

| Qué | Dónde |
|---|---|
| Los números | `evoviz/tools/tesis/numeros_<capítulo>.py` |
| El dibujo y la tabla | `evoviz/tools/tesis/fig_<capítulo>.py` |
| El texto | `evoviz/tesis/contenido/<capítulo>/<id>.md` |

Lo más rápido es copiar uno terminado: `con_estado/peores10` (un resultado), `operadores/op_reparto` (tabla de calor), `metodo/controlador` (diagrama) o
`marco/ap` (fórmulas). Los capítulos y los ids previstos están en `capitulos.json`.

**1. Los números** se calculan una vez y todos los leen por su clave. Con `completa=50` quedan «pendiente» hasta que estén las 50 corridas.

```python
from banco import numeros
from estilo import LOS3, LOS6, METODOS, ROBOTS

@numeros
def mi_prueba(N):
    t = N.csv("results/mi_prueba.csv")          # parte en neat-snn/; columnas: robot, brazo, mezcla, semilla, examen
    for r in LOS3:
        for m in LOS6:
            x = t[(t.robot == r) & (t.brazo == m)]
            N.media(f"mia.{r}.{m}", {k: g.examen for k, g in x.groupby("mezcla")}, ROBOTS[r].unidad, completa=50,
                    nombre=f"{METODOS[m].nombre}, {ROBOTS[r].nombre}")
```

**2. El dibujo** mide 16 cm de ancho; el alto se dice en centímetros. Se hace dos veces, en papel y en pantalla, así que los colores salen siempre del
tema: `T.met["ap"]`, `T.op["add_node"]`, `T.grupo["pesos"]`, `T.tinta`. Sin título general: va en la ficha.

```python
from estilo import Tabla, barras_metodos, figura, paneles_robots, tabla

@figura("mi_id", alto=7.5)
def mi_id(fig, T, N):
    for r, ax in paneles_robots(fig, T).items(): barras_metodos(ax, T, N, f"mia.{r}")

@tabla("mi_id")
def t_mi_id(N):
    return Tabla(["Método", "Hopper (m)"], [["AOS sin estado (AP)", N["mia.hopper.ap"].con_ic]], nota="Entre corchetes, el intervalo de 95 %.")
```

En `estilo.py` hay también `lineas`, `celdas`, `caja`, `flecha` y `figura_de_grafico`, que dibuja cualquier gráfico que la app ya tenga.

**3. El texto.** `{{mia.hopper.ap}}` pone el valor con su unidad; `|v`, sin unidad; `|ic`, el intervalo; `|vic`, los dos; `|n`, las corridas. `{{ref.stanley2002}}` pone la cita.

```
---
id: mi_id
tipo: figura                (figura, tabla, diagrama, formula, texto, operador o pregunta)
orden: 50                   (dentro del capítulo; 45 lo pone antes)
titulo: ¿La pregunta que contesta?
corto: Nombre corto
respuesta: La respuesta en una línea, con {{mia.hopper.ap}}.
estado: listo               (listo, borrador, en_curso o falta; los dos últimos piden además llega: 28 de diciembre)
figura: mi_id
tabla: mi_id
corridas: 50 por barra
seccion: 35.3               (de docs/metodologia-aos.md; «fenotipo 12» si es de la otra)
datos: results/mi_prueba.csv
relacionados: peores10
a_mano: 50                  (los números del texto que son del montaje y no un resultado)
---
## Pie
## Qué muestra
## Cómo se hizo
## Se puede escribir
## No se puede escribir
## Ojo
```

(Lo que está entre paréntesis es explicación: no va en el archivo.)

**4. Construir y mirar.**

```
python3 evoviz/tools/tesis/construye.py --solo mi_id      lo que se está haciendo; también acepta un capítulo
python3 evoviz/tools/tesis/construye.py                   todo lo que cambió: deja al día la app y ../informe_tesis
python3 evoviz/tools/tesis/revisa.py                      sólo revisa: LISTO, o la lista de lo que falta con su archivo y su línea
python3 evoviz/tools/tesis/banco.py p10.hopper            los números que empiezan así
```

Después hay que **abrir la imagen**, `figuras/mi_id.png` y `figuras/mi_id_osc.png`: el programa avisa si un texto se corta o se encima, no si la figura
se entiende. Con una falla grave, la app sigue mostrando lo anterior.

## Cuando llega un resultado

Se copia su CSV a `neat-snn/results/` y se corre `construye.py`: cambian a la vez los números, la figura, la tabla y los textos. Para las 10 peores mezclas
basta con que el nombre empiece por `peores10_`. Después se pone `estado: listo`, se borra `llega`, se releen «Se puede escribir» y «No se puede escribir» con
la regla de esa sección, y se actualiza `calendario.json`.

## Lo que hace fallar la revisión

- Un resultado escrito a mano: va con su clave. Las constantes del montaje, en `a_mano`.
- «AOS» solo: siempre «AOS sin estado» o «AOS con estado». La mezcla uniforme no «rescata» ni «protege»: es un nivel de referencia.
- Una figura sin pie, corridas, sección o datos; una tabla que no cabe en 16 cm; un enlace que no lleva a nada.

Un archivo que empieza con `_` no se lee: sirve para dejar algo a medias. La coma decimal se elige en `ajustes.json`. El diseño completo está en
`evoviz/docs/tesis.md`.
