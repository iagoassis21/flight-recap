"""Lê voos.json e monta a linha do tempo: trechos, viagens e movimento da câmera."""
import gzip, json, math

import numpy as np

from nativo import RAIZ
from pontos import PONTOS

FPS, FOCO, PAUSA = 30, 2200.0, 36
MESES = "Janeiro Fevereiro Março Abril Maio Junho Julho Agosto Setembro Outubro Novembro Dezembro".split()
MODELOS = ("A320", "B737", "E2", "A330", "A350", "B787", "B777")
# Trechos sem avião de linha: modelo, por onde vai e a altura do arco em relação à distância.
OUTROS = {"trem-bala": ("TREM_BALA", "terra", 0), "trem": ("TREM", "terra", 0), "carro": ("CARRO", "terra", 0),
          "ônibus": ("ONIBUS", "terra", 0),
          "navio": ("NAVIO", "mar", 0), "helicóptero": ("HELICOPTERO", "ar", .13), "balão": ("BALAO", "ar", .10)}
SEM_ACENTO = {"onibus": "ônibus", "helicoptero": "helicóptero", "balao": "balão"}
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


def comprimento(linha):
    return float(np.arccos(np.clip((linha[1:] * linha[:-1]).sum(1), -1, 1)).sum())


def contorno(pontos, n=90):
    """Caminho que passa pelos pontos informados, com as curvas suavizadas. Serve para o navio dar a volta na costa."""
    p = np.array(pontos)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    reta = lambda m: norm(np.stack([np.interp(np.linspace(0, d[-1], m), d, p[:, j]) for j in range(3)], 1))
    q, k = reta(n), 7
    r = np.pad(q, [(k, k), (0, 0)], "reflect", reflect_type="odd")
    return norm(np.stack([np.convolve(r[:, j], np.ones(2 * k + 1) / (2 * k + 1), "valid") for j in range(3)], 1))


def volta(A, t, raio=.0085):
    """Círculo que sai de A e volta para A."""
    leste = norm(np.cross([0, 0, 1.0], A))
    norte = np.cross(A, leste)
    g = 2 * math.pi * t
    return norm(A + raio * (1.5 * np.sin(g) * leste + (1 - np.cos(g)) * norte))


def nome_curto(cidade):
    """"Paris (Roissy-en-France, Val-d'Oise)" vira "Paris", e "Rio De Janeiro" vira "Rio de Janeiro"."""
    curto = cidade.split(" (")[0].split(",")[0].strip() or cidade
    for x in ("De", "Da", "Do", "Das", "Dos"):
        curto = curto.replace(f" {x} ", f" {x.lower()} ")
    return curto


def ler_aeroportos(codigos, nomes):
    todos = json.loads(gzip.decompress((RAIZ / "mapas" / "aeroportos.json.gz").read_bytes()))
    faltam = codigos - set(todos)
    if faltam:
        raise SystemExit("Aeroporto não encontrado: " + ", ".join(sorted(faltam)) + ". Cidades sem aeroporto vão em \"lugares\".")
    return {c: dict(lon=lon, lat=lat, pais=pais, cidade=nomes.get(c) or nome_curto(cidade), p=unidade(lon, lat))
            for c in codigos for lon, lat, pais, cidade in [todos[c]]}


