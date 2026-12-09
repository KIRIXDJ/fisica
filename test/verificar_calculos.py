#!/usr/bin/env python3
"""Comprueba los cálculos de index.html contra una referencia independiente en Python.

Uso:  python3 test/verificar_calculos.py
Necesita un Chromium/Chrome headless (variable CHROMIUM para indicar la ruta).
"""
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import tempfile

SRC = pathlib.Path(__file__).resolve().parent.parent / "index.html"
G = 9.81
CHROMIUM = os.environ.get("CHROMIUM") or shutil.which("chromium") or shutil.which("google-chrome")

if not CHROMIUM:
    raise SystemExit("No encuentro Chromium. Define CHROMIUM=/ruta/al/chromium")
if not SRC.exists():
    raise SystemExit(f"No encuentro {SRC}")


def r2(x):
    return round(x, 2)


# ---------------------------------------------------------------- referencia
def vectores(f1, a1, d1, f2, a2, d2):
    f1x = f1 * math.cos(math.radians(a1))
    f1y = d1 * f1 * math.sin(math.radians(a1))
    f2x = f2 * math.cos(math.radians(a2))
    f2y = d2 * f2 * math.sin(math.radians(a2))
    rx, ry = f1x + f2x, f1y + f2y
    return [math.hypot(rx, ry), math.degrees(math.atan2(ry, rx))]


def cables(w, a, b):
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    cb, sb = math.cos(math.radians(b)), math.sin(math.radians(b))
    ratio = ca / cb
    tca = w / (sa + ratio * sb)
    return [tca, ratio * tca]


def dcl(m, th, fext, ftype, alpha, mu):
    w = m * G
    wx, wy = w * math.sin(math.radians(th)), w * math.cos(math.radians(th))
    fperp = fpara = 0.0
    if fext > 0 and ftype != "none":
        if ftype == "down":
            fperp, fpara = fext * math.cos(math.radians(th)), -fext * math.sin(math.radians(th))
        elif ftype == "up":
            fperp, fpara = -fext * math.cos(math.radians(th)), fext * math.sin(math.radians(th))
        elif ftype == "pull_angle":
            fperp, fpara = -fext * math.sin(math.radians(alpha)), fext * math.cos(math.radians(alpha))
        elif ftype == "push_angle":
            fperp, fpara = fext * math.sin(math.radians(alpha)), fext * math.cos(math.radians(alpha))
        elif ftype == "parallel_up":
            fpara = fext
    n = max(0.0, wy + fperp)
    fk = mu * n
    drive = fpara - wx
    if drive > fk:
        fnet = drive - fk
    elif wx - fpara > fk:
        fnet = (wx - fpara) - fk
    else:
        fnet = 0.0
    a = fnet / m if m > 0 else 0.0
    return [w, n, a]


def encuentro(d, va, ha, vb, hb):
    t0a = int(ha[:2]) + int(ha[3:]) / 60
    t0b = int(hb[:2]) + int(hb[3:]) / 60
    delta = t0b - t0a
    ta = (d + vb * delta) / (va + vb)
    return [ta, t0a + ta, va * ta]


def caida(h, t_eval, vi=0.0):
    t = (-vi + math.sqrt(vi * vi + 2 * G * h)) / G
    return [t, vi + G * t, max(0.0, h - (vi * t_eval + 0.5 * G * t_eval**2))]


# ------------------------------------------------------------------- casos
CASES = []


def case(name, fn, inputs, out, expected):
    CASES.append({"name": name, "fn": fn, "inputs": inputs, "out": out, "exp": expected})


case("vectores 50@25 + 35@-15", "calcVectores",
     {"vec-f1": 50, "vec-a1": 25, "vec-dir1": "1", "vec-f2": 35, "vec-a2": 15, "vec-dir2": "-1"},
     "res-vectores", vectores(50, 25, 1, 35, 15, -1))

case("vectores 0@0 + 0@0 (degenerado)", "calcVectores",
     {"vec-f1": 0, "vec-a1": 0, "vec-dir1": "1", "vec-f2": 0, "vec-a2": 0, "vec-dir2": "1"},
     "res-vectores", [0.0, 0.0])

case("vectores 100@90 (vertical puro)", "calcVectores",
     {"vec-f1": 100, "vec-a1": 90, "vec-dir1": "1", "vec-f2": 0, "vec-a2": 0, "vec-dir2": "1"},
     "res-vectores", vectores(100, 90, 1, 0, 0, 1))

case("vectores 30@200 + 40@110", "calcVectores",
     {"vec-f1": 30, "vec-a1": 200, "vec-dir1": "1", "vec-f2": 40, "vec-a2": 110, "vec-dir2": "1"},
     "res-vectores", vectores(30, 200, 1, 40, 110, 1))

