"""Modelos 3D dos aviões. Medidas em relação à metade do comprimento do avião."""
import ctypes, functools, math

import cv2
import numpy as np

from nativo import compilar
from veiculos import TAMANHO, VEICULOS, VIDRO, Malha, bordas

lib = compilar("aviao")
fp = lambda a: a.ctypes.data_as(ctypes.c_void_p)
hx = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
BRANCO, CINZA, ESCURO, METAL = hx("#F7F9FC"), hx("#C3CAD4"), hx("#161C28"), hx("#9AA3B0")

# px: tamanho na tela | r: raio da fuselagem | nariz, cone: comprimento das pontas
# asa e estab: seções (y, x da frente, corda, z, espessura) | deriva: (z, x, corda, espessura)
# motor: (y, x da frente, x de trás, raio, z)
MODELOS = {
    "A320": dict(px=98, r=.105, nariz=.24, cone=.62, aft=-.60, mascara=False, ponta="cauda",
        asa=[(.06, .375, .375, -.055, .035), (.34, .235, .215, -.03, .022), (.86, -.035, .085, .02, .010),
             (.905, -.065, .07, .045, .008), (.93, -.10, .055, .10, .006), (.945, -.14, .035, .155, .004)],
        estab=[(.03, -.70, .20, .045, .012), (.33, -.885, .085, .075, .006)],
        deriva=[(.07, -.55, .34, .012), (.42, -.865, .13, .008)], motor=(.306, .385, .13, .066, -.135)),
    "B787": dict(px=122, r=.092, nariz=.23, cone=.56, aft=-.62, mascara=False, ponta=None,
        asa=[(.055, .36, .39, -.05, .037), (.31, .18, .205, -.02, .021), (.78, -.155, .09, .045, .010),
             (.87, -.235, .06, .075, .007), (.93, -.325, .028, .10, .004), (.957, -.385, .008, .112, .002)],
        estab=[(.03, -.74, .19, .04, .011), (.315, -.93, .075, .065, .005)],
        deriva=[(.062, -.58, .33, .011), (.36, -.875, .12, .008)], motor=(.31, .36, .11, .062, -.125)),
    "E2": dict(px=102, r=.076, nariz=.20, cone=.50, aft=-.62, mascara=False, ponta="detalhe",
        asa=[(.04, .215, .30, -.045, .028), (.27, .095, .165, -.025, .017), (.80, -.17, .06, .03, .008),
             (.845, -.215, .035, .037, .005), (.87, -.262, .012, .042, .003)],
        estab=[(.02, -.755, .17, .035, .010), (.29, -.90, .07, .055, .005)],
        deriva=[(.05, -.60, .32, .010), (.345, -.885, .115, .007)], motor=(.245, .27, .05, .066, -.115)),
    "A350": dict(px=128, r=.083, nariz=.19, cone=.52, aft=-.62, mascara=True, ponta=None,
        asa=[(.05, .35, .385, -.045, .036), (.30, .165, .205, -.02, .021), (.76, -.165, .095, .03, .010),
             (.82, -.215, .075, .045, .008), (.86, -.27, .05, .07, .005), (.885, -.335, .018, .10, .003)],
        estab=[(.03, -.75, .19, .035, .011), (.26, -.93, .075, .055, .005)],
        deriva=[(.055, -.59, .33, .011), (.33, -.885, .12, .008)], motor=(.285, .345, .09, .060, -.115)),
    "B737": dict(px=98, r=.096, nariz=.27, cone=.60, aft=-.60, mascara=False, ponta="cauda",
        asa=[(.055, .36, .37, -.055, .034), (.30, .215, .215, -.03, .021), (.80, -.06, .085, .02, .010),
             (.855, -.09, .07, .045, .008), (.88, -.125, .055, .10, .006), (.90, -.175, .03, .165, .004)],
        estab=[(.03, -.70, .20, .045, .012), (.36, -.895, .08, .075, .006)],
        deriva=[(.065, -.44, .46, .009), (.13, -.60, .30, .012), (.41, -.87, .12, .008)], motor=(.255, .40, .15, .060, -.115)),
    "B777": dict(px=130, r=.084, nariz=.20, cone=.50, aft=-.62, mascara=False, ponta=None,
        asa=[(.05, .33, .37, -.045, .036), (.29, .155, .20, -.02, .021), (.76, -.18, .085, .03, .010),
             (.83, -.245, .055, .042, .007), (.877, -.32, .008, .05, .002)],
        estab=[(.03, -.745, .19, .035, .011), (.29, -.93, .075, .05, .005)],
        deriva=[(.055, -.59, .33, .011), (.34, -.88, .12, .008)], motor=(.265, .345, .09, .068, -.12)),
    "A330": dict(px=124, r=.089, nariz=.20, cone=.54, aft=-.62, mascara=False, ponta="cauda",
        asa=[(.055, .35, .37, -.05, .036), (.31, .18, .20, -.02, .021), (.84, -.165, .085, .035, .010),
             (.895, -.21, .065, .055, .008), (.925, -.25, .045, .095, .005), (.945, -.295, .025, .14, .003)],
        estab=[(.03, -.745, .19, .04, .011), (.30, -.925, .075, .06, .005)],
        deriva=[(.06, -.58, .33, .011), (.35, -.875, .12, .008)], motor=(.295, .35, .10, .060, -.12)),
}
PADRAO = {"cauda": "#2F6F8F", "detalhe": "#7FC8E0", "motor": "#F1F3F7", "cauda_no_corpo": True}


