"""Desenha um quadro: globo, fronteiras, rotas, etiquetas, avião e textos."""
import ctypes, gzip, json, math, pickle

import cairocffi as cairo
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import avioes
import pontos as turisticos
from nativo import RAIZ, compilar
from roteiro import FOCO, chegada, em, norm, suave, unidade

cv2.setNumThreads(1)
W, H, DADOS, MAPAS = 1080, 1920, RAIZ / "dados", RAIZ / "mapas"
CORES = ["#6FD0FF", "#FFD23F", "#FF7A6B", "#8CF08A", "#D79BFF", "#FF9F45"]
CLARO = (205, 216, 232)
# Desenho por cima da rota: dormentes do trilho, faixa da estrada e espuma do navio.
TRACOS = {"trem": (5, (.05, .08, .14), .75, (1, 13)), "trem-bala": (5, (.05, .08, .14), .75, (1, 13)),
          "carro": (2, (1, 1, 1), .9, (9, 13)), "ônibus": (2, (1, 1, 1), .9, (9, 13)), "navio": (3, (1, 1, 1), .85, (1, 9))}
rgb = lambda h: tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
milhar = lambda n: f"{int(round(n)):,}".replace(",", ".")
angulo = lambda a, b: math.acos(float(np.clip(a @ b, -1, 1)))


class Camera:
    def __init__(self, c, R, cy):
        d = FOCO / R
        k = suave(min(1, max(0, (math.log(R) - math.log(720)) / (math.log(2600) - math.log(720)))))
        inc = math.radians(9 + 27 * k)  # inclina mais de perto
        leste = norm(np.cross([0, 0, 1.0], c))
        self.olho = c + d * (math.cos(inc) * c - math.sin(inc) * np.cross(c, leste))
        self.f, self.r, self.cy, self.R = norm(c - self.olho), leste, cy, R
        self.u = np.cross(self.r, self.f)

    def vetor(self):
        return (ctypes.c_double * 15)(*self.olho, *self.r, *self.u, *self.f, FOCO, W / 2, self.cy)

    def projetar(self, v):
        q = v - self.olho
        z = q @ self.f
        return np.stack([W / 2 + FOCO * (q @ self.r) / z, self.cy - FOCO * (q @ self.u) / z], -1), z

    def visivel(self, v):
        """Falso para o que está escondido atrás do globo."""
        d = v - self.olho
        L = np.linalg.norm(d, axis=-1)
        B = (self.olho * d / L[..., None]).sum(-1)
        D = B * B - (self.olho @ self.olho - .9995)
        return (D <= 0) | (-B - np.sqrt(np.maximum(D, 0)) > L - 1e-3) | (B > 0)


def ler_poligonos(nome, paises=None, minimo=9):
    out = []
    for f in json.loads(gzip.decompress((MAPAS / f"{nome}.json.gz").read_bytes())):
        if paises is not None and f["pais"] not in paises:
            continue
        for aneis in ([f["pontos"]] if f["tipo"] == "Polygon" else f["pontos"]):
            if len(aneis[0]) < minimo:
                continue
            v, corta = [], False
            for r in aneis:
                a = np.array(r)
                corta |= bool((np.abs(a[:, 0]) > 179.9).any())
                v.append(unidade(a[:, 0], a[:, 1]))
            c = norm(v[0].mean(0))
            out.append((f["pais"], v, c, math.acos(np.clip((v[0] @ c).min(), -1, 1)), corta))
    return out