def ler_lugares(lugares, codigos):
    """Cidades sem aeroporto, com a posição informada no arquivo de voos."""
    return {n: dict(lon=float(l["lon"]), lat=float(l["lat"]), pais=l["pais"], cidade=l.get("nome", n), lugar=True,
                    p=unidade(float(l["lon"]), float(l["lat"]))) for n, l in lugares.items() if n in codigos}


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
        codigos = {v[k] for v in voos for k in ("de", "para")} | {self.casa}
        lugares = ler_lugares(cfg.get("lugares", {}), codigos)
        self.aero = {**ler_aeroportos(codigos - set(lugares), cfg.get("nomes", {})), **lugares}
        self.pontos = {c: [p] if isinstance(p, str) else p for c, p in cfg.get("pontos", {}).items() if c in codigos}
        for p in sum(self.pontos.values(), []):
            if p not in PONTOS:
                raise SystemExit(f"Ponto turístico não disponível: {p}. Use um destes: " + ", ".join(PONTOS))
        self.vel = float(cfg.get("velocidade", 1))
        self._trechos(voos)
        self._linha_do_tempo()
        self._suavizar()
        self.km = sum(t["km"] for t in self.trechos)
        self.voos = sum(not t["outro"] for t in self.trechos)

    def _trechos(self, voos):
        """Uma viagem nova começa quando um voo sai de casa (ou não continua o anterior)."""
        self.trechos, viagem, anterior, num = [], -1, None, 0
        self.sem_cores = []  # companhias que não estão na lista
        cias = ler_companhias(self.cfg.get("companhias", {}))
        for v in voos:
            a, b = v["de"], v["para"]
            tipo = SEM_ACENTO.get(v.get("tipo", "voo"), v.get("tipo", "voo"))
            if tipo != "voo" and tipo not in OUTROS:
                raise SystemExit(f"Tipo de trecho não disponível: {tipo}. Use voo, " + ", ".join(OUTROS))
            outro = tipo in OUTROS
            modelo, meio, arco = OUTROS.get(tipo, (None, "ar", 0))
            passeio = a == b
            if passeio and not arco:
                raise SystemExit(f"O trecho de {v['data']} sai e chega em {a}. Só balão e helicóptero fazem passeio.")
            num += not outro
            nome = v.get("companhia", "")
            cia = cias.get(nome.casefold(), {})
            if nome and not cia and nome not in self.sem_cores:
                self.sem_cores.append(nome)
            if anterior is None or a == self.casa or a != anterior:
                viagem += 1
            A, B = self.aero[a]["p"], self.aero[b]["p"]
            w = math.acos(float(np.clip(A @ B, -1, 1)))
            t = np.linspace(0, 1, 90)[:, None]
            desvio = [unidade(lon, lat) for lat, lon in v.get("via", [])]
            if passeio:  # uma volta sobre a cidade, com tamanho fixo na tela
                chao, w = volta(A, t), .024
            elif desvio:
                chao = contorno([A, *desvio, B])
            else:
                chao = (np.sin((1 - t) * w) * A + np.sin(t * w) * B) / math.sin(w)
                # Curva de leve para o lado: assim ida e volta não ficam uma sobre a outra.
                chao = norm(chao + (.13 if w < .5 else .03) * w * np.sin(math.pi * t) * norm(np.cross(A, B)))
            sobe = np.maximum(np.sin(np.pi * t), 0)
            altura = (.0004 + arco * w * sobe) if outro else (.17 if w > .3 else .16) * w * sobe**.9
            km = float(v["km"]) if "km" in v else 0 if passeio else (comprimento(chao) if desvio else w) * 6371
            self.trechos.append(dict(a=a, b=b, w=w, km=km, longo=w > LONGO, viagem=viagem, desvio=desvio,
                chao=chao, linha=chao * (1 + altura), mes=MESES[int(v["data"][5:7]) - 1],
                outro=outro, meio=meio, tipo=tipo, num=num, aviao=modelo if outro else escolher_aviao(v, cia, w * 6371),
                pintura=tuple(sorted((k, x) for k, x in cia.items() if k not in ("modelos", "longo")))))
            anterior = b
        # Grupos: trechos curtos seguidos, na mesma viagem, dividem o mesmo enquadramento.
        g, ant = -1, None
        for t in self.trechos:
            if ant is None or t["longo"] or ant["longo"] or t["viagem"] != ant["viagem"] or t["outro"] != ant["outro"]:
                g += 1
            t["grupo"] = g
            ant = t
        self.enquadre = {}
        for i in range(g + 1):
            ts = [t for t in self.trechos if t["grupo"] == i]
            cods = list(dict.fromkeys(c for t in ts for c in (t["a"], t["b"])))
            self.enquadre[i] = (cods,) + self.enquadrar(cods, 13000 if ts[0]["outro"] else 4300, sum((t["desvio"] for t in ts), []))

    def enquadrar(self, cods, perto, desvios=()):
        P = np.array([self.aero[c]["p"] for c in cods] + list(desvios))
        c = norm(P.mean(0))
        leste = norm(np.cross([0, 0, 1.0], c))
        norte = np.cross(c, leste)
        x, y = P @ leste, P @ norte
        c = norm(c + leste * (x.max() + x.min()) / 2 + norte * (y.max() + y.min()) / 2)
        return c, min(perto, 700 / max(np.ptp(x), .01), 860 / max(np.ptp(y), .01))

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
        vistos_por_viagem, mostrados = {}, set()

        def camera(t):
            _, c, R = self.enquadre[t["grupo"]]
            if t["longo"]:
                R = max(660.0, min(1500.0, 553 / t["w"]))
                # A câmera anda só um pouco: quem atravessa a tela é o avião.
                c = lambda x, g=t["chao"]: norm(em(g, .5 + .36 * (voo_ease(x) - .5)))
            return c, R, c(0) if callable(c) else c

        for i, t in enumerate(self.trechos):
            nova = t["viagem"] not in self.inicio_viagem
            c, R, c0 = camera(t)
            if nova:
                self.inicio_viagem[t["viagem"]] = len(self.q)
                add(6, c0, R, leg=i - 1, p=1.0, viagem=t["viagem"])
            t["f0"] = len(self.q)
            seg = (.95 + .48 * t["w"]) if t["longo"] else (.6 if t["w"] > .06 else .45)
            if t["outro"] and not t["longo"]:
                seg = 1.3 if t["a"] == t["b"] else 1.2 if t["tipo"] in ("navio", "balão") else 1.0 if t["km"] > 100 else .7
            add(min(seg, 2.0) * FPS, c, R, leg=i, p=voo_ease, viagem=t["viagem"])
            t["f1"] = len(self.q)
            novo = t["b"] not in vistos_por_viagem.setdefault(t["viagem"], {self.casa})
            vistos_por_viagem[t["viagem"]].add(t["b"])
            prox = self.trechos[i + 1] if i + 1 < len(self.trechos) else None
            muda = prox and (t["longo"] or prox["longo"] or t["outro"] != prox["outro"])
            parada, c1 = 11 if muda else (6 if novo else 4), c(1) if callable(c) else c
            resto = dict(leg=i, p=1.0, viagem=t["viagem"])
            # Ponto turístico: aparece uma vez, na primeira chegada. Se o próximo enquadramento
            # é mais de perto, espera a câmera chegar nele; se é mais de longe, aparece antes de ela se afastar.
            ponto = self.pontos.get(t["b"]) if t["b"] not in mostrados else None
            mostrados.add(t["b"])
            pausa = PAUSA + 12 * (len(ponto) - 1) if ponto else 0
            depois = ponto and muda and prox["viagem"] == t["viagem"] and (t["longo"] or camera(prox)[1] > .8 * R)
            t["sai"], t["chega"], t["ponto"] = t["f1"], None, None
            if ponto and not depois:
                add(pausa, c1, R, **resto)
                t["ponto"], t["sai"] = (ponto, t["f1"], len(self.q)), len(self.q)
            add(parada, c1, R, **resto)
            if depois:
                _, R2, c2 = camera(prox)
                t["chega"] = len(self.q)
                add(pausa, c2, R2, grupo=prox["grupo"], pausa=pausa, **resto)
                t["ponto"] = (ponto, t["chega"] - 4, len(self.q))
            t["texto"] = t["ponto"][2] if ponto else t["f1"] + 3
        self.final = len(self.q)
        P = np.array([self.aero[a]["p"] for a in self.aero])
        meio = norm(P.mean(0) + casa["p"] * .15)
        lat = max(-35, min(35, math.degrees(math.asin(meio[2]))))
        meio = unidade(math.degrees(math.atan2(meio[1], meio[0])), lat)
        abertura = max(math.acos(float(np.clip(p @ meio, -1, 1))) for p in P)
        R = max(520.0, min(2200.0, 330 / max(abertura, .01)))
        add(92 * V, lambda x: norm(casa["p"] * (1 - suave(min(1, x * 1.1))) + meio * suave(min(1, x * 1.1)) + 1e-9),
            R, 640.0, leg=len(self.trechos) - 1, p=1.0, viagem=-2)
        deslizar(4, self.trechos[0]["f0"], self.q[2])
        for a, b in zip(self.trechos, self.trechos[1:]):
            deslizar(a["sai"], a["chega"] or b["f0"], self.q[a["f1"] - 1])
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
