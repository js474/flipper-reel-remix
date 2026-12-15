"""Eigenständigkeit + Hochauflösung für jede Trial-Variante.

Instagram meldete "zu ähnlicher Inhalt". Darum bekommt jede Variante einen eigenen, deutlich
anderen Bild- und Tonabdruck (aus einem Seed abgeleitet, reproduzierbar):
  - Bildausschnitt: Zoom 8 bis 16 %, versetzter Ausschnitt, Drehung 0,6 bis 1,4 Grad
    oder (etwa jede dritte Variante) Rahmen-Layout: Video auf 86 bis 92 % über unscharfem Hintergrund
  - Farbe: Kontrast, Helligkeit, Sättigung, Gamma, Farbton, Filmkorn
  - Tempo 0,95 bis 1,05 und Tonhöhe plus/minus 2 bis 4 % (unabhängig voneinander), leichte Klang-EQ
  - neue Kodierung ohne Metadaten
Ausgabe je Variante:
  <name>.mp4     1920 x 3412, 16 Mbit/s (maximale Breite, die die Instagram-API annimmt; echtes 4K 2160 x 3840 lehnt sie ab)
  <name>_sd.mp4  1080 x 1920, gleicher Abdruck, nur mit job "sizes": ["hq","sd"] (Ersatz, falls Metricool die große Datei ablehnt)

Aufruf eigenständig: python uniq.py finish.json out/
finish.json: {"run": "...", "sizes": ["hq"], "items": [{"src": "<URL oder Pfad>", "name": "<Dateiname ohne .mp4>", "seed": "<Text>"}]}
"""
import hashlib, json, os, random, subprocess, sys, urllib.request

HQ = (1920, 3412)
SD = (1080, 1920)
FPS = 30


def _run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(" ".join(cmd[:5]) + " ...\n" + r.stderr[-1500:])
    return r.stdout


def _dur(path):
    return float(_run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).strip())


def params(seed):
    r = random.Random(int(hashlib.sha256(str(seed).encode()).hexdigest()[:12], 16))
    p = {
        "framed": r.random() < 0.34,
        "zoom": r.uniform(1.08, 1.16),
        "ox": r.uniform(-1, 1), "oy": r.uniform(-1, 1),
        "rot": r.choice([-1, 1]) * r.uniform(0.6, 1.4),
        "inner": r.uniform(0.86, 0.92),
        "dy": r.uniform(-0.04, 0.04),
        "contrast": r.uniform(1.02, 1.10),
        "bright": r.uniform(-0.03, 0.04),
        "sat": r.choice([r.uniform(0.90, 0.97), r.uniform(1.04, 1.16)]),
        "gamma": r.uniform(0.94, 1.06),
        "hue": r.choice([-1, 1]) * r.uniform(2, 6),
        "grain": r.randint(3, 8),
        "speed": r.choice([r.uniform(0.95, 0.98), r.uniform(1.02, 1.05)]),
        "pitch": r.choice([r.uniform(0.96, 0.98), r.uniform(1.02, 1.04)]),
        "eqf": r.choice([250, 1200, 3500]),
        "eqg": r.choice([-2.5, -1.5, 1.5, 2.5]),
    }
    return p


def vfilter(p, W, H):
    look = (f"eq=contrast={p['contrast']:.3f}:brightness={p['bright']:.3f}:saturation={p['sat']:.3f}:gamma={p['gamma']:.3f},"
            f"hue=h={p['hue']:.2f},noise=alls={p['grain']}:allf=t,setpts=PTS/{p['speed']:.4f},fps={FPS}")
    if p["framed"]:
        iw, ih = int(W * p["inner"]) // 2 * 2, int(H * p["inner"]) // 2 * 2
        y = f"(H-h)/2+{int(p['dy'] * H)}"
        return (f"[0:v]scale={W}:{H}:flags=lanczos,split[a][b];"
                f"[b]scale={W // 8}:{H // 8},boxblur=6:2,scale={W}:{H},eq=brightness=-0.14:saturation=0.8[bg];"
                f"[a]scale={iw}:{ih}:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:{y},{look},format=yuv420p[vo]")
    z = p["zoom"]
    zw, zh = int(W * z) // 2 * 2, int(H * z) // 2 * 2
    mx, my = (zw - W * 1.04) / 2, (zh - H * 1.02) / 2
    x = int((zw - W) / 2 + p["ox"] * mx * 0.8)
    y = int((zh - H) / 2 + p["oy"] * my * 0.8)
    return (f"[0:v]scale={zw}:{zh}:flags=lanczos,rotate={p['rot']:.3f}*PI/180:ow=iw:oh=ih,"
            f"crop={W}:{H}:{x}:{y},{look},format=yuv420p[vo]")


