"""Monta o globo a partir dos arquivos da pasta mapas (ocupa cerca de 700 MB em disco; só roda uma vez).

O gerar.py chama este arquivo sozinho quando precisa. Não usa a internet.
"""
import math
from pathlib import Path

import cv2
import numpy as np

MAPAS = Path(__file__).parent / "mapas"
DADOS = Path(__file__).parent / "dados"


def tiles(zoom, x0, x1, y0, y1):
    """Junta os tiles de um retângulo em uma imagem só (projeção Web Mercator)."""
    from pmtiles.reader import MmapSource, Reader

    with open(MAPAS / "blue-marble.pmtiles", "rb") as f:
        leitor = Reader(MmapSource(f))
        img = np.zeros(((y1 - y0 + 1) * 512, (x1 - x0 + 1) * 512, 3), np.uint8)
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                b = leitor.get(zoom, x % 2**zoom, y)
                if b:
                    t = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)
                    img[(y - y0) * 512:(y - y0 + 1) * 512, (x - x0) * 512:(x - x0 + 1) * 512] = t
    return img


def reprojetar(zoom, lon0, lon1, lat0, lat1, ppd):
    """Recorta a imagem em latitude/longitude, com ppd pixels por grau."""
    n = 2**zoom
    ty = lambda la: (1 - math.asinh(math.tan(math.radians(max(-85.05, min(85.05, la))))) / math.pi) / 2 * n
    tx = lambda lo: (lo + 180) / 360 * n
    x0, x1 = int(tx(lon0)), min(n - 1, int(tx(lon1)))
    y0, y1 = max(0, int(ty(lat1))), min(n - 1, int(ty(lat0)))
    merc = tiles(zoom, x0, x1, y0, y1)
    w, h = round((lon1 - lon0) * ppd), round((lat1 - lat0) * ppd)
    lon = lon0 + (np.arange(w) + .5) / ppd
    lat = np.radians(np.clip(lat1 - (np.arange(h) + .5) / ppd, -85.05, 85.05))
    mx = ((lon + 180) / 360 * n * 512 - x0 * 512 - .5).astype(np.float32)
    my = ((1 - np.arcsinh(np.tan(lat)) / math.pi) / 2 * n * 512 - y0 * 512 - .5).astype(np.float32)
    out = np.empty((h, w, 3), np.uint8)
    for a in range(0, h, 1024):  # em faixas, para gastar menos memória
        gx, gy = np.meshgrid(mx, my[a:a + 1024])
        out[a:a + 1024] = cv2.remap(merc, gx, gy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return out


def niveis(img, nome, quantos):
    """Salva a imagem e versões reduzidas dela (evita serrilhado de longe)."""
    for i in range(quantos):
        np.save(DADOS / f"{nome}{i}.npy", img)
        img = cv2.resize(img, (img.shape[1] // 2, img.shape[0] // 2), interpolation=cv2.INTER_AREA)


def preparar_mundo():
    print("montando o globo", flush=True)
    m = reprojetar(5, -180, 180, -90, 90, 16384 / 360)
    # O Web Mercator não cobre os polos: preenche com a cor média da vizinhança.
    k, f = round((90 - 84.7) / 180 * len(m)), 40
    norte = np.median(m[k:k + 20].reshape(-1, 3), 0)
    sul = np.median(m[-k - 20:-k].reshape(-1, 3), 0)
    for y in range(k + f):
        a = min(1, max(0, (k + f - y) / f))
        m[y] = m[max(y, k)] * (1 - a) + norte * a
        m[-1 - y] = m[-1 - max(y, k)] * (1 - a) + sul * a
    niveis(m, "mundo", 6)


def main():
    DADOS.mkdir(exist_ok=True)
    if not (DADOS / "mundo5.npy").exists():
        preparar_mundo()


if __name__ == "__main__":
    main()
