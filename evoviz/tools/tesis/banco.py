#!/usr/bin/env python3
"""El banco de números de la tesis. Ningún número se escribe a mano en un texto, una tabla o una figura: se calcula aquí una vez y todos lo leen.
Contrato: evoviz/docs/tesis.md, punto 5.

    python3 banco.py                  todos los números, con su intervalo, sus corridas y de dónde salen
    python3 banco.py p10.hopper       sólo las claves que empiezan así
    python3 banco.py --comprobar      compara con lo que dice docs/metodologia-aos.md y anota toda diferencia

Un número, en numeros_<capitulo>.py:

    from banco import numeros
    @numeros
    def peores10(N):
        T = N.csv("results/peores10_mullo.csv")                                    # ruta desde neat-snn/; se lee una sola vez
        N.pon("p10.semanas", 3, "semanas", nombre="Lo que tardó", seccion="35")    # un valor ya calculado
        N.media("p10.idp.ap", {mezcla: valores, ...}, "s", completa=50)            # promedio e intervalo de 95 %, con sus corridas

Con completa=50, si hay menos de 50 corridas el número queda «pendiente» solo, y se llena solo cuando llegan.

El intervalo de un promedio (media, remuestrea) sortea mezclas con repetición y, dentro de cada una, corridas; siempre con la misma semilla, para que el
mismo dato dé el mismo número. Una comparación entre dos métodos (razon, resta) se hace mezcla por mezcla, con la distribución t: es la cuenta de
neat-snn/analysis/peores10.py, la que fija la regla de la sección 35.
"""
from __future__ import annotations

import ast
import difflib
import hashlib
import importlib
import json
import math
import os
import pickle
import sys
import traceback
from dataclasses import dataclass, field, replace
from functools import lru_cache
from pathlib import Path

import numpy as np

import estilo
from estilo import (AQUI, DATOS, EVOVIZ, FIJO, LOS3, METODOS, NEAT, PENDIENTE, REPO, ROBOTS, TESIS, Falla, Tabla, con_unidad, intervalo, num, ver_ruta)   # noqa: F401

SORTEOS = 50_000          # con esto el borde de un intervalo se mueve menos de 0.05 s o m de una semilla a otra


# ------------------------------------------------------------------------------------------------------------------------------- un número

@dataclass(frozen=True)
class Numero:
    clave: str
    valor: float | None
    unidad: str = ""
    dec: int | None = None
    ic: tuple | None = None
    n: int | None = None
    fuente: str = ""
    seccion: str = ""
    nombre: str = ""
    nivel: float = 95
    llega: str = ""

    @property
    def hay(self) -> bool: return self.valor is not None
    @property
    def v(self) -> str: return num(self.valor, self.dec)
    @property
    def texto_ic(self) -> str: return intervalo(*self.ic, self.dec) if self.ic and self.hay else ""
    @property
    def con_ic(self) -> str: return f"{self.v} {self.texto_ic}".strip()
    def __str__(self) -> str: return con_unidad(self.valor, self.unidad, self.dec)
    def __float__(self) -> float: return float("nan") if self.valor is None else float(self.valor)

    def __format__(self, forma: str) -> str:
        """f"{N['p10.idp.ap']}" → «36.9 s»; :v sin unidad; :ic el intervalo; :n las corridas; :vic «36.9 [33.4, 39.4]»."""
        if forma in ("", "v", "ic", "n", "vic"): return {"": str(self), "v": self.v, "ic": self.texto_ic, "n": num(self.n, 0) if self.n is not None else PENDIENTE, "vic": self.con_ic}[forma]
        raise Falla(f"{self.clave}: no hay forma «{forma}»; son v (sin unidad), ic (intervalo), n (corridas) y vic (valor e intervalo)")


class SinClave(Falla):
    """Se pidió un número que nadie puso."""


# --------------------------------------------------------------------------------------------------------------------------- la estadística

def _grupos(datos) -> list:
    """{mezcla: valores} o una lista de valores (una sola mezcla) → lista de arreglos."""
    if isinstance(datos, dict): X = list(datos.values())
    elif len(datos) and np.ndim(datos[0] if not hasattr(datos, "iloc") else datos.iloc[0]) > 0: X = list(datos)
    else: X = [datos]
    X = [np.asarray(x, float) for x in X]
    return [x[~np.isnan(x)] for x in X if len(x)]


