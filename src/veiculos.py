"""Modelos 3D dos veículos terrestres. Medidas em relação à metade do comprimento."""
import numpy as np

hx = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
TAMANHO = {"TREM_BALA": 92, "TREM": 82, "CARRO": 46}  # metade do comprimento, em pixels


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


VEICULOS = {"TREM_BALA": trem_bala, "TREM": trem, "CARRO": carro}
