"""Lê voos.json e monta a linha do tempo: trechos, viagens e movimento da câmera."""
import csv, json, math

import numpy as np

from nativo import RAIZ

FPS, FOCO = 30, 2200.0
MESES = "Janeiro Fevereiro Março Abril Maio Junho Julho Agosto Setembro Outubro Novembro Dezembro".split()
MODELOS = ("A320", "B737", "E2", "A330", "A350", "B787", "B777")
LONGO = .30  # em radianos: a partir de ~1.900 km a câmera mostra o globo


def unidade(lon, lat):
    lon, lat = np.radians(lon), np.radians(lat)
    return np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1)


norm = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
suave = lambda x: x * x * (3 - 2 * x)
chegada = lambda x: 1 - (1 - min(1, max(0, x)))**3
voo_ease = lambda x: .45 * x + .55 * suave(x)


def em(linha, p):
    e = p * (len(linha) - 1)
    k = min(int(e), len(linha) - 2)
    return linha[k] + (linha[k + 1] - linha[k]) * (e - k)


def ler_aeroportos(codigos, nomes):
    achados = {}
    with open(RAIZ / "dados" / "aeroportos.csv", encoding="utf-8") as f:
        for l in csv.DictReader(f):
            if l["iata_code"] in codigos and l["type"] != "closed":
                achados[l["iata_code"]] = dict(lon=float(l["longitude_deg"]), lat=float(l["latitude_deg"]),
                    pais=l["iso_country"], cidade=nomes.get(l["iata_code"], l["municipality"]))
    faltam = set(codigos) - set(achados)
    if faltam:
        raise SystemExit("Aeroporto não encontrado: " + ", ".join(sorted(faltam)))
    for a in achados.values():
        a["p"] = unidade(a["lon"], a["lat"])
    return achados


def ler_companhias(extras):
    """Junta o companhias.json com as cores definidas no arquivo de voos, que têm prioridade."""
    cias = {}
    for origem in (json.loads((RAIZ / "companhias.json").read_text(encoding="utf-8")), extras):
        for nome, dados in origem.items():
            cias[nome.casefold()] = {**cias.get(nome.casefold(), {}), **dados}
    return cias


def escolher_aviao(voo, cia, km):
    """Usa o modelo informado; sem ele, um que a companhia costuma usar nessa distância."""
    comuns = cia if cia.get("modelos") else {"modelos": ["A320"], "longo": "B787"}
    m = voo.get("aviao") or (comuns.get("longo") if km > 5000 else None) or comuns["modelos"][0]
    if m not in MODELOS:
        raise SystemExit(f"Avião não disponível: {m}. Use um destes: " + ", ".join(MODELOS))
    return m


