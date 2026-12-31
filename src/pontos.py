"""Pontos turísticos em 3D: cada um é montado com formas simples sobre uma base redonda de raio 1."""
import functools, math

import cv2
import numpy as np

import avioes
from veiculos import hx, suave

RAIO = 104  # raio da base, em pixels
GRAMA, TERRA, FOLHA = hx("#6FA05A"), hx("#6B4B36"), hx("#3F7D46")


class Peca:
    """Junta as formas. O eixo z aponta para cima e cada face tem a própria cor."""

    def __init__(self, chao=GRAMA):
        self.f = []
        if chao is None:  # sem base, para o que fica no ar
            return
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

    def torno(self, x, y, perfil, cor, n=16, giro=0.0):
        """Gira um perfil [(altura, raio), ...] em torno de um eixo em pé. A cor pode depender do gomo."""
        a = np.arange(n + 1) * 2 * math.pi / n + giro
        for (z0, r0), (z1, r1) in zip(perfil, perfil[1:]):
            for i in range(n):
                pt = lambda t, r, z: (x + r * math.cos(t), y + r * math.sin(t), z)
                self.quad(pt(a[i], r0, z0), pt(a[i + 1], r0, z0), pt(a[i + 1], r1, z1), pt(a[i], r1, z1), cor(i) if callable(cor) else cor)

    def arco(self, x, y, z, larg, alt, cor, lado=(0, -1), n=8):
        """Porta ou janela em arco, encostada na parede. Lado: para onde ela olha."""
        dx, dy = -lado[1], lado[0]
        r = larg / 2
        borda = [(-r, z), (r, z)] + [(r * math.cos(t), z + alt - r + r * math.sin(t)) for t in np.linspace(0, math.pi, n + 1)]
        pts = [(x + u * dx, y + u * dy, v) for u, v in borda]
        for a, b in zip(pts[1:], pts[2:]):
            self.tri(pts[0], a, b, cor)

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


def catedral_rio():
    """Catedral de São Sebastião, no Rio, com a torre do sino ao lado."""
    p, con, cla, esc = Peca(hx("#7FA868")), hx("#A2978A"), hx("#C2B8A9"), hx("#4A443E")
    X, R0, R1, z0, z1 = -.17, .74, .30, .06, 1.26
    raio = lambda z: R0 + (R1 - R0) * (z - z0) / (z1 - z0)
    p.tronco(X, 0, .03, .06, .80, .78, hx("#CFC8BA"), 40)
    n = 15
    for k in range(n):  # fileiras de janelas entre lajes de concreto
        a, b = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n
        m = a + (b - a) * .56
        p.torno(X, 0, [(a, raio(a) - .012), (m, raio(m) - .012)], lambda i: con if i % 2 else esc, 72)
        p.torno(X, 0, [(m, raio(m) - .012), (m, raio(m) + .012), (b, raio(b) + .012), (b, raio(b) - .012)], con, 36)
    p.tronco(X, 0, z1 - .02, z1 + .01, R1, R1 - .01, cla, 36)
    for k in range(4):  # quatro faixas lisas com os vitrais, do chão ao topo
        g = -math.pi / 2 + k * math.pi / 2
        u, v = np.array((math.cos(g), math.sin(g))), np.array((-math.sin(g), math.cos(g)))
        pt = lambda d, r, z: (X + u[0] * r + v[0] * d, u[1] * r + v[1] * d, z)
        ini, fim = (.21 if k == 0 else z0), z1 + .06
        for w0, w1, f, cor in ((.205, .135, .045, cla), (.150, .092, .056, hx("#3D4654"))):
            topo = fim if cor is cla else z1 - .02
            a0, a1 = raio(ini) + f, raio(topo) + f
            p.quad(pt(-w0, a0, ini), pt(w0, a0, ini), pt(w1, a1, topo), pt(-w1, a1, topo), cor)
            for s in (-1, 1):
                p.quad(pt(s * w0, a0, ini), pt(s * w1, a1, topo), pt(s * w1, a1 - .10, topo), pt(s * w0, a0 - .10, ini), cor)
            p.quad(pt(-w1, a1, topo), pt(w1, a1, topo), pt(w1, a1 - .10, topo), pt(-w1, a1 - .10, topo), cor)
            if cor is cla:
                p.quad(pt(-w1, a1 - .10, topo), pt(w1, a1 - .10, topo), pt(w1, a1 - .10, z1), pt(-w1, a1 - .10, z1), cor)
        for j, z in enumerate(np.linspace(ini + .05, z1 - .10, 13)):  # vidros coloridos
            w = .125 - .050 * (z - z0) / (z1 - z0)
            c = hx(("#3E9A5F", "#C9443A", "#3C72C4", "#E0AE3C")[k])
            for d in (-.5, .5):
                p.quad(*(pt(d * w + e * w * .40, raio(zz) + .060, zz) for e, zz in ((-1, z), (1, z), (1, z + .045), (-1, z + .045))), c)
    for a, b, r in ((X, 0, .0), ):  # cruz no teto
        p.caixa(a, b, z1 + .01, z1 + .03, .44, .10, hx("#DCE9F2"))
        p.caixa(a, b, z1 + .01, z1 + .03, .10, .44, hx("#DCE9F2"))
    p.caixa(X, -.76, .06, .20, .40, .16, esc)  # entrada
    p.caixa(X, -.79, .20, .23, .50, .22, cla)
    tx, ty = .78, -.20  # torre do sino, vazada
    zs = np.linspace(.03, 1.02, 7)
    w = lambda z: .125 - .075 * z
    for a, b in zip(zs, zs[1:]):
        for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
            p.barra((tx + sx * w(a), ty + sy * w(a), a), (tx + sx * w(b), ty + sy * w(b), b), .017, cla, n=4)
        p.caixa(tx, ty, b - .012, b + .012, 2 * w(b) + .05, 2 * w(b) + .05, con)
    p.barra((tx, ty, 1.02), (tx, ty, 1.34), .014, cla)
    p.barra((tx - .075, ty, 1.24), (tx + .075, ty, 1.24), .014, cla)
    for x, y, s in ((.62, .52, 1.1), (.84, .22, .9), (.50, -.72, .9), (-.72, .62, .8), (.24, .84, 1)):
        p.arvore(x, y, s)
    return p


