"""Baixa e prepara os dados do mapa (ocupa cerca de 1 GB em disco; só precisa rodar uma vez)."""
import io, math, tarfile, urllib.request
from pathlib import Path

import cv2
import numpy as np

DADOS = Path(__file__).parent / "dados"
NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
ARQUIVOS = {
    # NASA Blue Marble em tiles, empacotado por map-jr/natural-earth-tiles
    "blue-marble.pmtiles": "https://github.com/map-jr/natural-earth-tiles/releases/download/v1.4.0/blue-marble.pmtiles",
    "paises_50m.geojson": NE + "ne_50m_admin_0_countries.geojson",
    "paises_10m.geojson": NE + "ne_10m_admin_0_countries.geojson",
    "estados_10m.geojson": NE + "ne_10m_admin_1_states_provinces.geojson",
    "aeroportos.csv": "https://raw.githubusercontent.com/davidmegginson/ourairports-data/main/airports.csv",
}
INTER = "https://registry.npmjs.org/@fontsource/inter/-/inter-5.3.2.tgz"


def baixar(url):
    print("baixando", url.rsplit("/", 1)[-1], flush=True)
    with urllib.request.urlopen(url, timeout=300) as r:
        return r.read()


def tiles(zoom, x0, x1, y0, y1):
    """Junta os tiles de um retângulo em uma imagem só (projeção Web Mercator)."""
    from pmtiles.reader import MmapSource, Reader

    with open(DADOS / "blue-marble.pmtiles", "rb") as f:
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
    for nome, url in ARQUIVOS.items():
        if not (DADOS / nome).exists():
            (DADOS / nome).write_bytes(baixar(url))
    if not (DADOS / "inter-800.woff").exists():
        with tarfile.open(fileobj=io.BytesIO(baixar(INTER))) as t:
            for peso in (500, 600, 700, 800):
                f = t.extractfile(f"package/files/inter-latin-{peso}-normal.woff")
                (DADOS / f"inter-{peso}.woff").write_bytes(f.read())
    if not (DADOS / "mundo5.npy").exists():
        preparar_mundo()
    print("pronto")


if __name__ == "__main__":
    main()
