#!/usr/bin/env python3
"""Dibuja trazas de trace_runs.py a mp4 con MuJoCo fuera de pantalla (en mullo: EGL de Mesa, por software, sin pantalla).

Repite cada episodio cinemáticamente (qpos de la traza -> mj_kinematics): lo que se ve es exactamente lo que hizo la SNN.

Modos (--layout):
  lanes  todos los robots en la misma escena, una pista cada uno (estilo "muchas instancias" de Isaac Gym); color por grupo
         (NEAT clásico azul, AOS naranja, ...); los que terminan el episodio antes (caídas) quedan grises en su última pose.
  split  un panel por robot con su propia cámara de seguimiento (comparaciones lado a lado).

  MUJOCO_GL=egl ~/neat-venv/bin/python render/render_mj.py render/videos/walker_lanes.mp4 render/traces/walker/*.json --layout lanes
  ~/neat-venv/bin/python render/render_mj.py render/videos/k60_s7.mp4 render/traces/k60/*_s7.json --layout split --title "..."
"""
import os

os.environ.setdefault("MUJOCO_GL", "egl")

import argparse
import json
import math
import pathlib

import imageio.v2 as imageio
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
GROUP_RGB = [(0.16, 0.42, 0.86), (0.96, 0.52, 0.12), (0.18, 0.66, 0.34), (0.70, 0.28, 0.70)]
GROUP_ORDER = ["NEAT clásico", "AOS", "AOS con estado", "uniforme"]   # color y orden fijos en la leyenda
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
NAMES = {"hopper.xml": "Hopper", "walker2d.xml": "Walker2d", "half_cheetah.xml": "HalfCheetah", "ant.xml": "Ant",
         "inverted_double_pendulum.xml": "InvertedDoublePendulum", "inverted_pendulum.xml": "InvertedPendulum",
         "swimmer.xml": "Swimmer"}
# cámara por modelo: distancia, altura del punto mirado, elevación, azimut (vista de un robot), separación de pistas (m)
CAM = {"hopper.xml": (3.2, 0.9, -12, 90, 1.0), "walker2d.xml": (3.8, 0.9, -12, 90, 1.1),
       "half_cheetah.xml": (4.2, 0.35, -12, 90, 1.4), "ant.xml": (7.0, 0.3, -30, 120, 3.0),
       "inverted_double_pendulum.xml": (3.4, 0.55, -6, 90, 1.0), "inverted_pendulum.xml": (2.6, 0.3, -8, 90, 1.2),
       "swimmer.xml": (3.5, 0.0, -70, 90, 1.5)}


def font(sz):
    try:
        return ImageFont.truetype(FONT_PATH, sz)
    except OSError:
        return ImageFont.load_default()


def load_traces(paths):
    trs = []
    for p in paths:
        d = json.load(open(p))
        d["Q"] = np.asarray(d["states"], float)
        d.pop("states")
        trs.append(d)
    models = {t["model"] for t in trs}
    if len(models) != 1:
        raise SystemExit(f"todas las trazas deben ser del mismo modelo: {models}")
    return trs


def prepare_model(xml, w, h):
    m = mujoco.MjModel.from_xml_path(str(ROOT / "data" / "mujoco" / xml))
    m.vis.global_.offwidth = max(w, m.vis.global_.offwidth)
    m.vis.global_.offheight = max(h, m.vis.global_.offheight)
    m.vis.headlight.ambient[:] = 0.35   # escena más clara que la de la librería (que es para verse en pantalla)
    m.vis.headlight.diffuse[:] = 0.65
    for g in range(m.ngeom):   # piso 60x más grande (mismo tamaño de baldosa) para robots que avanzan cientos de metros
        if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_PLANE and m.geom_bodyid[g] == 0 and m.geom_size[g][0] > 0:
            m.geom_size[g][:2] *= 60.0
            mat = m.geom_matid[g]
            if mat >= 0 and not m.mat_texuniform[mat]:
                m.mat_texrepeat[mat] *= 60.0
    return m