def catedral_porto_alegre():
    """Catedral Metropolitana Nossa Senhora Madre de Deus, em Porto Alegre."""
    p, ped, cla, esc = Peca(), hx("#D9B79A"), hx("#EAD2BA"), hx("#4B3A33")
    cob, azul, ouro = hx("#5E6A63"), hx("#2F6FD0"), hx("#E8BE4A")
    p.caixa(0, 0, .03, .07, 1.30, 1.46, hx("#CDC5B8"))
    for k in range(3):
        p.caixa(0, -.72 - .03 * k, .03, .10 - .02 * k, .66, .06, hx("#DDD6CA"))
    p.caixa(0, .12, .07, .60, .62, 1.10, ped)  # nave
    p.caixa(0, .12, .60, .72, .66, 1.12, cob, .30)
    p.caixa(0, .26, .07, .60, 1.12, .46, ped)  # braços da cruz
    p.caixa(0, .26, .60, .72, 1.14, .48, cob, .40)
    for s in (-1, 1):
        p.cupula(s * .56, .26, .46, .17, .19, .20, cob, 14, 5)
        p.tronco(s * .56, .26, .07, .46, .17, .17, ped, 14)
    p.cupula(0, .66, .46, .24, .20, .20, cob, 16, 5)
    p.tronco(0, .66, .07, .46, .24, .24, ped, 16, 0, .84)
    # Cúpula: tambor com colunas, gomos escuros e lanterna.
    p.tronco(0, .26, .60, .76, .37, .36, ped, 28)
    p.torno(0, .26, [(.76, .315), (1.00, .315)], lambda i: esc if i % 2 else cla, 32)
    p.tronco(0, .26, 1.00, 1.05, .365, .355, cla, 28)
    perfil = [(1.05 + .43 * math.sin(t), .345 * math.cos(t)**.86 + .002) for t in np.linspace(0, 1.36, 9)]
    p.torno(0, .26, perfil, cob, 32)
    for i in range(16):
        t = i * math.pi / 8
        q = [(1.012 * r * math.cos(t), .26 + 1.012 * r * math.sin(t), z) for z, r in perfil[::2]]
        for a, b in zip(q, q[1:]):
            p.barra(a, b, .011, hx("#8A968E"), n=4)
    p.tronco(0, .26, 1.45, 1.49, .115, .115, cla, 14)
    p.torno(0, .26, [(1.49, .080), (1.62, .080)], lambda i: esc if i % 2 else cla, 16)
    p.tronco(0, .26, 1.62, 1.65, .100, .100, cla, 14)
    p.cupula(0, .26, 1.65, .085, .085, .10, cob, 14, 4)
    p.barra((0, .26, 1.74), (0, .26, 1.92), .010, ouro)
    p.barra((-.045, .26, 1.86), (.045, .26, 1.86), .010, ouro)
    # Fachada: corpo central com o portal e o mosaico azul, e alas com colunas.
    y = -.50
    p.caixa(0, y + .06, .07, .62, 1.16, .22, ped)
    p.caixa(0, y + .04, .60, .645, 1.22, .28, cla)
    p.caixa(0, y + .03, .07, .92, .50, .26, ped)
    p.caixa(0, y + .02, .90, .945, .56, .31, cla)
    f = y - .115
    for a, b, c in (((-.27, f, .945), (.27, f, .945), (0, f, 1.08)), ((-.27, y + .16, .945), (.27, y + .16, .945), (0, y + .16, 1.08))):
        p.tri(a, b, c, ped)
    for s in (-1, 1):
        p.quad((s * .29, f - .02, .94), (s * .29, y + .17, .94), (0, y + .17, 1.095), (0, f - .02, 1.095), cla)
    p.barra((0, f + .02, 1.08), (0, f + .02, 1.20), .009, cla)
    p.barra((-.03, f + .02, 1.16), (.03, f + .02, 1.16), .009, cla)
    f = y - .104
    for x, w in ((-.13, .105), (0, .120), (.13, .105)):
        p.arco(x, f, .665, w + .03, .215, ouro)
        p.arco(x, f - .004, .675, w, .190, azul)
        p.caixa(x, f - .008, .685, .775, .040, .006, hx("#E9D9B8"))
        p.caixa(x, f - .008, .775, .805, .024, .006, hx("#D8A27A"))
    p.arco(0, f, .07, .27, .46, cla)
    p.arco(0, f - .004, .07, .21, .42, esc)
    for x in (-.215, -.165, .165, .215):
        p.barra((x, f - .015, .07), (x, f - .015, .60), .017, cla, n=8)
    for s in (-1, 1):  # alas
        p.caixa(s * .36, y - .052, .09, .36, .20, .012, esc)
        for x in (.27, .33, .39, .45):
            p.barra((s * x, y - .07, .07), (s * x, y - .07, .37), .014, cla, n=8)
        p.caixa(s * .36, y - .062, .37, .40, .24, .05, cla)
        p.caixa(s * .36, y - .056, .43, .55, .20, .012, ouro)
        p.caixa(s * .36, y - .062, .44, .54, .185, .012, azul)
        for d in (-.05, 0, .05):
            p.caixa(s * .36 + d, y - .070, .45, .52, .022, .006, hx("#E9D9B8"))
    for s in (-1, 1):  # torres sineiras
        x, yt = s * .56, y + .05
        p.caixa(x, yt, .07, .70, .24, .27, ped)
        p.caixa(x, yt, .60, .645, .29, .32, cla)
        p.barra((x, yt - .136, .49), (x, yt - .142, .49), .058, cla, n=16)
        p.barra((x, yt - .140, .49), (x, yt - .146, .49), .044, hx("#5F7F92"), n=16)
        p.caixa(x, yt - .137, .18, .34, .075, .01, esc)
        p.caixa(x, yt, .70, 1.02, .21, .23, ped)
        for lado, d in (((0, -1), .118), ((0, 1), .118), ((1, 0), .108), ((-1, 0), .108)):
            p.arco(x + lado[0] * d, yt + lado[1] * d, .73, .105, .235, esc, lado)
        p.caixa(x, yt, 1.02, 1.06, .27, .29, cla)
        p.torno(x, yt, [(1.06, .080), (1.24, .080)], lambda i: esc if i % 2 else cla, 16)
        p.tronco(x, yt, 1.24, 1.275, .105, .105, cla, 14)
        p.cupula(x, yt, 1.275, .088, .088, .11, cob, 14, 4)
        p.barra((x, yt, 1.37), (x, yt, 1.52), .009, ouro)
        p.barra((x - .032, yt, 1.465), (x + .032, yt, 1.465), .009, ouro)
    for x, yy, s in ((-.82, -.30, .9), (.82, -.30, .9), (-.84, .16, 1), (.84, .16, 1), (-.66, .66, 1.1), (.66, .66, 1.1)):
        p.arvore(x, yy, s)
    return p


