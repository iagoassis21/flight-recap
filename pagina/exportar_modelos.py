"""Exporta os modelos 3D para a página: gera pagina/modelos.bin.

Rode de novo se mudar src/pontos.py, src/veiculos.py ou src/avioes.py.
Formato: tamanho do cabeçalho (uint32), cabeçalho em JSON, vértices (posição, normal e cor, 12 bytes) e índices (uint16).
"""
import json, struct, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "src")]

import numpy as np

import avioes, pontos

LATAM = (("cauda", "#2A14B4"), ("detalhe", "#ED1650"), ("motor", "#F1F3F7"))
VEICULOS = {"aviao": ("B787", LATAM), "trem_bala": ("TREM_BALA", ()), "carro": ("CARRO", ())}

PONTOS = ("paris", "londres", "rio", "toquio", "kyoto", "curitiba")  # os que aparecem na página


def pecas():
    for nome in PONTOS:
        P, N, C, _ = pontos.malha(nome)
        yield nome, P.reshape(-1, 3), np.repeat(N, 3, 0), np.repeat(C, 3, 0), np.arange(len(P) * 3)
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