def afilter(p):
    tempo = p["speed"] / p["pitch"]
    return (f"[0:a]asetrate=44100*{p['pitch']:.4f},aresample=44100,atempo={tempo:.4f},"
            f"equalizer=f={p['eqf']}:t=q:w=1.2:g={p['eqg']},aformat=sample_fmts=fltp:channel_layouts=stereo[ao]")


OUT = {"hq": ("", HQ, ["-b:v", "16M", "-maxrate", "20M", "-bufsize", "40M"]),
       "sd": ("_sd", SD, ["-b:v", "8M", "-maxrate", "10M", "-bufsize", "20M"])}


def make(src, out_dir, name, seed, sizes=("hq",)):
    """Erzeugt <name>.mp4 (hq, 1920x3412) und auf Wunsch <name>_sd.mp4 (1080x1920). Gibt Infos zurück."""
    p = params(seed)
    res = {"seed": str(seed), "framed": p["framed"], "speed": round(p["speed"], 3)}
    for key in sizes:
        suffix, (W, H), rate = OUT[key]
        dst = os.path.join(out_dir, f"{name}{suffix}.mp4")
        _run(["ffmpeg", "-y", "-v", "error", "-i", src, "-filter_complex", vfilter(p, W, H) + ";" + afilter(p),
              "-map", "[vo]", "-map", "[ao]", "-map_metadata", "-1", "-c:v", "libx264", "-preset", "veryfast",
              "-profile:v", "high", "-pix_fmt", "yuv420p", *rate, "-g", "60", "-c:a", "aac", "-b:a", "192k",
              "-ar", "44100", "-movflags", "+faststart", dst])
        info = json.loads(_run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration,size",
                                "-of", "json", dst]))
        v = next(s for s in info["streams"] if s["codec_type"] == "video")
        size = int(info["format"]["size"])
        if (v["width"], v["height"]) != (W, H) or size > 290 * 1024 * 1024:
            raise RuntimeError(f"{dst}: {v['width']}x{v['height']}, {size} Bytes")
        res[key] = {"file": os.path.basename(dst), "size": size,
                                            "duration": round(float(info["format"]["duration"]), 2)}
    return res


def finish(job_path, out_dir):
    job = json.load(open(job_path))
    os.makedirs(out_dir, exist_ok=True)
    manifest = {"run": job.get("run"), "items": []}
    for it in job["items"]:
        e = {"name": it["name"]}
        try:
            src = it["src"]
            if src.startswith("http"):
                local = os.path.join(out_dir, "_src.mp4")
                urllib.request.urlretrieve(src, local)
                src = local
            e.update(make(src, out_dir, it["name"], it.get("seed", it["name"]), tuple(job.get("sizes", ["hq"]))))
        except Exception as ex:
            e["error"] = str(ex)[:600]
        manifest["items"].append(e)
    if os.path.exists(os.path.join(out_dir, "_src.mp4")):
        os.remove(os.path.join(out_dir, "_src.mp4"))
    json.dump(manifest, open(os.path.join(out_dir, "manifest.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(manifest, indent=1, ensure_ascii=False))
    if not any("hq" in e for e in manifest["items"]):
        sys.exit("Keine Datei fertig")


if __name__ == "__main__":
    finish(sys.argv[1], sys.argv[2])
