#!/usr/bin/env python3
"""Etapa 2: grava a posição de referência (como a câmera vê a tag com o robô sobre o X).

Uso: coloque o robô EM PÉ com o centro sobre o X (pelo controle) e aperte "Gravar EM PÉ"
na página. Depois mande o robô DEITAR (pelo controle) e aperte "Gravar DEITADO".
Por fim, "Salvar". Cada gravação faz a média de ~2 s de imagens e mede o tremido.
Este programa NÃO move o robô.
Página: http://<IP do robô>:8095
"""
import argparse
import os
import time

import cv2
import numpy as np
import yaml

from go2_dock.calibracao import Calibracao
from go2_dock.camera import Camera
from go2_dock.painel import Painel
from go2_dock.tag import DetectorTag, desenhar

TREMIDO_MAX_MM, TREMIDO_MAX_GRAUS = 2.0, 0.5   # meta da Parte 2, seção 9


def media_rotacoes(Rs):
    """Média de matrizes de rotação (projeção da média aritmética de volta para uma rotação)."""
    U, _, Vt = np.linalg.svd(np.mean(Rs, axis=0))
    R = U @ Vt
    if np.linalg.det(R) < 0:
        U[:, -1] *= -1
        R = U @ Vt
    return R


def resumir(amostras):
    """Média e desvio-padrão das detecções de uma gravação."""
    cams = np.array([a["cam_na_tag_m"] for a in amostras])
    guin = np.array([a["guinada_graus"] for a in amostras])
    Rs = np.array([cv2.Rodrigues(np.asarray(a["rvec"]))[0] for a in amostras])
    ts = np.array([a["tvec"] for a in amostras])
    R = media_rotacoes(Rs)
    return {
        "amostras": len(amostras),
        "camera_na_tag_mm": {"lateral_x": float(cams[:, 0].mean() * 1000), "vertical_y": float(cams[:, 1].mean() * 1000),
                             "perpendicular_z": float(cams[:, 2].mean() * 1000)},
        "guinada_graus": float(guin.mean()),
        "tremido": {"lateral_mm": float(cams[:, 0].std() * 1000), "vertical_mm": float(cams[:, 1].std() * 1000),
                    "perpendicular_mm": float(cams[:, 2].std() * 1000), "guinada_graus": float(guin.std())},
        "lado_tag_px": float(np.mean([a["lado_px"] for a in amostras])),
        "centro_tag_px": [float(v) for v in np.mean([a["centro_px"] for a in amostras], axis=0)],
        "pose_tag_na_camera": {"R": R.tolist(), "t_m": ts.mean(axis=0).tolist()},
    }


