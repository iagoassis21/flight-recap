"""Gera o vídeo da retrospectiva a partir de um arquivo de voos.

  python gerar.py                       vídeo completo, usando voos.json
  python gerar.py meus.json -o meu.mp4  outro arquivo de voos
  python gerar.py --previa              um quadro por trecho, para conferir antes
  python gerar.py --ponto rio           mostra um ponto turístico
"""
import argparse, os, shutil, subprocess, sys
from multiprocessing import Process
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "src")]

import cv2
import numpy as np


def achar_ffmpeg():
    if shutil.which("ffmpeg"):
        return "ffmpeg"
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit("Instale o ffmpeg ou rode: pip install imageio-ffmpeg")


def mostrar_ponto(nome):
    """Salva ponto.jpg com um ponto turístico visto de quatro lados."""
    from pontos import PONTOS, desenhar

    if nome not in PONTOS:
        raise SystemExit("Pontos disponíveis: " + ", ".join(PONTOS))
    ims = []
    for t in (0, .5, 1, 3.5):
        im = np.full((560, 480, 4), (70, 95, 95, 255), np.uint8)
        desenhar(im, 230, 460, nome, 1.6, t, 26)
        ims.append(im[:, :, :3])
    cv2.imwrite("ponto.jpg", np.hstack(ims))
    print("salvo em ponto.jpg")


def parte(voos, a, b, saida):
    from desenho import H, W, Desenho
    from roteiro import FPS, Roteiro

    d = Desenho(Roteiro(voos))
    ff = subprocess.Popen([achar_ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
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
    ap.add_argument("--ponto", metavar="NOME", help="salva ponto.jpg com um ponto turístico, para conferir o modelo")
    ap.add_argument("--processos", type=int, default=os.cpu_count() or 2)
    o = ap.parse_args()
    if o.ponto:
        return mostrar_ponto(o.ponto)

    import preparar
    preparar.main()
    from desenho import Desenho, preparar as preparar_regioes
    from roteiro import FPS, Roteiro

    rot = Roteiro(o.voos)
    preparar_regioes(rot)
    print(f"{len(rot.trechos)} trechos, {rot.km:,.0f} km, {rot.n / FPS:.0f} segundos".replace(",", "."))
    if rot.sem_cores:
        print("Sem cores definidas, o avião sai branco: " + ", ".join(rot.sem_cores) + ". Informe no campo companhias.")
    if o.previa:
        d = Desenho(rot)
        ims = [cv2.resize(d.quadro(i)[:, :, :3], (360, 640), interpolation=cv2.INTER_AREA)
               for i in [0] + [(t["f0"] + t["f1"]) // 2 for t in rot.trechos] + [rot.n - 1]]
        ims += [np.zeros_like(ims[0])] * (-len(ims) % 5)
        cv2.imwrite("previa.jpg", np.vstack([np.hstack(ims[k:k + 5]) for k in range(0, len(ims), 5)]))
        print("salvo em previa.jpg")
        return

    pasta = RAIZ / "build"
    pasta.mkdir(exist_ok=True)
    n = max(1, min(o.processos, rot.n // 30))
    cortes = [rot.n * k // n for k in range(n + 1)]
    ps = [Process(target=parte, args=(o.voos, cortes[k], cortes[k + 1], pasta / f"parte{k}.mp4")) for k in range(n)]
    [p.start() for p in ps]
    [p.join() for p in ps]
    if any(p.exitcode for p in ps):
        raise SystemExit("Uma parte do vídeo falhou.")
    (pasta / "partes.txt").write_text("".join(f"file 'parte{k}.mp4'\n" for k in range(n)))
    subprocess.run([achar_ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(pasta / "partes.txt"),
                    "-c", "copy", "-movflags", "+faststart", o.saida], check=True)
    print("\rsalvo em", o.saida)


if __name__ == "__main__":
    main()
