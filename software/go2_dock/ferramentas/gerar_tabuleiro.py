#!/usr/bin/env python3
"""Gera o PDF do tabuleiro de xadrez para calibrar a câmera (roda em qualquer PC, só precisa do Pillow).

Padrão: folha A4 deitada, 10 x 7 quadrados de 25 mm (9 x 6 cantos internos).
Uso: python3 gerar_tabuleiro.py saida.pdf
"""
import sys

from PIL import Image, ImageDraw, ImageFont

DPI = 300
COLS, LINHAS, LADO_MM = 10, 7, 25.0
FOLHA_MM = (297.0, 210.0)


def mm(v):
    return int(round(v * DPI / 25.4))


def main(saida):
    img = Image.new("L", (mm(FOLHA_MM[0]), mm(FOLHA_MM[1])), 255)
    d = ImageDraw.Draw(img)
    x0 = (FOLHA_MM[0] - COLS * LADO_MM) / 2
    y0 = 14.0
    for j in range(LINHAS):
        for i in range(COLS):
            if (i + j) % 2 == 0:
                d.rectangle([mm(x0 + i * LADO_MM), mm(y0 + j * LADO_MM),
                             mm(x0 + (i + 1) * LADO_MM) - 1, mm(y0 + (j + 1) * LADO_MM) - 1], fill=0)
    try:
        fonte = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 34)
    except OSError:
        fonte = ImageFont.load_default()
    yt = y0 + LINHAS * LADO_MM + 5
    d.text((mm(x0), mm(yt)),
           f"Tabuleiro {COLS} x {LINHAS} quadrados ({COLS - 1} x {LINHAS - 1} cantos internos), quadrado de {LADO_MM:.0f} mm. "
           "Imprima em 100% (sem ajustar à página).", fill=0, font=fonte)
    d.text((mm(x0), mm(yt + 5)),
           "Confira com régua: 4 quadrados = 100 mm. Cole numa placa rígida e plana (MDF, papelão grosso duplo).",
           fill=0, font=fonte)
    img.save(saida, "PDF", resolution=DPI)
    print("gerado:", saida)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "tabuleiro_9x6_25mm_A4.pdf")
