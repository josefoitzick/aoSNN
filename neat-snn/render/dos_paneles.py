#!/usr/bin/env python3
"""Video de las 10 peores mezclas de un robot, cada una sola y con el AOS con estado simple encima. En el péndulo, dos paneles; en los robots que caminan, una carrera con una pista por mezcla.

Nada está elegido por bonito: de cada mezcla se muestra la corrida de examen mediano y, de 9 episodios nuevos, el mediano.

  MUJOCO_GL=egl ~/neat-venv/bin/python render/dos_paneles.py <idp|hopper|walker> <brazo> render/videos/peores10_<robot>.mp4 [--speed 2] [--segundos 50]
  <brazo>: mantiene (segunda versión), simple (primera versión), ap (AOS sin estado), uniforme ...
"""
import argparse, glob, json, math, os, pathlib, re, subprocess, sys, tempfile
os.environ.setdefault("MUJOCO_GL", "egl"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imageio.v2 as imageio, mujoco, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
import render_mj as R, trace_runs as T
ENV = {"idp": ("mjidp", "Péndulo doble", "s", 187.), "hopper": ("mjhopper_h0", "Hopper", "m", 125.), "walker": ("mjwalker_h0", "Walker2d", "m", 125.)}
NOM = {"fija": "La mezcla sola", "mantiene": "La misma mezcla con el AOS con estado simple", "simple": "La misma mezcla con el AOS con estado simple", "ap": "La misma mezcla con el AOS sin estado", "uniforme": "Repartir parejo", "critico": "La misma mezcla con el AOS con estado (árboles)"}


def examen(d): m = re.search(r"test_mean=(\S+)", open(d + "/generalization.txt").read()); return float(m[1])


def traza(d, bin):
    """El episodio mediano de 9 nuevos del campeón de la corrida d."""
    c = T.read_cfg(pathlib.Path(d)); E = []
    with tempfile.TemporaryDirectory() as t:
        for s in range(7000, 7009):
            f = f"{t}/{s}.json"; subprocess.run([bin, *T.controller_flags(c), "--eval-genome", d + "/best_genome.txt", "--eval-episodes", "1", "--eval-seed", str(s), "--trace", f, "--threads", "1", "--quiet"], cwd=R.ROOT, check=True, stdout=subprocess.DEVNULL); E.append(json.load(open(f)))
    e = sorted(E, key=lambda x: x["fitness"])[4]; e["Q"] = np.asarray(e.pop("states"), float); return e


def carrera(a, nombre, lados, xml):
    """Una pista por mezcla, vista de lado y a escala: los dos robots de la misma mezcla corren en la misma pista."""
    W, H, CAB, PISTA = 1280, 760, 96, 1.42; ph = H - CAB - 34; m = R.prepare_model(xml, W, ph); m.vis.global_.orthographic = 1; ALTO = 10 * PISTA + .3; m.vis.global_.fovy = ALTO; esc = ph / ALTO; rend = mujoco.Renderer(m, ph, W); dt = float(lados[0][0]["dt"])
    X = [[t["Q"][:, 0] - t["Q"][0, 0] for t in l] for l in lados]; ancho = W / esc; izq = 1.6; assert max(x.max() for l in X for x in l) < ancho - izq - .4, "no cabe"; fin = a.segundos or max(len(t["Q"]) for l in lados for t in l) * dt
    dat = [[mujoco.MjData(m) for _ in l] for l in lados]; opt, pert, dyn = mujoco.MjvOption(), mujoco.MjvPerturb(), int(mujoco.mjtCatBit.mjCAT_DYNAMIC); cam = mujoco.MjvCamera(); cam.type = mujoco.mjtCamera.mjCAMERA_FREE; cam.lookat[:] = [ancho / 2 - izq, 0, ALTO / 2 - .1]; cam.distance, cam.elevation, cam.azimuth = 30, 0, 90
    COL = ((.93, .45, .14), (.25, .55, .98)); fb, fs = R.font(21), R.font(18); px = lambda x: int((x + izq) * esc); py = lambda z: int(CAB + ph - (z + .1) * esc)  # noqa: E731
    w = imageio.get_writer(str(a.out), fps=a.fps, codec="libx264", quality=7, macro_block_size=8, output_params=["-movflags", "+faststart"]); n = int(math.ceil(fin / a.speed * a.fps)) + int(1.5 * a.fps)
    for f in range(n):
        t = min(f * a.speed / a.fps, fin); S = []
        for l, ds, x in zip(lados, dat, X):
            s = []
            for tr, d, v in zip(l, ds, x):
                i = min(int(round(t / dt)), len(tr["Q"]) - 1); d.qpos[:] = tr["Q"][i, :m.nq]; d.qpos[0] = v[i]; mujoco.mj_kinematics(m, d); s.append((i == len(tr["Q"]) - 1 and len(tr["Q"]) < 1000, float(v[i])))
            S.append(s)
        rend.update_scene(dat[0][0], camera=cam, scene_option=opt); sc = rend.scene; sc.flags[mujoco.mjtRndFlag.mjRND_SKYBOX] = 0; ran = [(0, 0, 0, sc.ngeom)]
        for j, ds in enumerate(dat):
            for i, d in enumerate(ds):
                if i or j: p = sc.ngeom; mujoco.mjv_addGeoms(m, d, opt, pert, dyn, sc); ran.append((j, i, p, sc.ngeom))
        for j, i, p, q in ran:
            for e in range(p, q):
                ge = sc.geoms[e]
                if ge.category != dyn: ge.rgba[3] = 0; continue
                ge.size[:2] *= 1.7; ge.pos[1] += j * .6; ge.pos[2] += (9 - i) * PISTA; ge.rgba[:] = (*COL[j], 1); ge.matid, ge.emission, ge.specular = -1, .3, .1     # sin la textura marrón de la librería, que ensucia el azul
                if S[j][i][0]: ge.rgba[:] = R.blend(ge.rgba, (.08, .13, .24), .55)
        foto = rend.render().copy(); foto[foto.sum(2) == 0] = (20, 33, 61); img = Image.new("RGB", (W, H), (20, 33, 61)); img.paste(Image.fromarray(foto), (0, CAB)); g = ImageDraw.Draw(img)
        for i in range(10): g.line([(px(-.6), py(i * PISTA) + 1), (W - 10, py(i * PISTA) + 1)], fill=(84, 99, 130), width=1)
        for v in range(0, int(ancho - izq) + 1, 5): g.line([(px(v), CAB), (px(v), H - 32)], fill=(52, 66, 98), width=1); g.text((px(v) - g.textlength(f"{v} m", font=fs) / 2, H - 28), f"{v} m", font=fs, fill=(214, 222, 235))
        for j, (s, b) in enumerate(zip(S, ("fija", a.brazo))):
            y = 12 + 38 * j; g.rectangle([14, y + 4, 30, y + 20], fill=tuple(int(255 * c) for c in COL[j])); g.text((42, y), NOM.get(b, b), font=fb, fill=(255, 255, 255)); txt = f"en pie {sum(not r[0] for r in s)} de 10   ·   avance promedio {np.mean([r[1] for r in s]):4.1f} m"; g.text((W - 14 - g.textlength(txt, font=fs), y + 2), txt, font=fs, fill=(214, 222, 235))
        g.text((640, 14), f"{nombre}, segundo {t:.1f}", font=fs, fill=(214, 222, 235)); w.append_data(np.asarray(img))
        if f == int(n * .7): img.save(a.out.with_suffix(".png"))
    w.close(); print(a.out, n, "cuadros", flush=True)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("robot", choices=ENV); a.add_argument("brazo"); a.add_argument("out", type=pathlib.Path)
    a.add_argument("--speed", type=float, default=1.); a.add_argument("--segundos", type=float, default=0.); a.add_argument("--bin", default="build/neat_snn_R13"); a.add_argument("--fps", type=int, default=30); a = a.parse_args(); os.chdir(R.ROOT)
    env, nombre, u, k = ENV[a.robot]; M = open(f"data/rates/azar100_{a.robot}_peores10.txt").read().split(); lados = []; elegidas = []
    for b in ("fija", a.brazo):
        D = []
        for m in M:
            L = sorted((examen(d), d) for d in glob.glob(f"runs_cluster/AR_P10*_{a.robot}_{a.robot}/{env}/{m}__{b}/s*") if os.path.exists(d + "/generalization.txt")); assert L, (m, b); D.append(L[len(L) // 2])
        with ThreadPoolExecutor(8) as P: lados.append(list(P.map(lambda x: traza(x[1], a.bin), D)))
        elegidas += [(b, m, f"{x / k:.1f} {u}", d) for m, (x, d) in zip(M, D)]; print(NOM.get(b, b), "examen medio de las elegidas:", round(sum(x for x, _ in D) / 10 / k, 1), u, flush=True)
    a.out.parent.mkdir(parents=True, exist_ok=True); json.dump(elegidas, open(a.out.with_suffix(".json"), "w"), ensure_ascii=False, indent=0)
    if a.robot != "idp": carrera(a, nombre, lados, lados[0][0]["model"]); os._exit(0)
    W, H, CAB = 1280, 720, 84; pw, ph = W // 2, H - CAB; xml = lados[0][0]["model"]; m = R.prepare_model(xml, pw, ph); m.vis.global_.fovy = 30.; rend = mujoco.Renderer(m, ph, pw); dt = float(lados[0][0]["dt"]); tope = max(len(t["Q"]) for l in lados for t in l); fin = a.segundos or tope * dt
    dat = [[mujoco.MjData(m) for _ in l] for l in lados]; opt, pert, dyn = mujoco.MjvOption(), mujoco.MjvPerturb(), int(mujoco.mjtCatBit.mjCAT_DYNAMIC); est = int(mujoco.mjtCatBit.mjCAT_STATIC); d0, z, _, az, sep = R.CAM[xml]; cam = mujoco.MjvCamera(); cam.type = mujoco.mjtCamera.mjCAMERA_FREE; fijo = "pendulum" in xml; centro = None
    fb, fs = R.font(21), R.font(18); a.out.parent.mkdir(parents=True, exist_ok=True); w = imageio.get_writer(str(a.out), fps=a.fps, codec="libx264", quality=7, macro_block_size=8, output_params=["-movflags", "+faststart"]); n = int(math.ceil(fin / a.speed * a.fps)) + int(1.5 * a.fps); x0 = None
    for f in range(n):
        t = min(f * a.speed / a.fps, fin); S = []
        for l, ds in zip(lados, dat):
            s = []
            for tr, d in zip(l, ds):
                i = min(int(round(t / dt)), len(tr["Q"]) - 1); d.qpos[:] = tr["Q"][i, :m.nq]; mujoco.mj_kinematics(m, d); s.append((i == len(tr["Q"]) - 1 and len(tr["Q"]) < 1000, float(d.xpos[1][0]), i * dt))
            S.append(s)
        if x0 is None: x0 = [[r[1] for r in s] for s in S]
        look = 0. if fijo else float(np.median([r[1] for r in S[1]])); centro = look if centro is None else .9 * centro + .1 * look; cam.lookat[:], cam.distance, cam.elevation, cam.azimuth = ([0, 0, .55], 14.6, 0, 90) if fijo else ([centro, 0, z], d0 + 1.15 * 9 * sep, -20, az + 35)
        img = Image.new("RGB", (W, H), (20, 33, 61)); g = ImageDraw.Draw(img)
        for j, (s, ds) in enumerate(zip(S, dat)):
            for q in range(m.nlight):
                if m.light_bodyid[q] == 0: ds[0].light_xpos[q][:2] = np.array([centro, 0]) + m.light_pos[q][:2]
            rend.update_scene(ds[0], camera=cam, scene_option=opt); sc = rend.scene; ran = [(0, sc.ngeom)]
            for d in ds[1:]: p = sc.ngeom; mujoco.mjv_addGeoms(m, d, opt, pert, dyn | (est if fijo else 0), sc); ran.append((p, sc.ngeom))
            for i, (p, q) in enumerate(ran):
                for e in range(p, q):
                    ge = sc.geoms[e]
                    if fijo:                                             # péndulo: 2 columnas y 5 filas vistas de frente, cada uno con su riel y sin piso
                        if ge.type == mujoco.mjtGeom.mjGEOM_PLANE: ge.rgba[3] = 0; continue
                        ge.pos[0] += (i % 2 - .5) * 3.6; ge.pos[2] += (2 - i // 2) * 1.5
                        if ge.category != dyn: ge.rgba[:] = (.55, .6, .7, 1); continue
                    if ge.category != dyn: continue
                    if not fijo: ge.pos[1] += (i - 4.5) * sep
                    ge.rgba[:] = R.blend(ge.rgba, (.45, .45, .45), .85) if s[i][0] else R.blend(ge.rgba, ((.93, .45, .14), (.25, .55, .98))[j], .85)
            foto = rend.render()
            if fijo: foto = foto.copy(); foto[foto.sum(2) == 0] = (20, 33, 61)
            img.paste(Image.fromarray(foto), (j * pw, CAB)); pie = sum(not r[0] for r in s); g.text((j * pw + 14, 12), NOM.get(("fija", a.brazo)[j], a.brazo), font=fb, fill=(255, 255, 255))
            g.text((j * pw + 14, 46), f"siguen en pie {pie} de 10" + ("" if fijo else f"   ·   avance promedio {np.mean([r[1] - o for r, o in zip(s, x0[j])]):.1f} m"), font=fs, fill=(214, 222, 235))
            txt = f"{nombre}, segundo {t:4.1f}"; g.text(((j + 1) * pw - 14 - g.textlength(txt, font=fs), 46), txt, font=fs, fill=(214, 222, 235))
        g.line([(pw, 0), (pw, H)], fill=(255, 255, 255), width=2); w.append_data(np.asarray(img))
        if f == int(n * .5): img.save(a.out.with_suffix(".png"))
    w.close(); print(a.out, n, "cuadros", flush=True); os._exit(0)


if __name__ == "__main__": main()
