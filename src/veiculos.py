"""Modelos 3D de trens, carro, ônibus, navio e helicóptero. Medidas em relação à metade do comprimento.

Janelas, faróis e faixas são peças próprias, encostadas na lataria: a borda fica nítida sem precisar de malha densa.
"""
import numpy as np

hx = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
TAMANHO = {"TREM_BALA": 92, "TREM": 82, "CARRO": 46, "ONIBUS": 64, "NAVIO": 88, **{f"HELICOPTERO_{k}": 62 for k in range(5)}}  # metade do comprimento, em pixels
BRANCO, CINZA, ESCURO, METAL = hx("#F7F9FC"), hx("#AEB7C4"), hx("#12171F"), hx("#C9D0D9")
VIDRO = (hx("#111B28"), hx("#3A536C"))  # de baixo para cima, como um reflexo do céu
FAROL, FREIO = hx("#FFF8DC"), hx("#E0262C")


def suave(t, v, novo):
    """Curva que passa pelos pontos sem ondular entre eles (Hermite monótona)."""
    h, d = np.diff(t), np.diff(v) / np.diff(t)
    m = np.concatenate([[d[0]], np.where(d[1:] * d[:-1] > 0, 2 * d[1:] * d[:-1] / np.where(d[1:] + d[:-1] == 0, 1, d[1:] + d[:-1]), 0), [d[-1]]])
    i = np.clip(np.searchsorted(t, novo) - 1, 0, len(h) - 1)
    s = (novo - t[i]) / h[i]
    return (1 + 2 * s) * (1 - s)**2 * v[i] + s * (1 - s)**2 * h[i] * m[i] + s * s * (3 - 2 * s) * v[i + 1] + s * s * (s - 1) * h[i] * m[i + 1]


def bordas(a, b, r, n):
    """Posições de a até b e quanto a peça encolhe em cada uma, para arredondar os cantos com raio r."""
    if r <= 0:
        return np.linspace(a, b, n), np.zeros(n)
    k = np.linspace(0, np.pi / 2, 4)
    s = np.sign(b - a)
    meio = np.linspace(a + s * r, b - s * r, n)[1:-1]
    ini = a + s * r * (1 - np.sin(k))[::-1]
    enc = r * (1 - np.cos(k))[::-1]
    return np.concatenate([ini, meio, (a + b - ini)[::-1]]), np.concatenate([enc, meio * 0, enc[::-1]])


class Malha:
    def __init__(self):
        self.V, self.C, self.T = [], [], []

    def pronta(self):
        return self.V, self.C, self.T

    def grade(self, P, cor, volta=False):
        """Superfície a partir de uma grade de pontos (n, m, 3). volta: liga a última coluna à primeira."""
        n, m = P.shape[:2]
        if isinstance(cor, tuple):  # degradê ao longo da segunda direção
            t = np.linspace(0, 1, m)[:, None]
            cor = cor[0] * (1 - t) + cor[1] * t
        b = len(self.V)
        self.V.extend(map(tuple, P.reshape(-1, 3)))
        self.C.extend(np.broadcast_to(cor, P.shape).reshape(-1, 3))
        for i in range(n - 1):
            for j in range(m if volta else m - 1):
                p, q = b + i * m + j, b + i * m + (j + 1) % m
                self.T += [(p, q, p + m), (q, q + m, p + m)]

    def barra(self, a, b, r, cor, n=8, r2=None):
        a, b = np.array(a, float), np.array(b, float)
        d = (b - a) / np.linalg.norm(b - a)
        u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0))
        u /= np.linalg.norm(u)
        t = np.linspace(0, 2 * np.pi, n, endpoint=False)[:, None]
        anel = np.cos(t) * u + np.sin(t) * np.cross(d, u)
        r2 = r if r2 is None else r2
        self.grade(np.stack([a + r * anel, b + r2 * anel]), cor, True)
        for p, k in ((a, r), (b, r2)):
            self.grade(np.stack([p + k * anel, p + 0 * anel]), cor, True)

    def prisma(self, planta, z0, z1, cor, topo=None, chanfro=.01):
        """Bloco com a planta dada (n, 2), quina de cima chanfrada e topo fechado."""
        m = planta.mean(0)
        em = lambda k, z: np.column_stack([m + (planta - m) * k, np.full(len(planta), z)])
        k = 1 - chanfro / np.abs(planta - m).max(0)
        self.grade(np.stack([em(1, z0), em(1, z1 - chanfro)]), cor, True)
        self.grade(np.stack([em(1, z1 - chanfro), em(k, z1)]), cor, True)
        self.grade(np.stack([em(k, z1), em(0, z1)]), cor if topo is None else topo, True)

    def bloco(self, x0, x1, y0, y1, z0, z1, cor, r=.02, chanfro=.008, topo=None):
        t = np.linspace(0, np.pi / 2, 4)
        cantos = [(x1 - r, y1 - r, 0), (x0 + r, y1 - r, 1), (x0 + r, y0 + r, 2), (x1 - r, y0 + r, 3)]
        self.prisma(np.concatenate([np.column_stack([x + r * np.cos(t + q * np.pi / 2), y + r * np.sin(t + q * np.pi / 2)]) for x, y, q in cantos]), z0, z1, cor, topo, chanfro)

    def roda(self, x, y, r, larg, lado, raios=5, n=28):
        """Pneu e roda em pé, tocando o chão. lado: 1 ou -1, para onde a roda aparece."""
        t = np.linspace(0, 2 * np.pi, n, endpoint=False)

        def torno(perfil, cor):
            self.grade(np.stack([np.column_stack([x + q * np.cos(t), np.full(n, y + lado * o), r + q * np.sin(t)]) for q, o in perfil]), cor, True)
        m = larg / 2
        torno([(r * .68, m), (r * .90, m), (r * .985, m * .72), (r, m * .4), (r, -m * .6), (r * .9, -m), (0, -m)], hx("#1A1E26"))
        torno([(r * .68, m), (r * .62, m * .84), (r * .56, m * .8), (0, m * .92)], METAL)
        for k in range(raios):  # vãos entre os raios
            a = 2 * np.pi * (k + np.linspace(.2, .8, 4)) / raios + np.pi / 2
            f = lambda q, o: np.column_stack([x + q * np.cos(a), np.full(4, y + lado * o), r + q * np.sin(a)])
            self.grade(np.stack([f(r * .53, m * .86 + .003), f(r * .20, m * .92 + .003)]), hx("#2B313B"))


