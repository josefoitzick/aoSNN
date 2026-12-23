"""Pose del Ant y luces del icono de evoviz. Escribe escena_grande.txt (128 px o más) y escena_chica.txt (barra, dock: patas más gruesas y claras).
Lo usa hacer.sh. Medidas: x a la derecha, y arriba, z hacia quien mira; el torso es una esfera en el origen."""
import numpy as np


def vec(*a): return np.array(a, float)
def unit(a): return a / np.linalg.norm(a)
def nums(c): return " ".join("%g" % x for x in c)
def girar(v, g): c, s = np.cos(np.radians(g)), np.sin(np.radians(g)); return vec(c * v[0] - s * v[1], s * v[0] + c * v[1], v[2])


# ---------------------------------------------------------------------------------------------- el Ant
# Como en MuJoCo, cada pata tiene un muslo que sale del torso en diagonal y una pierna que dobla en la rodilla.
# K: rodilla, T: fin de la pierna; la punta sigue como garra de largo `garra`, girada `gancho` grados.
PATAS = [
    dict(K=(.62, .44, .35), T=(.88, 1.12, .70), gancho=-60, garra=.32),         # delantera derecha, alzada hacia quien mira
    dict(K=(-.72, .32, -.05), T=(-.66, .84, .0), gancho=85, garra=.30),         # delantera izquierda, alzada
    dict(K=(.76, -.18, .15), T=(.86, -.82, .05), gancho=45, garra=.24),         # traseras: plantadas
    dict(K=(-.70, -.30, -.05), T=(-1.0, -.86, -.15), gancho=-35, garra=.24),
]
RADIOS = (0.143, 0.130, 0.130, 0.157, 0.150, 0.147, 0.118)                      # cadera, muslo, muslo, rodilla y tres de la pierna


def tubo(P, R, mezcla, onda, rodilla=None):
    s = f"tube {len(P)} {mezcla} {onda}" + (f" {rodilla[0]} {rodilla[1]}" if rodilla else "") + "\n"
    return s + "".join("  %.4f %.4f %.4f %.4f\n" % (*p, r) for p, r in zip(P, R))


def pata(K, T, gancho, garra, k, punta):
    K, T = vec(*K), vec(*T); a, b = unit(K), unit(T - K); r0, r1, r2, rk, r3, r4, r5 = [x * k for x in RADIOS]
    c1 = T + girar(b, gancho * 0.45) * garra * 0.45; c2 = c1 + girar(b, gancho) * garra * 0.55
    P = [a * 0.12, K * 0.45, K * 0.70, K - a * 0.045, K, K + b * 0.045, K + (T - K) * 0.42, K + (T - K) * 0.76, T, c1, c2]
    R = [r0, r1, r2, (r2 + rk) / 2, rk, (r3 + rk) / 2, r4, r5, 0.52 * r5, 0.26 * r5, punta]
    d, m = 0.20, unit(unit(b - a))                                              # y el metal que se estira por dentro de la rodilla
    return tubo(P, R, 0.105, 1.0, (4, 0.06)) + tubo([K - a * d, K + (b - a) * d * 0.42 + m * 0.015, K + b * d], [0.0375, 0.05, 0.0375], 0.11, 1.0)


# ---------------------------------------------------------------------------------------------- el estudio
# Un solo cielo: una rampa de color a lo largo de un eje inclinado (-1 abajo, 1 arriba) con tres paletas (izquierda, centro, derecha).
# Piso de color, horizonte negro, línea blanca, plata, y azul noche o negro arriba.
N = (0.002, 0.002, 0.005)
PISO = [(-1.100, (0.000, 0.015, 0.105), (0.0150, 0.000, 0.105), (0.045, 0.000, 0.0600)), (-0.920, (0.000, 0.015, 0.150), (0.0375, 0.000, 0.135), (0.105, 0.000, 0.0375)),
        (-0.560, (0.015, 0.225, 1.800), (1.4250, 0.000, 1.275), (2.400, 0.165, 0.0225)), (-0.505, (0.000, 0.750, 1.950), (2.1000, 0.015, 1.050), (2.850, 0.525, 0.0000)),
        (-0.485, N, N, N), (-0.455, N, N, N), (-0.435, (0.000, 1.350, 2.100), (2.8500, 0.225, 1.050), (3.600, 1.500, 0.0000)), (-0.380, (0.225, 2.700, 1.800), (3.4500, 1.050, 0.750), (3.900, 3.000, 0.2250)),
        (-0.350, N, N, N), (0.050, N, N, N), (0.090, (7, 7, 7), (7, 7, 7), (7, 7, 7)), (0.200, (2.3, 2.4, 2.6), (2.4, 2.3, 2.4), (2.5, 2.3, 2.1))]