def roma():
    """Coliseu."""
    p, ped, cla, esc = Peca(hx("#A9B27C")), hx("#D8B98C"), hx("#EAD3AB"), hx("#5B4330")
    p.volta([(.10, .034, cla), (.10, .05, hx("#CFC2A6")), (-.80, .05, hx("#CFC2A6"))], .80, .66, 1, 48)
    arcos = lambda a: esc if int(a / 3) % 2 else ped

    def andares(rx, ry, zs, a0, a1, d=0):
        perfil = [(d, zs[0], ped)]
        for a, b in zip(zs, zs[1:]):
            h = b - a
            perfil += [(d, a + h * .14, ped), (d, a + h * .74, arcos), (d, a + h * .84, ped), (d + .022, a + h * .84, cla), (d + .022, b, cla), (d, b, cla)]
        p.volta(perfil + [(d - .07, zs[-1], cla), (d - .07, zs[0], ped)], rx, ry, 1, int((a1 - a0) / 3), a0, a1)

    andares(.76, .62, (.05, .27, .48), 0, 360)
    andares(.80, .66, (.05, .29, .52, .75), 105, 297)
    p.volta([(0, .75, ped), (0, .82, ped), (0, .87, lambda a: esc if int(a / 3) % 4 == 1 else ped), (0, .95, ped), (.02, .95, cla), (.02, .98, cla), (-.06, .98, cla), (-.06, .72, ped)], .80, .66, 1, 56, 120, 288)
    degraus = [(-.07, .46, cla)]
    for k in range(6):
        degraus += [(-.07 - .055 * k, .42 - .055 * k, ped), (-.12 - .055 * k, .42 - .055 * k, cla)]
    p.volta(degraus + [(-.40, .08, esc)], .76, .62, 1, 48)
    p.tronco(0, 0, .05, .085, .37, .37, hx("#B98F63"), 32, 0, .62)
    for x in np.linspace(-.24, .24, 6):  # corredores embaixo da arena
        p.caixa(x, 0, .085, .13, .025, .32 * (1 - (x / .34)**2)**.5, hx("#8C6A48"))
    for x, y, s in ((.90, -.28, .7), (-.92, -.10, .7), (.52, .80, .8), (-.56, .78, .8), (-.48, -.80, .7), (.40, -.86, .7)):
        p.arvore(x, y, s, hx("#4C7A3F"))
    return p


def nova_york():
    """Estátua da Liberdade."""
    p, ver, som, ped = Peca(hx("#4F93C8")), hx("#8CC7AE"), hx("#6FAE97"), hx("#D8C8A8")
    ouro = hx("#F2C14B")
    p.tronco(0, 0, .035, .07, .88, .84, hx("#7DB662"), 32)
    for k in range(11):  # forte em estrela
        a, b, c = (2 * math.pi * (k + d) / 11 + .14 for d in (0, .5, 1))
        q = [(.68 * math.cos(b), .68 * math.sin(b)), (.50 * math.cos(a), .50 * math.sin(a)), (.50 * math.cos(c), .50 * math.sin(c))]
        for m, n in ((q[1], q[0]), (q[0], q[2])):
            p.quad((*m, .07), (*n, .07), (*n, .20), (*m, .20), hx("#B9A98B"))
        for m, n in ((q[1], q[0]), (q[0], q[2])):
            p.tri((0, 0, .20), (*m, .20), (*n, .20), hx("#CDBF9F"))
    p.caixa(0, 0, .20, .32, .56, .56, ped, .90)
    p.caixa(0, 0, .32, .72, .40, .40, ped, .84)
    p.caixa(0, 0, .72, .77, .42, .42, hx("#EADDC2"))
    for v in ((0, -1), (0, 1), (1, 0), (-1, 0)):
        for d in (-.09, 0, .09):
            p.arco(v[0] * .186 - v[1] * d, v[1] * .186 + v[0] * d, .44, .055, .20, hx("#5E5342"), v)
    # Manto com pregas: cada gomo alterna o tom.
    p.torno(0, 0, [(.77, .165), (.95, .150), (1.15, .128), (1.32, .118), (1.40, .125), (1.47, .10), (1.51, .045)], lambda i: ver if i % 2 else som, 18)
    p.barra((-.10, -.07, 1.42), (.11, -.10, .98), .036, som, .028)
    p.tronco(0, 0, 1.49, 1.56, .040, .040, ver, 12)
    p.torno(0, -.005, [(1.54, .035), (1.58, .060), (1.63, .066), (1.69, .056), (1.72, .02)], ver, 14)
    p.caixa(0, -.066, 1.60, 1.625, .018, .020, som)
    p.tronco(0, -.005, 1.655, 1.685, .078, .082, ver, 16)
    for k in range(7):  # coroa
        t = math.radians(k * 30)
        d = np.array((math.cos(t), 0, math.sin(t)))
        p.barra(np.array((0, -.005, 1.67)) + d * .06, np.array((0, -.005, 1.67)) + d * .17, .013, ver, .002, 5)
    p.barra((-.10, 0, 1.42), (-.19, -.01, 1.66), .044, ver, .034, 8)  # braço da tocha
    p.barra((-.19, -.01, 1.66), (-.205, -.01, 1.88), .032, ver, .024, 8)
    p.tronco(-.205, -.01, 1.88, 1.93, .022, .055, som, 12)
    p.torno(-.205, -.01, [(1.93, .032), (1.98, .042), (2.05, .020), (2.09, .001)], ouro, 10)
    p.barra((.11, 0, 1.40), (.17, -.05, 1.22), .042, ver, .034, 8)  # braço da tábua
    p.barra((.17, -.05, 1.22), (.13, -.13, 1.24), .032, ver, .026, 8)
    p.quad((.10, -.155, 1.14), (.21, -.10, 1.14), (.21, -.10, 1.37), (.10, -.155, 1.37), som)
    p.quad((.11, -.135, 1.14), (.22, -.08, 1.14), (.22, -.08, 1.37), (.11, -.135, 1.37), ver)
    for x, y, s in ((.70, .30, .7), (-.70, .30, .7), (.10, .78, .8), (-.36, .70, .8), (.46, .64, .7), (.72, -.24, .6), (-.72, -.24, .6)):
        p.arvore(x, y, s)
    return p