def torno(V, C, T, xs, rs, zc, cor, n=32, yc=0):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    b = len(V)
    for x, r, z in zip(xs, rs, zc):
        for t in a:
            V.append((x, yc + r * math.cos(t), z + r * math.sin(t)))
            C.append(cor(x, math.sin(t)))
    for i in range(len(xs) - 1):
        for j in range(n):
            p, q = b + i * n + j, b + i * n + (j + 1) % n
            T += [(p, q, p + n), (q, q + n, p + n)]


def placa(V, C, T, secoes, lado, cor, vertical=False):
    cs = np.linspace(0, 1, 9)
    perfil = 2 * np.sqrt(cs) * (1 - cs) * 1.3
    n = len(cs)
    for face in (1, -1):
        b = len(V)
        for k, (y, x, c, z, e) in enumerate(secoes):
            for u, p in zip(cs, perfil):
                o = face * e * p
                V.append((x - c * u, o, z) if vertical else (x - c * u, lado * y, z + o))
                C.append(cor(k / (len(secoes) - 1), u))
        for i in range(len(secoes) - 1):
            for j in range(n - 1):
                p = b + i * n + j
                T += [(p, p + 1, p + n), (p + 1, p + n + 1, p + n)]


def refinar(S, m=5):
    out = [tuple(np.array(a) * (1 - t) + np.array(b) * t)
           for a, b in zip(S, S[1:]) for t in np.linspace(0, 1, m, endpoint=False)]
    return out + [S[-1]]


