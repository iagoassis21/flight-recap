"""Pontos turísticos em 3D: cada um é montado com formas simples sobre uma base redonda de raio 1."""
import functools, math

import cv2
import numpy as np

import avioes
from veiculos import hx

RAIO = 104  # raio da base, em pixels
GRAMA, TERRA, FOLHA = hx("#6FA05A"), hx("#6B4B36"), hx("#3F7D46")


class Peca:
    """Junta as formas. O eixo z aponta para cima e cada face tem a própria cor."""

    def __init__(self, chao=GRAMA):
        self.f = []
        self.tronco(0, 0, -.16, 0, .90, 1, TERRA, 48)
        self.tronco(0, 0, 0, .035, 1, .97, chao, 48)

    def tri(self, a, b, c, cor):
        self.f.append((a, b, c, cor))

    def quad(self, a, b, c, d, cor):
        self.f += [(a, b, c, cor), (a, c, d, cor)]

    def tronco(self, x, y, z0, z1, r0, r1, cor, n=16, giro=0.0, achata=1.0):
        """Cilindro, cone ou prisma, conforme os raios e o número de lados."""
        a = np.arange(n) * 2 * math.pi / n + giro
        p = [(x + r0 * math.cos(t), y + r0 * achata * math.sin(t), z0) for t in a]
        q = [(x + r1 * math.cos(t), y + r1 * achata * math.sin(t), z1) for t in a]
        for i in range(n):
            j = (i + 1) % n
            self.quad(p[i], p[j], q[j], q[i], cor)
            self.tri((x, y, z1), q[i], q[j], cor)

    def caixa(self, x, y, z0, z1, lx, ly, cor, topo=1.0):
        """Bloco centrado em x, y. Topo menor que 1 inclina as paredes, como em um telhado."""
        b = [(x + sx * lx / 2, y + sy * ly / 2, z0) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        t = [(x + sx * lx / 2 * topo, y + sy * ly / 2 * topo, z1) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        for i in range(4):
            self.quad(b[i], b[(i + 1) % 4], t[(i + 1) % 4], t[i], cor)
        self.quad(*t, cor)

    def barra(self, a, b, r, cor, r2=None, n=6):
        a, b = np.array(a, float), np.array(b, float)
        d = (b - a) / np.linalg.norm(b - a)
        u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0))
        u /= np.linalg.norm(u)
        v, r2 = np.cross(d, u), r if r2 is None else r2
        ang = np.arange(n) * 2 * math.pi / n
        p = [tuple(a + r * (math.cos(t) * u + math.sin(t) * v)) for t in ang]
        q = [tuple(b + r2 * (math.cos(t) * u + math.sin(t) * v)) for t in ang]
        for i in range(n):
            j = (i + 1) % n
            self.quad(p[i], p[j], q[j], q[i], cor)
            self.tri(tuple(b), q[i], q[j], cor)
            self.tri(tuple(a), p[i], p[j], cor)

    def cupula(self, x, y, z, rx, ry, h, cor, n=20, m=8, expo=1.0):
        """Meia esfera; expo menor que 1 deixa o topo mais cheio."""
        g = [[(x + rx * math.cos(k * math.pi / 2 / m)**expo * math.cos(t), y + ry * math.cos(k * math.pi / 2 / m)**expo * math.sin(t),
               z + h * math.sin(k * math.pi / 2 / m)) for t in np.arange(n) * 2 * math.pi / n] for k in range(m + 1)]
        for k in range(m):
            for i in range(n):
                j = (i + 1) % n
                self.quad(g[k][i], g[k][j], g[k + 1][j], g[k + 1][i], cor)

    def volta(self, perfil, rx, ry, expo=1.0, n=64, a0=0.0, a1=360.0, x=0.0, y=0.0):
        """Gira um perfil em torno de um retângulo arredondado. Perfil: (afastamento, z, cor); a cor pode depender do ângulo.

        expo 1 dá uma elipse; quanto menor, mais quadrado. É a base das arquibancadas."""
        g = lambda v: math.copysign(abs(v)**expo, v)
        t = np.radians(np.linspace(a0, a1, n + 1))
        pt = lambda i, d, z: (x + (rx + d) * g(math.cos(t[i])), y + (ry + d) * g(math.sin(t[i])), z)
        for (d0, z0, _), (d1, z1, cor) in zip(perfil, perfil[1:]):
            for i in range(n):
                self.quad(pt(i, d0, z0), pt(i + 1, d0, z0), pt(i + 1, d1, z1), pt(i, d1, z1),
                          cor(math.degrees((t[i] + t[i + 1]) / 2)) if callable(cor) else cor)

    def campo(self, lx, ly, z=.05):
        """Gramado listrado com linhas brancas."""
        k = 8
        for i in range(k):
            self.caixa(-lx / 2 + lx * (i + .5) / k, 0, .03, z, lx / k, ly, hx("#4FA64B") if i % 2 else hx("#5DB956"))
        b = hx("#F4F8F2")
        for s in (-1, 1):
            self.caixa(0, s * ly * .46, z, z + .004, lx * .94, .012, b)
            self.caixa(s * lx * .47, 0, z, z + .004, .012, ly * .92, b)
            self.caixa(s * lx * .39, 0, z, z + .004, .010, ly * .46, b)
        self.caixa(0, 0, z, z + .004, .012, ly * .92, b)

    def arvore(self, x, y, s=1.0, cor=FOLHA):
        self.barra((x, y, .02), (x, y, .16 * s), .022 * s, TERRA)
        self.cupula(x, y, .13 * s, .12 * s, .12 * s, .17 * s, cor, 10, 4)
        self.tronco(x, y, .06 * s, .13 * s, .06 * s, .12 * s, cor * .85, 10)