def texto_gravacao(nome, r):
    if r is None:
        return f"{nome}: ainda não gravado"
    c, t = r["camera_na_tag_mm"], r["tremido"]
    ok = max(t["lateral_mm"], t["perpendicular_mm"]) <= TREMIDO_MAX_MM and t["guinada_graus"] <= TREMIDO_MAX_GRAUS
    return (f"{nome}: GRAVADO ({r['amostras']} imagens)\n"
            f"   distância até a placa {c['perpendicular_z']:.0f} mm, lateral {c['lateral_x']:+.0f} mm, guinada {r['guinada_graus']:+.1f}°\n"
            f"   tremido: {t['perpendicular_mm']:.1f} mm (distância), {t['lateral_mm']:.1f} mm (lateral), {t['guinada_graus']:.2f}°"
            + ("   ✔ estável" if ok else "   ⚠ tremido acima da meta (2 mm / 0,5°): grave de novo com o robô parado"))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--iface", default="eth0")
    ap.add_argument("--porta", type=int, default=8095)
    ap.add_argument("--tamanho", type=float, default=0.143, help="lado do quadrado preto da tag (m); medido 143 mm em 25/11/2026")
    ap.add_argument("--calib", default="/dados/calibracao/go2_frontal.yaml")
    ap.add_argument("--saida", default="/dados/referencia")
    ap.add_argument("--segundos", type=float, default=2.0, help="duração de cada gravação")
    a = ap.parse_args()
    if not os.path.exists(a.calib):
        raise SystemExit("falta a calibração da câmera: rode ./rodar.sh calibrar antes")
    calib = Calibracao.carregar(a.calib)
    det = DetectorTag(a.tamanho, ids=(0,), calibracao=calib)
    painel = Painel("Go2: gravar a posição de referência", a.porta,
                    [("em_pe", "1. Gravar EM PÉ (robô sobre o X)"), ("deitado", "2. Gravar DEITADO (mesmo lugar)"), ("salvar", "3. Salvar")])
    painel.iniciar()
    cam = Camera(a.iface)
    print(f"página em http://<IP do robô>:{a.porta}", flush=True)

    refs = {"em_pe": None, "deitado": None}
    gravando, amostras, t_fim, msg = None, [], 0.0, ""
    ultimo = 0.0
    while True:
        t, img = cam.ler(ultimo)
        if img is None:
            continue
        ultimo = t
        ds = det.detectar(img)
        d = ds[0] if ds and "cam_na_tag_m" in ds[0] else None

        for acao in painel.pegar_acoes():
            if acao in refs and gravando is None:
                gravando, amostras, t_fim = acao, [], time.time() + a.segundos
                msg = f"gravando {'EM PÉ' if acao == 'em_pe' else 'DEITADO'}… não mexa no robô"
            elif acao == "salvar":
                if refs["em_pe"] is None or refs["deitado"] is None:
                    msg = "grave EM PÉ e DEITADO antes de salvar"
                else:
                    os.makedirs(a.saida, exist_ok=True)
                    dados = {"data": time.strftime("%Y-%m-%d %H:%M:%S"), "tag_tamanho_m": a.tamanho,
                             "calibracao": {"arquivo": a.calib, "fx": float(calib.K[0, 0]), "fy": float(calib.K[1, 1])},
                             "em_pe": refs["em_pe"], "deitado": refs["deitado"]}
                    pe, de = refs["em_pe"]["camera_na_tag_mm"], refs["deitado"]["camera_na_tag_mm"]
                    dados["deitado_menos_em_pe_mm"] = {k: de[k] - pe[k] for k in pe}
                    for nome in ("referencia.yaml", time.strftime("referencia_%Y%m%d_%H%M%S.yaml")):
                        with open(os.path.join(a.saida, nome), "w") as f:
                            yaml.safe_dump(dados, f, sort_keys=False, allow_unicode=True)
                    msg = "SALVO em dados/referencia/referencia.yaml (e uma cópia com data e hora)"
                    print(msg, flush=True)

        if gravando:
            if d is not None:
                amostras.append(d)
            if time.time() >= t_fim:
                if len(amostras) < 0.6 * a.segundos * 10:
                    msg = f"poucas imagens com a tag ({len(amostras)}): a tag precisa aparecer o tempo todo. Tente de novo."
                else:
                    refs[gravando] = resumir(amostras)
                    msg = f"{'EM PÉ' if gravando == 'em_pe' else 'DEITADO'} gravado."
                    print(msg, texto_gravacao(gravando, refs[gravando]), flush=True)
                gravando = None

        if d is not None:
            c = d["cam_na_tag_m"]
            agora = (f"AGORA: tag a {d['perpendicular_m'] * 1000:.0f} mm, lateral {c[0] * 1000:+.0f} mm, "
                     f"guinada {d['guinada_graus']:+.1f}°, {d['lado_px']:.0f} px")
        else:
            agora = "AGORA: tag não encontrada"
        estado = "\n".join([agora, "", texto_gravacao("EM PÉ", refs["em_pe"]), texto_gravacao("DEITADO", refs["deitado"]), "", msg])
        painel.publicar(desenhar(img.copy(), ds), estado)


if __name__ == "__main__":
    main()