def gize():
    """Pirâmides de Gizé e a Esfinge."""
    p, are, som = Peca(hx("#E3C68C")), hx("#D9B370"), hx("#C49B5A")

    def piramide(x, y, base, alt, capa=None):
        n = 13
        for k in range(n):
            w = base * (1 - k / n)
            c = capa if capa is not None and k >= n - 4 else (are if k % 2 else are * .93)
            p.caixa(x, y, .03 + alt * k / n, .03 + alt * (k + 1) / n, w, w, c, 1 - .55 / (n - k) if k < n - 1 else .05)

    piramide(.20, .16, .94, .98)
    piramide(-.46, .34, .72, .80, hx("#EFE0BC"))
    piramide(-.70, -.14, .34, .32)
    x0, y0 = .02, -.58  # Esfinge, olhando para a direita
    p.caixa(x0, y0, .03, .05, .84, .32, hx("#CDA866"))
    p.caixa(x0 - .06, y0, .05, .20, .50, .17, som, .86)
    p.cupula(x0 - .24, y0, .12, .11, .10, .13, som, 12, 4)
    for s in (-1, 1):
        p.caixa(x0 + .28, y0 + s * .065, .05, .10, .28, .052, som)
    p.caixa(x0 + .15, y0, .16, .27, .12, .12, som, .8)
    p.caixa(x0 + .15, y0, .25, .40, .13, .19, are, .62)  # pano da cabeça
    p.caixa(x0 + .19, y0, .27, .39, .10, .09, hx("#E6C486"), .9)
    for s in (-1, 1):
        p.caixa(x0 + .242, y0 + s * .022, .335, .350, .006, .018, hx("#5B4330"))
    for x, y in ((.72, -.42), (.84, -.12), (-.44, -.74)):  # palmeiras
        p.barra((x, y, .03), (x + .02, y, .30), .018, hx("#8A6A45"), .012)
        for k in range(8):
            t = k * math.pi / 4
            a, b = (x + .02, y, .30), (x + .02 + .08 * math.cos(t), y + .08 * math.sin(t), .335)
            p.barra(a, b, .014, FOLHA, .012, 4)
            p.barra(b, (x + .02 + .14 * math.cos(t), y + .14 * math.sin(t), .27), .012, FOLHA, .003, 4)
    return p


def agra():
    """Taj Mahal."""
    p, mar, som, esc = Peca(), hx("#F7F3EC"), hx("#DDD5C8"), hx("#8C8A93")
    ouro = hx("#E3B341")
    p.caixa(0, .16, .03, .08, 1.36, 1.14, hx("#B9694A"))
    p.caixa(0, .22, .08, .17, 1.22, 1.06, mar)
    c = .22
    bulbo = lambda x, y, z, r, h: p.torno(x, y, [(z, r * .86), (z + h * .16, r * .98), (z + h * .32, r), (z + h * .50, r * .90), (z + h * .68, r * .66), (z + h * .83, r * .34), (z + h * .94, r * .10), (z + h, .002)], mar, 20)
    q = .37  # corpo quadrado com os cantos cortados
    k = .13
    cant = [(q, -q + k), (q, q - k), (q - k, q), (-q + k, q), (-q, q - k), (-q, -q + k), (-q + k, -q), (q - k, -q)]
    for i in range(8):
        a, b = cant[i], cant[(i + 1) % 8]
        p.quad((a[0], a[1] + c, .17), (b[0], b[1] + c, .17), (b[0], b[1] + c, .64), (a[0], a[1] + c, .64), mar)
        p.tri((0, c, .64), (a[0], a[1] + c, .64), (b[0], b[1] + c, .64), som)
        m, d = np.array(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)), np.array((b[0] - a[0], b[1] - a[1]))
        lado = np.array((d[1], -d[0])) / np.linalg.norm(d)
        if i % 2:
            for z in (.20, .42):
                p.arco(*(m + lado * .006 + (0, c)), z, .10, .18, esc, lado)
        else:
            f = m + lado * .02 + (0, c)
            t = np.array((-lado[1], lado[0])) * .155
            p.quad((*(f - t), .17), (*(f + t), .17), (*(f + t), .72), (*(f - t), .72), mar)
            p.quad((*(f - t), .72), (*(f + t), .72), (*(f + t - lado * .05), .72), (*(f - t - lado * .05), .72), som)
            for w in (-1, 1):
                p.quad((*(f + w * t), .17), (*(f + w * t), .72), (*(f + w * t - lado * .05), .72), (*(f + w * t - lado * .05), .17), mar)
            p.quad((*(f - t - lado * .05), .60), (*(f + t - lado * .05), .60), (*(f + t - lado * .05), .72), (*(f - t - lado * .05), .72), mar)
            p.arco(*(f + lado * .004), .17, .235, .47, som, lado)
            p.arco(*(f + lado * .008), .17, .195, .43, esc, lado)
            p.arco(*(f + lado * .012), .17, .085, .20, hx("#54525C"), lado)
            for w in (-1, 1):
                p.arco(*(f + lado * -.012 + w * t * 1.42), .20, .055, .17, esc, lado)
                p.arco(*(f + lado * -.012 + w * t * 1.42), .42, .055, .17, esc, lado)
    p.tronco(0, c, .64, .80, .215, .215, mar, 24)
    p.tronco(0, c, .78, .81, .230, .230, som, 24)
    bulbo(0, c, .80, .262, .56)
    p.barra((0, c, 1.33), (0, c, 1.50), .012, ouro, .004)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * .235, c + sy * .235
            p.torno(x, y, [(.64, .070), (.76, .070)], lambda i: esc if i % 2 else mar, 16)
            p.tronco(x, y, .76, .78, .095, .090, som, 12)
            bulbo(x, y, .78, .082, .17)
            x, y = sx * .55, c + sy * .47  # minaretes
            p.torno(x, y, [(.17, .052), (.98, .036)], mar, 12)
            for z in (.44, .71, .98):
                p.tronco(x, y, z, z + .022, .062, .062, som, 12)
            p.torno(x, y, [(1.0, .034), (1.08, .034)], lambda i: esc if i % 2 else mar, 12)
            bulbo(x, y, 1.08, .046, .11)
    p.caixa(0, -.68, .036, .044, .30, .52, hx("#E5DCCB"))
    p.caixa(0, -.68, .044, .050, .20, .48, hx("#5AA5D6"))
    for s in (-1, 1):
        for y in (-.84, -.70, -.56):
            p.tronco(s * .22, y, .03, .20, .040, .004, hx("#2F6B3A"), 8)
        for x, y in ((.46, -.62), (.70, -.50)):
            p.arvore(s * x, y, .8)
    return p


