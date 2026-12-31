"""Exporta para a página os modelos 3D (pagina/modelos.bin) e o mapa do fundo (pagina/terra.jpg).

Rode de novo se mudar src/pontos.py, src/veiculos.py ou src/avioes.py.
Se trocar só o vídeo, a capa ou o ícone, rode com --versoes: os endereços no index.html ganham um código
novo, e o navegador não mistura arquivos antigos com a página nova.
Formato: tamanho do cabeçalho (uint32), cabeçalho em JSON, vértices (posição, normal e cor, 12 bytes) e índices (uint16).
"""
import hashlib, json, re, struct, sys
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

LATAM = (("cauda", "#2A14B4"), ("detalhe", "#ED1650"), ("motor", "#F1F3F7"))
VEICULOS = {"aviao": ("B787", LATAM), "trem_bala": ("TREM_BALA", ()), "carro": ("CARRO", ()),
            "navio": ("NAVIO", ()), "helicoptero": ("HELICOPTERO_0", ())}

PONTOS = ("paris", "londres", "rio", "kyoto", "roma", "nova_york", "gize", "agra", "sydney", "chichen_itza", "buenos_aires", "curitiba", "balao")  # os que aparecem na página


def pecas():
    for nome in PONTOS:
        P, N, C, _ = pontos.malha(nome)
        V = P.reshape(-1, 3)
        if nome == "balao":  # na página, gira em torno do meio, como os veículos
            V = (V - (V.max(0) + V.min(0)) / 2) * .95
        yield nome, V, np.repeat(N, 3, 0), np.repeat(C, 3, 0), np.arange(len(P) * 3)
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
mapa = cv2.resize(preparar.reprojetar(3, -180, 180, -90, 90, 4096 / 360), (2048, 1024), interpolation=cv2.INTER_AREA)
cv2.imwrite(str(terra), mapa, [cv2.IMWRITE_JPEG_QUALITY, 78, cv2.IMWRITE_JPEG_PROGRESSIVE, 1])
print(terra.name, terra.stat().st_size // 1024, "KB")
versoes()