class Casco:
    """Corpo com cantos arredondados. Seções: (x, meia largura, base, topo), da frente para trás."""

    def __init__(self, M, secoes, canto=.45):
        self.M, self.canto = M, canto
        S = np.array(secoes, float)
        self.dobras = S[:, 0]
        t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))])
        self.D = np.column_stack([suave(t, S[:, k], np.linspace(0, t[-1], 500)) for k in range(4)])

    def anel(self, D, m):
        a = np.linspace(0, 2 * np.pi, m, endpoint=False)
        f = lambda v: np.sign(v) * np.abs(v)**self.canto
        x, w, z0, z1 = D.T[..., None]
        return np.stack(np.broadcast_arrays(x, w * f(np.cos(a)), (z0 + z1) / 2 + (z1 - z0) / 2 * f(np.sin(a))), 2)

    def corpo(self, cor, n=26, m=32, x0=9, x1=-9, baixo=None):
        """Desenha o corpo entre x0 e x1. Usa mais seções onde ele faz curva. baixo: cor da parte de baixo."""
        D = self.D[(self.D[:, 0] <= x0) & (self.D[:, 0] >= x1)]
        d = np.diff(D, axis=0)
        passo = np.linalg.norm(d, axis=1)
        u = d / (passo[:, None] + 1e-9)
        curva = np.concatenate([[0], np.linalg.norm(np.diff(u, axis=0), axis=1)])
        s = np.concatenate([[0], np.cumsum(passo / passo.sum() + 2.2 * curva / (curva.sum() + 1e-9))])
        D = np.column_stack([np.interp(np.linspace(0, s[-1], n), s, D[:, k]) for k in range(4)])
        P = self.anel(D, m)
        if baixo is not None:
            a, b = D[:, 2].min(), D[:, 3].max()
            cor = np.where((P[..., 2] < a + (b - a) * .12)[..., None], baixo, cor)
        self.M.grade(P, cor, True)

    def em(self, x):
        D = self.D[::-1]
        return [np.interp(x, D[:, 0], D[:, k]) for k in (1, 2, 3)]

    def _solta(self, P, para, fora, cor):
        """Afasta a peça da lataria e desenha."""
        N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))
        N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-12
        self.M.grade(P + fora * N * np.where(N @ np.array(para, float) < 0, -1, 1)[..., None], cor)

    def _colunas(self, a, b, lo, hi, r, n, m, dobras=()):
        p, enc = bordas(a, b, r, n)
        d = [q for q in dobras if min(a, b) + r < q < max(a, b) - r and np.abs(p - q).min() > .004]
        if d:  # a peça dobra junto com a lataria
            q = np.sort(np.concatenate([p, d]))[::1 if b > a else -1]
            k = np.argsort(p)
            p, enc = q, np.interp(q, p[k], enc[k])
        f = lambda k: k(p) if callable(k) else np.full(len(p), float(k))
        lo, hi = f(lo) + enc, f(hi) - enc
        t = np.linspace(0, 1, m)
        return np.repeat(p[:, None], m, 1), lo[:, None] * (1 - t) + hi[:, None] * t

    def lado(self, x0, x1, z0, z1, cor, r=0, n=2, m=3, fora=.004, lados=(1, -1)):
        """Peça nas laterais, entre x0 e x1 e entre as alturas z0 e z1 (números ou funções de x)."""
        x, z = self._colunas(x0, x1, z0, z1, r, n, m, self.dobras)
        w, a, b = self.em(x)
        v = np.clip((2 * z - a - b) / (b - a + 1e-9), -1, 1)
        y = w * np.maximum(0, 1 - np.abs(v)**(2 / self.canto))**(self.canto / 2)
        for s in lados:
            self._solta(np.stack([x, s * y, z], 2), (0, s, 0), fora, cor)

    def topo(self, x0, x1, y0, y1, cor, r=0, n=2, m=5, fora=.004):
        """Peça em cima, entre x0 e x1 e entre y0 e y1."""
        x, y = self._colunas(x0, x1, y0, y1, r, n, m, self.dobras)
        w, a, b = self.em(x)
        z = (a + b) / 2 + (b - a) / 2 * np.maximum(0, 1 - np.minimum(1, np.abs(y) / w)**(2 / self.canto))**(self.canto / 2)
        self._solta(np.stack([x, y, z], 2), (0, 0, 1), fora, cor)

    def ponta(self, y0, y1, z0, z1, cor, r=0, n=3, m=3, fora=.004, frente=1):
        """Peça na frente (ou atrás, com frente=-1), entre y0 e y1 e entre z0 e z1."""
        y, z = self._colunas(y0, y1, z0, z1, r, n, m)
        X, w, a, b = (self.D[::frente]).T
        e = 2 / self.canto
        k = (np.abs(y)[..., None] / (w + 1e-9))**e + np.abs((2 * z[..., None] - a - b) / (b - a + 1e-9))**e
        i = np.maximum(1, np.argmax(k <= 1, axis=2))
        pega = lambda q: np.take_along_axis(k, q[..., None], 2)[..., 0]
        k0, k1 = np.minimum(pega(i - 1), 9), pega(i)
        f = np.clip((k0 - 1) / (k0 - k1 + 1e-9), 0, 1)
        self._solta(np.stack([X[i - 1] + (X[i] - X[i - 1]) * f, y, z], 2), (frente, 0, 0), fora, cor)

    def caixa_de_roda(self, x, r, cor=ESCURO):
        arco = lambda q: np.maximum(self.em(q)[1] + .012, r / 1.16 + np.sqrt(np.maximum(0, r * r - (q - x)**2)))
        self.lado(x + r * .999, x - r * .999, lambda q: self.em(q)[1] + .010, arco, cor, n=17, m=6, fora=.006)