def preparar(rot):
    """Gera (uma vez por roteiro) o recorte em alta resolução e as fronteiras."""
    (RAIZ / "build").mkdir(exist_ok=True)
    curtos = [t for t in rot.trechos if not t["longo"]]
    cods = {c for t in curtos for c in (t["a"], t["b"])}

    def recorte(cs):
        lon, lat = [rot.aero[c]["lon"] for c in cs], [rot.aero[c]["lat"] for c in cs]
        cx = (max(-180, min(lon) - 24), min(180, max(lon) + 24), max(-84, min(lat) - 16), min(84, max(lat) + 22))
        return tuple(round(v) for v in cx)

    # Uma região para cada parte do mundo: junta as que cabem em um recorte só.
    regioes = []
    for g in dict.fromkeys(t["grupo"] for t in curtos):
        cs = set(rot.enquadre[g][0])
        for r in list(regioes):
            cx = recorte(cs | r)
            if cx[1] - cx[0] <= 110 and cx[3] - cx[2] <= 100:
                cs |= r
                regioes.remove(r)
        regioes.append(cs)
    caixas = [cx for cx in map(recorte, regioes) if cx[1] - cx[0] <= 110]
    paises = sorted({rot.aero[c]["pais"] for c in cods})
    for caixa in caixas:
        if (DADOS / f"perto_{caixa}_0.npy").exists():
            continue
        from preparar import niveis, reprojetar
        print("preparando uma região em alta resolução", flush=True)
        b = reprojetar(6, *caixa, 90)
        niveis(cv2.addWeighted(b, 1.7, cv2.GaussianBlur(b, (0, 0), 1.6), -.7, 0), f"perto_{caixa}_", 3)
    arq = RAIZ / "build" / ("fronteiras_" + "".join(paises) + ".pkl")
    if not arq.exists():
        print("preparando as fronteiras", flush=True)
        arq.write_bytes(pickle.dumps((ler_poligonos("paises_50m"), ler_poligonos("paises_10m"),
            ler_poligonos("estados_10m", paises, 30))))
    return caixas, arq


