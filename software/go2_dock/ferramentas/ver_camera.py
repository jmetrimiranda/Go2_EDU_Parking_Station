#!/usr/bin/env python3
"""Mostra a câmera frontal do Go2 com a AprilTag detectada numa página web.

Abra no navegador: http://<IP do robô>:8095
Não move o robô: só lê a câmera.
"""
import argparse
import os
import time

import cv2
import numpy as np

from go2_dock.calibracao import Calibracao
from go2_dock.camera import Camera
from go2_dock.painel import Painel
from go2_dock.tag import DetectorTag, desenhar


def texto_estado(ds, img, quadros, fps, calib):
    H, W = img.shape[:2]
    linhas = [f"quadros: {quadros}  ({fps:.1f} por segundo)   imagem: {W} x {H}"]
    if calib is None:
        linhas.append("calibração: ainda não feita (distâncias em mm aparecem depois de calibrar)")
    else:
        linhas.append(f"calibração: {calib.modelo}, erro {calib.rms:.2f} px" if calib.rms else f"calibração: {calib.modelo}")
    if not ds:
        linhas.append("nenhuma tag na imagem")
    for d in ds:
        cx, cy = d["centro_px"]
        f = d["folga_px"]
        linhas.append(f"tag ID {d['id']}: lado {d['lado_px']:.0f} px, centro ({cx:.0f}, {cy:.0f}), "
                      f"desvio do meio da imagem {cx - W / 2:+.0f} px (horiz.) {cy - H / 2:+.0f} px (vert.)")
        linhas.append(f"   folga do quadrado preto até a borda: cima {f['cima']:.0f}, baixo {f['baixo']:.0f}, "
                      f"esquerda {f['esq']:.0f}, direita {f['dir']:.0f} px")
        if "perpendicular_m" in d:
            linhas.append(f"   distância da câmera até a placa: {d['perpendicular_m'] * 1000:.0f} mm "
                          f"(em linha reta: {d['distancia_m'] * 1000:.0f} mm), guinada {d['guinada_graus']:+.1f} graus")
    return "\n".join(linhas)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--iface", default="eth0", help="interface da rede interna do robô")
    ap.add_argument("--porta", type=int, default=8095)
    ap.add_argument("--tamanho", type=float, default=0.143, help="lado do quadrado preto da tag (m); medido 143 mm em 25/11/2026")
    ap.add_argument("--calib", default="/dados/calibracao/go2_frontal.yaml")
    ap.add_argument("--fotos", default="/dados/fotos")
    a = ap.parse_args()

    calib = Calibracao.carregar(a.calib) if os.path.exists(a.calib) else None
    det = DetectorTag(a.tamanho, ids=(), calibracao=calib)
    painel = Painel("Go2: câmera frontal e AprilTag", a.porta, [("foto", "Salvar foto")])
    painel.iniciar()
    cam = Camera(a.iface)
    print(f"página em http://<IP do robô>:{a.porta}  (calibração: {'sim' if calib else 'não'})", flush=True)

    vazio = np.zeros((360, 640, 3), np.uint8)
    cv2.putText(vazio, "sem imagem da camera", (150, 180), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    ultimo, n, t0, fps = 0.0, 0, time.time(), 0.0
    while True:
        t, img = cam.ler(ultimo)
        if img is None:
            painel.publicar(vazio, "sem imagem da câmera há 3 s: confira a rede interna (eth0) e se o robô está ligado")
            continue
        ultimo = t
        n += 1
        if time.time() - t0 >= 2.0:
            fps, n, t0 = n / (time.time() - t0), 0, time.time()
        ds = det.detectar(img)
        for acao in painel.pegar_acoes():
            if acao == "foto":
                os.makedirs(a.fotos, exist_ok=True)
                nome = os.path.join(a.fotos, time.strftime("foto_%Y%m%d_%H%M%S.jpg"))
                cv2.imwrite(nome, img, [cv2.IMWRITE_JPEG_QUALITY, 95])
                print("foto salva:", nome, flush=True)
        painel.publicar(desenhar(img.copy(), ds), texto_estado(ds, img, cam.quadros, fps, calib))


if __name__ == "__main__":
    main()