class Roteiro:
    def __init__(self, arquivo):
        cfg = json.loads(open(arquivo, encoding="utf-8").read())
        self.cfg, voos = cfg, cfg["voos"]
        if not voos:
            raise SystemExit("Nenhum voo em " + str(arquivo))
        self.casa = cfg.get("casa") or voos[0]["de"]
        self.aero = ler_aeroportos({v[k] for v in voos for k in ("de", "para")} | {self.casa}, cfg.get("nomes", {}))
        self.vel = float(cfg.get("velocidade", 1))
        self._trechos(voos)
        self._linha_do_tempo()
        self._suavizar()
        self.km = sum(t["km"] for t in self.trechos)

    def _trechos(self, voos):
        """Uma viagem nova começa quando um voo sai de casa (ou não continua o anterior)."""
        self.trechos, viagem, anterior = [], -1, None
        cias = ler_companhias(self.cfg.get("companhias", {}))
        for v in voos:
            a, b = v["de"], v["para"]
            if a == b:
                raise SystemExit(f"O voo de {v['data']} sai e chega em {a}.")
            cia = cias.get(v.get("companhia", "").casefold(), {})
            if anterior is None or a == self.casa or a != anterior:
                viagem += 1
            A, B = self.aero[a]["p"], self.aero[b]["p"]
            w = math.acos(float(np.clip(A @ B, -1, 1)))
            t = np.linspace(0, 1, 90)[:, None]
            chao = (np.sin((1 - t) * w) * A + np.sin(t * w) * B) / math.sin(w)
            # Curva de leve para o lado: assim ida e volta não ficam uma sobre a outra.
            chao = norm(chao + (.13 if w < .5 else .03) * w * np.sin(math.pi * t) * norm(np.cross(A, B)))
            altura = (.17 if w > .3 else .16) * w * np.maximum(np.sin(np.pi * t), 0)**.9
            self.trechos.append(dict(a=a, b=b, w=w, km=w * 6371, longo=w > LONGO, viagem=viagem,
                chao=chao, linha=chao * (1 + altura), mes=MESES[int(v["data"][5:7]) - 1],
                aviao=escolher_aviao(v, cia, w * 6371),
                pintura=tuple(sorted((k, x) for k, x in cia.items() if k not in ("modelos", "longo")))))
            anterior = b
        # Grupos: trechos curtos seguidos, na mesma viagem, dividem o mesmo enquadramento.
        g, ant = -1, None
        for t in self.trechos:
            if ant is None or t["longo"] or ant["longo"] or t["viagem"] != ant["viagem"]:
                g += 1
            t["grupo"] = g
            ant = t
        self.enquadre = {}
        for i in range(g + 1):
            ts = [t for t in self.trechos if t["grupo"] == i]
            cods = list(dict.fromkeys(c for t in ts for c in (t["a"], t["b"])))
            self.enquadre[i] = (cods,) + self.enquadrar(cods)

    def enquadrar(self, cods):
        P = np.array([self.aero[c]["p"] for c in cods])
        c = norm(P.mean(0))
        leste = norm(np.cross([0, 0, 1.0], c))
        norte = np.cross(c, leste)
        x, y = P @ leste, P @ norte
        c = norm(c + leste * (x.max() + x.min()) / 2 + norte * (y.max() + y.min()) / 2)
        return c, min(4300, 700 / max(np.ptp(x), .01), 860 / max(np.ptp(y), .01))

    def _linha_do_tempo(self):
        self.q, self.inicio_viagem, V = [], {}, self.vel

        def add(n, c, R, cy=820.0, **k):
            n = max(1, round(n / V))
            for i in range(n):
                x = i / n
                self.q.append(dict(c=c(x) if callable(c) else c, R=R, cy=cy,
                                   **{a: (b(x) if callable(b) else b) for a, b in k.items()}))

        def deslizar(h0, h1, de):
            """Leva a câmera do quadro 'de' até o quadro h1."""
            fim = self.q[h1]
            for i in range(h0, h1):
                x = suave((i - h0 + 1) / (h1 - h0 + 1))
                self.q[i].update(c=norm(de["c"] * (1 - x) + fim["c"] * x),
                    R=math.exp(math.log(de["R"]) * (1 - x) + math.log(fim["R"]) * x), cy=de["cy"] * (1 - x) + fim["cy"] * x)

        casa = self.aero[self.casa]
        add(22, unidade(casa["lon"] - 3, casa["lat"] * .8), 700.0, 800.0, leg=-1, p=0.0, viagem=-1)
        self.fim_intro = len(self.q)
        vistos_por_viagem = {}
        for i, t in enumerate(self.trechos):
            nova = t["viagem"] not in self.inicio_viagem
            _, c, R = self.enquadre[t["grupo"]]
            if t["longo"]:
                R = max(660.0, min(1500.0, 553 / t["w"]))
                # A câmera anda só um pouco: quem atravessa a tela é o avião.
                c = lambda x, g=t["chao"]: norm(em(g, .5 + .36 * (voo_ease(x) - .5)))
            c0 = c(0) if callable(c) else c
            if nova:
                self.inicio_viagem[t["viagem"]] = len(self.q)
                add(9, c0, R, leg=i - 1, p=1.0, viagem=t["viagem"])
            t["f0"] = len(self.q)
            seg = (1.1 + .55 * t["w"]) if t["longo"] else (.75 if t["w"] > .06 else .5)
            add(min(seg, 2.0) * FPS, c, R, leg=i, p=voo_ease, viagem=t["viagem"])
            t["f1"] = len(self.q)
            novo = t["b"] not in vistos_por_viagem.setdefault(t["viagem"], {self.casa})
            vistos_por_viagem[t["viagem"]].add(t["b"])
            prox = self.trechos[i + 1] if i + 1 < len(self.trechos) else None
            muda = prox and (t["longo"] or prox["longo"])
            add(15 if muda else (9 if novo else 5), c(1) if callable(c) else c, R, leg=i, p=1.0, viagem=t["viagem"])
        self.final = len(self.q)
        P = np.array([self.aero[a]["p"] for a in self.aero])
        meio = norm(P.mean(0) + casa["p"] * .15)
        lat = max(-35, min(35, math.degrees(math.asin(meio[2]))))
        meio = unidade(math.degrees(math.atan2(meio[1], meio[0])), lat)
        abertura = max(math.acos(float(np.clip(p @ meio, -1, 1))) for p in P)
        R = max(520.0, min(2200.0, 330 / max(abertura, .01)))
        add(117 * V, lambda x: norm(casa["p"] * (1 - suave(min(1, x * 1.1))) + meio * suave(min(1, x * 1.1)) + 1e-9),
            R, 640.0, leg=len(self.trechos) - 1, p=1.0, viagem=-2)
        deslizar(4, self.trechos[0]["f0"], self.q[2])
        for a, b in zip(self.trechos, self.trechos[1:]):
            deslizar(a["f1"], b["f0"], self.q[a["f1"] - 1])
        deslizar(self.final, self.final + 26, self.q[self.final - 1])
        self.n = len(self.q)

    def _suavizar(self, s=2.5):
        k = np.exp(-.5 * (np.arange(-10, 11) / s)**2)
        k /= k.sum()

        def f(v):
            v = np.pad(v, [(10, 10), (0, 0)], "edge")
            return np.stack([np.convolve(v[:, j], k, "valid") for j in range(v.shape[1])], 1)

        self.C = norm(f(np.array([q["c"] for q in self.q])))
        self.R = np.exp(f(np.log([[q["R"]] for q in self.q])))[:, 0]
        self.CY = f(np.array([[q["cy"]] for q in self.q]))[:, 0]