def promedio(datos) -> float:
    """El promedio entre mezclas del promedio de cada una."""
    return float(np.mean([x.mean() for x in _grupos(datos)]))


def remuestrea(datos, sorteos: int = SORTEOS, semilla: int = 1) -> np.ndarray:
    """Los promedios de muchas muestras con repetición: primero se sortean mezclas y, dentro de cada una, corridas."""
    X = _grupos(datos); k, n = len(X), np.array([len(x) for x in X]); s = int(n.max())
    P = np.zeros((k, s))
    for i, x in enumerate(X): P[i, :len(x)] = x
    parejas, rng, sale = bool((n == s).all()), np.random.default_rng(semilla), np.empty(sorteos)
    paso = max(1, 400_000 // (k * s))
    for a in range(0, sorteos, paso):
        b = min(paso, sorteos - a)
        i = rng.integers(0, k, (b, k)) if k > 1 else np.zeros((b, 1), int)
        ni = n[i][..., None]; v = P[i[..., None], (rng.random((b, k, s)) * ni).astype(int)]
        sale[a:a + b] = v.mean((1, 2)) if parejas else (np.where(np.arange(s) < ni, v, 0).sum(2) / ni[..., 0]).mean(1)
    return sale


def bordes(q, nivel: float = 95) -> tuple:
    """El intervalo de ese nivel de una muestra de valores."""
    a = (100 - nivel) / 2
    return tuple(float(x) for x in np.percentile(q, [a, 100 - a]))


def media_ic(datos, nivel: float = 95) -> tuple:
    """(promedio, (desde, hasta))."""
    return promedio(datos), bordes(remuestrea(datos), nivel)


def _t(d: np.ndarray, nivel: float) -> tuple:
    from scipy.stats import t
    m, e = float(d.mean()), float(d.std(ddof=1) / math.sqrt(len(d))) * float(t.ppf(0.5 + nivel / 200, len(d) - 1))
    return m, m - e, m + e


def _parejas(A: dict, B: dict) -> tuple:
    k = sorted(set(A) & set(B))
    if len(k) < 2: raise Falla(f"para comparar hacen falta al menos 2 mezclas en común y hay {len(k)}")
    return np.array([np.mean(A[i]) for i in k]), np.array([np.mean(B[i]) for i in k])


def razon(A: dict, B: dict, nivel: float = 95) -> tuple:
    """A / B mezcla por mezcla: (razón, desde, hasta). Promedio geométrico entre mezclas, con la distribución t."""
    a, b = _parejas(A, B)
    return tuple(math.exp(x) for x in _t(np.log(a / b), nivel))


def resta(A: dict, B: dict, nivel: float = 95) -> tuple:
    """A − B mezcla por mezcla: (diferencia, desde, hasta), en las unidades del robot."""
    a, b = _parejas(A, B)
    return _t(a - b, nivel)


def contra_linea(A, linea, nivel: float = 95) -> tuple:
    """El promedio de A dividido por el de una línea de referencia, que tiene sus propias corridas: (razón, desde, hasta)."""
    return promedio(A) / promedio(linea), *bordes(remuestrea(A, semilla=1) / remuestrea(linea, semilla=2), nivel)


# -------------------------------------------------------------------------------------------------------------------------------- el banco

@dataclass
class Uso:
    """Lo que leyó una función: con eso se sabe si hay que volver a correrla."""
    claves: dict
    archivos: dict
    mirados: dict = field(default_factory=dict)     # claves de las que sólo se preguntó si ya están


def _sello(f: Path) -> tuple:
    e = f.stat()
    return e.st_mtime_ns, e.st_size


class Banco:
    def __init__(self):
        self.numeros: dict[str, Numero] = {}
        self.lugar: dict[str, str] = {}            # clave → archivo:línea que la puso
        self.rotos: list[str] = []                 # módulos o funciones que fallaron
        self._usos: list[Uso] = []
        self._tablas: dict = {}
        self._quien = ""

    # ----- leer
    def __contains__(self, clave: str) -> bool: return clave in self.numeros

    def __getitem__(self, clave: str) -> Numero:
        if clave not in self.numeros:
            cerca = difflib.get_close_matches(clave, self.numeros, 3, 0.6)
            raise SinClave(f"no existe el número «{clave}»" + (f"; ¿quisiste decir {' o '.join(cerca)}?" if cerca else "") + (f" (ojo, no cargó: {'; '.join(self.rotos)})" if self.rotos else ""))
        x = self.numeros[clave]
        for u in self._usos: u.claves[clave] = x
        return x

    def hay(self, clave: str) -> bool:
        """¿Ya está ese número? Para decidir qué se dibuja o qué se dice mientras falta: no lo agrega a la lista de números de la ficha."""
        usos, self._usos = self._usos, []
        try: x = self[clave].hay
        finally: self._usos = usos
        for u in usos: u.mirados[clave] = x
        return x

    def claves(self, prefijo: str = "") -> list: return [k for k in self.numeros if k.startswith(prefijo)]

    def ruta(self, ruta: str) -> Path:
        """Un archivo por su nombre corto: desde neat-snn/ (results/…), el repositorio (docs/…, evoviz/…) o la carpeta de arriba (datos_tesis/…)."""
        p = Path(ruta)
        sitios = [p] if p.is_absolute() else [b / p for b in (NEAT, REPO, REPO.parent, TESIS)]
        for q in sitios:
            if q.exists() or any(c in ruta for c in "*?[") and any(q.parent.glob(q.name)): return q
        raise Falla(f"no está el archivo {ruta} (se buscó en {', '.join(str(q.parent) for q in sitios)})")

    def archivo(self, ruta: str) -> Path:
        """La ruta completa de un archivo de datos. Pedirlo por aquí deja anotado que este número o esta figura depende de él."""
        q = self.ruta(ruta)
        for u in self._usos: u.archivos[str(q)] = _sello(q)
        return q

    def csv(self, ruta: str, **opciones):
        """Un CSV como tabla de pandas. Con asterisco lee y junta todos: N.csv("results/peores10_*.csv"). Cada archivo se lee una sola vez."""
        import pandas as pd
        q = self.ruta(ruta); fs = sorted(q.parent.glob(q.name)) if any(c in q.name for c in "*?[") else [q]
        k = (tuple(map(str, fs)), repr(sorted(opciones.items())))
        for f in fs: self.archivo(str(f))
        for u in self._usos:
            if len(fs) != 1 or fs[0] != q: u.archivos[f"{q.parent}/{q.name}"] = tuple(str(f) for f in fs)       # si aparece otro archivo, se relee
        if k not in self._tablas: self._tablas[k] = pd.concat([pd.read_csv(f, **opciones).assign(archivo=f.name) for f in fs], ignore_index=True)
        return self._tablas[k].copy()

    def json(self, ruta: str): return json.loads(self.archivo(ruta).read_text(encoding="utf-8"))
    def texto(self, ruta: str) -> str: return self.archivo(ruta).read_text(encoding="utf-8")

    # ----- poner
    def pon(self, clave: str, valor, unidad: str = "", dec: int | None = None, ic=None, n: int | None = None, fuente: str = "", seccion: str = "", nombre: str = "", nivel: float = 95, llega: str = "") -> Numero:
        """Guarda un número. valor=None: pendiente (llega: cuándo; si ya hay valor no se anota). Los que tienen nombre salen en la lista de números de la ficha."""
        if clave in self.numeros: raise Falla(f"el número «{clave}» ya lo puso {self.lugar[clave]}")
        if not clave.replace(".", "").replace("_", "").isalnum() or clave != clave.strip(): raise Falla(f"clave «{clave}»: sólo letras, números, puntos y _")
        if valor is not None: valor = float(valor); valor = None if math.isnan(valor) else valor
        if not fuente and self._usos and valor is not None: fuente = ", ".join(corta(f) for f in self._usos[-1].archivos if "*" not in f)
        x = Numero(clave, valor, unidad, dec, tuple(float(a) for a in ic) if ic is not None and valor is not None else None, int(n) if n is not None else None, fuente, str(seccion), nombre, nivel, llega if valor is None else "")
        self.numeros[clave] = x; self.lugar[clave] = self._quien
        return x

    def media(self, clave: str, datos, unidad: str = "", dec: int = 1, completa: int | None = None, nivel: float = 95, **meta) -> Numero:
        """Promedio con su intervalo. datos: {mezcla: valores} o una lista. completa: cuántas corridas tiene que haber para darlo por hecho."""
        n = sum(len(x) for x in _grupos(datos)) if len(datos) else 0
        if n == 0 or (completa and n < completa): return self.pon(clave, None, unidad, dec, n=n, nivel=nivel, **meta)
        m, ic = media_ic(datos, nivel)
        return self.pon(clave, m, unidad, dec, ic=ic, n=n, nivel=nivel, **meta)

    def razon(self, clave: str, A: dict, B: dict, nivel: float = 95, dec: int = 2, **meta) -> Numero:
        """A / B mezcla por mezcla, con su intervalo: se escribe «×1.05 [0.98, 1.13]»."""
        if not A or not B: return self.pon(clave, None, "×", dec, nivel=nivel, **meta)
        r, lo, hi = razon(A, B, nivel)
        return self.pon(clave, r, "×", dec, ic=(lo, hi), nivel=nivel, **meta)

    def resta(self, clave: str, A: dict, B: dict, unidad: str = "", nivel: float = 95, dec: int = 1, **meta) -> Numero:
        """A − B mezcla por mezcla, con su intervalo."""
        if not A or not B: return self.pon(clave, None, unidad, dec, nivel=nivel, **meta)
        r, lo, hi = resta(A, B, nivel)
        return self.pon(clave, r, unidad, dec, ic=(lo, hi), nivel=nivel, **meta)

    def cuenta(self, clave: str, cuantas, de: int | None, **meta) -> Numero:
        """«2 de 50», que nunca se corta."""
        return self.pon(clave, None if not de else cuantas, f"de{FIJO}{num(de, 0)}" if de else "", 0, n=de or 0, **meta)

    # ----- saber qué leyó cada quien
    def anota(self) -> "_Anota": return _Anota(self)


class _Anota:
    def __init__(self, N: Banco): self.N, self.uso = N, Uso({}, {})
    def __enter__(self) -> Uso: self.N._usos.append(self.uso); return self.uso
    def __exit__(self, *_): self.N._usos.remove(self.uso)


def corta(ruta) -> str:
    """El nombre corto de un archivo, como se escribe en un elemento: results/…, docs/…, datos_tesis/…"""
    p = Path(ruta)
    for base in (NEAT, REPO, REPO.parent):
        if p.is_relative_to(base): return str(p.relative_to(base))
    return str(p)


# ------------------------------------------------------------------------------------------------------- las funciones que ponen los números

@dataclass
class Fuente:
    funcion: object; nombre: str; archivo: Path; linea: int


FUENTES: list[Fuente] = []
CONTROL: list[tuple] = []            # lo que dice la metodología: (sección, clave, valor, desde, hasta)


def numeros(f):
    """Decorador: esta función recibe el banco y pone números en él."""
    m = sys._getframe(1)
    FUENTES.append(Fuente(f, f.__name__, Path(m.f_code.co_filename), m.f_lineno))
    return f


def control(seccion: str, clave: str, valor: float, desde: float | None = None, hasta: float | None = None):
    """Lo que docs/metodologia-aos.md dice de ese número. «python3 banco.py --comprobar» y la revisión avisan si el banco da otra cosa."""
    CONTROL.append((seccion, clave, valor, desde, hasta))


def lugar(e: BaseException, carpeta: Path = AQUI) -> str:
    """«…/numeros_metodo.py:41: …»: la línea de quien escribe, no la de la biblioteca donde reventó. Una Falla de los programas de base ya dice su lugar."""
    if isinstance(e, SyntaxError) and e.filename: return f"{ver_ruta(Path(e.filename), e.lineno)}: {e.msg}"
    pasos = [p for p in traceback.extract_tb(e.__traceback__) if Path(p.filename).parent == carpeta]
    propios = [p for p in pasos if Path(p.filename).name not in ("banco.py", "estilo.py", "construye.py", "revisa.py", "contenido.py", "informe.py")]
    if not propios and not isinstance(e, Falla): propios = pasos
    donde = f"{ver_ruta(Path(propios[-1].filename), propios[-1].lineno)}: " if propios else ""
    return donde + (str(e) if isinstance(e, Falla) else f"{type(e).__name__}: {e}")


def modulos(prefijo: str) -> list[Path]: return sorted(p for p in AQUI.glob(f"{prefijo}_*.py"))


def importa(prefijo: str) -> list[str]:
    """Carga todos los numeros_*.py o fig_*.py. Devuelve los que no se pudieron leer, con su línea."""
    malos = []
    sys.path.insert(0, str(AQUI)) if str(AQUI) not in sys.path else None
    for p in AQUI.glob("*.py"): _texto(p)                                                                   # se lee antes de cargarlo: si alguien lo cambia entremedio, su huella queda vieja y la próxima vez se recalcula
    for p in modulos(prefijo):
        if p.stem in sys.modules: continue
        try: importlib.import_module(p.stem)
        except Exception as e: malos.append(lugar(e))                                                       # noqa: BLE001 (que un archivo roto no detenga a los demás)
    return malos


@lru_cache(None)
def _texto(ruta: Path) -> str: return ruta.read_text(encoding="utf-8")


@lru_cache(None)
def _ayudas(ruta: Path) -> tuple:
    """Los demás programas de esta carpeta que ese archivo importa (robots.py, por ejemplo), y los que importan ellos."""
    sale, faltan = set(), [ruta]
    while faltan:
        for nodo in ast.walk(ast.parse(_texto(faltan.pop()))):
            nombres = [nodo.module] if isinstance(nodo, ast.ImportFrom) and nodo.module else [a.name for a in nodo.names] if isinstance(nodo, ast.Import) else []
            for f in (AQUI / f"{n.split('.')[0]}.py" for n in nombres):
                if f.exists() and f != ruta and f not in sale: sale.add(f); faltan.append(f)
    return tuple(sorted(sale - {AQUI / "estilo.py", AQUI / "banco.py"}))


@lru_cache(None)
def huella_codigo(ruta: Path, funcion: str) -> str:
    """Cambia si cambia esa función, algo que la rodea en su archivo, un programa que usa o el estilo; no, si cambia otra figura del mismo archivo."""
    texto = _texto(ruta); lineas = texto.split("\n")
    for nodo in ast.parse(texto).body:
        if isinstance(nodo, ast.FunctionDef) and nodo.name != funcion and any(getattr(getattr(d, "func", d), "id", "") in ("figura", "tabla", "numeros") for d in nodo.decorator_list):
            for i in range(min(d.lineno for d in nodo.decorator_list) - 1, nodo.end_lineno): lineas[i] = ""
    limpio = "\n".join(x for x in lineas if x.strip())
    return hashlib.sha256("\0".join([limpio, *map(_texto, (AQUI / "estilo.py", AQUI / "banco.py", *_ayudas(ruta))), json.dumps(estilo.AJUSTES)]).encode()).hexdigest()


def vigente(uso: dict | None) -> bool:
    """¿Siguen iguales los archivos que se leyeron?"""
    for f, sello in (uso or {}).items():
        p = Path(f)
        if "*" in p.name:
            if tuple(str(x) for x in sorted(p.parent.glob(p.name))) != tuple(sello): return False
        elif not p.exists() or _sello(p) != tuple(sello): return False
    return True


CACHE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "evoviz_tesis" / hashlib.sha256(str(TESIS).encode()).hexdigest()[:10]


class Memoria:
    """Lo ya hecho, para no repetirlo. Se puede borrar cuando se quiera: se rehace sola."""
    def __init__(self, nombre: str):
        self.f = CACHE / f"{nombre}.pkl"; self.d = {}; self.vistos = set()
        try: self.d = pickle.loads(self.f.read_bytes())
        except Exception: pass                                                                              # noqa: BLE001 (sin memoria se empieza de cero)

    def get(self, k): self.vistos.add(k); return self.d.get(k)
    def pon(self, k, v): self.vistos.add(k); self.d[k] = v

    def guarda(self, limpia: bool = False):
        d = {k: v for k, v in self.d.items() if k in self.vistos} if limpia else self.d
        self.f.parent.mkdir(parents=True, exist_ok=True); t = self.f.with_suffix(f".{os.getpid()}"); t.write_bytes(pickle.dumps(d)); os.replace(t, self.f)


def cargar(todo: bool = False) -> Banco:
    """El banco completo. Sólo recalcula lo que cambió: el programa que pone el número o los archivos que leyó. todo=True recalcula entero."""
    N = Banco(); N.rotos += importa("numeros"); memoria = Memoria("numeros"); faltan = list(FUENTES)
    while faltan:
        postergadas, avance = [], False
        for f in faltan:                                                                                    # una función puede usar números que puso otra: se la deja para después
            k = f"{f.archivo.name}:{f.nombre}"; N._quien = f"{f.archivo.name}:{f.linea}"
            try:
                h = huella_codigo(f.archivo, f.nombre); m = None if todo else memoria.get(k)
                if m and m["huella"] == h and vigente(m["archivos"]) and all(N.numeros.get(c) == x for c, x in m["claves"].items()):
                    for x in m["numeros"]:
                        if x.clave in N.numeros: raise Falla(f"el número «{x.clave}» ya lo puso {N.lugar[x.clave]}")
                        N.numeros[x.clave] = x; N.lugar[x.clave] = N._quien
                    avance = True; continue
                antes = set(N.numeros)
                with N.anota() as uso: f.funcion(N)
                memoria.pon(k, dict(huella=h, archivos=uso.archivos, claves={c: x for c, x in uso.claves.items() if c in antes}, numeros=[x for c, x in N.numeros.items() if c not in antes]))
                avance = True
            except SinClave as e:
                for c in set(N.numeros) - antes: del N.numeros[c]
                postergadas.append((f, lugar(e)))
            except Exception as e:                                                                          # noqa: BLE001 (se informa y se sigue con las demás)
                N.rotos.append(lugar(e)); avance = True
        if not avance: N.rotos += [m for _, m in postergadas]; break
        faltan = [f for f, _ in postergadas]
    memoria.guarda(limpia=not N.rotos)
    return N


def diferencias(N: Banco) -> list[tuple]:
    """Cada número de control: (sección, clave, lo que dice la metodología, lo que da el banco, igual o no).
    El valor tiene que calzar con sus decimales. Un borde de intervalo puede moverse un poco: la metodología lo sacó con 3000 a 5000 sorteos y aquí hay 50 000."""
    sale = []
    for sec, k, v, lo, hi in CONTROL:
        if k not in N.numeros or not N.numeros[k].hay: sale.append((sec, k, f"{v}", PENDIENTE if k in N.numeros else "no está", False)); continue
        x = N.numeros[k]; d = x.dec if x.dec is not None else 1; paso = 10 ** -d
        dice = num(v, d) + (f" {intervalo(lo, hi, d)}" if lo is not None else ""); da = x.con_ic if lo is not None else x.v
        bien = abs(round(x.valor, d) - v) < paso * 0.51
        if lo is not None: tol = max(1.01 * paso, 0.05 * (hi - lo)); bien &= bool(x.ic) and all(abs(round(a, d) - b) <= tol for a, b in zip(x.ic, (lo, hi)))
        sale.append((sec, k, dice, da, bien))
    return sale


def main(args: list[str]) -> int:
    N = cargar("--todo" in args)
    for r in N.rotos: print("NO CARGÓ  " + r)
    if "--comprobar" in args:
        D = diferencias(N); an = max(len(d[1]) for d in D) if D else 0
        print("  sección  " + "clave".ljust(an) + "  metodología               banco")
        for sec, k, dice, da, bien in D: print(f"  {sec:<7}  {k:<{an}}  {dice:<24}  {da:<24}{'' if dice == da else '  se mueve el intervalo' if bien else '  DIFIERE'}")
        malos = sum(not d[4] for d in D); print(f"\n{len(D)} números de control: {sum(d[2] == d[3] for d in D)} idénticos, {sum(d[4] and d[2] != d[3] for d in D)} con el intervalo movido en su último decimal, {malos} que difieren")
        return 1 if malos or N.rotos else 0
    pre = [a for a in args if not a.startswith("--")]
    for k, x in N.numeros.items():
        if not pre or any(k.startswith(p) for p in pre): print(f"  {k:<34} {str(x):>12}  {x.texto_ic:<18} {'n ' + str(x.n) if x.n is not None else '':<7} {x.nombre}{'  · ' + x.fuente if x.fuente else ''}{'  · ' + x.seccion if x.seccion else ''}")
    print(f"\n{len(N.numeros)} números, {sum(not x.hay for x in N.numeros.values())} pendientes")
    return 1 if N.rotos else 0


if __name__ == "__main__":
    import signal

    import banco                                  # el mismo módulo que importan los demás, no una segunda copia
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # para poder cortar la lista con «| head»
    sys.exit(banco.main(sys.argv[1:]))