def toquio():
    """Torre de Tóquio."""
    p, lar, bra = Peca(), hx("#F2502B"), hx("#F6F7F9")
    zs = [0, .26, .50, .72, .94, 1.16, 1.36, 1.54, 1.70, 1.84]
    larg = lambda z: .055 + .47 * (1 - z / 1.9)**2.3
    for k, (a, b) in enumerate(zip(zs, zs[1:])):
        wa, wb, cor = larg(a), larg(b), bra if k in (4, 6, 8) else lar
        ca = [(sx * wa, sy * wa, a + .03) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        cb = [(sx * wb, sy * wb, b + .03) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        for i in range(4):
            j = (i + 1) % 4
            p.barra(ca[i], cb[i], .034 - .002 * k, cor)
            p.barra(cb[i], cb[j], .020, cor)
            p.barra(ca[i], cb[j], .013, cor)
            p.barra(ca[j], cb[i], .013, cor)
    p.caixa(0, 0, 0, .13, .42, .42, hx("#C9CFD8"))
    p.caixa(0, 0, .90, .96, .46, .46, lar)
    p.caixa(0, 0, .96, 1.08, .43, .43, bra)
    p.caixa(0, 0, 1.00, 1.045, .44, .44, hx("#25405F"))
    p.caixa(0, 0, 1.52, 1.62, .22, .22, bra)
    p.barra((0, 0, 1.84), (0, 0, 2.12), .030, lar, .018)
    p.barra((0, 0, 2.12), (0, 0, 2.34), .016, bra, .006)
    for x, y, s in ((.74, .30, 1), (.60, -.58, 1.15), (-.72, -.40, 1), (-.62, .55, 1.1), (.05, .82, .9), (.02, -.84, .9)):
        p.arvore(x, y, s, hx("#F3A6BE"))
    return p


def kyoto():
    """Portais vermelhos do santuário Fushimi Inari."""
    p, ver, pre = Peca(), hx("#E8401C"), hx("#23211F")
    p.caixa(0, 0, .03, .05, .62, 1.7, hx("#C9C1B2"))
    for y, s in ((-.55, 1.0), (0, .92), (.52, .84)):
        for x in (-.46 * s, .46 * s):
            p.barra((x * 1.05, y, .05), (x * .97, y, 1.30 * s), .068 * s, ver, .058 * s, 12)
            p.tronco(x * 1.05, y, .04, .17, .088 * s, .080 * s, pre, 12)
        p.caixa(0, y, 1.00 * s, 1.09 * s, 1.16 * s, .085, ver)
        p.caixa(0, y, 1.27 * s, 1.37 * s, 1.30 * s, .13, ver)
        for lado in (-1, 1):  # a viga de cima sobe nas pontas
            p.barra((0, y, 1.41 * s), (lado * .80 * s, y, 1.49 * s), .062 * s, pre, .056 * s, 4)
        p.caixa(0, y - .055, 1.09 * s, 1.27 * s, .15 * s, .03, hx("#E9C46A"))
    for x, y, s, c in ((-.80, .10, 1.35, "#C8442F"), (.80, .22, 1.3, "#D9672E"), (-.68, -.60, 1, "#3F7D46"), (.72, -.52, 1, "#C8442F"), (-.55, .70, 1.2, "#3F7D46"), (.52, .74, 1.2, "#D9672E")):
        p.arvore(x, y, s, hx(c))
    return p


def osaka():
    """Castelo de Osaka."""
    p, par, tel, ouro = Peca(), hx("#F5F3EC"), hx("#4E9C88"), hx("#E3B341")
    p.caixa(0, 0, .03, .42, 1.22, 1.22, hx("#8B8A84"), .80)
    z, w = .42, .88
    for k in range(4):
        h = .21 - .012 * k
        p.caixa(0, 0, z, z + h, w, w, par)
        for s in (-1, 1):  # janelas
            for d in np.linspace(-.30, .30, 4):
                p.caixa(d * w, s * w / 2, z + .06, z + .14, .055, .02, hx("#2B3440"))
                p.caixa(s * w / 2, d * w, z + .06, z + .14, .02, .055, hx("#2B3440"))
        z += h
        p.caixa(0, 0, z - .02, z + .015, w + .24, w + .24, ouro)
        p.caixa(0, 0, z + .015, z + .15, w + .26, w + .26, tel, .66)
        z, w = z + .10, w - .17
    p.caixa(0, 0, z + .03, z + .22, .52, .40, tel, .22)
    for s in (-1, 1):
        p.barra((s * .13, 0, z + .19), (s * .19, 0, z + .34), .03, ouro, .008)
    for x, y, s in ((.80, .15, 1), (.70, -.52, 1), (-.80, -.2, 1), (-.62, -.66, .9), (.25, -.86, .9), (-.60, .66, 1.1), (.55, .72, 1.1)):
        p.arvore(x, y, s, hx("#F3A6BE") if x > 0 else FOLHA)
    return p


def rio():
    """Cristo Redentor."""
    p, ped = Peca(hx("#4C8A4A")), hx("#E9E4D8")
    p.tronco(0, 0, .02, .34, .88, .56, hx("#3E7B42"), 14, .2)
    p.tronco(.03, 0, .34, .62, .56, .27, hx("#5E7F4E"), 11, .5)
    p.tronco(0, 0, .60, .67, .30, .28, hx("#B9B3A6"), 24)
    p.caixa(0, 0, .67, .90, .22, .20, hx("#CFC9BB"), .86)
    p.tronco(0, 0, .90, 1.32, .135, .115, ped, 14, 0, .82)
    p.tronco(0, 0, 1.32, 1.66, .115, .150, ped, 14, 0, .70)
    p.tronco(0, 0, 1.66, 1.75, .150, .055, ped, 14, 0, .70)
    # Braços: a manga larga do manto cai reta embaixo do braço, e só a mão sai dela.
    manga = [(.00, 1.715, 1.36, .115), (.10, 1.705, 1.45, .092), (.20, 1.690, 1.545, .066), (.34, 1.685, 1.560, .056), (.54, 1.680, 1.545, .052)]
    for s in (-1, 1):
        for (x0, c0, b0, e0), (x1, c1, b1, e1) in zip(manga, manga[1:]):
            q = [[(s * x, e, b), (s * x, e, c), (s * x, -e, c), (s * x, -e, b)] for x, c, b, e in ((x0, c0, b0, e0), (x1, c1, b1, e1))]
            for i in range(4):
                p.quad(q[0][i], q[0][(i + 1) % 4], q[1][(i + 1) % 4], q[1][i], ped)
        p.quad(*q[1], hx("#D3CDBF"))
        p.barra((s * .52, 0, 1.635), (s * .70, 0, 1.635), .036, ped, .022, 8)  # mão
        p.barra((s * .05, -.105, 1.55), (s * .03, -.12, .94), .018, hx("#D3CDBF"), .018, 5)
    p.cupula(0, 0, 1.83, .070, .072, .085, ped, 14, 5)
    p.tronco(0, 0, 1.73, 1.83, .045, .070, ped, 14)
    for k in range(13):
        a = k * 2.4
        p.arvore(.76 * math.cos(a), .76 * math.sin(a), .85 + .25 * (k % 3) / 2, hx(("#2F6B3A", "#3F7D46", "#57934E")[k % 3]))
    return p


def porto_alegre():
    """Usina do Gasômetro, na beira do Guaíba."""
    p, par, jan, tij = Peca(), hx("#E8D3A8"), hx("#4A3B32"), hx("#A65A3C")
    p.caixa(0, -.70, .036, .05, 1.36, .50, hx("#4F93C8"))
    p.caixa(-.10, .08, .03, .62, 1.16, .56, par)
    p.caixa(-.10, .08, .62, .68, 1.22, .62, hx("#C9B083"))
    p.caixa(-.34, .08, .68, .86, .56, .44, par)
    p.caixa(-.34, .08, .86, .90, .60, .48, hx("#C9B083"))
    for x in np.linspace(-.58, .38, 7):
        for z0, z1 in ((.12, .30), (.36, .56)):
            for y in (-.205, .365):
                p.caixa(x, y, z0, z1, .088, .02, jan)
    for y in (-.06, .20):
        for z0, z1 in ((.12, .30), (.36, .56)):
            for x in (-.685, .485):
                p.caixa(x, y, z0, z1, .02, .10, jan)
    p.caixa(.36, .16, .03, .78, .34, .34, tij, .82)
    p.tronco(.36, .16, .70, 2.02, .118, .078, tij, 20)
    for z in (1.02, 1.40, 1.78):
        p.tronco(.36, .16, z, z + .06, .123 - .040 * (z - .7) / 1.32, .121 - .040 * (z - .7) / 1.32, hx("#F1E6D0"), 20)
    p.tronco(.36, .16, 2.02, 2.10, .094, .094, hx("#F1E6D0"), 20)
    for x, y, s in ((-.86, .10, 1), (.86, -.06, 1), (-.70, .56, 1.2), (-.20, .78, 1.2), (.30, .78, 1.1), (.72, .52, 1.2)):
        p.arvore(x, y, s)
    return p


def arena_gremio():
    """Arena do Grêmio."""
    p, bra, azul, gelo = Peca(hx("#8E9A8A")), hx("#F3F6F9"), hx("#0D80BF"), hx("#C9D3DC")
    escuro, vidro = hx("#1B2A3D"), hx("#2C5F8E")
    p.volta([(0, .03, bra), (0, .09, hx("#CFC6B8")), (-.10, .09, hx("#DDD5C8"))], .93, .84, .62)
    faixa = lambda a: vidro if int(a / 4.5) % 2 else escuro
    p.volta([(0, .09, bra), (.02, .20, faixa), (.03, .235, bra), (.05, .37, faixa), (.06, .40, azul)], .74, .65, .60, 80)
    nerv = lambda a: bra if int(a / 4.5) % 2 else hx("#E4EAF0")
    p.volta([(.07, .40, gelo), (.13, .44, bra), (.12, .50, bra), (.02, .565, nerv), (-.22, .59, nerv), (-.23, .565, gelo), (.03, .42, gelo)], .74, .65, .60, 80)
    p.volta([(-.03, .52, azul), (-.13, .41, azul), (-.14, .39, bra), (-.30, .25, azul), (-.30, .20, escuro)], .74, .65, .60, 80)
    p.campo(.86, .66, .25)  # mais alto que o real, para aparecer pelo vão
    for x, y in ((.93, .22), (-.94, .15), (.70, -.66), (-.72, -.64), (-.66, .70), (.68, .70)):
        p.arvore(x, y, .55)
    return p


def sao_januario():
    """Estádio de São Januário."""
    p, pre, bra, cin = Peca(hx("#9AA58E")), hx("#23262B"), hx("#F2F2EE"), hx("#A9ACAE")
    creme, tel = hx("#F1E7D0"), hx("#5B6167")
    p.volta([(-.30, .034, hx("#7FAE68")), (.02, .034, hx("#7FAE68"))], .66, .44, .80)
    # Ferradura: a arquibancada dá a volta por um lado só e deixa o outro aberto.
    setor = lambda a: bra if int((a - 20) / 19) % 3 == 1 else pre
    degraus = [(0, .04, cin)]
    for k in range(6):
        degraus += [(.042 * k, .10 + .05 * k, cin), (.042 * (k + 1), .10 + .05 * k, setor)]
    p.volta(degraus + [(.252, .42, cin), (.262, .42, bra), (.262, .04, hx("#D9D6CC"))], .60, .40, .80, 72, 20, 212)
    p.campo(.86, .52)
    # Social: a arquibancada coberta, com a fachada colonial virada para a rua.
    p.caixa(.02, -.60, .03, .27, 1.24, .20, creme)
    for k in range(4):
        p.caixa(.02, -.50 + .035 * k * -1, .03, .12 + .05 * k, 1.20, .05, pre if k % 2 else cin)
    p.caixa(.02, -.58, .425, .45, 1.28, .34, tel)
    for x in np.linspace(-.56, .60, 9):
        p.barra((x, -.64, .26), (x, -.64, .43), .010, bra)
    p.caixa(.02, -.705, .255, .285, 1.28, .025, bra)
    for x in np.linspace(-.54, .58, 13):
        if abs(x - .02) > .15:
            p.caixa(x, -.705, .07, .15, .045, .02, hx("#5A4A3C"))
            p.caixa(x, -.705, .18, .235, .045, .02, hx("#5A4A3C"))
    p.caixa(.02, -.72, .03, .40, .26, .07, creme)  # portada
    p.caixa(.02, -.72, .40, .50, .20, .07, creme, .45)
    p.caixa(.02, -.76, .03, .17, .10, .02, hx("#3A2E26"))
    p.barra((.02, -.755, .17), (.02, -.772, .17), .05, hx("#3A2E26"), n=16)
    p.caixa(.02, -.72, .385, .405, .29, .09, bra)
    p.barra((.02, -.72, .50), (.02, -.72, .66), .008, bra)
    p.caixa(.075, -.72, .59, .65, .10, .008, pre)
    for x, y in ((.80, .36), (.80, -.36), (-.60, .66), (-.86, -.22)):  # refletores
        p.barra((x, y, .03), (x, y, .74), .016, bra, .011)
        p.caixa(x, y, .72, .82, .15, .035, hx("#FFF6D6"))
    for x, y in ((.90, .12), (.90, -.12), (.52, .78), (-.84, .44)):
        p.arvore(x, y, .6)
    return p


def arena_baixada():
    """Arena da Baixada."""
    p, met, con = Peca(hx("#7C9A6B")), hx("#D5DADF"), hx("#8C9196")
    ver, pre, som = hx("#C8202F"), hx("#20242B"), hx("#AEB6BE")
    p.caixa(0, 0, .03, .07, 1.50, 1.16, hx("#B9BCBE"))
    p.volta([(0, .07, con), (0, .15, pre), (.0, .17, con), (.0, .27, ver), (.0, .29, con), (.0, .40, pre)], .66, .48, .12, 64)
    for x in np.linspace(-.68, .68, 13):  # pilares
        for y in (-.51, .51):
            p.caixa(x, y, .07, .42, .026, .05, met)
    for y in np.linspace(-.46, .46, 9):
        for x in (-.69, .69):
            p.caixa(x, y, .07, .42, .05, .026, met)
    # Cobertura metálica: uma caixa larga e baixa, com o vão no meio.
    X, Y, x1, y1, z0, z1 = .79, .60, .48, .33, .40, .55
    for s in (-1, 1):
        n = 44
        for i in range(n):  # laterais em lâminas
            c = met if i % 2 else som
            a, b = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
            p.quad((a * X, s * Y, z0), (b * X, s * Y, z0), (b * X * .985, s * Y * .98, z1), (a * X * .985, s * Y * .98, z1), c)
            p.quad((s * X, a * Y, z0), (s * X, b * Y, z0), (s * X * .985, b * Y * .98, z1), (s * X * .985, a * Y * .98, z1), c)
        for i in range(16):
            c, a, b = (met if i % 2 else hx("#E6EAED")), -1 + i / 8, -1 + (i + 1) / 8
            p.quad((a * X * .985, s * y1, z1), (b * X * .985, s * y1, z1), (b * X * .985, s * Y * .98, z1), (a * X * .985, s * Y * .98, z1), c)
        p.quad((s * x1, -y1, z1), (s * x1, y1, z1), (s * X * .985, y1, z1), (s * X * .985, -y1, z1), met)
        p.quad((-x1, s * y1, z1), (x1, s * y1, z1), (x1, s * y1, z0), (-x1, s * y1, z0), con)
        p.quad((s * x1, -y1, z1), (s * x1, y1, z1), (s * x1, y1, z0), (s * x1, -y1, z0), con)
        p.barra((s * x1 * .55, -y1, z1), (s * x1 * .55, y1, z1), .012, con)
    p.volta([(.10, .45, ver), (.0, .34, ver), (-.01, .33, pre), (-.09, .24, ver)], .50, .36, .25, 48)
    p.campo(.80, .52, .25)
    for x, y in ((-.90, .10), (.90, -.14), (.88, .22), (-.86, -.30), (-.40, .80), (.10, .84), (.55, .74), (-.50, -.76), (.05, -.80), (.52, -.76)):
        p.arvore(x, y, .8, hx("#2F6B3A"))
    return p


def paris():
    """Torre Eiffel."""
    p, fer, cla = Peca(), hx("#8A6A4C"), hx("#A5835F")
    zs = [0, .20, .40, .60, .82, 1.06, 1.32, 1.60, 1.88]
    larg = lambda z: .035 + .50 * math.exp(-1.75 * z)
    for k, (a, b) in enumerate(zip(zs, zs[1:])):
        cantos = lambda z: [(sx * larg(z), sy * larg(z), z + .03) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        ca, cb = cantos(a), cantos(b)
        for i in range(4):
            j = (i + 1) % 4
            p.barra(ca[i], cb[i], .046 * .86**k, fer)
            if k:
                p.barra(cb[i], cb[j], .016, fer)
                p.barra(ca[i], cb[j], .012, cla)
                p.barra(ca[j], cb[i], .012, cla)
    for i in range(4):  # arcos da base
        g = i * math.pi / 2
        arco = [(.37 * math.cos(t), -.42, .05 + .30 * math.sin(t)) for t in np.linspace(0, math.pi, 11)]
        arco = [(x * math.cos(g) - y * math.sin(g), x * math.sin(g) + y * math.cos(g), z) for x, y, z in arco]
        for a, b in zip(arco, arco[1:]):
            p.barra(a, b, .020, cla)
    for z, w in ((.42, .56), (.84, .29), (1.82, .11)):
        p.caixa(0, 0, z, z + .045, w, w, cla)
        p.caixa(0, 0, z + .045, z + .075, w * .92, w * .92, fer)
    p.barra((0, 0, 1.88), (0, 0, 2.16), .020, fer, .006)
    for s in (-1, 1):
        p.caixa(s * .68, 0, .035, .045, .16, 1.2, hx("#CDBF9F"))
        for y in (-.44, -.15, .15, .44):
            p.arvore(s * .86, y, .8)
        for x in (-.32, .32):
            p.arvore(x, s * .82, .9)
    return p


def londres():
    """Big Ben e o Parlamento."""
    p, ped, esc, tel = Peca(), hx("#D9BC85"), hx("#B8975F"), hx("#4C5B66")
    ouro = hx("#E3B341")
    p.caixa(-.36, 0, .03, 1.18, .30, .30, ped)
    for z in (.30, .55, .80, 1.05):
        p.caixa(-.36, 0, z, z + .025, .325, .325, esc)
    for d in (-.09, -.03, .03, .09):
        for s in (-1, 1):
            p.caixa(-.36 + d, s * .152, .10, 1.14, .018, .012, esc)
            p.caixa(-.36 + s * .152, d, .10, 1.14, .012, .018, esc)
    p.caixa(-.36, 0, 1.18, 1.52, .36, .36, ped)
    for v in ((0, -1), (0, 1), (1, 0), (-1, 0)):  # relógios
        c = np.array((-.36 + v[0] * .18, v[1] * .18, 1.35))
        d = np.array((*v, 0.))
        p.barra(c, c + d * .012, .135, ouro, n=24)
        p.barra(c, c + d * .020, .115, hx("#FBF8EC"), n=24)
        lado = np.array((-v[1], v[0], 0.))
        for q in (np.array((0, 0, .09)), lado * .06 + np.array((0, 0, -.03))):
            p.barra(c + d * .026, c + d * .026 + q, .010, hx("#20242B"))
    p.caixa(-.36, 0, 1.52, 1.56, .42, .42, ouro)
    p.caixa(-.36, 0, 1.56, 1.74, .36, .36, tel, .62)
    p.caixa(-.36, 0, 1.74, 1.82, .21, .21, ouro)
    p.caixa(-.36, 0, 1.82, 2.10, .23, .23, tel, .06)
    p.barra((-.36, 0, 2.08), (-.36, 0, 2.20), .010, ouro)
    p.caixa(.28, .04, .03, .46, .98, .34, ped)
    p.caixa(.28, .04, .46, .60, .98, .34, tel, .72)
    for x in np.linspace(-.12, .72, 9):
        for y in (-.135, .215):
            p.caixa(x, y, .10, .24, .045, .012, hx("#4A3F33"))
            p.caixa(x, y, .29, .41, .045, .012, hx("#4A3F33"))
            p.barra((x + .05, y, .03), (x + .05, y, .62), .014, esc, .004)
    p.caixa(0, -.70, .036, .05, 1.20, .30, hx("#4F93C8"))
    for x, y, s in ((-.80, .30, 1), (-.50, .66, 1.1), (.10, .72, 1.1), (.62, .58, 1), (-.84, -.16, .8)):
        p.arvore(x, y, s)
    return p


def curitiba():
    """Estufa do Jardim Botânico."""
    p, vid, fer = Peca(hx("#7DB662")), hx("#A9DCE6"), hx("#F7FAFB")
    p.caixa(0, .12, .03, .09, 1.62, .66, hx("#E5E1D6"))

    def nave(x, rx, ry, base, h):
        """Corpo de vidro com cúpula e nervuras brancas."""
        n = 8
        a = np.arange(n) * 2 * math.pi / n + math.pi / n
        p.tronco(x, .12, .09, base, rx, rx, vid, n, math.pi / n, ry / rx)
        m = 6
        perfil = [(math.cos(k * math.pi / 2 / m)**.72, base + h * math.sin(k * math.pi / 2 / m)) for k in range(m + 1)]
        pt = lambda t, f, z: (x + rx * f * math.cos(t), .12 + ry * f * math.sin(t), z)
        for (f0, z0), (f1, z1) in zip(perfil, perfil[1:]):
            for i in range(n):
                t, u = a[i], a[(i + 1) % n]
                p.quad(pt(t, f0, z0), pt(u, f0, z0), pt(u, f1, z1), pt(t, f1, z1), vid)
                p.barra(pt(t, f0 * 1.012, z0), pt(t, f1 * 1.012 + .001, z1), .017, fer, n=5)
                p.barra(pt(t, f0 * 1.012, z0), pt(u, f0 * 1.012, z0), .012, fer, n=5)
        for i in range(n):
            t, u = a[i], a[(i + 1) % n]
            p.barra(pt(t, 1.012, .09), pt(t, 1.012, base), .018, fer, n=5)
            meio = (t + (u - t + 2 * math.pi) % (2 * math.pi) / 2)
            p.barra(pt(meio, .95, .09), pt(meio, .95, base), .010, fer, n=5)
            z = (.09 + base) / 2
            p.barra(pt(t, 1.012, z), pt(u, 1.012, z), .010, fer, n=5)

    nave(-.52, .30, .27, .40, .34)
    nave(.52, .30, .27, .40, .34)
    nave(0, .40, .36, .66, .56)
    p.barra((0, .12, 1.21), (0, .12, 1.36), .016, fer, .006)
    p.caixa(0, -.56, .036, .045, .16, .70, hx("#E5E1D6"))
    for s in (-1, 1):  # canteiros geométricos
        for k, y in enumerate((-.34, -.56, -.76)):
            p.caixa(s * (.42 - .06 * k), y, .035, .085, .52 - .16 * k, .09, hx("#2F7A3D"))
            p.caixa(s * (.42 - .06 * k), y + .095, .035, .06, .46 - .16 * k, .06, hx(("#E5484D", "#F2B63C", "#B565D9")[k]))
    for x, y, s in ((-.62, .66, 1.2), (.62, .66, 1.2), (0, .82, 1.1), (-.88, .20, .8), (.88, .20, .8)):
        p.arvore(x, y, s)
    return p


PONTOS = {"toquio": toquio, "kyoto": kyoto, "osaka": osaka, "rio": rio, "sao_januario": sao_januario,
          "porto_alegre": porto_alegre, "arena_gremio": arena_gremio, "curitiba": curitiba, "arena_baixada": arena_baixada,
          "paris": paris, "londres": londres}
ESTADIOS = {"sao_januario", "arena_gremio", "arena_baixada"}  # vistos mais de cima, para o campo aparecer


@functools.lru_cache(None)
def malha(nome):
    f = PONTOS[nome]().f
    P = np.array([t[:3] for t in f], np.float64)
    N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ok = np.linalg.norm(N, axis=1) > 1e-9
    P, N, C = P[ok], N[ok], np.array([t[3] for t in f])[ok]
    return P, N / np.linalg.norm(N, axis=1, keepdims=True), C, np.arange(len(P) * 3, dtype=np.int32).reshape(-1, 3)


def desenhar_todos(im, x, y, nomes, forca, t):
    """Um ou mais pontos turísticos da mesma cidade, lado a lado."""
    n = len(nomes)
    tam = 1 if n == 1 else .92 if n == 2 else .74
    passo = 2.12 * RAIO * tam
    folga = passo * n / 2 + 24
    x = min(max(x, folga), im.shape[1] - folga)
    for k, nome in enumerate(nomes):
        desenhar(im, x + (k - (n - 1) / 2) * passo * forca, y, nome, forca * tam, t, 33 if nome in ESTADIOS else 18)


def largura(n):
    """Metade do espaço que n pontos turísticos ocupam na tela, em pixels."""
    return 150 if n == 1 else 2.12 * RAIO * (.92 if n == 2 else .74) * n / 2 + 30


def desenhar(im, x, y, nome, forca, t, inclina=20):
    """Desenha o ponto turístico em pé sobre (x, y), girando devagar. t vai de 0 a 1."""
    P, N, C, T = malha(nome)
    az, el = math.radians(26 - 44 * t), math.radians(inclina)
    ca, sa, ce, se = math.cos(az), math.sin(az), math.cos(el), math.sin(el)
    dir_ = np.array([ca, sa, 0])
    fundo = np.array([-sa * ce, ca * ce, -se])  # para onde a câmera olha
    cima = np.array([-sa * se, ca * se, ce])
    s = RAIO * forca
    v = P.reshape(-1, 3)
    tela = np.column_stack([x + s * (v @ dir_), y - s * (v @ cima), v @ fundo + 10])
    n = N * np.where(N @ fundo > 0, -1, 1)[:, None]
    luz = -.45 * dir_ + .75 * cima - .60 * fundo
    d = np.clip(n @ (luz / np.linalg.norm(luz)), 0, 1)
    cor = np.repeat(np.clip(C * (.46 + .66 * d)[:, None], 0, 1), 3, 0)
    m, x0, y0 = avioes.rasterizar(tela, cor, T, 3, 26)
    # Sombra no chão e contorno escuro, para destacar do mapa.
    h, w = m.shape[:2]
    chao = np.zeros((h, w, 4), np.float32)
    cv2.ellipse(chao, (int(x - x0 + 10 * forca), int(y - y0 + 16 * forca)), (int(s * 1.02), int(s * .42)), 0, 0, 360, (0, 0, 0, 1), -1)
    chao[..., 3] = cv2.GaussianBlur(chao[..., 3], (0, 0), 9) * .5
    halo = np.zeros_like(m)
    halo[..., 3] = cv2.GaussianBlur(cv2.dilate(m[..., 3], np.ones((3, 3))), (0, 0), 2.2) * .5
    for camada in (chao, halo, m):
        avioes.compor(im, camada, x0, y0)