@functools.lru_cache(None)
def malha(modelo, pintura):
    if modelo in VEICULOS:
        return com_normais(*VEICULOS[modelo]())
    m, p = MODELOS[modelo], {**PADRAO, **dict(pintura)}
    cauda, detalhe, motor = hx(p["cauda"]), hx(p["detalhe"]), hx(p["motor"])
    r, nf, tf = m["r"], m["nariz"], m["cone"]
    V, C, T = [], [], []

    xs = np.concatenate([1 - nf * (1 - np.cos(np.linspace(.02, np.pi / 2, 26))),
                         np.linspace(1 - nf, -1 + tf, 14)[1:], np.linspace(-1 + tf, -1, 26)[1:]])
    rs, zc = [], []
    for x in xs:
        if x > 1 - nf:
            q = max(r * (1 - ((x - 1 + nf) / nf)**2.1)**.62, .004)
            rs.append(q); zc.append(-.25 * (r - q))
        elif x < -1 + tf:
            t = (-1 + tf - x) / tf
            q = r * (1 - t**1.55) * .94 + r * .06 * (1 - t) + .010 * t
            rs.append(q); zc.append((r - q) * .62)
        else:
            rs.append(r); zc.append(0)

    xs, rs, zc = np.array(xs), np.array(rs), np.array(zc)
    raio, meio = (lambda x: np.interp(-x, -xs, rs)), (lambda x: np.interp(-x, -xs, zc))
    M = Malha()
    M.V, M.C, M.T = V, C, T
    pele = lambda x, a, fora=0: np.stack(np.broadcast_arrays(x, (raio(x) + fora) * np.cos(a), meio(x) + (raio(x) + fora) * np.sin(a)), -1)

    def peca(d0, d1, a0, a1, cor, canto=0, lados=(1, -1), n=2, k=3, fora=.0025):
        """Janela ou faixa sobre a fuselagem, entre as posições d0 e d1 e entre os ângulos a0 e a1."""
        x, enc = bordas(d0, d1, canto, n)
        f = lambda q: q(x) if callable(q) else np.full(len(x), q)
        g = enc / np.maximum(raio(x), .01)
        a = (f(a0) + g)[:, None] + (f(a1) - f(a0) - 2 * g)[:, None] * np.linspace(0, 1, k)
        for s in lados:
            M.grade(pele(x[:, None], a, fora) * (1, s, 1), cor)

    # Fuselagem em duas partes, com o corte inclinado onde começa a pintura da cauda.
    ang = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    corte = (m["aft"] if p["cauda_no_corpo"] else -1.2) - .06 * np.sin(ang)
    frente = np.concatenate([xs[:26:2], np.linspace(1 - nf, m["aft"] + .07, 9)[1:]])
    P = np.stack([pele(np.full(40, x), ang) for x in frente] + ([pele(corte, ang)] if p["cauda_no_corpo"] else [pele(np.full(40, x), ang) for x in np.linspace(m["aft"], -1, 16)]))
    M.grade(P, np.where((np.sin(ang) > -.55)[:, None], BRANCO, CINZA), True)
    if p["cauda_no_corpo"]:
        M.grade(np.stack([pele(corte + (-1 - corte) * q, ang) for q in np.linspace(0, 1, 16)]), cauda, True)
    vao = .030
    for x in np.arange(1 - nf * 1.25, m["aft"] + .07, -vao):  # janelas
        peca(x, x - .015, .14, .33, hx("#33445A"), .004)
    for x in (1 - nf * 1.05, .02, m["aft"] + .10):  # portas
        for q in (0, .034):
            peca(x + .017 - q, x + .014 - q, -.25, .52, hx("#9AA5B4"), 0, k=4)
        peca(x + .017, x - .020, .50, .53, hx("#9AA5B4"), 0, k=2)
    if m["mascara"]:
        peca(1 - nf * .20, 1 - nf * .64, .20, lambda x: 1.15 - 1.1 * (1 - x) + .22, ESCURO, .012, n=7, k=6)
    else:
        peca(1 - nf * .26, 1 - nf * .43, .66, 1.52, VIDRO, .006, n=4, k=5)
        peca(1 - nf * .33, 1 - nf * .52, .30, .62, VIDRO, .006, n=4, k=3)

    def cor_asa(k, u):
        if m["ponta"] and k > .80:
            return cauda if m["ponta"] == "cauda" else detalhe
        return hx("#D5DBE4") if .12 < u < .70 else hx("#B3BBC8")

    y, x0, x1, er, z = m["motor"]
    L = x0 - x1
    ex = [x0 - .02, x0, x0 - .02, x0 - L * .25, x0 - L * .6, x1, x1 + .01, x1 - .05]
    ez = np.array([.80, .88, .98, 1.06, 1.0, .70, .42, .10]) * er
    for g in (1, -1):
        placa(V, C, T, refinar(m["asa"]), g, cor_asa)
        placa(V, C, T, refinar(m["estab"]), g, lambda k, u: hx("#D9DEE6") if u < .7 else hx("#B8C0CC"))
        torno(V, C, T, ex[:3][::-1], ez[:3][::-1], [z] * 3, lambda x, s: METAL, 28, g * y)
        torno(V, C, T, ex[2:6], ez[2:6], [z] * 4, lambda x, s: motor, 28, g * y)
        torno(V, C, T, ex[5:], ez[5:], [z] * 3, lambda x, s: hx("#59616D"), 20, g * y)
        torno(V, C, T, [x0 - .020, x0 - .021], [er * .80, .001], [z] * 2, lambda x, s: hx("#232A35"), 28, g * y)
        torno(V, C, T, [x0 - .021, x0 - .004, x0 + .004], [er * .26, .15 * er, .001], [z] * 3, lambda x, s: METAL, 14, g * y)
        ya, xa, ca, za, _ = [np.interp(y, [q[0] for q in m["asa"]], [q[k] for q in m["asa"]]) for k in range(5)]
        suporte = np.array([[(x0 - L * .18, z + er * .9), (xa - ca * .10, za)], [(x1, z + er * .5), (xa - ca * .55, za)]])  # liga o motor à asa
        for o in (.010, -.010):
            M.grade(np.stack([suporte[..., 0], np.full((2, 2), g * y + o), suporte[..., 1]], -1), CINZA)
    placa(V, C, T, refinar([(z, x, c, z, e) for z, x, c, e in m["deriva"]]), 1,
          lambda k, u: cauda + (detalhe - cauda) * min(1, max(0, (k + u * .3 - .45) / .45)), True)

    return com_normais(V, C, T)