class Desenho:
    def __init__(self, rot):
        self.rot = rot
        caixas, arq = preparar(rot)
        self.p50, self.p10, self.estados = pickle.loads(arq.read_bytes())
        self.mundo = [np.load(DADOS / f"mundo{i}.npy", mmap_mode="r") for i in range(6)]
        pt = lambda L: (ctypes.c_void_p * len(L))(*[a.ctypes.data for a in L])
        wh = lambda L: (ctypes.c_int * (2 * len(L)))(*[v for a in L for v in (a.shape[1], a.shape[0])])
        self.regioes = []
        for cx in caixas or [(999, 1000, 999, 1000)]:
            perto = [np.load(DADOS / f"perto_{cx}_{i}.npy", mmap_mode="r") for i in range(3)] if caixas else self.mundo[:1]
            self.regioes.append((cx, perto, (pt(self.mundo), wh(self.mundo), 6, pt(perto), wh(perto), len(perto),
                                             (ctypes.c_double * 5)(*cx, 90))))
        self.lib = compilar("globo")
        self.cache, self.fontes = {}, {}
        a = rot.aero
        self.chegadas = [(t["f1"], a[t["b"]]["pais"]) for t in rot.trechos if a[t["a"]]["pais"] != a[t["b"]]["pais"]]
        self.lados = self._escolher_lados()
        self.no_final = self._codigos_do_final()
        y = np.clip((np.arange(1230.0, H) - 1230) / 230, 0, 1)
        s = (y * y * (3 - 2 * y) * .74)[:, None, None].astype(np.float32)
        self.sombra = np.repeat(np.repeat(s, W, 1), 3, 2)

    def regiao(self, c):
        """Recorte em alta resolução mais próximo do centro da câmera."""
        lon, lat = math.degrees(math.atan2(c[1], c[0])), math.degrees(math.asin(c[2]))
        return max(self.regioes, key=lambda r: min(lon - r[0][0], r[0][1] - lon, lat - r[0][2], r[0][3] - lat))[2]

    # ---------- etiquetas e textos
    def fonte(self, tam, peso=700):
        if (tam, peso) not in self.fontes:
            self.fontes[tam, peso] = ImageFont.truetype(str(MAPAS / f"inter-{peso}.woff"), tam)
        return self.fontes[tam, peso]

    def bandeira(self, pais, h):
        b = Image.open(MAPAS / "bandeiras" / f"{pais}.png").convert("RGBA")
        b = b.resize((round(b.width * h / b.height), h), Image.LANCZOS)
        m = Image.new("L", (b.width * 4, h * 4), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, b.width * 4 - 1, h * 4 - 1), 16, fill=255)
        b.putalpha(m.resize(b.size, Image.LANCZOS))
        return b

    def etiqueta(self, cod, curta=False):
        k = ("etq", cod, curta)
        if k not in self.cache:
            S = .74 if curta else 1
            px = lambda v: round(v * S)
            a, h = self.rot.aero[cod], px(76)
            fc, fn, fg = self.fonte(px(46), 800), self.fonte(px(32), 500), self.bandeira(a["pais"], px(30))
            lugar = a.get("lugar")
            nome = a["cidade"] if lugar else cod
            lc, ln = fc.getlength(nome), 0 if curta or lugar else fn.getlength(a["cidade"]) + px(12)
            w = int(px(18) + fg.width + px(12) + lc + ln + px(22))
            im = Image.new("RGBA", (w * 3, h * 3), 0)
            ImageDraw.Draw(im).rounded_rectangle((0, 0, w * 3 - 1, h * 3 - 1), px(20) * 3, fill=(8, 14, 26, 205))
            im = im.resize((w, h), Image.LANCZOS)
            d, x = ImageDraw.Draw(im), px(18)
            im.alpha_composite(fg, (x, (h - fg.height) // 2))
            x += fg.width + px(12)
            d.text((x, h / 2), nome, font=fc, fill="white", anchor="lm")
            if not curta and not lugar:
                d.text((x + lc + px(12), h / 2 + px(4)), a["cidade"], font=fn, fill=(214, 224, 238, 255), anchor="lm")
            self.cache[k] = np.array(im)
        return self.cache[k]

    @staticmethod
    def posicao(lado, x, y, w, h, o=24):
        return {"l": (x - w - o, y - h / 2), "r": (x + o, y - h / 2), "t": (x - w / 2, y - h - o), "b": (x - w / 2, y + o)}[lado]

    def lugar(self, lado, x, y, w, h):
        """Posição final da etiqueta: perto da borda, a que fica ao lado do ponto desliza para baixo dele."""
        xx, yy = self.posicao(lado, x, y, w, h)
        if lado in "lr":
            folga = xx - 36 if lado == "l" else W - 36 - xx - w
            m = suave(min(1, max(0, (50 - folga) / 110)))
            xx, yy = xx + (x - w / 2 - xx) * m, yy + (y + 36 - yy) * m
        return min(max(xx, 36), W - 36 - w), yy

    def _escolher_lados(self):
        """Escolhe, em cada enquadramento, o lado da etiqueta que cobre menos coisas."""
        rot, lados = self.rot, {}
        for g, (cods, c, R) in rot.enquadre.items():
            t = next(t for t in rot.trechos if t["grupo"] == g)
            if t["longo"]:
                i = (t["f0"] + t["f1"]) // 2
                c, R = rot.C[i], rot.R[i]
            cam = Camera(c, R, 820.0)
            pos = {k: cam.projetar(rot.aero[k]["p"][None])[0][0] for k in cods}
            # Fora do avião, e em voo curtinho, a etiqueta também desvia do caminho.
            # Se o trecho é curto na tela, o veículo ocupa quase tudo: ficar perto também conta, mas pesa menos.
            caminho = []
            for u in (u for u in rot.trechos if u["grupo"] == g):
                curto = np.linalg.norm(pos[u["b"]] - pos[u["a"]]) < 330
                if u["outro"] or curto:
                    folgas = [(12, 6, 1500)] + [(55, 40, 500)] * (curto and u["a"] != u["b"])
                    caminho += [(*cam.projetar(em(u["linha"], f)[None])[0][0], *m) for f in np.linspace(.1, .9, 9) for m in folgas]
            opcoes = {}
            for k in cods:
                h, w = self.etiqueta(k).shape[:2]
                opcoes[k] = []
                for s in "lrtb":
                    x, y = self.lugar(s, *pos[k], w, h)
                    fora = max(0, y + h - 1330)
                    pontos = sum(x - 20 < q[0] < x + w + 20 and y - 20 < q[1] < y + h + 20 for q in pos.values())
                    para_fora = (pos[k] - np.mean(list(pos.values()), 0)) @ {"l": (-1, 0), "r": (1, 0), "t": (0, -1), "b": (0, 1)}[s]
                    caminhos = sum(q[4] * (x - q[2] < q[0] < x + w + q[2] and y - q[3] < q[1] < y + h + q[3]) for q in caminho)
                    opcoes[k].append((s, fora * 20 + pontos * 3000 + caminhos - para_fora, (x, y, w, h)))

            def cobre(p, q):
                """Área em que duas etiquetas se cobrem, com uma folga entre elas."""
                (x, y, w, h), (a, b, c_, d) = p, q
                return max(0, min(x + w, a + c_) - max(x, a) + 8) * max(0, min(y + h, b + d) - max(y, b) + 8)

            # Decide os lados em conjunto, guardando as melhores combinações a cada cidade.
            melhores = [(0, ())]
            for k in cods:
                melhores = sorted(((v + custo + 4 * sum(cobre(cx, q[1]) for q in ja), ja + ((s, cx),))
                                   for v, ja in melhores for s, custo, cx in opcoes[k]), key=lambda m: m[0])[:200]
            for k, (s, _) in zip(cods, melhores[0][1]):
                lados[g, k] = s
        return lados

    def _codigos_do_final(self):
        """Cidades com etiqueta no resumo: a casa e as mais distantes que ficam à vista, sem uma encostar na outra."""
        rot, a, out = self.rot, self.rot.aero, {}
        cam = Camera(rot.C[-1], float(rot.R[-1]), float(rot.CY[-1]))
        for k in sorted(a, key=lambda k: (k != rot.casa, -angulo(a[k]["p"], a[rot.casa]["p"]))):
            P = a[k]["p"][None]
            if len(out) == 6 or not cam.visivel(P * 1.0005)[0]:
                continue
            x, y = cam.projetar(P)[0][0]
            h, w = self.etiqueta(k, True).shape[:2]
            cx, cy = self.lugar("l" if x < W / 2 else "r", x, y, w, h)
            if all(cx > u + l + 10 or u > cx + w + 10 or cy > v + m + 10 or v > cy + h + 10 for u, v, l, m in out.values()):
                out[k] = (cx, cy, w, h)
        return list(out)

    @staticmethod
    def colar(im, a, x, y, al):
        x, y = int(round(x)), int(round(y))
        h, w = a.shape[:2]
        x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
        if x1 <= x0 or y1 <= y0 or al < .01:
            return
        s = a[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
        m, r = s[..., 3:] * (al / 255), im[y0:y1, x0:x1, :3]
        r[:] = (r * (1 - m) + s[..., 2::-1] * m + .5).astype(np.uint8)

    def texto(self, im, s, x, base, f, cor=(255, 255, 255), al=1, centro=False):
        k = (s, id(f), cor)
        if k not in self.cache:
            a, d = f.getmetrics()
            t = Image.new("RGBA", (int(f.getlength(s)) + 8, a + d + 4), cor + (0,))
            ImageDraw.Draw(t).text((4, 0), s, font=f, fill=cor + (255,))
            self.cache[k] = np.array(t), a
        t, a = self.cache[k]
        w = t.shape[1] - 8
        self.colar(im, t, x - 4 - (w / 2 if centro else 0), base - a, al)
        return w

    def hodometro(self, im, s, x, base, f, al):
        dw = f.getlength("0")
        for ch in s:
            if ch.isdigit():
                self.texto(im, ch, x + dw / 2, base, f, al=al, centro=True)
                x += dw
            else:
                x += self.texto(im, ch, x, base, f, al=al)
        return x

    # ---------- mapa
    def fronteiras(self, im, cam, i):
        R, er = cam.R, np.linalg.norm(cam.olho)
        c, hz = cam.olho / er, math.acos(1 / er)
        acesos = [(p, i - f) for f, p in self.chegadas if 0 <= i - f < 44]
        if i < 28:
            acesos.append((self.rot.aero[self.rot.casa]["pais"], i + 16))

        def linhas(aneis, cheio=None):
            for r in aneis:
                ok = (r @ cam.olho) > 1.0
                if not ok.any():
                    continue
                q, z = cam.projetar(r)
                # Bem de perto há pontos muito fora da tela: ligados entre si, riscariam o mapa.
                dentro = ok & (z > 0) & (np.abs(q - 1000) < 7000).all(-1)
                q = np.round(np.clip(q, -6000, 8000) * 16).astype(np.int32)
                if cheio is not None:
                    cheio.append(q[ok])
                idx = np.where(dentro)[0]
                for s in np.split(idx, np.where(np.diff(idx) > 1)[0] + 1):
                    if len(s) > 1:
                        yield q[s]

        m = np.zeros((H, W), np.uint8)
        base = self.p10 if R > 1500 else self.p50
        fora = lambda cc, rad: angulo(cc, c) - rad > hz
        for _, aneis, cc, rad, corta in base + (self.estados if R > 1500 else []):
            if corta or rad * R < 14 or fora(cc, rad):
                continue
            for s in linhas(aneis):
                cv2.polylines(m, [s], False, 255, 1, cv2.LINE_AA, 4)
        im[:] = cv2.add(im, cv2.merge([cv2.convertScaleAbs(m, alpha=.24)] * 4))
        for pais, t in acesos:
            k = min(1, t / 9) * min(1, (44 - t) / 16)
            f, o = np.zeros((H, W), np.uint8), np.zeros((H, W), np.uint8)
            for p, aneis, cc, rad, _ in base:
                if p != pais or rad * R < 2 or fora(cc, rad):
                    continue
                cheio = []
                for s in linhas(aneis, cheio):
                    cv2.polylines(o, [s], False, 255, 3, cv2.LINE_AA, 4)
                if cheio:
                    cv2.fillPoly(f, cheio, 255, cv2.LINE_AA, 4)
            z = cv2.addWeighted(f, .17 * k, o, .62 * k, 0)
            im[:] = cv2.add(im, cv2.merge([z, cv2.convertScaleAbs(z, alpha=.86), cv2.convertScaleAbs(z, alpha=.55), z]))

    # ---------- quadro
    def quadro(self, i):
        rot, q = self.rot, self.rot.q[i]
        ts, li, p, vg = rot.trechos, q["leg"], q["p"], q["viagem"]
        fim, voando = vg == -2, li >= 0 and q["p"] < 1
        cam = Camera(rot.C[i], float(rot.R[i]), float(rot.CY[i]))
        im = np.empty((H, W, 4), np.uint8)
        self.lib.render(im.ctypes.data_as(ctypes.c_void_p), W, H, cam.vetor(), *self.regiao(rot.C[i]))
        self.fronteiras(im, cam, i)
        im[..., 3] = 255
        k = min(1, (i - rot.final) / 14) * .6 if fim else min(1, max(0, (i - 6) / 14))
        if k > 0:
            r = im[1230:, :, :3]
            r[:] = cv2.multiply(r, 1 - self.sombra * k, dtype=cv2.CV_8U)

        sf = cairo.ImageSurface.create_for_data(im, cairo.FORMAT_ARGB32, W, H, W * 4)
        g = cairo.Context(sf)
        g.set_line_cap(cairo.LINE_CAP_ROUND)
        g.set_line_join(cairo.LINE_JOIN_ROUND)

        def traco(v, larg, cor, a, dash=()):
            pen = False
            for (x, y), ok in zip(cam.projetar(v)[0], cam.visivel(v)):
                if not ok or abs(x) > 9000 or abs(y) > 9000:
                    pen = False
                    continue
                (g.line_to if pen else g.move_to)(x, y)
                pen = True
            g.set_dash(list(dash))
            g.set_line_width(larg)
            g.set_source_rgba(*cor, a)
            g.stroke()

        for j, t in enumerate(ts[:li + 1]):
            v = t["linha"]
            if j == li and voando:
                v = np.vstack([v[:int(p * (len(v) - 1)) + 1], em(v, p)[None]])
            atual = fim or t["viagem"] == vg
            if atual:
                traco(v, 12, (0, 0, 0), .22)
            traco(v, (5 if fim else 7) if atual else 3.5, rgb(CORES[t["viagem"] % len(CORES)]), 1 if atual else .5)
            if atual and not fim and t["tipo"] in TRACOS:
                traco(v, *TRACOS[t["tipo"]])
        if voando:
            v = ts[li]["linha"]
            traco(np.vstack([em(v, p)[None], v[int(p * (len(v) - 1)) + 1:]])[::-1], 5, (1, 1, 1), .75, (1, 15))

        pontos = {rot.casa: 0}
        for j, t in enumerate(ts[:li + 1]):
            if (j < li or p >= 1) and (fim or t["viagem"] == vg):
                pontos[t["b"]] = t["f1"]
        if voando:
            pontos.setdefault(ts[li]["a"], 0)
            pontos.setdefault(ts[li]["b"], None)
        for c, f0 in pontos.items():
            P = rot.aero[c]["p"]
            if not cam.visivel(P[None] * 1.0005)[0]:
                continue
            x, y = cam.projetar(P[None])[0][0]
            g.set_dash([])
            if f0 and 0 <= i - f0 < 16:  # onda no pouso
                t = (i - f0) / 16
                g.arc(x, y, 10 + 54 * chegada(t), 0, 7)
                g.set_line_width(5 * (1 - t) + 1)
                g.set_source_rgba(1, 1, 1, 1 - t)
                g.stroke()
            g.new_path()
            g.arc(x, y, 7 if fim else 9, 0, 7)
            g.set_source_rgba(1, 1, 1, 1)
            g.fill_preserve()
            g.set_line_width(3)
            g.set_source_rgba(.03, .06, .1, .9)
            g.stroke()
        sf.flush()

        ponto, forca = self.ponto_atual(i, li, fim)
        self.etiquetas(im, cam, i, li, p, vg, fim, voando, ts[li]["b"] if ponto else None, min(1, forca), len(ponto or ()))
        if not fim:
            self.aviao(im, cam, i, li, p, voando, max(0, 1 - forca * 1.5))
        if ponto and forca > .02:
            P = rot.aero[ts[li]["b"]]["p"]
            x, y = cam.projetar(P[None])[0][0]
            a, b = ts[li]["ponto"][1:]
            turisticos.desenhar_todos(im, x, y, ponto, forca, (i - a) / (b - a))
        self.numeros(im, i, li, p, fim, voando)
        return im

    def ponto_atual(self, i, li, fim):
        """Ponto turístico da chegada e o tamanho dele: cresce passando um pouco do ponto e depois encolhe."""
        if fim or li < 0 or not self.rot.trechos[li]["ponto"]:
            return None, 0
        nome, a, b = self.rot.trechos[li]["ponto"]
        if not a <= i < b:
            return None, 0
        t = min(1, (i - a) / 11) - 1
        return nome, max(0, 1 + 2.6 * t**3 + 1.6 * t * t) * chegada((b - i) / 7)

    def etiquetas(self, im, cam, i, li, p, vg, fim, voando, com_ponto=None, forca=0, n_pontos=1):
        rot, ts = self.rot, self.rot.trechos

        def por(c, al, lado, curta=False):
            P = rot.aero[c]["p"]
            if al < .02 or not cam.visivel(P[None] * 1.0005)[0]:
                return
            x, y = cam.projetar(P[None])[0][0]
            if not (-60 < x < W + 60 and -60 < y < H + 60):
                return
            e = self.etiqueta(c, curta)
            h, w = e.shape[:2]
            xx, yy = self.lugar(lado, x, y, w, h)
            if com_ponto and c == com_ponto:  # o ponto turístico fica em pé sobre a cidade: a etiqueta desce para baixo dele
                xx, yy = xx + (min(max(x - w / 2, 36), W - 36 - w) - xx) * forca, yy + (y + 52 - yy) * forca
            elif com_ponto:  # e as vizinhas que ficariam por baixo dele somem enquanto ele está na tela
                bx, by = cam.projetar(rot.aero[com_ponto]["p"][None])[0][0]
                lg = turisticos.largura(n_pontos)
                if xx < bx + lg and xx + w > bx - lg and yy < by + 135 and yy + h > by - turisticos.altura(n_pontos):
                    al *= 1 - forca
            if not fim:  # não passa por cima do contador
                al *= min(1, max(0, (1400 - yy - h) / 30))
            self.colar(im, e, xx, yy, al)

        if fim:
            for c in self.no_final:
                x = cam.projetar(rot.aero[c]["p"][None])[0][0][0]
                por(c, chegada((i - rot.final - 16) / 12), "l" if x < W / 2 else "r", True)
            return
        if vg < 0:
            return
        # Quem aparece: as cidades já visitadas neste enquadramento e o próximo destino.
        n = li if li >= 0 and ts[li]["viagem"] == vg else li + 1
        g, visto = rot.q[i].get("grupo", ts[n]["grupo"]), {}
        for t in ts:
            if t["grupo"] == g:
                if not visto:
                    inicio = rot.inicio_viagem[vg]
                    visto[t["a"]] = (inicio if t["f0"] - inicio <= 12 else t["f0"] - 15 - rot.q[t["f0"] - 1].get("pausa", 0)) - 6
                if i >= t["f0"]:
                    visto.setdefault(t["b"], t["f0"] + 2)
        for c, f0 in visto.items():
            al = chegada((i - f0) / 8)
            if ts[n]["longo"] and c == ts[n]["a"] and n == li:
                al *= max(0, 1 - max(0, p - .25) * 4)
            por(c, al, self.lados[g, c])

    def aviao(self, im, cam, i, li, p, voando, tamanho=1):
        ts = self.rot.trechos
        n = li if voando else min(li + 1, len(ts) - 1)
        t, pp = ts[n], (p if voando else (1.0 if li == len(ts) - 1 else 0.0))

        def eixos(t, pp):
            a, b = em(t["linha"], max(0, pp - .012)), em(t["linha"], min(1, pp + .012))
            f = norm(b - a)
            r = norm(np.cross(f, norm(em(t["chao"], pp))))
            return f, r, np.cross(r, f)

        frente, direita, cima = eixos(t, pp)
        pos = em(t["linha"], pp)
        alt = math.sin(math.pi * pp)**.6 if 0 < pp < 1 else 0
        quem, escala = t, .74 + .60 * alt
        if not voando and 0 <= li < len(ts) - 1:  # no chão: vira para o próximo trecho
            ant = ts[li]
            x = suave(min(1, max(0, (i - ant["f1"]) / max(1, t["f0"] - ant["f1"]))))
            u, f0 = norm(pos), eixos(ant, 1.0)[0]
            a0, a1 = norm(f0 - u * (f0 @ u)), norm(frente - u * (frente @ u))
            th = math.atan2(np.cross(a0, a1) @ u, a0 @ a1) * x
            frente = a0 * math.cos(th) + np.cross(u, a0) * math.sin(th)
            direita, cima = np.cross(frente, u), u
            if (ant["aviao"], ant["pintura"]) != (t["aviao"], t["pintura"]):  # troca de avião
                quem = ant if x < .5 else t
                escala *= abs(1 - 2 * x)
        if quem["outro"]:
            escala = escala / (.74 + .60 * alt)
        escala *= tamanho
        modelo = quem["aviao"]
        if modelo == "BALAO":
            return self.balao(im, cam, pos, alt, escala, i)
        if modelo == "HELICOPTERO":
            modelo, escala = f"HELICOPTERO_{i * 2 % 5}", escala * (1 + .25 * alt)
        if cam.visivel(pos[None])[0]:
            avioes.desenhar(im, cam, pos * 1.0008, norm(pos) * 1.0002, frente, direita, cima, modelo, quem["pintura"], escala, FOCO)

    def balao(self, im, cam, pos, alt, escala, i):
        """O balão fica em pé na tela, como os pontos turísticos, com a sombra no chão."""
        if escala < .05 or not cam.visivel(pos[None])[0]:
            return
        (x, y), (sx, sy) = cam.projetar(np.array([pos, norm(pos)]))[0]
        s = np.zeros((90, 160, 4), np.float32)
        cv2.ellipse(s, (80, 45), (max(1, int(38 * escala)), max(1, int(15 * escala))), 0, 0, 360, (0, 0, 0, 1), -1)
        s[..., 3] = cv2.GaussianBlur(s[..., 3], (0, 0), 6) * .5
        avioes.compor(im, s, int(sx - 80), int(sy - 45))
        turisticos.desenhar(im, x + 3 * math.sin(i / 9), y - 14 * alt, "balao", .80 * escala, i / 60, 14, False)

    def numeros(self, im, i, li, p, fim, voando):
        rot, ts, F = self.rot, self.rot.trechos, self.fonte
        if not fim:
            al = min(1, max(0, (i - rot.fim_intro + 6) / 12)) * min(1, max(0, (rot.final + 4 - i) / 10))
            km = sum(t["km"] for t in ts[:max(li, 0)]) + (ts[li]["km"] * p if li >= 0 else 0)
            n = li if voando or (li >= 0 and i < ts[li]["texto"]) else min(li + 1, len(ts) - 1)
            trecho = ts[n]["tipo"] if ts[n]["outro"] else f"voo {ts[n]['num']} de {rot.voos}"
            self.texto(im, f"{ts[n]['mes']}, {trecho}", 72, 1412, F(42, 600), al=al)
            x = self.hodometro(im, milhar(km), 70, 1522, F(116), al)
            self.texto(im, "km", x + 16, 1522, F(58, 600), CLARO, al)
            return
        t = i - rot.final

        def linha(k, s, x, y, f, cor=(255, 255, 255)):
            a = chegada((t - 6 - k * 4) / 12)
            self.texto(im, s, x, y + (1 - a) * 36, f, cor, a, True)

        c = chegada((t - 6) / 26)
        total = f"{int(rot.km // 1000 * c)} mil km" if rot.km >= 10000 else milhar(rot.km * c) + " km"
        voltas = rot.km / 40075
        linha(0, total, 540, 1262, F(150))
        if voltas >= .1:
            linha(1, f"ou {voltas:.1f}".replace(".", ",") + (" voltas" if voltas >= 1.95 else " volta") + " ao redor da Terra", 540, 1328, F(46, 600), CLARO)
        paises = len({a["pais"] for a in rot.aero.values()})
        lugares = sum(bool(a.get("lugar")) for a in rot.aero.values())
        dados = [(rot.voos, "voo", "voos"), (len(rot.aero) - lugares, "aeroporto", "aeroportos"), (paises, "país", "países")]
        if rot.voos < len(ts):
            meios = {t["meio"] for t in ts if t["outro"]}
            nome = {"terra": "por terra", "mar": "por mar"}.get(meios.pop() if len(meios) == 1 else "")
            dados.insert(1, (len(ts) - rot.voos, nome or "outro trecho", nome or "outros trechos"))
        colunas, tam = ((150, 385, 670, 925), 38) if len(dados) == 4 else ((215, 540, 865), 42)
        for k, (n, um, varios) in enumerate(dados):
            x = colunas[k]
            linha(2 + k, str(n), x, 1468, F(112))
            linha(2 + k, um if n == 1 else varios, x, 1524, F(tam, 600), CLARO)