def pantografo(M, x, z, cor=ESCURO):
    for s in (-1, 1):
        M.barra((x + .05, s * .045, z), (x - .02, s * .02, z + .035), .005, cor, 5)
        M.barra((x - .02, s * .02, z + .035), (x + .035, s * .015, z + .07), .004, cor, 5)
    M.barra((x + .035, -.075, z + .07), (x + .035, .075, z + .07), .006, cor, 6)


def trem_bala():
    M = Malha()
    azul, saia = hx("#1C4FB8"), hx("#8C96A5")
    ponta = [(1 - .44 * s, .137 * (1 - (1 - s)**2.2)**.6 + .003, .022, .034 + .216 * s**.80) for s in np.linspace(0, 1, 14)]
    c = Casco(M, ponta + [(.40, .139, .02, .25), (0, .139, .02, .25), (-.40, .139, .02, .25)] + [(-x, w, a, b) for x, w, a, b in reversed(ponta)], .45)
    Casco(M, [(.88, .085, .012, .05), (.6, .125, .008, .1), (-.6, .125, .008, .1), (-.88, .085, .012, .05)], .4).corpo(ESCURO, 8, 20)
    for a, b, n in ((9, .306, 30), (.294, -.294, 4), (-.306, -9, 30)):  # três vagões
        c.corpo(BRANCO, n, 36, a, b, saia)
    Casco(M, [(.32, .126, .03, .238), (-.32, .126, .03, .238)], .45).corpo(ESCURO, 2, 28)  # sanfonas
    for a, b in ((.955, .306), (.294, -.294), (-.306, -.955)):
        alto = lambda x: np.minimum(.112, c.em(x)[2] * .60)
        c.lado(a, b, lambda x: alto(x) - .030 * np.clip((1 - np.abs(x)) / .4, .25, 1), alto, azul, n=14 if abs(a - b) > .6 else 3)
    for x in [.265 - k * .053 for k in range(11)] + [s * (.345 + k * .053) for k in range(5) for s in (1, -1)]:
        c.lado(x + .017, x - .017, .150, .188, VIDRO, .008)
    for s in (1, -1):
        c.topo(s * .800, s * .690, lambda x: -.088 + .10 * np.clip(np.abs(x) - .69, 0, 1), lambda x: .088 - .10 * np.clip(np.abs(x) - .69, 0, 1), VIDRO[0], .02, 5, 7)
        for y in (1, -1):
            c.topo(s * .925, s * .865, *sorted((y * .040, y * .068)), FAROL, .010, 5, 5, .008)
    for x in (.45, -.45):
        M.bloco(x - .10, x + .10, -.065, .065, .235, .262, CINZA)
    M.bloco(-.14, .02, -.06, .06, .235, .260, CINZA)
    pantografo(M, .12, .25)
    return M.pronta()


