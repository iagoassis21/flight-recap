"""Baixa de novo os mapas desta pasta, direto das fontes. Só é preciso para atualizar os dados."""
import csv, gzip, io, json, tarfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MAPAS = Path(__file__).parent
NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
FRONTEIRAS = {
    "paises_50m": ("ne_50m_admin_0_countries.geojson", "ISO_A2_EH"),
    "paises_10m": ("ne_10m_admin_0_countries.geojson", "ISO_A2_EH"),
    "estados_10m": ("ne_10m_admin_1_states_provinces.geojson", "iso_a2"),
}
# NASA Blue Marble em tiles, empacotado por map-jr/natural-earth-tiles
GLOBO = "https://github.com/map-jr/natural-earth-tiles/releases/download/v1.4.0/blue-marble.pmtiles"
AEROPORTOS = "https://raw.githubusercontent.com/davidmegginson/ourairports-data/main/airports.csv"
INTER = "https://registry.npmjs.org/@fontsource/inter/-/inter-5.3.2.tgz"
BANDEIRAS = "https://raw.githubusercontent.com/googlefonts/noto-emoji/main/third_party/region-flags/png/"


def baixar(url):
    with urllib.request.urlopen(url, timeout=300) as r:
        return r.read()


def arredondar(c):
    return [arredondar(x) for x in c] if isinstance(c[0], list) else [round(c[0], 3), round(c[1], 3)]


def salvar(nome, texto):
    (MAPAS / nome).write_bytes(gzip.compress(texto.encode(), 9, mtime=0))
    print(nome, (MAPAS / nome).stat().st_size // 1024, "KB", flush=True)


def fronteiras(nome):
    arquivo, chave = FRONTEIRAS[nome]
    itens = [{"pais": f["properties"].get(chave), "tipo": f["geometry"]["type"], "pontos": arredondar(f["geometry"]["coordinates"])}
             for f in json.loads(baixar(NE + arquivo))["features"] if f["geometry"]]
    salvar(nome + ".json.gz", json.dumps(itens, separators=(",", ":")))


def main():
    for nome in FRONTEIRAS:
        fronteiras(nome)
    linhas = [l for l in csv.DictReader(io.StringIO(baixar(AEROPORTOS).decode())) if l["iata_code"] and l["type"] != "closed"]
    salvar("aeroportos.json.gz", json.dumps({l["iata_code"]: [float(l["longitude_deg"]), float(l["latitude_deg"]), l["iso_country"],
           l["municipality"]] for l in linhas}, ensure_ascii=False, separators=(",", ":")))
    (MAPAS / "blue-marble.pmtiles").write_bytes(baixar(GLOBO))
    with tarfile.open(fileobj=io.BytesIO(baixar(INTER))) as t:
        for peso in (500, 600, 700, 800):
            (MAPAS / f"inter-{peso}.woff").write_bytes(t.extractfile(f"package/files/inter-latin-{peso}-normal.woff").read())
        (MAPAS / "inter-LICENSE.txt").write_bytes(t.extractfile("package/LICENSE").read())
    pasta = MAPAS / "bandeiras"
    pasta.mkdir(exist_ok=True)

    def bandeira(pais):
        try:
            (pasta / f"{pais}.png").write_bytes(baixar(f"{BANDEIRAS}{pais}.png"))
        except OSError:
            print("sem bandeira:", pais)
    with ThreadPoolExecutor(12) as ex:
        list(ex.map(bandeira, sorted({l["iso_country"] for l in linhas})))


if __name__ == "__main__":
    main()
