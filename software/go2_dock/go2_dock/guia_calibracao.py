"""Sequência guiada das 25 posições do tabuleiro na calibração.

Só dados (sem dependências): usada pela página da calibração e pelo gerador das figuras.
Robô deitado; distâncias medidas da frente da cabeça do robô até o tabuleiro.
"""

ONDE_TEXTO = {
    "meio": "no meio da imagem",
    "ce": "no canto de cima, à esquerda",
    "cd": "no canto de cima, à direita",
    "be": "no canto de baixo, à esquerda",
    "bd": "no canto de baixo, à direita",
    "e": "na borda esquerda (meio da altura)",
    "d": "na borda direita (meio da altura)",
    "c": "na borda de cima (meio da largura)",
}

RODADAS = {
    1: "Rodada 1 · perto · tabuleiro reto",
    2: "Rodada 2 · médio · tabuleiro reto",
    3: "Rodada 3 · inclinado · no meio",
    4: "Rodada 4 · inclinado · nos lados",
    5: "Rodada 5 · longe · tabuleiro reto (+ 2 extras)",
    6: "Complemento · tabuleiro EM PÉ NO CHÃO (parte de baixo da imagem)",
    7: "Complemento · lado esquerdo da imagem",
}

# (rodada, número, onde, distância em cm, guinada em graus, arfagem em graus)
# guinada > 0: borda ESQUERDA do tabuleiro mais perto da câmera (gira como uma porta)
# arfagem > 0: borda de CIMA mais longe (deitado para trás)
_SEQUENCIA = [
    (1, 1, "meio", 40, 0, 0), (1, 2, "ce", 40, 0, 0), (1, 3, "cd", 40, 0, 0), (1, 4, "be", 40, 0, 0), (1, 5, "bd", 40, 0, 0),
    (2, 6, "meio", 80, 0, 0), (2, 7, "e", 80, 0, 0), (2, 8, "d", 80, 0, 0), (2, 9, "ce", 80, 0, 0), (2, 10, "cd", 80, 0, 0),
    (2, 11, "c", 80, 0, 0),
    (3, 12, "meio", 60, 30, 0), (3, 13, "meio", 60, -30, 0), (3, 14, "meio", 60, 0, 30), (3, 15, "meio", 60, 0, -30),
    (4, 16, "e", 60, -30, 0), (4, 17, "d", 60, 30, 0), (4, 18, "ce", 60, 0, 30), (4, 19, "cd", 60, 0, 30),
    (5, 20, "meio", 120, 0, 0), (5, 21, "e", 120, 0, 0), (5, 22, "d", 120, 0, 0), (5, 23, "c", 120, 0, 0),
    (5, 24, "meio", 40, 30, 0), (5, 25, "meio", 40, -30, 0),
]


# Complemento: cobre a parte de baixo e a esquerda da imagem, que ficam vazias quando o
# tabuleiro está preso no poste (acima da câmera do robô deitado).
_COMPLEMENTO = [
    (6, 26, "b", 40, 0, 0), (6, 27, "be", 40, 0, 0), (6, 28, "bd", 40, 0, 0),
    (6, 29, "be", 60, 0, 0), (6, 30, "b", 60, 0, 0), (6, 31, "bd", 60, 0, 0),
    (6, 32, "b", 40, 30, 0), (6, 33, "b", 40, -30, 0),
    (7, 34, "e", 80, 0, 0), (7, 35, "ce", 80, 0, 0),
]
ONDE_TEXTO["b"] = "na borda de baixo (meio da largura)"

APOIO_CHAO = "Apoie o tabuleiro em pé no chão, encostado num livro ou numa caixa (ele fica parado sozinho). "
BEM_ESQUERDA = "Leve o poste, ou segure o tabuleiro, bem para a esquerda, até ele aparecer na borda esquerda da imagem. "


def como_segurar(guinada, arfagem):
    if guinada > 0:
        return "Gire como uma porta: a borda ESQUERDA do tabuleiro fica uns 12 cm mais perto da câmera que a direita."
    if guinada < 0:
        return "Gire como uma porta: a borda DIREITA do tabuleiro fica uns 12 cm mais perto da câmera que a esquerda."
    if arfagem > 0:
        return "Deite para trás, como uma prancheta apoiada: a borda de cima fica uns 9 cm mais longe que a de baixo."
    if arfagem < 0:
        return "Deite para a frente: a borda de cima fica uns 9 cm mais perto da câmera que a de baixo."
    return "Tabuleiro reto, de frente para a câmera."


def _passos(sequencia):
    return [
    {
        "n": n,
        "rodada": r,
        "rodada_txt": RODADAS[r],
        "distancia_cm": cm,
        "onde": onde,
        "onde_txt": ONDE_TEXTO[onde],
        "guinada": g,
        "arfagem": a,
        "como": (APOIO_CHAO if r == 6 else BEM_ESQUERDA if r == 7 else "") + como_segurar(g, a),
        "imagem": f"vista_{n:02d}.jpg",
    }
    for r, n, onde, cm, g, a in sequencia
    ]


PASSOS = _passos(_SEQUENCIA)
COMPLEMENTO = _passos(_COMPLEMENTO)
SEQUENCIAS = {"tudo": PASSOS + COMPLEMENTO, "completa": PASSOS, "complemento": COMPLEMENTO}