def trem():
    M = Malha()
    prata, laranja, teto = hx("#DCE1E8"), hx("#F07A1A"), hx("#8F99A8")
    c = Casco(M, [(.9985, .001, .14, .141), (.998, .10, .06, .22), (.985, .130, .05, .255), (.95, .143, .045, .27), (.5, .145, .045, .272), (-.5, .145, .045, .272),
                  (-.95, .143, .045, .27), (-.985, .130, .05, .255), (-.998, .10, .06, .22), (-.9985, .001, .14, .141)], .30)
    for a, b, n in ((9, .342, 10), (.326, -.326, 2), (-.342, -9, 10)):
        c.corpo(prata, n, 40, a, b)
    Casco(M, [(.35, .125, .06, .255), (-.35, .125, .06, .255)], .30).corpo(ESCURO, 2, 28)
    for a, b in ((.965, .342), (.326, -.326), (-.342, -.965)):
        c.lado(a, b, .118, .138, laranja, n=5)
        c.lado(a, b, .228, .243, laranja, n=5)
        c.topo(a - .02, b + .02, -.112, .112, teto, .02, 4, 5)
        m = (a + b) / 2
        for x in (m + .165, m - .165):  # portas
            c.lado(x + .040, x - .040, .062, .222, laranja, .006, 2, 3, .005)
            for k in (.018, -.018):
                c.lado(x + k + .013, x + k - .013, .148, .212, VIDRO, .005, 2, 3, .008)
        for x in (m + .075, m, m - .075, m + .245, m - .245):
            c.lado(x + .030, x - .030, .150, .214, VIDRO, .009)
        M.bloco(m - .11, m + .11, -.065, .065, .262, .292, METAL)
        for x in (m + .20, m - .20):  # truques e rodas
            M.bloco(x - .085, x + .085, -.105, .105, .025, .06, ESCURO)
            for k in (.045, -.045):
                for s in (1, -1):
                    M.roda(x + k, s * .105, .034, .03, s, 0, 14)
    for s in (1, -1):
        c.ponta(-.100, .100, .150, .235, VIDRO, .018, 5, 4, frente=s)
        c.ponta(-.115, .115, .068, .085, laranja, .004, 5, 2, frente=s)
        for y in (1, -1):
            c.ponta(*sorted((y * .062, y * .100)), .108, .130, FAROL if s > 0 else FREIO, .008, frente=s)
    pantografo(M, .20, .27)
    return M.pronta()