NOCHE = [(0.40, (0.75, 0.88, 1.10), (0.85, 0.86, 1.05), (1.00, 0.86, 0.95)), (0.70, (0.10, 0.24, 0.75), (0.16, 0.18, 0.70), (0.32, 0.14, 0.55)), (1.00, (0.01, 0.04, 0.30), (0.03, 0.03, 0.28), (0.10, 0.02, 0.22))]
NEGRO = [(0.38, (0.75, 0.88, 1.10), (0.85, 0.86, 1.05), (1.00, 0.86, 0.95)), (0.58, (0.10, 0.24, 0.75), (0.16, 0.18, 0.70), (0.32, 0.14, 0.55)),
         (0.82, (0.006, 0.014, 0.09), (0.010, 0.008, 0.09), (0.022, 0.006, 0.065)), (1.00, (0.002, 0.002, 0.010), (0.002, 0.002, 0.010), (0.003, 0.002, 0.008))]
HIELO = [(0.40, (0.85, 0.98, 1.20), (0.95, 0.96, 1.15), (1.10, 0.96, 1.05)), (0.70, (0.22, 0.40, 0.95), (0.30, 0.32, 0.90), (0.48, 0.30, 0.75)), (1.00, (0.05, 0.12, 0.50), (0.09, 0.08, 0.46), (0.18, 0.06, 0.38))]
CLARO = [(0.42, (1.5, 1.7, 2.0), (1.6, 1.65, 1.95), (1.8, 1.65, 1.8)), (0.75, (0.85, 1.10, 1.60), (0.95, 1.05, 1.55), (1.15, 0.98, 1.40)), (1.00, (0.55, 0.80, 1.40), (0.62, 0.72, 1.35), (0.80, 0.66, 1.20))]
BORDES = [((-2.6, 2.4, -3.2), 57, 2.6, (0.1, 0.9, 1.2), (0.35, 0.70, 1.4), (0.8, 0.4, 1.4)), ((2.7, -2.4, -3.0), 57, 4.5, (1.3, 0.15, 0.5), (1.40, 0.45, 0.1), (1.3, 0.9, 0.1)),            # franjas detrás del Ant que dibujan su contorno
          ((-2.3, -2.7, -3.0), -52, 2.6, (0.2, 0.3, 1.5), (0.40, 0.15, 1.4), (0.9, 0.1, 1.0)), ((2.8, 2.0, -3.2), -57, 3.3, (1.0, 0.3, 1.1), (0.50, 0.40, 1.4), (0.2, 0.9, 1.2))]


def giros(q, eje):
    """El cielo gira a lo largo de cada pata, así la línea blanca y la negra la recorren de punta a punta. Grados en el muslo, la pierna y la garra."""
    cerca = lambda x: (x - eje + 180) % 360 - 180; rumbo = lambda v: np.degrees(np.arctan2(v[1], v[0]))
    a = vec(*q["K"]); b = vec(*q["T"]) - a; t, s = rumbo(a), rumbo(b); lado = 90 if abs(cerca(t + 90)) < 90 else -90
    return cerca(t + lado), cerca(s + lado), cerca(s + lado) + q["gancho"] * 0.8


def escena(cam, torso, grosor, punta, corta, arriba, arriba_patas, eje):
    s = f"cam 4 {nums(cam)}\ntorso 0 0 0 {torso}\n"
    for i, q in enumerate(PATAS):
        s += f"limb {i + 1}\n" + pata(q["K"], q["T"], q["gancho"], q["garra"] * corta, grosor, punta)
    a, z = np.radians(eje), 0.12; A, B = (np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z), (np.sin(a), -np.cos(a), 0)
    s += f"limb 0\nripple 0.07 6 0.8 0.4\nmetal 0.93 1150 0.12 0 0 0\ntone 1.05 1.32 1.05 0\nwarp 0.15 2 0.3\nsky {nums(A)} {nums(B)} 0 0.08 1  0.2 2.6 0.4  0.06 5 1 0.8\nback 0 0\nlimbzone 0.43 0.65\n"
    fila = lambda w, t: "%s %.4f %s %s %s\n" % (w, t[0], nums(t[1]), nums(t[2]), nums(t[3]))
    s += "".join(fila("stop", t) for t in PISO + arriba) + "".join(fila("stoplimb", t) for t in PISO + arriba_patas)
    for i, q in enumerate(PATAS):
        s += "limbsky %d %.1f %.1f %.1f 0 0\n" % (i + 1, *giros(q, eje))
    for p, rol, fuerza, izq, cen, der in BORDES:
        s += f"light {nums(p)} 0 0 0 {rol} 2.8 0.24 0.09 0.12 {fuerza} {nums(izq)} {nums(cen)} {nums(der)} 0.3 1 1 0.08 1.5 0\n"
    return s


if __name__ == "__main__":           # cam: media altura del cuadro y su centro
    open("escena_grande.txt", "w").write(escena((1.4250, 0.1425, 0.2850), 0.46, 1.15, 0.004, 1.00, NEGRO, HIELO, 128))
    open("escena_chica.txt", "w").write(escena((1.3222, 0.1425, 0.2850), 0.48, 1.50, 0.010, 0.92, NOCHE, CLARO, 122))
