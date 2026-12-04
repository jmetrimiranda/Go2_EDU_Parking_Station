#!/usr/bin/env python3
"""Teste de repetição: quanto o robô se desloca cada vez que deita e levanta.

Você faz o robô deitar e levantar várias vezes pelo controle, sem tirá-lo do lugar. O programa
percebe sozinho cada parada (em pé ou deitado, pela altura da câmera em relação à tag), mede a
posição (média de ~1,5 s) e compara com a referência gravada na etapa 2.
Não move o robô. Página: http://<IP do robô>:8095
"""
import argparse
import json
import os
import time
from collections import deque

import numpy as np
import yaml

from go2_dock.calibracao import Calibracao
from go2_dock.camera import Camera
from go2_dock.painel import Painel
from go2_dock.tag import DetectorTag, desenhar

JANELA = 20             # leituras seguidas (~1,5 s) para considerar o robô parado
PARADO_MM, PARADO_GRAUS = 2.5, 0.4


def postura(y_mm):
    """Câmera acima do centro da tag = em pé; bem abaixo = deitado (y do referencial da tag aponta para baixo)."""
    if y_mm < 20:
        return "em_pe"
    if y_mm > 60:
        return "deitado"
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--iface", default="eth0")
    ap.add_argument("--porta", type=int, default=8095)
    ap.add_argument("--tamanho", type=float, default=0.143)
    ap.add_argument("--calib", default="/dados/calibracao/go2_frontal.yaml")
    ap.add_argument("--referencia", default="/dados/referencia/referencia.yaml")
    ap.add_argument("--saida", default="/dados/medidas")
    a = ap.parse_args()
    with open(a.referencia) as f:
        ref = yaml.safe_load(f)
    det = DetectorTag(a.tamanho, ids=(0,), calibracao=Calibracao.carregar(a.calib))
    painel = Painel("Go2: teste de repetição (deitar e levantar)", a.porta, [("zerar", "Zerar o teste")])
    painel.iniciar()
    cam = Camera(a.iface)
    os.makedirs(a.saida, exist_ok=True)
    arq = os.path.join(a.saida, time.strftime("repeticao_%Y%m%d_%H%M%S.json"))
    print(f"página em http://<IP do robô>:{a.porta}; resultados em {arq}", flush=True)

    hist = deque(maxlen=JANELA)
    paradas, ultima_postura, ultimo = [], None, 0.0
    while True:
        t, img = cam.ler(ultimo)
        if img is None:
            continue
        ultimo = t
        for acao in painel.pegar_acoes():
            if acao == "zerar":
                paradas, ultima_postura = [], None
        ds = det.detectar(img)
        d = ds[0] if ds and "cam_na_tag_m" in ds[0] else None
        if d is None:
            hist.clear()
        else:
            c = d["cam_na_tag_m"] * 1000
            hist.append((c[0], c[1], c[2], d["guinada_graus"]))

        agora = "tag não encontrada"
        if len(hist) == JANELA:
            h = np.array(hist)
            p = postura(h[:, 1].mean())
            parado = h[:, [0, 2]].std(axis=0).max() < PARADO_MM and h[:, 3].std() < PARADO_GRAUS
            agora = f"{'EM PÉ' if p == 'em_pe' else 'DEITADO' if p == 'deitado' else 'mudando'}, {'parado' if parado else 'mexendo'}"
            if p and parado and p != ultima_postura:
                m = h.mean(axis=0)
                r = ref[p]["camera_na_tag_mm"]
                ev = {"n": len(paradas) + 1, "postura": p, "hora": time.strftime("%H:%M:%S"),
                      "perpendicular_mm": float(m[2]), "lateral_mm": float(m[0]), "vertical_mm": float(m[1]), "guinada_graus": float(m[3]),
                      "dif_ref_perpendicular_mm": float(m[2] - r["perpendicular_z"]), "dif_ref_lateral_mm": float(m[0] - r["lateral_x"]),
                      "dif_ref_guinada_graus": float(m[3] - ref[p]["guinada_graus"])}
                if p == "deitado" and paradas and paradas[-1]["postura"] == "em_pe":
                    pe = paradas[-1]
                    ev["recuo_ao_deitar_mm"] = float(m[2] - pe["perpendicular_mm"])
                    ev["lateral_ao_deitar_mm"] = float(m[0] - pe["lateral_mm"])
                    ev["giro_ao_deitar_graus"] = float(m[3] - pe["guinada_graus"])
                paradas.append(ev)
                ultima_postura = p
                with open(arq, "w") as f:
                    json.dump({"referencia": a.referencia, "paradas": paradas}, f, indent=1, ensure_ascii=False)
                print(json.dumps(ev, ensure_ascii=False), flush=True)

        linhas = [f"AGORA: {agora}", "",
                  "Faça o robô DEITAR e LEVANTAR pelo controle, sem tirá-lo do lugar, umas 3 vezes.",
                  "Espere uns 2 s parado em cada posição (aparece uma linha nova abaixo).", ""]
        for ev in paradas:
            s = (f"{ev['n']:2d}. {'EM PÉ  ' if ev['postura'] == 'em_pe' else 'DEITADO'}  distância {ev['perpendicular_mm']:.0f} mm, "
                 f"lateral {ev['lateral_mm']:+.0f}, guinada {ev['guinada_graus']:+.1f}°  | vs referência: "
                 f"{ev['dif_ref_perpendicular_mm']:+.0f} mm, {ev['dif_ref_lateral_mm']:+.0f} mm, {ev['dif_ref_guinada_graus']:+.1f}°")
            if "recuo_ao_deitar_mm" in ev:
                s += f"\n     ao deitar: recuou {ev['recuo_ao_deitar_mm']:+.0f} mm, lado {ev['lateral_ao_deitar_mm']:+.0f} mm, giro {ev['giro_ao_deitar_graus']:+.1f}°"
            linhas.append(s)
        painel.publicar(desenhar(img.copy(), ds), "\n".join(linhas))


if __name__ == "__main__":
    main()