def sydney():
    """Ópera de Sydney."""
    p, bra, som, vid = Peca(hx("#3F86BF")), hx("#FAF8F2"), hx("#DCD8CC"), hx("#6B4A3A")
    p.caixa(0, .04, .035, .12, 1.36, 1.02, hx("#C9A98A"))
    p.caixa(0, .06, .12, .20, 1.22, .86, hx("#D8BA9A"))
    for k in range(5):  # escadaria
        p.caixa(-.66 + .025 * k, .06, .12, .135 + .013 * k, .05, .74, hx("#E2C8AC"))

    def vela(x, y, comp, alt, larg, s, z=.20):
        """Concha: sobe da ponta de trás até o bico e desce em curva para os dois lados. s: sentido do bico."""
        n, m = 9, 7
        g = []
        for i in range(n + 1):
            u = i / n
            cx, cz = comp * (u**.80), alt * math.sin(u * math.pi / 2)**.80
            pe = comp * .62 * u
            linha = []
            for j in range(-m, m + 1):
                v = abs(j) / m
                larg_u = larg * math.sin(u * math.pi / 2)**.75
                linha.append((x + s * (cx + (pe - cx) * v**1.5), y + math.copysign(larg_u * math.sin(v * math.pi / 2)**.95, j), z + cz * (1 - v**1.9)))
            g.append(linha)
        for i in range(n):
            for j in range(2 * m):
                p.quad(g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1], bra if (j + i) % 2 else hx("#F1EDE2"))
        dentro = (x + s * comp * .60, y, z)
        for j in range(2 * m):  # vidro da boca, um pouco para dentro
            a, b = (np.array(q) - np.array((s * .035, 0, .012)) for q in (g[n][j], g[n][j + 1]))
            p.tri(tuple(a), tuple(b), dentro, vid)
        for a, b in zip(g[n], g[n][1:]):
            p.barra(a, b, .012, som, n=4)

    for y, k in ((-.14, 1.0), (.34, .80)):  # duas fileiras de conchas
        vela(-.02, y, .60 * k, .48 * k, .25 * k, 1)
        vela(-.27, y, .56 * k, .74 * k, .27 * k, 1)
        vela(-.44, y, .42 * k, .54 * k, .23 * k, 1)
        vela(-.14, y, .38 * k, .38 * k, .21 * k, -1)
    vela(-.44, -.40, .20, .22, .08, 1)
    vela(-.42, -.40, .16, .17, .07, -1)
    for x, y, a in ((.55, -.72, .3), (-.30, -.80, -.2)):  # veleiros
        p.caixa(x, y, .035, .065, .14, .05, hx("#FFFFFF"), .8)
        p.barra((x, y, .06), (x, y, .27), .006, som)
        p.tri((x, y, .26), (x, y, .08), (x + .10, y + a * .1, .08), bra)
    return p


def chichen_itza():
    """Pirâmide de Kukulcán."""
    p, ped, cla, esc = Peca(), hx("#C9BFA6"), hx("#DDD5BF"), hx("#4C4436")
    n, w0, w1, h = 9, 1.30, .50, .82
    for k in range(n):
        w = w0 + (w1 - w0) * k / (n - 1)
        a = .03 + h * k / n
        p.caixa(0, 0, a, a + h / n * .78, w, w, ped, .965)
        p.caixa(0, 0, a + h / n * .78, a + h / n, w * .985, w * .985, cla)
        for v in ((0, -1), (0, 1), (1, 0), (-1, 0)):  # painéis dos terraços
            for d in np.linspace(.20, .44, 4 if k < 5 else 2) * w:
                for s in (-1, 1):
                    f = w / 2 * .992 + .002
                    if d + .02 < w / 2:
                        p.caixa(v[0] * f - v[1] * d * s, v[1] * f + v[0] * d * s, a + h / n * .20, a + h / n * .62, .05 if v[1] else .012, .05 if v[0] else .012, esc * 1.7)
    topo = .03 + h
    for v in ((0, -1), (0, 1), (1, 0), (-1, 0)):  # escadarias
        m = 18
        for k in range(m):
            z = .03 + (topo - .03) * (k + 1) / m
            d0, d1 = w0 / 2 + .13 - (w0 / 2 + .13 - w1 / 2 + .02) * k / m, w1 / 2 - .06
            c, l = (d0 + d1) / 2, d0 - d1
            p.caixa(v[0] * c, v[1] * c, z - (topo - .03) / m, z, l if v[0] else .22, l if v[1] else .22, cla if k % 2 else ped)
        for s in (-1, 1):
            a = np.array((v[0] * (w0 / 2 + .13) - v[1] * .13 * s, v[1] * (w0 / 2 + .13) + v[0] * .13 * s, .05))
            b = np.array((v[0] * (w1 / 2) - v[1] * .13 * s, v[1] * (w1 / 2) + v[0] * .13 * s, topo))
            p.barra(a, b, .030, cla, n=4)
    p.caixa(0, 0, topo, topo + .20, .36, .36, ped)
    p.caixa(0, 0, topo + .20, topo + .25, .40, .40, cla)
    p.caixa(0, 0, topo + .25, topo + .29, .34, .34, ped)
    for v in ((0, -1), (0, 1), (1, 0), (-1, 0)):
        for d in ((-.10, 0, .10) if v == (0, -1) else (0,)):
            p.caixa(v[0] * .181 - v[1] * d, v[1] * .181 + v[0] * d, topo, topo + .15, .065 if v[1] else .012, .065 if v[0] else .012, esc)
    for x, y, s in ((.78, .52, 1.1), (-.78, .52, 1.1), (.80, -.50, 1), (-.80, -.50, 1), (.52, .80, 1), (-.52, .80, 1)):
        p.arvore(x, y, s, hx("#2F7A3D"))
    return p


def buenos_aires():
    """Obelisco."""
    p, bra, som, asf = Peca(hx("#8C9196")), hx("#F4F1EA"), hx("#D9D4C9"), hx("#5A5F66")
    for s in (-1, 1):  # Avenida 9 de Julio
        p.caixa(s * .50, 0, .035, .042, .30, 1.62 if s else 0, asf)
        for y in np.linspace(-.66, .66, 8):
            p.caixa(s * .50, y, .042, .046, .012, .09, bra)
    p.tronco(0, 0, .035, .06, .31, .31, hx("#7DB662"), 28, 0, 1.9)
    p.tronco(0, 0, .06, .08, .25, .25, hx("#D5CBB8"), 28)
    p.caixa(0, 0, .08, .16, .32, .32, som)
    p.caixa(0, 0, .16, 1.86, .235, .235, bra, .70)
    p.caixa(0, 0, 1.86, 2.04, .1645, .1645, bra, .10)
    for v in ((0, -1), (0, 1), (1, 0), (-1, 0)):
        p.caixa(v[0] * .119, v[1] * .119, .16, .34, .06 if v[1] else .012, .06 if v[0] else .012, hx("#4A4238"))
        for z in np.linspace(.50, 1.70, 6):  # juntas da pedra
            w = .235 * (1 - .30 * (z - .16) / 1.70)
            p.caixa(v[0] * w / 2, v[1] * w / 2, z, z + .010, w if v[1] else .004, w if v[0] else .004, som * .9)
        p.caixa(v[0] * .081, v[1] * .081, 1.90 - .10, 1.90 - .05, .03 if v[1] else .010, .03 if v[0] else .010, hx("#4A4238"))
    for s in (-1, 1):  # canteiros com o verde e as árvores de flor lilás
        p.caixa(s * .82, 0, .035, .05, .16, .84, hx("#7DB662"))
        for y in (-.36, -.12, .12, .36):
            p.arvore(s * .81, y, .9, hx("#A98BD6") if round(y * 100) % 24 else FOLHA)
        for y in (-.44, .44):
            p.arvore(0, y, .7)
    for x, y, c in ((.46, -.46, "#F2C230"), (.55, .22, "#E5484D"), (-.46, -.20, "#F2C230"), (-.55, .46, "#3C72C4")):  # carros
        p.caixa(x, y, .045, .085, .065, .13, hx("#20242B"), .95)
        p.caixa(x, y, .060, .090, .070, .14, hx(c))
        p.caixa(x, y, .090, .120, .060, .075, hx("#20242B"), .8)
    return p