case("cables 500 N, 45/35", "calcCables",
     {"cab-w": 500, "cab-a": 45, "cab-b": 35}, "res-cables", cables(500, 45, 35))

case("cables 800 N, 60/30", "calcCables",
     {"cab-w": 800, "cab-a": 60, "cab-b": 30}, "res-cables", cables(800, 60, 30))

case("DCL 10 kg, 20 grados, sin friccion", "calcDCL",
     {"dcl-m": 10, "dcl-theta": 20, "dcl-fext": 0, "dcl-ftype": "none", "dcl-alpha": 0, "dcl-mu": 0},
     "res-dcl", dcl(10, 20, 0, "none", 0, 0))

case("DCL 12 kg horizontal, empuje vertical 30 N", "calcDCL",
     {"dcl-m": 12, "dcl-theta": 0, "dcl-fext": 30, "dcl-ftype": "down", "dcl-alpha": 0, "dcl-mu": 0},
     "res-dcl", dcl(12, 0, 30, "down", 0, 0))

case("DCL 10 kg horizontal, tiron 50 N a 37 gr, mu 0.2", "calcDCL",
     {"dcl-m": 10, "dcl-theta": 0, "dcl-fext": 50, "dcl-ftype": "pull_angle", "dcl-alpha": 37, "dcl-mu": 0.2},
     "res-dcl", dcl(10, 0, 50, "pull_angle", 37, 0.2))

case("DCL 10 kg, rampa 30 gr, vertical abajo 50 N", "calcDCL",
     {"dcl-m": 10, "dcl-theta": 30, "dcl-fext": 50, "dcl-ftype": "down", "dcl-alpha": 0, "dcl-mu": 0.1},
     "res-dcl", dcl(10, 30, 50, "down", 0, 0.1))

case("DCL 10 kg, rampa 30 gr, vertical arriba 50 N", "calcDCL",
     {"dcl-m": 10, "dcl-theta": 30, "dcl-fext": 50, "dcl-ftype": "up", "dcl-alpha": 0, "dcl-mu": 0.1},
     "res-dcl", dcl(10, 30, 50, "up", 0, 0.1))

case("DCL 10 kg horizontal, paralela 40 N, mu 0.3", "calcDCL",
     {"dcl-m": 10, "dcl-theta": 0, "dcl-fext": 40, "dcl-ftype": "parallel_up", "dcl-alpha": 0, "dcl-mu": 0.3},
     "res-dcl", dcl(10, 0, 40, "parallel_up", 0, 0.3))

case("MRU 15 m/s, 2 min", "calcMRU",
     {"mru-target": "d", "mru-d": 0, "mru-v": 15, "mru-t": 2, "mru-tunit": "min"},
     "res-mru", [1800])

case("MRU 450 m en 3 min", "calcMRU",
     {"mru-target": "v", "mru-d": 450, "mru-v": 0, "mru-t": 3, "mru-tunit": "min"},
     "res-mru", [2.5])

case("MRU t: 600 m a 12 m/s", "calcMRU",
     {"mru-target": "t", "mru-d": 600, "mru-v": 12, "mru-t": 0, "mru-tunit": "s"},
     "res-mru", [50.0])

case("encuentro 400 km, 80/100, 08:00/08:30", "calcEncuentro",
     {"enc-dist": 400, "enc-va": 80, "enc-ha": "08:00", "enc-vb": 100, "enc-hb": "08:30"},
     "res-encuentro", encuentro(400, 80, "08:00", 100, "08:30"))

case("encuentro 300 km, 60/90, 07:00/07:00", "calcEncuentro",
     {"enc-dist": 300, "enc-va": 60, "enc-ha": "07:00", "enc-vb": 90, "enc-hb": "07:00"},
     "res-encuentro", encuentro(300, 60, "07:00", 90, "07:00"))

case("encuentro 400 km, B sale 30 min ANTES", "calcEncuentro",
     {"enc-dist": 400, "enc-va": 80, "enc-ha": "09:00", "enc-vb": 100, "enc-hb": "08:30"},
     "res-encuentro", encuentro(400, 80, "09:00", 100, "08:30"))

case("MRUA 5 m/s, 2.5 m/s2, 8 s", "calcMRUA",
     {"mrua-mode": "acel_t", "mrua-vi": 5, "mrua-vunit": "ms", "mrua-a": 2.5, "mrua-t": 8},
     "res-mrua", [25.0, 120.0])

case("frenado 72 km/h, 3.5 m/s2", "calcMRUA",
     {"mrua-mode": "frenado", "mrua-vi": 72, "mrua-vunit": "kmh", "mrua-a": 3.5, "mrua-t": 0},
     "res-mrua", [20 / 3.5, 400 / 7])