def blend(rgba, rgb, a):
    return [rgba[0] * (1 - a) + rgb[0] * a, rgba[1] * (1 - a) + rgb[1] * a, rgba[2] * (1 - a) + rgb[2] * a, rgba[3]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=pathlib.Path)
    ap.add_argument("traces", nargs="+")
    ap.add_argument("--layout", choices=["lanes", "split"], default="lanes")
    ap.add_argument("--width", type=int, default=1024)
    ap.add_argument("--height", type=int, default=576)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--speed", type=float, default=1.0, help="1 = tiempo real; 0.5 = cámara lenta")
    ap.add_argument("--hold", type=float, default=1.5, help="segundos congelados al final")
    ap.add_argument("--cols", type=int, default=0, help="split: columnas (0 = automático)")
    ap.add_argument("--lane", type=float, default=0.0, help="lanes: separación entre pistas en m (0 = por modelo)")
    ap.add_argument("--title", default="")
    ap.add_argument("--poster", type=pathlib.Path, help="PNG de un cuadro representativo (60 %% del video)")
    ap.add_argument("--max-seconds", type=float, default=0.0, help="cortar el video a estos segundos de simulación")
    args = ap.parse_args()

    trs = load_traces(args.traces)
    def lane_key(t):   # pistas por semilla y, dentro de la semilla, NEAT clásico antes que AOS: pares lado a lado
        sd = str(t.get("seed", "")).lstrip("s")
        g = t.get("group", "")
        return (int(sd) if sd.isdigit() else 0, GROUP_ORDER.index(g) if g in GROUP_ORDER else 99)
    trs.sort(key=lane_key)
    xml = trs[0]["model"]
    dist0, zlook, elev, azim, lane0 = CAM.get(xml, (4.0, 0.5, -15, 90, 1.5))
    lane = args.lane or lane0
    groups = list(dict.fromkeys(t.get("group", "") for t in trs))
    groups.sort(key=lambda g: GROUP_ORDER.index(g) if g in GROUP_ORDER else len(GROUP_ORDER))
    color_of = {g: GROUP_RGB[(GROUP_ORDER.index(g) if g in GROUP_ORDER else i) % len(GROUP_RGB)] for i, g in enumerate(groups)}
    tint = len(groups) > 1   # con un solo grupo se dejan los colores de la librería
    W, H = args.width, args.height
    n = len(trs)
    if args.layout == "split":
        cols = args.cols or math.ceil(math.sqrt(n))
        rows = math.ceil(n / cols)
        pw, ph = (W // cols) // 2 * 2, (H // rows) // 2 * 2
    else:
        pw, ph = W, H
    m = prepare_model(xml, pw, ph)
    if args.layout == "lanes" and n > 1:
        m.vis.global_.fovy = 30.0   # lente más cerrado: tamaños parejos entre pistas cercanas y lejanas
    nq = m.nq
    rend = mujoco.Renderer(m, ph, pw)
    datas = [mujoco.MjData(m) for _ in trs]
    opt, pert = mujoco.MjvOption(), mujoco.MjvPerturb()
    dyn = int(mujoco.mjtCatBit.mjCAT_DYNAMIC)
    dt = float(trs[0]["dt"])
    T = max(len(t["Q"]) for t in trs) * dt
    if args.max_seconds > 0:
        T = min(T, args.max_seconds)
    nframes = int(math.ceil(T / args.speed * args.fps)) + int(args.hold * args.fps)
    lanes_y = [(i - (n - 1) / 2) * lane for i in range(n)] if args.layout == "lanes" else [0.0] * n
    f_big, f_small = font(max(14, H // 28)), font(max(11, H // 38))
    x0 = None
    cams = [mujoco.MjvCamera() for _ in range(n + 1)]
    for c in cams:
        c.type = mujoco.mjtCamera.mjCAMERA_FREE
    smooth = [None] * (n + 1)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    writer = imageio.get_writer(str(args.out), fps=args.fps, codec="libx264", quality=7, macro_block_size=8,
                                output_params=["-movflags", "+faststart"])
    poster_frame = int(nframes * 0.6)

    def set_cam(ci, look, distance, el, az):
        a = 0.12   # suavizado exponencial del punto mirado
        smooth[ci] = np.array(look) if smooth[ci] is None else (1 - a) * smooth[ci] + a * np.array(look)
        c = cams[ci]
        c.lookat[:] = smooth[ci]
        c.distance, c.elevation, c.azimuth = distance, el, az

    for f in range(nframes):
        t = min(f * args.speed / args.fps, T)
        state = []   # por robot: (índice, terminó antes, x del tronco)
        for i, tr in enumerate(trs):
            k = min(int(round(t / dt)), len(tr["Q"]) - 1)
            datas[i].qpos[:] = tr["Q"][k, :nq]
            mujoco.mj_kinematics(m, datas[i])
            done = k == len(tr["Q"]) - 1 and len(tr["Q"]) < 1000
            state.append((k, done, float(datas[i].xpos[1][0]), float(datas[i].xpos[1][1])))
        if x0 is None:
            x0 = [s[2] for s in state]
        dist = [s[2] - x0[i] for i, s in enumerate(state)]

        if args.layout == "lanes":
            xs = np.array([s[2] for s in state])
            lo, hi = np.percentile(xs, 20), np.percentile(xs, 80)
            span = (n - 1) * lane
            ys = np.array([s[3] for s in state])
            look = [(lo + hi) / 2, float(np.median(ys)) if n == 1 else 0.0, zlook]
            distance = dist0 + 1.05 * span + 0.7 * (hi - lo) if n > 1 else dist0
            set_cam(n, look, distance, elev if n == 1 else min(elev, -22), azim if n == 1 else azim + 35)
            for l in range(m.nlight):   # la luz direccional sigue a la cámara (sombras lejos del origen)
                if m.light_bodyid[l] == 0:
                    datas[0].light_xpos[l][:2] = smooth[n][:2] + m.light_pos[l][:2]
            rend.update_scene(datas[0], camera=cams[n], scene_option=opt)
            scn = rend.scene
            ranges = [(0, scn.ngeom)]
            for i in range(1, n):
                a = scn.ngeom
                mujoco.mjv_addGeoms(m, datas[i], opt, pert, dyn, scn)
                ranges.append((a, scn.ngeom))
            for i, (a, b) in enumerate(ranges):
                rgb = color_of[trs[i].get("group", "")] if tint else None
                for j in range(a, b):
                    g = scn.geoms[j]
                    if g.category != dyn:
                        continue
                    g.pos[1] += lanes_y[i]
                    if state[i][1]:
                        g.rgba[:] = blend(g.rgba, (0.45, 0.45, 0.45), 0.8)
                    elif rgb is not None:
                        g.rgba[:] = blend(g.rgba, rgb, 0.55)
            img = Image.fromarray(rend.render())
        else:
            img = Image.new("RGB", (W, H), (20, 22, 26))
            for i in range(n):
                look = [state[i][2], state[i][3], zlook]
                set_cam(i, look, dist0, elev, azim)
                for l in range(m.nlight):
                    if m.light_bodyid[l] == 0:
                        datas[i].light_xpos[l][:2] = smooth[i][:2] + m.light_pos[l][:2]
                rend.update_scene(datas[i], camera=cams[i], scene_option=opt)
                scn = rend.scene
                rgb = color_of[trs[i].get("group", "")] if tint else None
                for j in range(scn.ngeom):
                    g = scn.geoms[j]
                    if g.category == dyn:
                        if state[i][1]:
                            g.rgba[:] = blend(g.rgba, (0.45, 0.45, 0.45), 0.8)
                        elif rgb is not None:
                            g.rgba[:] = blend(g.rgba, rgb, 0.45)
                panel = Image.fromarray(rend.render())
                d = ImageDraw.Draw(panel)
                lab = f"{trs[i].get('group', '')} · {trs[i].get('seed', '')}"
                info = (f"x = {dist[i]:5.1f} m" if xml not in ("inverted_double_pendulum.xml", "inverted_pendulum.xml")
                        else f"en equilibrio {state[i][0] * dt:4.1f} s")
                if state[i][1]:
                    info += "  · terminó (cayó)"
                d.rectangle([0, 0, pw, int(ph * 0.13) + 4], fill=(0, 0, 0))
                d.text((8, 4), lab, font=f_small, fill=(255, 255, 255))
                d.text((8, 4 + f_small.size + 2), info, font=f_small, fill=(230, 230, 230))
                img.paste(panel, ((i % cols) * pw, (i // cols) * ph))

        d = ImageDraw.Draw(img)
        y = 8
        title = args.title or NAMES.get(xml, xml)
        if args.layout == "lanes":
            d.rectangle([0, 0, W, f_big.size + 16 + (f_small.size + 4) * len(groups)], fill=(0, 0, 0))
        else:
            d.rectangle([0, H - f_big.size - 12, W, H], fill=(0, 0, 0))
            y = H - f_big.size - 8
        d.text((10, y), f"{title}    t = {t:4.1f} s", font=f_big, fill=(255, 255, 255))
        if args.layout == "lanes":
            y += f_big.size + 6
            for gname in groups:
                idx = [i for i, tr in enumerate(trs) if tr.get("group", "") == gname]
                alive = sum(not state[i][1] for i in idx)
                med = float(np.median([dist[i] for i in idx]))
                rgb = tuple(int(255 * c) for c in color_of[gname])
                d.rectangle([12, y + 3, 12 + f_small.size - 4, y + f_small.size - 1], fill=rgb if tint else (200, 200, 200))
                txt = (f"{gname or 'campeón'} · {trs[idx[0]].get('seed', '')}: avance {med:5.1f} m" if n == 1 else
                       f"{gname or 'campeón'} (n = {len(idx)}): avance mediano {med:5.1f} m · siguen {alive}/{len(idx)}")
                if n == 1 and alive == 0:
                    txt += " · terminó (cayó)"
                txt = (txt
                       if xml not in ("inverted_double_pendulum.xml", "inverted_pendulum.xml")
                       else f"{gname or 'campeón'} (n = {len(idx)}): siguen en equilibrio {alive}/{len(idx)}")
                d.text((12 + f_small.size + 4, y), txt, font=f_small, fill=(235, 235, 235))
                y += f_small.size + 4
        frame = np.asarray(img)
        writer.append_data(frame)
        if args.poster and f == poster_frame:
            args.poster.parent.mkdir(parents=True, exist_ok=True)
            img.save(args.poster)
    writer.close()
    rend.close()
    print(f"{args.out}: {nframes} cuadros, {T:.1f} s de simulación, {n} robots")
    os._exit(0)   # evita errores de EGL al destruir el contexto al salir


if __name__ == "__main__":
    main()
