"""terminar.py <grande.f32> <lado> <chico.f32> <lado> <carpeta>: de los dos dibujos en luz lineal a los archivos del icono (ver README.txt)."""
import sys
import numpy as np
from PIL import Image

LADO = 1024
DENTRO, FUERA = (0.040, 0.012, 0), (0.050, 0.032, 0.018)          # brillo de los reflejos: ceñido sobre el metal (los negros siguen negros), suave sobre el fondo


def a_srgb(x): x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)
def a_lineal(x): x = np.asarray(x, float); return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
def escalar(im, n, f=Image.LANCZOS): return np.stack([np.asarray(Image.fromarray(c.astype(np.float32)).resize((n, n), f)) for c in np.moveaxis(im, -1, 0)], -1)


def difuminar(im, s):
    n = max(1, int(3 * s)); k = np.exp(-0.5 * (np.arange(-n, n + 1) / s) ** 2); k /= k.sum(); p = np.pad(im, ((n, n), (n, n), (0, 0)))
    p = np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 0, p); return np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 1, p)


def brillo(luz, w, lado):
    """Luz que se derrama de los reflejos más fuertes: suma de un halo angosto, uno medio y uno ancho (se calcula en chico, es suave)."""
    h = escalar(np.clip(luz, 0, 12), 256, Image.BOX); fuerte = h * np.clip((h.max(-1, keepdims=True) - 1.6) / 3.0, 0, 1)
    return np.clip(escalar(sum(k * difuminar(fuerte, s) for k, s in zip(w, (1.6, 5, 14)) if k), lado, Image.BICUBIC), 0, None)


def tramar(x, azar): return np.clip(np.floor(x * 255 + azar.random(x.shape) * 0.9 + 0.05), 0, 255).astype(np.uint8)          # sin escalones en los degradados


def directo(rgb, a):
    """De premultiplicado a color directo; el color del borde se repite unos 2 px hacia afuera para que al achicar no aparezca un borde oscuro."""
    c = np.where(a > 1 / 512, rgb / np.maximum(a, 1e-6), 0); w = (a > 0.02).astype(float); b, bw = difuminar(c * w, 0.8), difuminar(w, 0.8)
    return a_srgb(np.where((a <= 0.02) & (bw > 1e-3), b / np.maximum(bw, 1e-6), c))


def redondeado(n, r):
    y, x = np.mgrid[0:n, 0:n] + 0.5; q = np.maximum(np.abs(np.stack([x, y]) - n / 2) - (n / 2 - r), 0); return np.clip(r - np.sqrt((q ** 2).sum(0)) + 0.5, 0, 1)


def logo(crudo, azar):
    m = escalar(crudo, LADO, Image.BOX) if len(crudo) != LADO else crudo; rgb, a, luz = m[..., :3], np.clip(m[..., 3:4], 0, 1), m[..., 4:]
    lg = rgb + (a - rgb) * (1 - np.exp(-brillo(luz, DENTRO, LADO))); return Image.fromarray(np.dstack([tramar(directo(lg, a), azar), np.round(a * 255).astype(np.uint8)]), "RGBA")


def con_fondo(crudo, azar, escala):
    """El Ant sobre una tarjeta casi negra de esquinas redondeadas."""
    n = int(round(LADO * escala)); o = (LADO - n) // 2; sub = np.zeros((LADO, LADO, 7)); sub[o:o + n, o:o + n] = escalar(crudo, n)
    rgb, a, luz = np.clip(sub[..., :3], 0, 1), np.clip(sub[..., 3:4], 0, 1), np.clip(sub[..., 4:], 0, None); y, x = (np.mgrid[0:LADO, 0:LADO] + 0.5) / LADO
    fondo = a_lineal(np.array([14, 16, 22]) / 255.) * (1 - y)[..., None] + a_lineal(np.array([5, 6, 9]) / 255.) * y[..., None]
    mancha = lambda cx, cy, s: np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * s * s))[..., None]
    fondo = fondo + 0.010 * mancha(0.42, 0.44, 0.22) * np.array([0.30, 0.50, 1.0]) + 0.007 * mancha(0.64, 0.62, 0.20) * np.array([0.75, 0.20, 0.80]); fondo = fondo * (1 - 0.45 * np.clip(difuminar(a, 14), 0, 1))
    im = rgb + fondo * (1 - a); im = im + (1 - im) * (1 - np.exp(-(brillo(luz, DENTRO, LADO) * a + brillo(luz, FUERA, LADO) * (1 - a))))
    r, w = 0.22 * LADO, 2; masc = redondeado(LADO, r); dentro = np.zeros((LADO, LADO)); dentro[w:-w, w:-w] = redondeado(LADO - 2 * w, r - w)
    im = im + (masc - dentro)[..., None] * (0.10 * (1 - y) + 0.03)[..., None] * np.array([0.75, 0.82, 1.0])          # línea fina que separa la tarjeta de un dock oscuro
    return Image.fromarray(np.dstack([tramar(a_srgb(im), azar), np.round(masc * 255).astype(np.uint8)]), "RGBA")


def reducir(im, n):
    """Achicar con alfa premultiplicado y buen filtro."""
    f = np.asarray(im).astype(np.float64) / 255; p = np.clip(escalar(np.dstack([f[..., :3] * f[..., 3:], f[..., 3:]]), n), 0, 1)
    return Image.fromarray(np.round(np.dstack([np.clip(p[..., :3] / np.maximum(p[..., 3:], 1e-6), 0, 1), p[..., 3:]]) * 255).astype(np.uint8), "RGBA")


def main():
    leer = lambda p, n: np.fromfile(p, np.float32).reshape(n, n, 7).astype(np.float64); G, C, sal = leer(sys.argv[1], int(sys.argv[2])), leer(sys.argv[3], int(sys.argv[4])), sys.argv[5]; azar = np.random.default_rng(7)
    lg, lc, tg, tc = logo(G, azar), logo(C, azar), con_fondo(G, azar, 0.89), con_fondo(C, azar, 0.93)
    lg.save(f"{sal}/evoviz_logo.png"); reducir(tg, 512).save(f"{sal}/evoviz_icon.png"); reducir(tc, 512).save(f"{sal}/evoviz_lanzador.png")
    open(f"{sal}/logo_256.rgba", "wb").write(reducir(lc, 256).tobytes()); open(f"{sal}/icon_256.rgba", "wb").write(reducir(tc, 256).tobytes())


if __name__ == "__main__":
    main()
