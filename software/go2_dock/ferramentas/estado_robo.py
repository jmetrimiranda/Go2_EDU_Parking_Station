#!/usr/bin/env python3
"""Etapa 3, parte 1: mostra o estado do Go2 (lido pelo SDK oficial) junto com a câmera e a tag.

Só lê. Não move o robô. Página: http://<IP do robô>:8095
"""
import argparse
import os

from go2_dock.calibracao import Calibracao
from go2_dock.camera import Camera
from go2_dock.painel import Painel
from go2_dock.robo import EstadoRobo
from go2_dock.tag import DetectorTag, desenhar


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--iface", default="eth0")
    ap.add_argument("--porta", type=int, default=8095)
    ap.add_argument("--tamanho", type=float, default=0.143)
    ap.add_argument("--calib", default="/dados/calibracao/go2_frontal.yaml")
    a = ap.parse_args()
    estado = EstadoRobo(a.iface)
    calib = Calibracao.carregar(a.calib) if os.path.exists(a.calib) else None
    det = DetectorTag(a.tamanho, ids=(0,), calibracao=calib)
    painel = Painel("Go2: estado do robô (só leitura)", a.porta)
    painel.iniciar()
    cam = Camera(a.iface)
    print(f"página em http://<IP do robô>:{a.porta}", flush=True)
    ultimo, n_impresso = 0.0, 0
    while True:
        t, img = cam.ler(ultimo)
        if img is None:
            continue
        ultimo = t
        ds = det.detectar(img)
        r = estado.resumo()
        linhas = ["ESTADO DO ROBÔ (SDK oficial, tópico rt/sportmodestate) — só leitura"]
        if r is None:
            linhas.append("nenhuma mensagem do robô ainda (DDS na eth0?)")
        else:
            rpy = r["rolagem_arfagem_guinada_graus"]
            linhas += [
                f"mensagens recebidas: {estado.contagem}   (a última há {r['idade_s'] * 1000:.0f} ms)",
                f"modo: {r['modo']}   marcha: {r['marcha']}   progresso: {r['progresso']:.2f}",
                f"altura do corpo: {r['altura_corpo_m'] * 1000:.0f} mm",
                f"velocidade: x {r['velocidade_ms'][0]:+.3f}  y {r['velocidade_ms'][1]:+.3f} m/s   giro {r['giro_rads']:+.3f} rad/s",
                f"posição (odometria): x {r['posicao_m'][0]:+.3f}  y {r['posicao_m'][1]:+.3f} m",
                f"inclinação: rolagem {rpy[0]:+.1f}°  arfagem {rpy[1]:+.1f}°  guinada {rpy[2]:+.1f}°",
                f"força nos pés: {r['forca_pes']}",
            ]
            if n_impresso < 3:
                print(r, flush=True)
                n_impresso += 1
        if ds and "perpendicular_m" in ds[0]:
            d = ds[0]
            linhas += ["", f"TAG: {d['perpendicular_m'] * 1000:.0f} mm, lateral {d['cam_na_tag_m'][0] * 1000:+.0f} mm, guinada {d['guinada_graus']:+.1f}°"]
        painel.publicar(desenhar(img.copy(), ds), "\n".join(linhas))


if __name__ == "__main__":
    main()
