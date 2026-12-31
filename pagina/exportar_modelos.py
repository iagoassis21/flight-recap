"""Exporta para a página os modelos 3D (pagina/modelos.bin), o globo (pagina/terra.jpg) e o mapa da abertura
(pagina/mapa.js e pagina/mini_*.webp).

Rode de novo se mudar src/pontos.py, src/veiculos.py ou src/avioes.py.
Se mudar o voos.json ou o vídeo de exemplo, rode com --mapa: a rota da abertura acompanha o vídeo.
Se trocar só o vídeo, a capa ou o ícone, rode com --versoes: os endereços no index.html ganham um código
novo, e o navegador não mistura arquivos antigos com a página nova.
Formato: tamanho do cabeçalho (uint32), cabeçalho em JSON, vértices (posição, normal e cor, 12 bytes) e índices (uint16).
"""
import gzip, hashlib, json, math, re, struct, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "src")]

import cv2
import numpy as np

import avioes, pontos, preparar


def versoes():
    """Põe em cada endereço de pagina/ no index.html um código tirado do conteúdo do arquivo."""
    html = RAIZ / "index.html"
    cod = lambda m: f"{m[1]}?v={hashlib.sha1((RAIZ / m[1]).read_bytes()).hexdigest()[:8]}"
    html.write_text(re.sub(r"(pagina/[\w.]+)(?:\?v=\w+)?", cod, html.read_text(encoding="utf-8")), encoding="utf-8")


if "--versoes" in sys.argv:
    versoes()
    raise SystemExit("versões atualizadas no index.html")


MINIATURAS = ("nova_york", "chichen_itza", "buenos_aires", "rio", "roma", "gize", "burj_khalifa", "agra", "kyoto", "sydney")


def miniatura(nome):
    """Desenha um ponto turístico com fundo transparente, para o mapa da abertura."""
    from PIL import Image
    P, N, C, T = pontos.malha(nome)
    az, el = math.radians(22), math.radians(20)
    ca, sa, ce, se = math.cos(az), math.sin(az), math.cos(el), math.sin(el)
    dir_, fundo, cima = np.array([ca, sa, 0]), np.array([-sa * ce, ca * ce, -se]), np.array([-sa * se, ca * se, ce])
    v = P.reshape(-1, 3)
    tela = np.column_stack([700 + 220 * (v @ dir_), 700 - 220 * (v @ cima), v @ fundo + 10])
    n = N * np.where(N @ fundo > 0, -1, 1)[:, None]
    luz = -.45 * dir_ + .75 * cima - .6 * fundo
    d = np.clip(n @ (luz / np.linalg.norm(luz)), 0, 1)
    m = np.asarray(avioes.rasterizar(tela, np.repeat(np.clip(C * (.5 + .66 * d)[:, None], 0, 1), 3, 0), T, 3, 4)[0], np.float32)
    a = m[..., 3:]
    cor = np.where(a > 0, m[..., :3] / np.maximum(a, 1e-4), 0)  # o desenho vem multiplicado pela transparência
    im = Image.fromarray((np.clip(np.concatenate([cor, a], 2), 0, 1) * 255).astype(np.uint8), "RGBA")
    im = im.crop(im.getbbox())
    im.thumbnail((300, 300), Image.LANCZOS)
    im.save(RAIZ / "pagina" / f"mini_{nome}.webp", quality=84, method=6)