def carro():
    M = Malha()
    tinta, friso = hx("#E5383B"), hx("#6E0F13")
    c = Casco(M, [(.9985, .001, .29, .291), (.998, .20, .20, .38), (.975, .32, .15, .425), (.92, .385, .125, .46), (.78, .415, .115, .495), (.45, .425, .11, .545), (0, .43, .11, .570),
                  (-.55, .427, .11, .585), (-.84, .412, .125, .580), (-.95, .375, .15, .555), (-.990, .29, .20, .50), (-.9905, .001, .35, .351)], .40)
    c.corpo(tinta, 34, 40)
    cab = Casco(M, [(.54, .27, .49, .505), (.44, .315, .49, .575), (.26, .345, .49, .700), (.08, .355, .49, .800), (-.08, .357, .49, .832), (-.34, .355, .49, .830),
                    (-.58, .345, .49, .772), (-.78, .315, .49, .650), (-.90, .27, .49, .560)], .46)
    cab.corpo(tinta, 24, 36)
    cab.topo(.485, .125, -.268, .268, VIDRO, .05, 8, 7)
    cab.topo(-.560, -.815, -.250, .250, VIDRO, .05, 6, 7)
    alto = lambda x: cab.em(x)[1] + (cab.em(x)[2] - cab.em(x)[1]) * .845
    cab.lado(.345, -.115, .592, alto, VIDRO, .018, 10, 7, .006)
    cab.lado(-.155, -.640, .592, alto, VIDRO, .018, 10, 7, .006)
    for x in (.60, -.60):
        c.caixa_de_roda(x, .225)
        for s in (1, -1):
            M.roda(x, s * .368, .19, .15, s)
    linha = lambda x0, x1, z0, z1: c.lado(x0, x1, z0, z1, friso, n=4, m=13, fora=.007)
    for x in (.350, -.132, -.60):  # contorno das portas
        linha(x + .005, x - .005, .20 if x > -.5 else .44, .555)
    linha(.350, -.36, .195, .204)
    linha(.36, -.36, .135, .165)
    for x in (-.035, -.505):  # maçanetas
        c.lado(x + .04, x - .04, .470, .490, METAL, .008, fora=.012)
    c.ponta(-.215, .215, .200, .285, ESCURO, .03, 7, 3)  # grade
    c.ponta(-.215, .215, .236, .247, METAL, 0, 7, 2, .008)
    c.ponta(-.075, .075, .300, .335, BRANCO, .008, 3, 2)
    c.ponta(-.085, .085, .345, .395, BRANCO, .008, 3, 2, frente=-1)
    c.ponta(-.30, .30, .175, .215, ESCURO, .015, 7, 3, frente=-1)
    for y in (1, -1):
        c.ponta(*sorted((y * .225, y * .365)), .330, .405, FAROL, .03, 6, 4)
        c.ponta(*sorted((y * .215, y * .370)), .400, .490, hx("#8E0F14"), .03, 6, 4, frente=-1)
        c.ponta(*sorted((y * .245, y * .310)), .205, .245, FAROL, .018, 3, 3)
        M.bloco(.265, .335, *sorted((y * .375, y * .475)), .575, .645, tinta, .025, .012)  # retrovisores
    return M.pronta()


def onibus():
    """Ônibus de viagem."""
    M = Malha()
    faixa = hx("#12A594")
    c = Casco(M, [(1.0005, .001, .33, .331), (1, .17, .09, .575), (.990, .205, .07, .600), (.965, .222, .058, .616), (.92, .23, .052, .622), (0, .23, .05, .625), (-.94, .23, .052, .622),
                  (-.975, .220, .06, .612), (-.995, .195, .08, .590), (-.9955, .001, .33, .331)], .24)
    c.corpo(BRANCO, 26, 44, baixo=CINZA)
    c.lado(.955, -.965, .355, .540, hx("#1B2735"), .025, 6)  # faixa de vidros
    for k in range(7):
        x = .765 - k * .268
        c.lado(x + .125, x - .125, .372, .525, VIDRO, .018, 2, 4, .008)
    c.lado(.965, -.975, .262, .305, faixa, n=6)
    c.lado(-.52, -.975, .305, lambda x: .305 + .05 * np.clip((-.52 - x) / .12, 0, 1), faixa, n=8)
    c.lado(.965, -.975, .238, .248, faixa, n=6)
    for x in (.40, .13, -.14):  # bagageiros
        c.lado(x + .122, x - .122, .085, .220, hx("#DCE1E8"), .012)
        c.lado(x + .025, x - .025, .195, .206, ESCURO, .004, fora=.007)
    c.lado(.955, .815, .085, .540, hx("#1B2735"), .02, 3, 3, .006, (-1,))  # porta
    c.lado(.940, .830, .100, .520, VIDRO, .015, 3, 3, .010, (-1,))
    for x in (.66, -.46, -.69):
        c.caixa_de_roda(x, .115)
        for s in (1, -1):
            M.roda(x, s * .200, .098, .075, s, 8)
    c.ponta(-.195, .195, .300, .555, VIDRO, .035, 7, 5)  # para-brisa
    c.ponta(-.004, .004, .310, .545, ESCURO, 0, 2, 2, .007)
    c.ponta(-.12, .12, .562, .592, ESCURO, .008, 5, 2)  # letreiro
    c.ponta(-.195, .195, .245, .285, faixa, .006, 7, 2)
    c.ponta(-.09, .09, .150, .215, ESCURO, .015, 4, 2)
    c.ponta(-.045, .045, .105, .130, METAL, .005, 3, 2)
    c.ponta(-.160, .160, .385, .555, VIDRO, .03, 6, 4, frente=-1)
    c.ponta(-.110, .110, .130, .260, hx("#8C96A5"), .012, 6, 4, .009, -1)
    for z in (.155, .185, .215):
        c.ponta(-.095, .095, z, z + .012, ESCURO, 0, 4, 2, .012, -1)
    for y in (1, -1):
        c.ponta(*sorted((y * .110, y * .190)), .150, .210, FAROL, .022, 5, 4, .008)
        c.ponta(*sorted((y * .145, y * .192)), .150, .300, FREIO, .015, 3, 3, frente=-1)
        M.barra((.97, y * .20, .575), (1.045, y * .245, .555), .008, ESCURO, 6)  # retrovisores
        M.bloco(1.025, 1.06, *sorted((y * .222, y * .272)), .435, .56, ESCURO, .012, .01)
    M.bloco(-.02, .30, -.12, .12, .60, .665, METAL, .04, .015)  # ar-condicionado
    for x in (.07, .14, .21):
        M.bloco(x - .012, x + .012, -.08, .08, .66, .669, hx("#8C96A5"), .006, .002)
    M.bloco(-.62, -.47, -.09, .09, .60, .645, METAL, .03, .012)
    return M.pronta()