def disney():
    """Castelo da Cinderela, da Disneyland de Tóquio."""
    p, bra, ped, azul = Peca(hx("#5AA5D6")), hx("#F3F1EC"), hx("#BFC3CC"), hx("#2F62B8")
    ouro, esc, som = hx("#E8BE4A"), hx("#3B4256"), hx("#D9DCE3")
    p.tronco(0, .06, .035, .08, .80, .76, hx("#7DB662"), 32)
    p.caixa(0, -.78, .035, .10, .24, .44, hx("#D8CDB8"))  # ponte

    def torre(x, y, z0, z1, r, ponta, corpo=bra, n=12):
        """Torre redonda com beiral dourado e telhado azul em cone."""
        p.tronco(x, y, z0, z1, r, r * .94, corpo, n)
        p.tronco(x, y, z1 - r * .7, z1, r * .96, r * 1.28, corpo, n)
        p.tronco(x, y, z1, z1 + .018, r * 1.32, r * 1.32, ouro, n)
        p.torno(x, y, [(z1 + .018, r * 1.26), (z1 + ponta * .35, r * .72), (z1 + ponta, .002)], azul, n)
        p.barra((x, y, z1 + ponta - .01), (x, y, z1 + ponta + .07), .007, ouro, .003, 5)
        for k in range(4):
            t = k * math.pi / 2 - math.pi / 2
            p.arco(x + math.cos(t) * r * 1.01, y + math.sin(t) * r * 1.01, z1 - r * .7 - r * 1.3, r * .5, r * 1.1, esc, (math.cos(t), math.sin(t)), 5)

    def ameias(x, y, z, lx, ly, cor):
        for sx in np.arange(-lx / 2, lx / 2 + .01, .075):
            for sy in (-ly / 2, ly / 2):
                p.caixa(x + sx, y + sy, z, z + .035, .038, .03, cor)
        for sy in np.arange(-ly / 2, ly / 2 + .01, .075):
            for sx in (-lx / 2, lx / 2):
                p.caixa(x + sx, y + sy, z, z + .035, .03, .038, cor)

    p.caixa(0, .10, .06, .46, 1.02, .74, ped)  # muralha
    ameias(0, .10, .46, 1.02, .74, ped)
    p.caixa(0, .14, .46, .84, .66, .50, bra)
    ameias(0, .14, .84, .66, .50, som)
    p.caixa(0, .16, .84, 1.16, .40, .34, bra)
    p.caixa(0, .16, 1.16, 1.38, .44, .38, azul, .30)
    # Portão: arco alto entre duas torres, com o frontão azul.
    p.caixa(0, -.30, .06, .60, .34, .16, ped)
    p.arco(0, -.383, .08, .23, .42, ouro)
    p.arco(0, -.387, .08, .19, .39, esc)
    p.tri((-.17, -.384, .60), (.17, -.384, .60), (0, -.384, .80), bra)
    for s in (-1, 1):
        p.quad((s * .19, -.40, .59), (s * .19, -.10, .59), (0, -.10, .82), (0, -.40, .82), azul)
    p.barra((0, -.386, .665), (0, -.392, .665), .038, ouro, n=14)
    for s in (-1, 1):
        torre(s * .235, -.30, .06, .66, .072, .34, ped)
        torre(s * .51, -.27, .06, .56, .085, .36, ped)
        torre(s * .51, .47, .06, .62, .085, .38, ped)
        torre(s * .33, -.10, .46, 1.02, .062, .36)
        torre(s * .33, .38, .46, 1.12, .066, .38)
        torre(s * .19, .00, .84, 1.30, .046, .32)
        for x in (.12, .24):  # janelas da ala principal
            p.arco(s * x, -.112, .56, .055, .18, esc)
        for x in (.36, .44):
            p.arco(s * x, -.272, .18, .040, .15, esc)
    torre(0, .16, 1.10, 1.62, .098, .56, n=16)  # torre principal
    torre(.15, .26, 1.10, 1.44, .044, .34)
    torre(-.14, .28, 1.10, 1.36, .042, .32)
    for x, y, s in ((-.68, -.20, .8), (.68, -.20, .8), (-.70, .22, .9), (.70, .22, .9), (-.40, .72, .9), (.40, .72, .9), (0, .78, .9)):
        p.arvore(x, y, s)
    for x, y, c in ((-.30, -.56, "#F06C9B"), (.30, -.56, "#F06C9B"), (-.46, -.48, "#F2C14B"), (.46, -.48, "#F2C14B")):
        p.cupula(x, y, .07, .075, .055, .05, hx(c), 10, 3)
    return p