def mapa():
    """Países em projeção de Miller (2000 de largura) e os trechos do vídeo de exemplo, com o segundo de cada um."""
    from roteiro import Roteiro
    for nome in MINIATURAS:
        miniatura(nome)
    L = 2000
    miller = lambda la: 1.25 * np.log(np.tan(np.pi / 4 + .4 * np.radians(la)))
    topo = miller(78)
    aneis, risco = [], []

    def catar(o):
        if isinstance(o, dict):
            o = o.values()
        elif not isinstance(o, list):
            return
        elif len(o) > 3 and isinstance(o[0], list) and len(o[0]) == 2 and isinstance(o[0][0], (int, float)):
            return aneis.append(np.array(o, float))
        for v in o:
            catar(v)

    catar(json.loads(gzip.decompress((RAIZ / "mapas" / "paises_50m.json.gz").read_bytes())))
    for a in aneis:
        if a[:, 1].max() < -58:  # sem a Antártida
            continue
        p = np.column_stack([(a[:, 0] + 180) / 360 * L, (topo - miller(np.clip(a[:, 1], -60, 78))) * L / (2 * np.pi)]).astype(np.float32)
        q = cv2.approxPolyDP(p.reshape(-1, 1, 2), .55, True).reshape(-1, 2)
        if cv2.contourArea(p) >= 5 and len(q) > 2:
            risco.append("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in q) + "Z")
    trechos = []
    for t in Roteiro(str(RAIZ / "voos.json")).trechos:
        c = t["chao"][::6 if t["w"] > .1 else 15].tolist() + [t["chao"][-1].tolist()]
        linha = [[round(math.degrees(math.atan2(y, x)), 2), round(math.degrees(math.asin(max(-1, min(1, z)))), 2)] for x, y, z in c]
        trechos.append({"ini": round(t["f0"] / 30, 2), "fim": round(t["f1"] / 30, 2), "linha": linha})
    (RAIZ / "pagina" / "mapa.js").write_text(
        "// Gerado por exportar_modelos.py: países em projeção de Miller e trechos do vídeo de exemplo.\n"
        f"const TERRA = {json.dumps(''.join(risco))};\nconst TRECHOS = {json.dumps(trechos, separators=(',', ':'))};\n", encoding="utf-8")
    print("mapa.js e", len(MINIATURAS), "miniaturas")


if "--mapa" in sys.argv:
    mapa()
    versoes()
    raise SystemExit

LATAM = (("cauda", "#2A14B4"), ("detalhe", "#ED1650"), ("motor", "#F1F3F7"))
VEICULOS = {"aviao": ("B787", LATAM), "trem_bala": ("TREM_BALA", ()), "trem": ("TREM", ()), "carro": ("CARRO", ()),
            "onibus": ("ONIBUS", ()), "navio": ("NAVIO", ()), "helicoptero": ("HELICOPTERO_0", ())}

PONTOS = ("paris", "londres", "rio", "kyoto", "roma", "nova_york", "gize", "agra", "sydney", "chichen_itza", "buenos_aires", "curitiba", "balao")  # os que aparecem na página


def pecas():
    for nome in PONTOS:
        P, N, C, _ = pontos.malha(nome)
        V = P.reshape(-1, 3)
        if nome == "balao":  # na página, gira em torno do meio, como os veículos
            V = (V - (V.max(0) + V.min(0)) / 2) * .95
        N = np.repeat(N, 3, 0)
        if nome == "balao":  # superfície lisa: faces vizinhas dividem a luz, menos nas quinas
            _, g = np.unique(np.round(V * 1e4), axis=0, return_inverse=True)
            S = np.stack([np.bincount(g.ravel(), N[:, k]) for k in range(3)], 1)[g.ravel()]
            S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-12
            N = np.where(((S * N).sum(1) > .85)[:, None], S, N)
        yield nome, V, N, np.repeat(C, 3, 0), np.arange(len(P) * 3)
    for nome, (modelo, pintura) in VEICULOS.items():
        V, C, T, N = avioes.malha(modelo, pintura)
        yield nome, V - (V.max(0) + V.min(0)) / 2, N, C, T.ravel()


tudo, indices, info, base = [], [], {}, 0
for nome, V, N, C, T in pecas():
    v = np.zeros(len(V), [("p", "<i2", 3), ("n", "i1", 3), ("c", "u1", 3)])
    v["p"], v["n"], v["c"] = np.round(V * 12000), np.round(N * 127), np.round(np.clip(C, 0, 1) * 255)
    v, inv = np.unique(v, return_inverse=True)
    assert len(v) < 65536 and abs(V).max() < 2.7
    info[nome] = [base, sum(map(len, indices)), len(T)]  # primeiro vértice, primeiro índice, quantidade
    tudo.append(v); indices.append(inv.ravel()[T].astype("<u2"))
    base += len(v)
cab = json.dumps({"vertices": base, "pecas": info}).encode()
cab += b" " * (-len(cab) % 4)
saida = RAIZ / "pagina" / "modelos.bin"
saida.write_bytes(struct.pack("<I", len(cab)) + cab + np.concatenate(tudo).tobytes() + np.concatenate(indices).tobytes())
print(saida.name, saida.stat().st_size // 1024, "KB", info)

terra = RAIZ / "pagina" / "terra.jpg"
globo = cv2.resize(preparar.reprojetar(3, -180, 180, -90, 90, 4096 / 360), (2048, 1024), interpolation=cv2.INTER_AREA)
cv2.imwrite(str(terra), globo, [cv2.IMWRITE_JPEG_QUALITY, 78, cv2.IMWRITE_JPEG_PROGRESSIVE, 1])
print(terra.name, terra.stat().st_size // 1024, "KB")
mapa()
versoes()