def navio():
    """Navio de cruzeiro."""
    M = Malha()
    azul, conves, verm = hx("#173A6B"), hx("#D9B07C"), hx("#D8343A")
    ouro, laranja = hx("#F2B632"), hx("#F07A1A")
    vidro = (hx("#22384F"), hx("#4B6C8A"))
    # Casco: a proa é mais longa em cima do que na linha d'água.
    t = np.concatenate([np.linspace(0, .45, 16)**1.5 / .45**.5, np.linspace(.45, 1, 7)[1:]])
    larg = lambda s: .168 * np.clip(1 - (1 - np.clip(s / .36, 0, 1))**2.1, 0, 1) * (1 - .14 * np.clip((s - .85) / .15, 0, 1)**2)
    borda = lambda s: .175 + .040 * np.clip(1 - s / .45, 0, 1)**1.6

    def linha(h, s):
        """Metade do contorno a uma altura (0 a 1): x, y, z."""
        proa = .86 + .14 * h**.8
        return np.column_stack([proa - s * (proa + .985 + .015 * h), larg(s) * (.80 + .20 * h**.6) * (.75 + .25 * h)**(1 - np.clip(s / .4, 0, 1)), .02 + (borda(s) - .02) * h])

    def faixa(h0, h1, cor, n=3, fora=0):
        a = [linha(h, t) + (0, fora, 0) for h in np.linspace(h0, h1, n)]
        for s in (1, -1):
            M.grade(np.stack(a, 1) * (1, s, 1), cor)
        popa = np.stack([a_[-1] for a_ in a])
        M.grade(np.stack([popa, popa * (1, -1, 1)]), cor)

    faixa(0, .16, verm, 2)
    faixa(.16, .20, BRANCO, 2)
    faixa(.20, .66, azul, 4)
    faixa(.66, 1, BRANCO, 3)
    d = linha(1, t) - (0, 0, .010)
    M.grade(np.stack([d, d * (1, -1, 1)]), conves)
    for x in np.arange(.50, -.88, -.046):  # escotilhas
        s = (1 - x) / 2
        y, z = np.interp(s, t, linha(.76, t)[:, 1]), np.interp(s, t, linha(.76, t)[:, 2])
        a = np.linspace(0, 2 * np.pi, 8, endpoint=False)
        for q in (1, -1):
            p = np.column_stack([x + .008 * np.cos(a), np.full(8, q * (y + .003)), z + .008 * np.sin(a)])
            M.grade(np.stack([p, 0 * p + p.mean(0)]), vidro[0], True)

    def andar(a, b, w, z0, z1, n, janelas=True):
        """Andar com a frente arredondada."""
        g = np.linspace(-np.pi / 2, np.pi / 2, 15)
        r = w * .85
        q = np.linspace(0, np.pi / 2, 4)
        k = .03
        frente = np.column_stack([a - r + r * np.cos(g), w * np.sin(g)])
        tras = np.concatenate([np.column_stack([b + k - k * np.sin(q), w - k + k * np.cos(q)]), np.column_stack([b + k - k * np.cos(q), -w + k - k * np.sin(q)])])
        M.prisma(np.concatenate([frente, tras]), z0, z1, BRANCO, hx("#E9EDF2"), .005)
        if not janelas:
            return
        h = z1 - z0
        fita = lambda e, z: np.column_stack([a - r + (r + e) * np.cos(g[2:-2]), (w + e) * np.sin(g[2:-2]), np.full(len(g) - 4, z)])
        M.grade(np.stack([fita(.003, z0 + h * .32), fita(.003, z0 + h * .74)], 1), vidro)
        for x in np.linspace(a - r - .02, b + .06, n):
            for s in (1, -1):
                p = lambda u, v: (x + u * .0125, s * (w + .003), z0 + h * v)
                M.grade(np.array([[p(-1, .26), p(-1, .80)], [p(1, .26), p(1, .80)]]), vidro)

    andar(.60, -.90, .146, .165, .222, 38)
    andar(.53, -.82, .138, .222, .276, 34)
    andar(.46, -.74, .128, .276, .328, 30)
    andar(.38, -.60, .112, .328, .376, 24)
    M.bloco(.28, .37, -.165, .165, .330, .374, BRANCO, .02, .006)  # ponte de comando
    M.grade(np.array([[(.374, y, .342), (.374, y, .364)] for y in (-.150, .150)]), vidro)
    for s in (1, -1):
        M.grade(np.array([[(x, s * .168, .342), (x, s * .168, .364)] for x in (.355, .295)]), vidro)
    M.bloco(-.02, .20, -.075, .075, .370, .384, BRANCO, .03, .004)  # piscina
    M.bloco(0, .18, -.055, .055, .376, .387, hx("#3FB4E6"), .025, .002)
    for x in (-.07, -.12, -.17):
        for y in (.05, -.05):
            M.bloco(x - .014, x + .014, y - .030, y + .030, .376, .384, laranja, .006, .002)
    for y in (1, -1):  # botes
        for x in np.linspace(.30, -.58, 8):
            b = Malha()
            f = Casco(b, [(x + .044, .001, .238, .246), (x + .036, .011, .230, .254), (x + .015, .016, .226, .258), (x - .015, .016, .226, .258), (x - .036, .011, .230, .254), (x - .044, .001, .238, .246)], .8)
            f.corpo(laranja, 8, 12, baixo=BRANCO)
            k = len(M.V)
            M.V += [(p[0], p[1] + y * .157, p[2]) for p in b.V]
            M.C += b.C
            M.T += [tuple(np.array(q) + k) for q in b.T]
    a = np.linspace(0, 2 * np.pi, 20, endpoint=False)  # chaminé inclinada, com listras
    elipse = lambda h, k=1: np.column_stack([-.40 - .05 * h + (.088 - .016 * h) * k * np.cos(a), (.056 - .010 * h) * k * np.sin(a), np.full(20, .372 + .150 * h)])
    for h0, h1, cor in ((0, .45, BRANCO), (.45, .62, ouro), (.62, 1, azul)):
        M.grade(np.stack([elipse(h0), elipse(h1)]), cor, True)
    M.grade(np.stack([elipse(1), elipse(1, .78)]), azul, True)
    M.grade(np.stack([elipse(.97, .78), elipse(.97, 0)]), ESCURO, True)
    M.barra((.25, 0, .37), (.235, 0, .47), .009, BRANCO, 8, .005)  # mastro e radares
    M.barra((.24, -.045, .435), (.24, .045, .435), .005, BRANCO, 6)
    for x, y, r in ((.16, .07, .020), (.16, -.07, .020), (-.54, 0, .024)):
        f = Casco(M, [(x + r, .001, .376 + r, .380 + r), (x + r * .7, r * .7, .376 + r * .3, .376 + r * 1.7), (x, r, .376, .376 + 2 * r), (x - r * .7, r * .7, .376 + r * .3, .376 + r * 1.7), (x - r, .001, .376 + r, .380 + r)], 1)
        k = len(M.V)
        f.corpo(BRANCO, 8, 12)
        M.V[k:] = [(p[0], p[1] + y, p[2]) for p in M.V[k:]]
    return M.pronta()


