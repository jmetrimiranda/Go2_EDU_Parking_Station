#!/usr/bin/env python3
"""Etapa 3, parte 2: primeiro movimento pelo software (pulso curto de RÉ, afastando do poste).

O robô SÓ se move quando você aperta o botão na página. Fique com o controle na mão.
Depois de cada pulso, o programa espera o robô assentar e mede quanto ele andou
(pela tag na câmera e pela odometria do robô).
Página: http://<IP do robô>:8095
"""
import argparse
import math
import os
import threading
import time
from collections import deque

import numpy as np

from go2_dock.calibracao import Calibracao
from go2_dock.camera import Camera
from go2_dock.movimento import Movimento
from go2_dock.painel import Painel
from go2_dock.robo import EstadoRobo
from go2_dock.tag import DetectorTag, desenhar

PULSOS = {  # ação da página -> (vx, vy, vyaw, duração, descrição). Sempre de RÉ (afastando do poste).
    "re_010_03": (-0.10, 0.0, 0.0, 0.3, "ré 0,10 m/s por 0,3 s (ideal 3 cm)"),
    "re_010_05": (-0.10, 0.0, 0.0, 0.5, "ré 0,10 m/s por 0,5 s (ideal 5 cm)"),
    "re_010_10": (-0.10, 0.0, 0.0, 1.0, "ré 0,10 m/s por 1,0 s (ideal 10 cm)"),
    "re_010_15": (-0.10, 0.0, 0.0, 1.5, "ré 0,10 m/s por 1,5 s (ideal 15 cm)"),
    "re_020_03": (-0.20, 0.0, 0.0, 0.3, "ré 0,20 m/s por 0,3 s (ideal 6 cm)"),
    "re_030_05": (-0.30, 0.0, 0.0, 0.5, "ré 0,30 m/s por 0,5 s (ideal 15 cm)"),
    "re_015_05": (-0.15, 0.0, 0.0, 0.5, "ré 0,15 m/s por 0,5 s (ideal 7,5 cm)"),
    "re_020_05": (-0.20, 0.0, 0.0, 0.5, "ré 0,20 m/s por 0,5 s (ideal 10 cm)"),
    "re_025_05": (-0.25, 0.0, 0.0, 0.5, "ré 0,25 m/s por 0,5 s (ideal 12,5 cm)"),
    "re_030_02": (-0.30, 0.0, 0.0, 0.2, "ré 0,30 m/s por 0,2 s (ideal 6 cm)"),
    "re_030_03": (-0.30, 0.0, 0.0, 0.3, "ré 0,30 m/s por 0,3 s (ideal 9 cm)"),
}
PULSOS.update({  # frente, lado e giro (convenção da Unitree: +x frente, +y esquerda, +giro anti-horário visto de cima)
    "frente_020_05": (0.20, 0.0, 0.0, 0.5, "FRENTE 0,20 m/s por 0,5 s (ideal 10 cm)"),
    "esq_020_05": (0.0, 0.20, 0.0, 0.5, "LADO ESQUERDO 0,20 m/s por 0,5 s (ideal 10 cm)"),
    "dir_020_05": (0.0, -0.20, 0.0, 0.5, "LADO DIREITO 0,20 m/s por 0,5 s (ideal 10 cm)"),
    "giro_esq_05": (0.0, 0.0, 0.50, 0.5, "GIRO p/ ESQUERDA 0,5 rad/s por 0,5 s (ideal 14°)"),
    "giro_dir_05": (0.0, 0.0, -0.50, 0.5, "GIRO p/ DIREITA 0,5 rad/s por 0,5 s (ideal 14°)"),
})
DIST_MIN_FRENTE_MM = 450   # trava: não anda para a frente com a câmera a menos disto da placa (ou sem ver a tag)
# todo pulso começa pelo modo de equilíbrio (BalanceStand), que o robô aceita e não faz mal
SERIE = ["frente_020_05", "esq_020_05", "dir_020_05", "giro_esq_05", "giro_dir_05"]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--iface", default="eth0")
    ap.add_argument("--porta", type=int, default=8095)
    ap.add_argument("--tamanho", type=float, default=0.143)
    ap.add_argument("--calib", default="/dados/calibracao/go2_frontal.yaml")
    a = ap.parse_args()
    estado = EstadoRobo(a.iface)
    mov = Movimento(estado, a.iface)
    det = DetectorTag(a.tamanho, ids=(0,), calibracao=Calibracao.carregar(a.calib))
    painel = Painel("Go2: primeiro movimento (teste)", a.porta,
                    [("parar", "⛔ PARAR")] + [(k, f"{i}. {PULSOS[k][4]}") for i, k in enumerate(SERIE, 1)])
    painel.iniciar()
    cam = Camera(a.iface)
    print(f"página em http://<IP do robô>:{a.porta}", flush=True)

    leituras = deque(maxlen=12)       # (perpendicular, lateral, guinada) em mm/graus
    resultados, msg = [], ""
    trabalho = {"thread": None}

    def media():
        if len(leituras) < 8:
            return None
        return np.array(leituras).mean(axis=0)

    def odom():
        r = estado.resumo()
        return None if r is None else (r["posicao_m"][0], r["posicao_m"][1], r["rolagem_arfagem_guinada_graus"][2])

    def executar(nome):
        nonlocal msg
        vx, vy, vyaw, dur, desc = PULSOS[nome]
        antes_tag, antes_od = media(), odom()
        if vx > 0 and (antes_tag is None or antes_tag[0] < DIST_MIN_FRENTE_MM):
            msg = (f"NÃO executado: para a frente só com a tag visível e a câmera a {DIST_MIN_FRENTE_MM} mm ou mais da placa "
                   f"(agora: {'tag não vista' if antes_tag is None else f'{antes_tag[0]:.0f} mm'})")
            print(msg, flush=True)
            return
        r0 = estado.resumo()
        modo_antes = (r0["modo"], r0["marcha"]) if r0 else None
        modos_durante = set()

        def vigiar():  # anota os modos/marchas que aparecem durante o pulso
            fim = time.time() + dur + 0.5
            while time.time() < fim:
                rr = estado.resumo()
                if rr:
                    modos_durante.add((rr["modo"], rr["marcha"]))
                time.sleep(0.05)
        threading.Thread(target=vigiar, daemon=True).start()
        msg = f"executando: {desc}…"
        mov.equilibrio()
        time.sleep(0.3)
        ok, m = mov.pulso(vx, vy, vyaw, dur)
        if not ok:
            msg = "NÃO executado: " + m
            print(msg, flush=True)
            return
        leituras.clear()
        time.sleep(2.0)                # espera o robô assentar
        depois_tag, depois_od = media(), odom()
        res = {"pulso": desc, "hora": time.strftime("%H:%M:%S"), "modo_marcha_antes": modo_antes,
               "modos_durante": sorted(modos_durante)}
        if antes_tag is not None and depois_tag is not None:
            d = depois_tag - antes_tag
            res.update({"tag_distancia_mm": float(d[0]), "tag_lateral_mm": float(d[1]), "tag_guinada_graus": float(d[2])})
        if antes_od and depois_od:
            dx, dy = depois_od[0] - antes_od[0], depois_od[1] - antes_od[1]
            res.update({"odom_andou_mm": float(math.hypot(dx, dy) * 1000), "odom_giro_graus": float(depois_od[2] - antes_od[2])})
        resultados.append(res)
        msg = "pulso feito."
        print(res, flush=True)

    ultimo = 0.0
    while True:
        t, img = cam.ler(ultimo)
        if img is None:
            continue
        ultimo = t
        ds = det.detectar(img)
        if ds and "perpendicular_m" in ds[0]:
            d = ds[0]
            leituras.append((d["perpendicular_m"] * 1000, d["cam_na_tag_m"][0] * 1000, d["guinada_graus"]))

        for acao in painel.pegar_acoes():
            if acao == "equilibrio":
                ok_e, m_e = mov.equilibrio()
                msg = m_e if ok_e else "NÃO enviado: " + m_e
                print(msg, flush=True)
            elif acao == "parar":
                mov.parar()
                msg = "PARAR enviado."
                print(msg, flush=True)
            elif acao in PULSOS:
                th = trabalho["thread"]
                if th is not None and th.is_alive():
                    msg = "espere o pulso anterior terminar"
                else:
                    trabalho["thread"] = threading.Thread(target=executar, args=(acao,), daemon=True)
                    trabalho["thread"].start()

        r = estado.resumo()
        ok, porque = mov.pode_mover()
        linhas = ["PRIMEIRO MOVIMENTO — fique com o controle na mão.",
                  f"pode mover: {'SIM' if ok else 'NÃO (' + porque + ')'}"]
        if r:
            linhas.append(f"corpo a {r['altura_corpo_m'] * 1000:.0f} mm, velocidade x {r['velocidade_ms'][0]:+.3f} m/s, modo {r['modo']}, marcha {r['marcha']}")
        m = media()
        linhas.append("tag: " + (f"{m[0]:.0f} mm, lateral {m[1]:+.0f} mm, guinada {m[2]:+.1f}°" if m is not None else "não encontrada"))
        linhas += ["", msg, ""]
        for k, res in enumerate(resultados, 1):
            s = f"{k}. {res['hora']} {res['pulso']}:"
            if "tag_distancia_mm" in res:
                s += f" tag {res['tag_distancia_mm']:+.0f} mm (lado {res['tag_lateral_mm']:+.0f}, giro {res['tag_guinada_graus']:+.1f}°)"
            if "odom_andou_mm" in res:
                s += f" | odometria {res['odom_andou_mm']:.0f} mm, giro {res['odom_giro_graus']:+.1f}°"
            s += f" | modo/marcha antes {res['modo_marcha_antes']}, durante {res['modos_durante']}"
            linhas.append(s)
        painel.publicar(desenhar(img.copy(), ds), "\n".join(linhas))


if __name__ == "__main__":
    main()