def universal():
    """Globo da entrada da Universal Studios Japan, em Osaka."""
    import gzip, json

    from nativo import RAIZ

    p, ped, agua = Peca(hx("#C9C3B8")), hx("#8E8A86"), hx("#5DB4E6")
    mar, terra, ouro = hx("#1F5FB4"), hx("#5BB56A"), hx("#F0B63A")
    # Continentes: o mapa do mundo em baixa resolução, pintado na esfera.
    m, n = 60, 120
    mapa = np.zeros((m * 6, n * 6), np.uint8)
    for f in json.loads(gzip.decompress((RAIZ / "mapas" / "paises_50m.json.gz").read_bytes())):
        for aneis in ([f["pontos"]] if f["tipo"] == "Polygon" else f["pontos"]):
            a = np.array(aneis[0])
            cv2.fillPoly(mapa, [np.round(np.column_stack([(a[:, 0] + 180) / 360 * n * 6, (90 - a[:, 1]) / 180 * m * 6])).astype(np.int32)], 255)
    mapa = cv2.resize(mapa, (n, m), interpolation=cv2.INTER_AREA) > 115
    c, R, incl, giro = np.array((0, 0, 1.06)), .66, math.radians(18), math.radians(128)

    def pt(i, j, r=R):
        la, lo = math.pi / 2 - math.pi * i / m, 2 * math.pi * j / n - math.pi - giro - math.pi / 2
        x, y, z = math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)
        return tuple(c + r * np.array((x * math.cos(incl) + z * math.sin(incl), y, z * math.cos(incl) - x * math.sin(incl))))

    for i in range(m):
        for j in range(n):
            p.quad(pt(i, j), pt(i, j + 1), pt(i + 1, j + 1), pt(i + 1, j), terra if mapa[i, j] else mar)
    # Faixa dourada em volta do globo, sem o letreiro.
    a = np.linspace(0, 2 * math.pi, 61)
    for t, u in zip(a, a[1:]):
        q = lambda v, r, z: (r * math.cos(v), r * math.sin(v), 1.06 + z + .13 * math.cos(v))
        p.quad(q(t, .80, -.055), q(u, .80, -.055), q(u, .80, .055), q(t, .80, .055), ouro)
        p.quad(q(t, .77, -.055), q(u, .77, -.055), q(u, .77, .055), q(t, .77, .055), ouro * .8)
        p.quad(q(t, .77, .055), q(u, .77, .055), q(u, .80, .055), q(t, .80, .055), ouro)
        p.quad(q(t, .77, -.055), q(u, .77, -.055), q(u, .80, -.055), q(t, .80, -.055), ouro * .7)
    p.tronco(0, 0, .035, .10, .84, .84, ped, 36)  # fonte
    p.tronco(0, 0, .10, .108, .78, .78, agua, 36)
    p.torno(0, 0, [(.10, .40), (.18, .36), (.26, .22), (.36, .17), (.46, .26)], ped, 20)
    for k in range(12):  # jatos de água
        t = k * math.pi / 6 + .2
        q = [((.66 - .20 * u) * math.cos(t), (.66 - .20 * u) * math.sin(t), .11 + .62 * u * (1 - u)) for u in np.linspace(0, 1, 6)]
        for b, d in zip(q, q[1:]):
            p.barra(b, d, .012, hx("#E4F4FD"), .010, 4)
    for k in range(6):
        t = k * math.pi / 3 + .5
        p.arvore(.92 * math.cos(t), .92 * math.sin(t), .5)
    return p


def maracana():
    """Estádio do Maracanã, no Rio de Janeiro."""
    p, bra, conc, som = Peca(hx("#9AA58E")), hx("#F4F6F8"), hx("#D3CFC4"), hx("#59616B")
    azul, ama = hx("#1F6FC4"), hx("#F2C230")
    p.volta([(0, .034, hx("#C9C4B6")), (-.12, .034, hx("#C9C4B6"))], .95, .87)
    # Fachada: dois anéis de concreto e os pilares em Y por fora.
    p.volta([(-.03, .03, som), (-.03, .20, som), (.02, .20, conc), (.02, .235, conc), (-.02, .235, conc), (-.02, .39, som), (.03, .39, conc), (.03, .43, bra)], .78, .70, n=80)
    for t in np.radians(np.arange(0, 360, 7.5)):
        c, d = math.cos(t), math.sin(t)
        p.barra((.83 * c, .75 * d, .03), (.79 * c, .71 * d, .24), .014, conc, n=5)
        for u in (-.035, .035):
            p.barra((.79 * c, .71 * d, .24), (.83 * math.cos(t + u), .75 * math.sin(t + u), .43), .010, conc, n=5)
    # Cobertura: lona branca com gomos, aberta no meio.
    gomo = lambda a: bra if int(a / 4.5) % 2 else hx("#DDE4EA")
    p.volta([(.05, .43, bra), (.07, .47, gomo), (-.05, .51, gomo), (-.25, .475, gomo), (-.255, .455, bra), (-.02, .44, bra)], .78, .70, n=80)
    p.volta([(-.250, .477, som), (-.265, .477, som)], .78, .70, n=80)
    cad = lambda a: ama if int(a / 15) % 3 == 0 else azul
    p.volta([(-.10, .40, azul), (-.22, .36, cad), (-.23, .35, bra), (-.33, .31, cad), (-.33, .20, som)], .78, .70, n=72)
    p.campo(.76, .56, .31)  # mais alto que o real, para aparecer pelo vão
    for x, y in ((.94, .20), (-.95, .12), (.72, -.64), (-.74, -.62), (-.68, .68), (.70, .66)):
        p.arvore(x, y, .5)
    return p


def burj_khalifa():
    """Burj Khalifa, em Dubai."""
    p, agua, piso = Peca(hx("#D8C9A8")), hx("#4FB3D9"), hx("#E9DFC8")
    aco, vidro, claro = hx("#B9C7D6"), hx("#6F93B5"), hx("#E3EAF1")
    p.tronco(0, 0, .035, .05, .90, .90, agua, 40)
    p.tronco(0, 0, .05, .075, .50, .48, piso, 32)
    # Planta em Y: três alas que recuam em espiral, uma de cada vez, até sobrar o miolo.
    niveis = 24
    alt = lambda k: .075 + 1.72 * (k / niveis) ** .95
    for k in range(niveis):
        z0, z1 = alt(k), alt(k + 1)
        for ala in range(3):
            t = math.radians(90 + 120 * ala)
            recuos = max(0, k - ala + 2) // 3
            comp = .34 - .040 * recuos
            if comp < .07:
                continue
            c, d, r = math.cos(t), math.sin(t), .072 - .003 * recuos
            for f in np.arange(comp, .03, -.07):
                p.tronco(f * c, f * d, z0, z1 - .012, r, r, aco if k % 6 else vidro, 10)
                p.tronco(f * c, f * d, z1 - .012, z1, r * 1.05, r * 1.05, claro, 10)
        r = .092 - .0018 * k
        p.tronco(0, 0, z0, z1 - .012, r, r, aco if k % 6 else vidro, 12)
        p.tronco(0, 0, z1 - .012, z1, r * 1.04, r * 1.04, claro, 12)
    z = alt(niveis)
    for r, h in ((.048, .14), (.032, .14), (.018, .16)):
        p.tronco(0, 0, z, z + h, r, r * .8, aco, 10)
        z += h
    p.barra((0, 0, z), (0, 0, z + .20), .010, claro, .002)
    for k in range(9):  # fontes do lago
        t = math.radians(205 + k * 16)
        p.barra((.75 * math.cos(t), .75 * math.sin(t), .05), (.75 * math.cos(t), .75 * math.sin(t), .13 + .07 * (k % 3)), .014, hx("#F1FAFF"), .004, 5)
    for a in (10, 38, 66, 114, 142, 170, 196, 344):  # palmeiras
        x, y = .76 * math.cos(math.radians(a)), .76 * math.sin(math.radians(a))
        p.tronco(x, y, .05, .062, .09, .09, piso, 12)
        p.barra((x, y, .05), (x, y, .20), .014, TERRA, .010)
        for f in range(6):
            t = f * math.pi / 3
            p.tri((x, y, .21), (x + .09 * math.cos(t - .3), y + .09 * math.sin(t - .3), .18), (x + .09 * math.cos(t + .3), y + .09 * math.sin(t + .3), .18), FOLHA)
    return p