def helicoptero(fase=0):
    """Helicóptero. As pás mudam de posição conforme a fase, para o rotor girar no vídeo."""
    M = Malha()
    tinta, escuro = hx("#E5383B"), hx("#23272F")
    c = Casco(M, [(.80, .012, .26, .29), (.785, .065, .205, .345), (.74, .125, .155, .415), (.66, .170, .118, .480), (.54, .203, .095, .545), (.36, .220, .082, .592), (.15, .222, .08, .604),
                  (-.05, .218, .085, .604), (-.20, .185, .125, .596), (-.34, .125, .230, .575), (-.46, .072, .340, .545), (-.62, .052, .395, .535), (-.95, .030, .452, .532), (-1, .006, .480, .504)], .74)
    c.corpo(tinta, 40, 36)
    cinto = lambda x: .27 + .235 * np.clip((.10 - x) / .75, 0, 1)**1.35
    c.lado(.700, -.93, lambda x: cinto(x) - .030 + .016 * np.clip(-x, 0, 1), lambda x: cinto(x) + .012 - .008 * np.clip(-x, 0, 1), BRANCO, .010, 26, 3)
    for y in (1, -1):  # bolha da frente, em duas metades
        c.ponta(*sorted((y * .012, y * .165)), lambda q: .300 + .10 * np.abs(q), lambda q: .553 - 1.6 * q * q, VIDRO, .018, 9, 9)
        c.ponta(*sorted((y * .050, y * .105)), .185, .235, FAROL, .02, 4, 3)
    arco = lambda x: c.em(x)[2] - .115
    c.lado(.465, .245, .318, arco, VIDRO, .03, 5, 5)
    c.lado(.205, -.055, .318, arco, VIDRO, .03, 5, 5)
    for x in (.225, -.080):  # portas
        c.lado(x + .004, x - .004, .13, .50, hx("#6E0F13"), n=2, m=11, fora=.006)
    for x in (.175, -.030):
        c.lado(x + .025, x - .025, .235, .250, METAL, .006, fora=.010)
    m = Casco(M, [(.26, .01, .575, .60), (.22, .075, .565, .650), (.10, .105, .56, .690), (-.12, .105, .56, .690), (-.27, .070, .55, .650), (-.33, .02, .55, .60)], .6)
    m.corpo(tinta, 16, 24)
    m.lado(.14, -.02, .610, .655, ESCURO, .015, 3, 3)
    for s in (1, -1):
        M.barra((-.20, s * .075, .635), (-.30, s * .095, .645), .024, METAL, 10)  # escapamentos

    def aleta(pontos, e, cor, giro):
        """Placa fina com a borda chanfrada. giro leva (comprimento, largura, espessura) para (x, y, z)."""
        P = np.array(pontos, float)
        m = P.mean(0)
        f = lambda k, h: np.array([giro(*(m + (p - m) * k), h) for p in P])
        M.grade(np.stack([f(0, -e), f(.88, -e), f(1, 0), f(.88, e), f(0, e)]), cor, True)

    pe = lambda x, z, h: (x, h, z)
    aleta([(-.80, .505), (-.90, .52), (-1.03, .80), (-.955, .80)], .012, tinta, pe)
    aleta([(-.922, .66), (-.974, .66), (-1.035, .803), (-.950, .803)], .0145, BRANCO, pe)
    aleta([(-.86, .475), (-.95, .475), (-1.0, .36), (-.95, .36)], .010, tinta, pe)
    for s in (1, -1):
        aleta([(-.70, .03), (-.82, .03), (-.82, .20), (-.74, .20)], .009, tinta, lambda x, y, h, s=s: (x, s * y, .487 + h))
        aleta([(-.725, .195), (-.83, .195), (-.85, .212), (-.73, .212)], .034, BRANCO, lambda x, y, h, s=s: (x, s * y, .487 + h))
        tubo = [(.66, .10), (.62, .055), (.56, .028), (.48, .02), (-.36, .02)]  # esquis
        for (x0, z0), (x1, z1) in zip(tubo, tubo[1:]):
            M.barra((x0, s * .25, z0), (x1, s * .25, z1), .016, CINZA, 8)
        for x in (.34, -.12):
            for (y0, z0), (y1, z1) in (((.25, .02), (.215, .085)), ((.215, .085), (.10, .135))):
                M.barra((x, s * y0, z0), (x, s * y1, z1), .014, CINZA, 8)
    M.barra((0, 0, .68), (0, 0, .785), .026, CINZA, 12)
    M.barra((0, 0, .750), (0, 0, .772), .060, escuro, 16, .070)
    M.barra((0, 0, .772), (0, 0, .806), .070, escuro, 16, .030)
    M.barra((-.96, .010, .66), (-.96, .048, .66), .016, CINZA, 10)

    def pa(c, d, n, comp, larg, cor):
        """Pá: centro, direção, lado e medidas. A raiz é mais estreita e a ponta é amarela."""
        c, d, n = (np.array(k, float) for k in (c, d, n))
        cima = np.cross(d, n)
        for trecho, tinta_ in ((((.05, .45), (.16, .5), (.22, 1), (.86, .92)), cor), (((.86, .92), (.985, .88), (1, .6)), hx("#FFD23F"))):
            M.grade(np.array([[c + d * comp * q + n * larg * k * u + cima * larg * .16 * (1 - u * u) for u in (-1, 0, 1)] for q, k in trecho]), tinta_)

    for k in range(4):
        t = np.pi / 2 * (k + fase / 5) + .4
        pa((0, 0, .785), (np.cos(t), np.sin(t), 0), (-np.sin(t), np.cos(t), 0), .88, .036, escuro)
        pa((-.96, .046, .66), (np.cos(t), 0, np.sin(t)), (-np.sin(t), 0, np.cos(t)), .15, .016, escuro)
    return M.pronta()


VEICULOS = {"TREM_BALA": trem_bala, "TREM": trem, "CARRO": carro, "ONIBUS": onibus, "NAVIO": navio,
            **{f"HELICOPTERO_{k}": (lambda k=k: helicoptero(k)) for k in range(5)}}