def com_normais(V, C, T):
    V, C, T = np.array(V, np.float32), np.array(C, np.float32), np.array(T, np.int32)
    N = np.zeros_like(V)
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    for j in range(3):
        np.add.at(N, T[:, j], f)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    # Pontos repetidos na emenda de duas peças dividem a mesma luz, menos nas quinas.
    _, g = np.unique(np.round(V * 2e4).astype(np.int32), axis=0, return_inverse=True)
    S = np.zeros((g.max() + 1, 3), np.float32)
    np.add.at(S, g.ravel(), N)
    S = S[g.ravel()]
    S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-12
    N = np.where(((S * N).sum(1) > .85)[:, None], S, N)
    return V, C, T, N


def rasterizar(p, c, T, ss=3, pad=16):
    x0, y0 = np.floor(p[:, :2].min(0)).astype(int) - pad
    x1, y1 = np.ceil(p[:, :2].max(0)).astype(int) + pad
    w, h = int((x1 - x0) * ss), int((y1 - y0) * ss)
    q = np.array(p, np.float32)
    q[:, 0], q[:, 1] = (q[:, 0] - x0) * ss, (q[:, 1] - y0) * ss
    c = np.ascontiguousarray(c, np.float32)
    o, z = np.zeros((h, w, 4), np.float32), np.full((h, w), 1e9, np.float32)
    lib.ras(fp(q), fp(c), fp(T), len(T), fp(o), fp(z), w, h)
    return cv2.resize(o, (w // ss, h // ss), interpolation=cv2.INTER_AREA), x0, y0


def compor(im, rgba, x, y):
    H, W = im.shape[:2]
    h, w = rgba.shape[:2]
    a0, b0, a1, b1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if a1 > a0 and b1 > b0:
        s = rgba[b0 - y:b1 - y, a0 - x:a1 - x]
        r = im[b0:b1, a0:a1, :3]
        r[:] = np.clip(r * (1 - s[..., 3:]) + s[..., 2::-1] * 255 + .5, 0, 255).astype(np.uint8)


def desenhar(im, cam, pos, chao, frente, direita, cima, modelo, pintura, escala, foco):
    """Desenha a sombra no chão e o avião em pos, orientado pelos três eixos."""
    V, C, T, N = malha(modelo, pintura)
    L = (TAMANHO[modelo] if modelo in VEICULOS else MODELOS[modelo]["px"]) * escala
    if L < 2:
        return
    B = np.stack([frente, direita, cima])

    def projetar(o, v):
        s = L * float(cam.projetar(o[None])[1][0]) / foco
        p, z = cam.projetar(o + s * (v @ B))
        return np.column_stack([p, z * 1e3])

    m, x, y = rasterizar(projetar(chao, V * [1, 1, 0]), C * 0, T, 1, 30)
    m[..., 3] = cv2.GaussianBlur(m[..., 3], (0, 0), 2.2 + 3 * escala) * .42
    m[..., :3] = 0
    compor(im, m, x, y)

    n = N @ B
    n = n * np.where((n @ -cam.f) < 0, -1, 1)[:, None]
    luz = cima * .75 - cam.f * .55 + cam.u * .35 - cam.r * .25
    luz /= np.linalg.norm(luz)
    meio = luz - cam.f
    meio /= np.linalg.norm(meio)
    d, brilho = np.clip(n @ luz, 0, 1), np.clip(n @ meio, 0, 1)**40
    sat = np.clip((C.max(1) - C.min(1)) * 2.2, 0, 1)
    c = C * ((.40 + .66 * d) * (1 - sat) + (.86 + .24 * d) * sat)[:, None] + (brilho * .16)[:, None]
    m, x, y = rasterizar(projetar(pos, V), c, T)
    halo = np.zeros_like(m)
    halo[..., 3] = cv2.GaussianBlur(cv2.dilate(m[..., 3], np.ones((3, 3))), (0, 0), 1.6) * .55
    compor(im, halo, x, y)
    compor(im, m, x, y)