def balao():
    """Balão de ar quente. O cesto fica na origem, que segue a rota."""
    p = Peca(None)
    cores = [hx(c) for c in ("#E5383B", "#FFD23F", "#F7F9FC", "#2F7FD0")]
    perfil = [(.50, .10), (.62, .19), (.80, .35), (.98, .48), (1.16, .56), (1.34, .58), (1.52, .53), (1.66, .43), (1.77, .28), (1.83, .13), (1.85, .001)]
    z0, r0 = np.array(perfil).T
    z = np.concatenate([np.linspace(.50, 1.60, 14), 1.60 + .25 * np.sin(np.linspace(0, np.pi / 2, 9)[1:])])
    r, a = suave(z0, r0, z), np.arange(65) * 2 * np.pi / 64
    gomo = 1 + .035 * np.abs(np.sin(a * 8))  # 16 gomos estufados, 4 lados em cada
    P = np.stack([np.outer(r, gomo * np.cos(a)), np.outer(r, gomo * np.sin(a)), np.repeat(z[:, None], 65, 1)], 2)
    for k in range(len(z) - 1):
        for i in range(64):
            p.quad(P[k, i], P[k, i + 1], P[k + 1, i + 1], P[k + 1, i], cores[(i // 4) % 4])
    p.torno(0, 0, [(1.13, .562), (1.13, .590), (1.21, .606), (1.21, .575)], hx("#17325C"), 64)
    p.torno(0, 0, [(.50, .104), (.44, .085)], hx("#17325C"), 32)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.barra((sx * .085, sy * .085, .17), (sx * .068, sy * .068, .50), .008, hx("#3A2E26"), n=4)
    p.torno(0, 0, [(.27, .018), (.35, .030), (.43, .002)], hx("#FFB02E"), 8)
    p.caixa(0, 0, -.02, .17, .19, .19, hx("#B07A45"), 1.12)
    p.caixa(0, 0, .15, .185, .235, .235, hx("#6B4423"))
    p.caixa(0, 0, .06, .08, .212, .212, hx("#8A5A30"))
    return p


PONTOS = {"toquio": toquio, "disney": disney, "kyoto": kyoto, "osaka": osaka, "universal": universal, "rio": rio, "maracana": maracana, "sao_januario": sao_januario,
          "porto_alegre": porto_alegre, "arena_gremio": arena_gremio, "curitiba": curitiba, "arena_baixada": arena_baixada,
          "paris": paris, "londres": londres,
          "catedral_rio": catedral_rio, "catedral_porto_alegre": catedral_porto_alegre, "roma": roma, "nova_york": nova_york,
          "gize": gize, "agra": agra, "sydney": sydney, "burj_khalifa": burj_khalifa, "chichen_itza": chichen_itza, "buenos_aires": buenos_aires}
ESTADIOS = {"maracana", "sao_januario", "arena_gremio", "arena_baixada", "roma"}  # vistos mais de cima, para o campo aparecer


@functools.lru_cache(None)
def malha(nome):
    f = (balao if nome == "balao" else PONTOS[nome])().f
    P = np.array([t[:3] for t in f], np.float64)
    N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ok = np.linalg.norm(N, axis=1) > 1e-9
    P, N, C = P[ok], N[ok], np.array([t[3] for t in f])[ok]
    return P, N / np.linalg.norm(N, axis=1, keepdims=True), C, np.arange(len(P) * 3, dtype=np.int32).reshape(-1, 3)


def desenhar_todos(im, x, y, nomes, forca, t):
    """Um ou mais pontos turísticos da mesma cidade, lado a lado."""
    lugares, tam = arranjo(len(nomes))
    folga = largura(len(nomes))
    x = min(max(x, folga), im.shape[1] - folga)
    for (dx, dy), nome in zip(lugares, nomes):
        desenhar(im, x + dx * RAIO * tam * forca, y - dy * RAIO * tam * forca, nome, forca * tam, t, 33 if nome in ESTADIOS else 18)


def arranjo(n):
    """Posição de cada ponto turístico, em raios, e o tamanho. A partir de três, os primeiros da lista vão para trás."""
    if n < 3:
        return ([(0, 0)], 1) if n == 1 else ([(-1.06, 0), (1.06, 0)], .92)
    tras = n // 2
    linha = lambda k, y: [((i - (k - 1) / 2) * 2.12, y) for i in range(k)]
    return linha(tras, .80 if n == 3 else 1.55) + linha(n - tras, 0), .86 if n == 3 else .80 if n == 4 else .68


def largura(n):
    """Metade do espaço que n pontos turísticos ocupam na tela, em pixels."""
    lugares, tam = arranjo(n)
    return (max(x for x, _ in lugares) + 1.06) * RAIO * tam + (40 if n == 1 else 28)


def altura(n):
    """Espaço que eles ocupam acima da cidade, em pixels."""
    lugares, tam = arranjo(n)
    return (max(y for _, y in lugares) + 2.4) * RAIO * tam


def desenhar(im, x, y, nome, forca, t, inclina=20, sombra=True):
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
    if sombra:
        cv2.ellipse(chao, (int(x - x0 + 10 * forca), int(y - y0 + 16 * forca)), (int(s * 1.02), int(s * .42)), 0, 0, 360, (0, 0, 0, 1), -1)
    chao[..., 3] = cv2.GaussianBlur(chao[..., 3], (0, 0), 9) * .5
    halo = np.zeros_like(m)
    halo[..., 3] = cv2.GaussianBlur(cv2.dilate(m[..., 3], np.ones((3, 3))), (0, 0), 2.2) * .5
    for camada in (chao, halo, m):
        avioes.compor(im, camada, x0, y0)
