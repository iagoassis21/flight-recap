"""Modelos 3D de trens, carro, navio e helicóptero. Medidas em relação à metade do comprimento."""
import numpy as np

hx = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
TAMANHO = {"TREM_BALA": 92, "TREM": 82, "CARRO": 46, "NAVIO": 88, **{f"HELICOPTERO_{k}": 62 for k in range(5)}}  # metade do comprimento, em pixels


def casco(V, C, T, secoes, cor, canto=.45, n=40):
    """Corpo com cantos arredondados. Seções: (x, meia largura, base, topo)."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    f = lambda v: np.sign(v) * np.abs(v)**canto
    y, z = f(np.cos(a)), f(np.sin(a))
    b = len(V)
    for x, w, z0, z1 in secoes:
        for u, v in zip(y, z):
            V.append((x, w * u, (z0 + z1) / 2 + (z1 - z0) / 2 * v))
            C.append(cor(x, u, v))
    for i in range(len(secoes) - 1):
        for j in range(n):
            p, q = b + i * n + j, b + i * n + (j + 1) % n
            T += [(p, q, p + n), (q, q + n, p + n)]


def caixa(V, C, T, x0, x1, y0, y1, z0, z1, cor):
    casco(V, C, T, [(x0, 0, z0, z0), (x0, (y1 - y0) / 2, z0, z1), (x1, (y1 - y0) / 2, z0, z1), (x1, 0, z0, z0)],
          lambda *_: cor, .1, 24)


def trem_bala():
    V, C, T = [], [], []
    branco, azul, escuro, cinza = hx("#F7F9FC"), hx("#1C4FB8"), hx("#141B28"), hx("#AEB7C4")

    def cor(x, u, v):
        if abs(abs(x) - .30) < .011:
            return escuro  # junção entre os vagões
        if .70 < abs(x) < .79 and v > .55 and abs(u) < .85:
            return escuro  # para-brisa
        if abs(u) > .80 and .30 < v < .97:
            return azul
        return branco if v > -.6 else cinza

    ponta = [(1 - .42 * s, .135 * (1 - (1 - s)**2.2)**.6 + .004, .02, .035 + .215 * s**.75) for s in np.linspace(0, 1, 22)]
    meio = [(x, .139, .02, .25) for x in np.linspace(.57, -.57, 90)]
    tras = [(-x, w, a, b) for x, w, a, b in reversed(ponta)]
    casco(V, C, T, ponta + meio + tras, cor)
    for x in (.43, 0, -.43):
        caixa(V, C, T, x + .07, x - .07, -.05, .05, .24, .268, cinza)
    return V, C, T


def trem():
    V, C, T = [], [], []
    prata, laranja, escuro, teto = hx("#D5DBE3"), hx("#F07A1A"), hx("#141B28"), hx("#A7B0BD")

    def cor(x, u, v):
        if abs(abs(x) - .34) < .015:
            return escuro
        if abs(x) > .955 and -.1 < v < .75:
            return escuro
        if abs(u) > .80 and v > .15:
            return laranja
        return teto if v > .6 else prata

    xs = np.linspace(.97, -.97, 120)
    casco(V, C, T, [(1, .02, .05, .1), (.995, .13, .03, .25)] + [(x, .145, .02, .27) for x in xs] + [(-.995, .13, .03, .25), (-1, .02, .05, .1)], cor, .3)
    for x in (.67, 0, -.67):
        caixa(V, C, T, x + .12, x - .12, -.075, .075, .26, .30, prata)
    return V, C, T


def carro():
    V, C, T = [], [], []
    tinta, vidro, escuro = hx("#E5383B"), hx("#18222F"), hx("#11151C")
    for x in (.60, -.60):
        for y in (.37, -.37):
            b = len(V)
            caixa(V, C, T, x + .19, x - .19, -.07, .07, 0, .34, escuro)
            for k in range(b, len(V)):
                V[k] = (V[k][0], V[k][1] + y, V[k][2])
    farol, freio = hx("#FFF3C4"), hx("#8E1216")
    corpo = lambda x, u, v: farol if x > .93 and abs(u) > .5 and v > 0 else freio if x < -.95 and abs(u) > .5 and v > 0 else tinta
    casco(V, C, T, [(1, .05, .2, .3), (.97, .34, .13, .40), (.85, .40, .1, .47), (.45, .42, .1, .53), (-.6, .42, .1, .55),
                    (-.9, .40, .1, .52), (-.98, .35, .14, .46), (-1, .05, .2, .3)], corpo, .42)
    casco(V, C, T, [(.42, .30, .50, .53), (.10, .33, .50, .80), (-.42, .33, .50, .82), (-.80, .29, .50, .55)],
          lambda x, u, v: tinta if v > .8 and -.5 < x < .15 else vidro, .4)
    casco(V, C, T, [(.10, .02, .79, .80), (.06, .28, .78, .83), (-.40, .28, .80, .845), (-.44, .02, .80, .81)], lambda *_: tinta, .4)
    return V, C, T


def navio():
    """Navio de cruzeiro."""
    V, C, T = [], [], []
    branco, azul, vidro, conves = hx("#F7F9FC"), hx("#173A6B"), hx("#2C4A66"), hx("#D9B07C")
    verm, ouro = hx("#D8343A"), hx("#F2B632")

    def corpo(x, u, v):
        if v > .93 and abs(u) < .93:
            return conves
        return verm if v < -.72 else azul if v < .25 else branco

    xs = np.linspace(1, -1, 60)
    larg = lambda x: .165 * (1 - max(0, (x - .35) / .65)**2.2) * (1 - .12 * max(0, (-x - .7) / .3)) + .004
    casco(V, C, T, [(1, 0, .02, .16)] + [(x, larg(x), .02 + .05 * max(0, x - .6), .155 + .035 * max(0, x)) for x in xs] + [(-1, 0, .02, .15)], corpo, .30)
    janelas = lambda x, u, v: vidro if abs(u) > .75 and -.35 < v < .45 and int((x + 2) * 42) % 3 else branco
    for a, b, w, z0, z1 in ((.56, -.88, .142, .16, .225), (.50, -.80, .134, .225, .290), (.44, -.70, .124, .290, .350)):
        casco(V, C, T, [(a + .03, 0, z0, z0 + .01), (a, w * .86, z0, z1)] + [(x, w, z0, z1) for x in np.linspace(a - .04, b, 70)] + [(b - .01, 0, z0, z0 + .01)], janelas, .14)
    caixa(V, C, T, .42, .30, -.150, .150, .350, .395, vidro)  # ponte de comando
    caixa(V, C, T, .41, .28, -.120, .120, .392, .410, branco)
    caixa(V, C, T, .16, -.10, -.075, .075, .350, .362, hx("#3FA9DC"))  # piscina
    for y in (-.098, .098):  # botes
        for x in np.linspace(.36, -.60, 7):
            b = len(V)
            caixa(V, C, T, x + .045, x - .045, -.017, .017, .232, .268, hx("#F07A1A"))
            for k in range(b, len(V)):
                V[k] = (V[k][0], V[k][1] + y * 1.5, V[k][2])
    casco(V, C, T, [(-.30, 0, .35, .36), (-.31, .062, .35, .50), (-.48, .062, .35, .52), (-.50, 0, .35, .36)], lambda x, u, v: azul if v > .55 else ouro if v > .25 else branco, .5)
    return V, C, T


def helicoptero(fase=0):
    """Helicóptero. As pás mudam de posição conforme a fase, para o rotor girar no vídeo."""
    V, C, T = [], [], []
    tinta, faixa, vidro, escuro, cinza = hx("#E5383B"), hx("#F7F9FC"), hx("#1B2C40"), hx("#23272F"), hx("#9AA3B0")

    def corpo(x, u, v):
        if x > .34 and v > -.25 and not (abs(u) < .10 and v > .3):
            return vidro
        if -.02 < x < .28 and abs(u) > .70 and .05 < v < .75:
            return vidro
        return faixa if -.45 < v < -.15 else tinta

    casco(V, C, T, [(.80, .01, .24, .27), (.77, .09, .17, .36), (.68, .16, .12, .46), (.52, .205, .09, .55), (.34, .22, .08, .59), (.29, .22, .08, .60),
                    (.05, .22, .08, .60), (-.02, .22, .08, .60), (-.18, .19, .12, .59), (-.32, .12, .24, .56), (-.42, .065, .34, .52)], corpo, .72)
    casco(V, C, T, [(-.38, .065, .36, .52), (-.95, .030, .44, .53), (-1, .005, .47, .50)], lambda x, u, v: faixa if -.72 < x < -.60 else tinta, .9)
    casco(V, C, T, [(.20, .01, .58, .60), (.16, .10, .57, .68), (-.16, .10, .57, .68), (-.26, .01, .56, .60)], lambda *_: tinta, .6)
    casco(V, C, T, [(-.84, .0, .50, .52), (-.88, .014, .48, .70), (-1.0, .014, .50, .80), (-1.03, 0, .74, .80)], lambda x, u, v: faixa if v > .2 else tinta, .5)
    casco(V, C, T, [(-.74, .0, .47, .48), (-.75, .20, .47, .49), (-.84, .20, .47, .49), (-.85, 0, .47, .48)], lambda *_: tinta, .3)

    def barra(a, b, r, cor):
        a, b = np.array(a, float), np.array(b, float)
        d = (b - a) / np.linalg.norm(b - a)
        u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0))
        u /= np.linalg.norm(u)
        w, base = np.cross(d, u), len(V)
        for p in (a, b):
            for t in np.arange(8) * np.pi / 4:
                V.append(tuple(p + r * (np.cos(t) * u + np.sin(t) * w)))
                C.append(cor)
        for i in range(8):
            j = (i + 1) % 8
            T.extend([(base + i, base + j, base + i + 8), (base + j, base + j + 8, base + i + 8)])

    for s in (-1, 1):  # esquis
        barra((.52, s * .24, .02), (-.36, s * .24, .02), .018, cinza)
        barra((.52, s * .24, .02), (.62, s * .24, .07), .018, cinza)
        for x in (.32, -.12):
            barra((x, s * .24, .02), (x, s * .13, .14), .015, cinza)
    barra((0, 0, .66), (0, 0, .78), .030, cinza)
    barra((0, 0, .755), (0, 0, .795), .065, escuro)

    def pa(c, d, n, comp, larg, cor, ponta):
        """Pá plana: centro, direção, lado e medidas."""
        c, d, n = (np.array(k, float) for k in (c, d, n))
        for a, b, tinta_ in ((.05, .84, cor), (.84, 1, ponta)):
            k = len(V)
            for q in (c + d * comp * a - n * larg, c + d * comp * a + n * larg, c + d * comp * b + n * larg, c + d * comp * b - n * larg):
                V.append(tuple(q))
                C.append(tinta_)
            T.extend([(k, k + 1, k + 2), (k, k + 2, k + 3)])

    for k in range(4):
        t = np.pi / 2 * (k + fase / 5) + .4
        pa((0, 0, .785), (np.cos(t), np.sin(t), 0), (-np.sin(t), np.cos(t), 0), .88, .034, escuro, hx("#FFD23F"))
        pa((-.95, .035, .66), (np.cos(t), 0, np.sin(t)), (-np.sin(t), 0, np.cos(t)), .15, .014, escuro, hx("#FFD23F"))
    return V, C, T


VEICULOS = {"TREM_BALA": trem_bala, "TREM": trem, "CARRO": carro, "NAVIO": navio,
            **{f"HELICOPTERO_{k}": (lambda k=k: helicoptero(k)) for k in range(5)}}
