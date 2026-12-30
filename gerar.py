"""Gera o vídeo da retrospectiva a partir de um arquivo de voos.

  python gerar.py                       vídeo completo, usando voos.json
  python gerar.py meus.json -o meu.mp4  outro arquivo de voos
  python gerar.py --previa              um quadro por voo, para conferir antes
"""
import argparse, os, subprocess, sys, urllib.request
from multiprocessing import Process
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "src")]

import cv2
import numpy as np


def bandeiras(rot):
    pasta = RAIZ / "dados" / "bandeiras"
    pasta.mkdir(exist_ok=True)
    for pais in {a["pais"] for a in rot.aero.values()}:
        if not (pasta / f"{pais}.png").exists():
            url = f"https://raw.githubusercontent.com/googlefonts/noto-emoji/main/third_party/region-flags/png/{pais}.png"
            with urllib.request.urlopen(url, timeout=60) as r:
                (pasta / f"{pais}.png").write_bytes(r.read())


def parte(voos, a, b, saida):
    from desenho import H, W, Desenho
    from roteiro import FPS, Roteiro

    d = Desenho(Roteiro(voos))
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264",
        "-crf", "18", "-maxrate", "16M", "-bufsize", "32M", "-preset", "veryfast", "-threads", "1", "-colorspace", "bt709",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", str(saida)], stdin=subprocess.PIPE)
    for i in range(a, b):
        ff.stdin.write(cv2.cvtColor(d.quadro(i), cv2.COLOR_BGRA2RGB).tobytes())
        if a == 0 and i % 30 == 0:
            print(f"\r{100 * i // b}%", end="", flush=True)
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("O ffmpeg falhou.")


def main():
    ap = argparse.ArgumentParser(description="Gera a retrospectiva de voos em vídeo.")
    ap.add_argument("voos", nargs="?", default=str(RAIZ / "voos.json"))
    ap.add_argument("-o", "--saida", default="retrospectiva.mp4")
    ap.add_argument("--previa", action="store_true", help="salva previa.jpg em vez do vídeo")
    ap.add_argument("--processos", type=int, default=os.cpu_count() or 2)
    o = ap.parse_args()
    if not (RAIZ / "dados" / "mundo5.npy").exists():
        raise SystemExit("Rode antes: python baixar_dados.py")

    from desenho import Desenho, preparar
    from roteiro import FPS, Roteiro

    rot = Roteiro(o.voos)
    bandeiras(rot)
    preparar(rot)
    print(f"{len(rot.trechos)} voos, {rot.km:,.0f} km, {rot.n / FPS:.0f} segundos".replace(",", "."))
    if o.previa:
        d = Desenho(rot)
        ims = [cv2.resize(d.quadro(i)[:, :, :3], (360, 640), interpolation=cv2.INTER_AREA)
               for i in [0] + [(t["f0"] + t["f1"]) // 2 for t in rot.trechos] + [rot.n - 1]]
        ims += [np.zeros_like(ims[0])] * (-len(ims) % 5)
        cv2.imwrite("previa.jpg", np.vstack([np.hstack(ims[k:k + 5]) for k in range(0, len(ims), 5)]))
        print("salvo em previa.jpg")
        return

    pasta = RAIZ / "build"
    n = max(1, min(o.processos, rot.n // 30))
    cortes = [rot.n * k // n for k in range(n + 1)]
    ps = [Process(target=parte, args=(o.voos, cortes[k], cortes[k + 1], pasta / f"parte{k}.mp4")) for k in range(n)]
    [p.start() for p in ps]
    [p.join() for p in ps]
    if any(p.exitcode for p in ps):
        raise SystemExit("Uma parte do vídeo falhou.")
    (pasta / "partes.txt").write_text("".join(f"file 'parte{k}.mp4'\n" for k in range(n)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(pasta / "partes.txt"),
                    "-c", "copy", "-movflags", "+faststart", o.saida], check=True)
    print("\rsalvo em", o.saida)


if __name__ == "__main__":
    main()