case("caida libre 45 m, t=2 s", "calcMRUA",
     {"mrua-mode": "caida", "mrua-vi": 0, "mrua-vunit": "ms", "mrua-h": 45, "mrua-teval": 2},
     "res-mrua", caida(45, 2))

case("caida con vi=5 m/s desde 45 m", "calcMRUA",
     {"mrua-mode": "caida", "mrua-vi": 5, "mrua-vunit": "ms", "mrua-h": 45, "mrua-teval": 1},
     "res-mrua", caida(45, 1, 5))

case("persecucion 90 km/h, 3 m/s2", "calcPersecucion",
     {"pers-v": 90, "pers-vunit": "kmh", "pers-a": 3},
     "res-persecucion", [2 * 25 / 3, 25 * (2 * 25 / 3), 3 * (2 * 25 / 3)])

case("trabajo 60 N, 15 m, 10 s", "calcTrabajo",
     {"trab-mode": "fuerza", "trab-f": 60, "trab-theta": 0, "trab-d": 15, "trab-t": 10},
     "res-trabajo", [900.0, 90.0])

case("trabajo 60 N a 30 gr, 15 m, 10 s", "calcTrabajo",
     {"trab-mode": "fuerza", "trab-f": 60, "trab-theta": 30, "trab-d": 15, "trab-t": 10},
     "res-trabajo", [60 * 15 * math.cos(math.radians(30)), 60 * 15 * math.cos(math.radians(30)) / 10])

case("trabajo elevar 20 kg a 5 m en 10 s", "calcTrabajo",
     {"trab-mode": "altura", "trab-m": 20, "trab-h": 5, "trab-t": 10},
     "res-trabajo", [20 * G * 5, 20 * G * 5 / 10])


# ------------------------------------------------------------------- probe
def build_probe():
    src = SRC.read_text(encoding="utf-8")
    probe = """
<script>
(function () {
  const cases = %s;
  const out = [];
  for (const c of cases) {
    for (const [id, val] of Object.entries(c.inputs)) {
      const el = document.getElementById(id);
      if (!el) { out.push({name: c.name, error: 'falta ' + id}); continue; }
      el.value = val;
    }
    try { window[c.fn](); } catch (e) { out.push({name: c.name, error: String(e)}); continue; }
    const box = document.getElementById(c.out);
    const nums = [...box.querySelectorAll('.num')].map(n => n.textContent.trim());
    out.push({name: c.name, nums});
  }
  const pre = document.createElement('pre');
  pre.id = 'VERIFY';
  pre.textContent = JSON.stringify(out);
  document.body.appendChild(pre);
})();
</script>
""" % json.dumps(CASES, ensure_ascii=False)
    path = pathlib.Path(tempfile.gettempdir()) / "fisica_probe.html"
    path.write_text(src.replace("</body>", probe + "</body>"), encoding="utf-8")
    return path


def run():
    path = build_probe()
    dom = subprocess.run(
        [CHROMIUM, "--headless=new", "--no-sandbox", "--disable-gpu",
         "--virtual-time-budget=8000", "--dump-dom", path.as_uri()],
        capture_output=True, text=True, timeout=120).stdout
    m = re.search(r'<pre id="VERIFY">(.*?)</pre>', dom, re.S)
    if not m:
        raise SystemExit("no se pudo leer el resultado del probe")
    return json.loads(m.group(1))


NUM = re.compile(r"-?\d+(?:\.\d+)?")


def numbers(texts):
    vals = []
    for t in texts:
        t = t.replace("−", "-").strip()
        clock = re.match(r"^(\d{1,2}):(\d{2})\s*(a\.\s?m\.|p\.\s?m\.)?$", t)
        if clock:
            hh = int(clock.group(1)) % 12
            if clock.group(3) and clock.group(3).startswith("p"):
                hh += 12
            vals.append(hh + int(clock.group(2)) / 60)
            continue
        found = NUM.findall(t)
        if found:
            vals.append(float(found[0]))
    return vals


def main():
    results = run()
    bad = 0
    for c, r in zip(CASES, results):
        if "error" in r:
            print(f"ERROR  {c['name']}: {r['error']}")
            bad += 1
            continue
        got = numbers(r["nums"])
        exp = c["exp"]
        if len(got) < len(exp):
            print(f"FALTA  {c['name']}: esperaba {len(exp)} valores, obtuve {got}")
            bad += 1
            continue
        diffs = [(g, e) for g, e in zip(got, exp) if abs(g - round(e, 2)) > 0.02]
        if diffs:
            bad += 1
            print(f"FALLA  {c['name']}")
            print(f"       pagina: {got[:len(exp)]}")
            print(f"       deberia: {[round(e, 2) for e in exp]}")
        else:
            print(f"ok     {c['name']}  -> {got[:len(exp)]}")
    print(f"\n{len(CASES) - bad}/{len(CASES)} casos correctos")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
