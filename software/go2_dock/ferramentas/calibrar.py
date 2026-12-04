#!/usr/bin/env python3
"""Calibração guiada da câmera frontal do Go2 com um tabuleiro de xadrez.

Abra http://<IP do robô>:8095 no celular. A página mostra a câmera, a situação e a próxima
posição do tabuleiro (25 posições, ver go2_dock/guia_calibracao.py). O programa guarda sozinho
uma vista quando o tabuleiro está parado e numa posição diferente das anteriores, e avança o guia.
No fim, calcula a lente pelos modelos pinhole e olho de peixe, compara os dois e grava o melhor.
Não move o robô: só lê a câmera.
"""
import argparse
import json
import math
import os
import time

import cv2
import numpy as np

from go2_dock.calibracao import Calibracao
from go2_dock.camera import Camera
from go2_dock.guia_calibracao import SEQUENCIAS
from go2_dock.painel import Painel

FLAGS_SB = cv2.CALIB_CB_NORMALIZE_IMAGE | cv2.CALIB_CB_EXHAUSTIVE | cv2.CALIB_CB_ACCURACY
AQUI = os.path.dirname(os.path.abspath(__file__))


def achar_tabuleiro(cinza, tam):
    """Teste rápido em meia resolução; se achar, refina na resolução cheia."""
    peq = cv2.resize(cinza, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    ok, _ = cv2.findChessboardCorners(peq, tam, cv2.CALIB_CB_FAST_CHECK | cv2.CALIB_CB_ADAPTIVE_THRESH)
    if not ok:
        return None
    ok, c = cv2.findChessboardCornersSB(cinza, tam, FLAGS_SB)
    return c.reshape(-1, 2).astype(np.float32) if ok else None


def descritor(p, cols, W, H):
    """Posição, tamanho e inclinação aparente do tabuleiro (para não repetir vistas parecidas)."""
    a, b, c, d = p[0], p[cols - 1], p[-1], p[-cols]
    area = cv2.contourArea(np.array([a, b, c, d], np.float32))
    cima, baixo = np.linalg.norm(b - a), np.linalg.norm(c - d)
    esq, dir_ = np.linalg.norm(d - a), np.linalg.norm(c - b)
    cx, cy = p.mean(axis=0)
    # tamanho em escala logarítmica: 80 cm e 1,2 m contam como vistas diferentes
    return np.array([cx / W, cy / H, 0.5 * math.log(math.sqrt(area) / W), math.log(cima / baixo), math.log(esq / dir_)])


def regiao_alvo(onde, W, H):
    """Retângulo (x0, x1, y0, y1) onde o CENTRO do tabuleiro precisa estar para a posição pedida."""
    hx = {"e": (0, .35), "ce": (0, .35), "be": (0, .35), "d": (.65, 1), "cd": (.65, 1), "bd": (.65, 1)}.get(onde, (.3, .7))
    hy = {"c": (0, .4), "ce": (0, .4), "cd": (0, .4), "b": (.58, 1), "be": (.58, 1), "bd": (.58, 1)}.get(onde, (.25, .75))
    return hx[0] * W, hx[1] * W, hy[0] * H, hy[1] * H


def dica_direcao(cx, cy, reg):
    """Para onde mover o tabuleiro, em palavras (a imagem é a visão do robô, espelhada para quem está de frente)."""
    x0, x1, y0, y1 = reg
    partes = []
    if cy < y0:
        partes.append("mais para BAIXO (abaixe até o chão)")
    elif cy > y1:
        partes.append("mais para CIMA")
    if cx < x0:
        partes.append("mais para a DIREITA na imagem (= para a sua esquerda, se você está de frente para o robô)")
    elif cx > x1:
        partes.append("mais para a ESQUERDA na imagem (= para a sua direita, se você está de frente para o robô)")
    return " e ".join(partes)


def calibrar(vistas, cols, linhas, quadrado, W, H):
    obj = np.zeros((cols * linhas, 3), np.float32)
    obj[:, :2] = np.mgrid[0:cols, 0:linhas].T.reshape(-1, 2) * quadrado
    todos_pts = [v.reshape(-1, 1, 2) for v in vistas]
    res = {}

    # descarta vistas com erro muito acima das outras (papel dobrado, tremido) e recalcula
    usar, descartadas = list(range(len(vistas))), []
    for _ in range(3):
        objs = [obj.copy() for _ in usar]
        pts = [todos_pts[i] for i in usar]
        rms, K, D, rv, tv, dp_int, _, _ = cv2.calibrateCameraExtended(objs, pts, (W, H), None, None)
        por_vista = []
        for o, p, r, t in zip(objs, pts, rv, tv):
            proj, _ = cv2.projectPoints(o, r, t, K, D)
            por_vista.append(float(np.sqrt(np.mean(np.sum((proj - p) ** 2, axis=2)))))
        med = float(np.median(por_vista))
        ruins = [usar[j] for j, e in enumerate(por_vista) if e > max(0.8, 2.5 * med)]
        if not ruins or len(usar) - len(ruins) < 10:
            break
        descartadas += ruins
        usar = [i for i in usar if i not in ruins]
    incl = []
    for r in rv:
        R, _ = cv2.Rodrigues(r)
        incl.append(float(np.degrees(np.arccos(abs(R[2, 2])))))
    info = {"usadas": usar, "descartadas": descartadas, "dp_fx": float(dp_int[0]), "dp_fy": float(dp_int[1]),
            "inclinadas_20": sum(a > 20 for a in incl), "dist_m": [float(t[2][0]) for t in tv]}
    res["plumb_bob"] = (Calibracao(K, D.ravel(), W, H, "plumb_bob", rms), por_vista)

    objs_f = [o.reshape(-1, 1, 3).astype(np.float64) for o in objs]  # mesmas vistas usadas no pinhole
    pts_f = [p.astype(np.float64) for p in pts]
    base = cv2.fisheye.CALIB_RECOMPUTE_EXTRINSIC | cv2.fisheye.CALIB_FIX_SKEW
    crit = (cv2.TERM_CRITERIA_COUNT + cv2.TERM_CRITERIA_EPS, 200, 1e-8)
    for flags in (base | cv2.fisheye.CALIB_CHECK_COND, base):
        try:
            rms_f, Kf, Df, _, _ = cv2.fisheye.calibrate(objs_f, pts_f, (W, H), np.zeros((3, 3)), np.zeros((4, 1)),
                                                        flags=flags, criteria=crit)
            res["equidistant"] = (Calibracao(Kf, Df.ravel(), W, H, "equidistant", rms_f), None)
            break
        except cv2.error as e:
            print("olho de peixe falhou com flags", flags, ":", str(e).splitlines()[-1], flush=True)
    return res, info


def resumo(c):
    fx, fy = c.K[0, 0], c.K[1, 1]
    hfov = math.degrees(2 * math.atan(c.largura / (2 * fx)))
    vfov = math.degrees(2 * math.atan(c.altura / (2 * fy)))
    return (f"{c.modelo}: erro {c.rms:.3f} px | fx {fx:.1f} fy {fy:.1f} cx {c.K[0, 2]:.1f} cy {c.K[1, 2]:.1f} | "
            f"campo de visão ≈ {hfov:.0f} x {vfov:.0f} graus")


def avaliacao(rms):
    if rms < 0.5:
        return "Ótimo (erro abaixo de 0,5 px)."
    if rms < 1.0:
        return "Bom (erro entre 0,5 e 1 px)."
    return "Fraco (erro acima de 1 px): vale refazer, com o papel bem plano e sem reflexo."


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--iface", default="eth0")
    ap.add_argument("--porta", type=int, default=8095)
    ap.add_argument("--colunas", type=int, default=9, help="cantos internos na horizontal")
    ap.add_argument("--linhas", type=int, default=6, help="cantos internos na vertical")
    ap.add_argument("--quadrado", type=float, default=0.025, help="lado do quadrado medido com régua (m)")
    ap.add_argument("--alvo", type=int, default=None, help="calibra sozinho ao chegar neste número de vistas (padrão: vistas anteriores + posições da sequência)")
    ap.add_argument("--sequencia", choices=sorted(SEQUENCIAS), default="tudo", help="tudo (35 posições), completa (25) ou complemento (10)")
    ap.add_argument("--continuar", action="store_true", help="começa com as vistas da calibração anterior (cantos.json)")
    ap.add_argument("--minimo", type=int, default=15, help="no fim da sequência, calibra sozinho se tiver pelo menos isto")
    ap.add_argument("--saida", default="/dados/calibracao")
    ap.add_argument("--guia", default="/ws/calibracao/guia", help="pasta com as figuras vista_NN.jpg")
    a = ap.parse_args()
    tam = (a.colunas, a.linhas)
    SEQ = SEQUENCIAS[a.sequencia]
    os.makedirs(os.path.join(a.saida, "vistas"), exist_ok=True)

    with open(os.path.join(AQUI, "calibracao.html"), encoding="utf-8") as f:
        pagina = f.read()
    painel = Painel("Go2: calibração da câmera", a.porta, pagina=pagina, estaticos={"/guia/": a.guia})
    painel.iniciar()
    cam = Camera(a.iface)
    print(f"página em http://<IP do robô>:{a.porta}; tabuleiro {a.colunas}x{a.linhas} cantos, quadrado {a.quadrado * 1000:.1f} mm", flush=True)

    vistas, descs, imagens, passos_das_vistas = [], [], [], []
    n_antes, passos_antes = 0, []
    arq_cantos = os.path.join(a.saida, "vistas", "cantos.json")
    if a.continuar and os.path.exists(arq_cantos):
        with open(arq_cantos) as f:
            ant = json.load(f)
        if (ant["colunas"], ant["linhas"]) != tam or abs(ant["quadrado_m"] - a.quadrado) > 1e-6:
            raise SystemExit("a calibração anterior usou outro tabuleiro; rode sem --continuar")
        for c in ant["cantos"]:
            v = np.array(c, np.float32)
            vistas.append(v); descs.append(descritor(v, a.colunas, 1280, 720)); imagens.append(None); passos_das_vistas.append(0)
        n_antes = len(vistas)
        passos_antes = list(ant.get("passos") or [None] * n_antes)
        print(f"continuando com {n_antes} vistas anteriores", flush=True)
    alvo = a.alvo or (n_antes + len(SEQ))
    passo = 0                      # índice da próxima posição do guia
    anterior, ultimo, t_ult_vista, quietos = None, 0.0, 0.0, 0
    calibrado, mapas, resultado_txt, msg = None, None, "", ""
    while True:
        t, img = cam.ler(ultimo)
        if img is None:
            continue
        ultimo = t
        H, W = img.shape[:2]
        pedir = False

        for acao in painel.pegar_acoes():
            if acao == "pular" and calibrado is None and passo < len(SEQ):
                msg = f"Posição {SEQ[passo]['n']} pulada."
                passo += 1
            elif acao == "desfazer" and len(vistas) > n_antes and calibrado is None:
                vistas.pop(); descs.pop(); imagens.pop()
                passo = passos_das_vistas.pop()
                msg = "Última vista apagada: refaça esta posição."
            elif acao == "zerar":
                vistas, descs, imagens, passos_das_vistas = vistas[:n_antes], descs[:n_antes], imagens[:n_antes], passos_das_vistas[:n_antes]
                passo, calibrado, mapas, resultado_txt = 0, None, None, ""
                msg = f"Recomeçando (mantidas as {n_antes} vistas anteriores)." if n_antes else "Recomeçando do zero."
            elif acao == "calibrar" and calibrado is None:
                if len(vistas) < 10:
                    msg = "Precisa de pelo menos 10 vistas para calibrar."
                else:
                    pedir = True

        novas = len(vistas) - n_antes
        fim = passo >= len(SEQ)
        if calibrado is None and (len(vistas) >= alvo or (fim and (novas >= 4 if n_antes else len(vistas) >= a.minimo))):
            pedir = True

        if pedir:
            painel.publicar(img, {"vistas": len(vistas), "alvo": alvo, "situacao": f"Calculando a calibração com {len(vistas)} vistas…",
                                  "nivel": "info", "mensagem": "", "passo": None, "total_passos": SEQ[-1]["n"], "calibrado": False})
            res, info = calibrar(vistas, a.colunas, a.linhas, a.quadrado, W, H)
            for modelo, (c, _) in res.items():
                c.salvar(os.path.join(a.saida, f"go2_frontal_{modelo}.yaml"))
                print(resumo(c), flush=True)
            pin = res["plumb_bob"][0]
            fis = res.get("equidistant", (None,))[0]
            calibrado = fis if (fis is not None and fis.rms < 0.85 * pin.rms) else pin
            calibrado.salvar(os.path.join(a.saida, "go2_frontal.yaml"))
            for k, im in enumerate(imagens):
                if im is None:  # vista de uma calibração anterior: a foto já está gravada
                    continue
                cv2.imwrite(os.path.join(a.saida, "vistas", f"vista_{k:02d}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 95])
            with open(os.path.join(a.saida, "vistas", "cantos.json"), "w") as f:
                json.dump({"colunas": a.colunas, "linhas": a.linhas, "quadrado_m": a.quadrado,
                           "passos": passos_antes + [SEQ[i]["n"] if i < len(SEQ) else None for i in passos_das_vistas[n_antes:]],
                           "cantos": [v.tolist() for v in vistas]}, f)
            piores = sorted(zip(info["usadas"], res["plumb_bob"][1]), key=lambda x: -x[1])[:3]
            todos = np.concatenate([vistas[i] for i in info["usadas"]])
            grade = np.zeros((3, 4), int)
            for x, y in todos:
                grade[min(2, int(y / H * 3)), min(3, int(x / W * 4))] += 1
            cobertas = int((grade > 0).sum())
            resultado_txt = (f"{avaliacao(calibrado.rms)}\nModelo usado: {calibrado.modelo}, com {len(info['usadas'])} vistas"
                             + (f" ({len(info['descartadas'])} descartadas por erro alto: {', '.join(f'#{i}' for i in info['descartadas'])})" if info["descartadas"] else "")
                             + f".\nFocal: {pin.K[0, 0]:.1f} ± {info['dp_fx']:.1f} px.  Vistas inclinadas (> 20°): {info['inclinadas_20']}."
                             + f"\nCobertura da imagem: {cobertas} de 12 regiões.\n{grade}\n\n"
                             + resumo(pin) + ("\n" + resumo(fis) if fis is not None else "\nolho de peixe: não convergiu")
                             + "\npiores vistas (pinhole): " + ", ".join(f"#{k} {e:.2f} px" for k, e in piores)
                             + "\n\nArquivo: dados/calibracao/go2_frontal.yaml")
            print(resultado_txt, flush=True)
            mapas = calibrado.mapas_sem_distorcao(0.0)

        if calibrado is not None:
            vis = cv2.remap(img, mapas[0], mapas[1], cv2.INTER_LINEAR)
            estado = {"vistas": len(vistas), "alvo": alvo, "situacao": "Calibração pronta.", "nivel": "ok",
                      "mensagem": msg, "passo": None, "total_passos": SEQ[-1]["n"], "calibrado": True,
                      "resultado": resultado_txt}
            painel.publicar(vis, estado)
            continue

        vis = img.copy()
        p = achar_tabuleiro(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), tam)
        for v in vistas:  # cobertura: cantos já guardados
            for x, y in v[:: max(1, len(v) // 12)]:
                cv2.circle(vis, (int(x), int(y)), 4, (255, 128, 0), -1)
        if time.time() - t_ult_vista < 1.5:
            situacao, nivel = f"VISTA {len(vistas)} GUARDADA! Vá para a próxima posição.", "ok"
        elif p is None:
            situacao, nivel = "Tabuleiro não encontrado: ele precisa aparecer inteiro, bem iluminado e sem reflexo.", "erro"
        else:
            situacao, nivel = "Aguarde…", "info"
        reg = regiao_alvo(SEQ[passo]["onde"], W, H) if passo < len(SEQ) else None
        if reg is not None:  # retângulo amarelo: onde o centro do tabuleiro tem que ficar
            x0, x1, y0, y1 = (int(v) for v in reg)
            cv2.rectangle(vis, (x0 + 3, y0 + 3), (x1 - 3, y1 - 3), (0, 220, 255), 4)
            cv2.putText(vis, "centro do tabuleiro aqui", (x0 + 14, y0 + 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 5, cv2.LINE_AA)
            cv2.putText(vis, "centro do tabuleiro aqui", (x0 + 14, y0 + 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 220, 255), 2, cv2.LINE_AA)
        if p is not None:
            cv2.drawChessboardCorners(vis, tam, p.reshape(-1, 1, 2), True)
            mexeu = anterior is None or anterior.shape != p.shape or float(np.mean(np.linalg.norm(p - anterior, axis=1))) >= 1.0
            quietos = 0 if mexeu else quietos + 1
            parado = quietos >= 3      # ~0,2 s sem tremer
            d = descritor(p, a.colunas, W, H)
            novo = not descs or min(float(np.linalg.norm(d - e)) for e in descs) > 0.10
            cx_t, cy_t = p.mean(axis=0)
            no_lugar = reg is None or (reg[0] <= cx_t <= reg[1] and reg[2] <= cy_t <= reg[3])
            # nas posições inclinadas, a vista só vale se o tabuleiro estiver realmente inclinado (~20° ou mais)
            alvo_p = SEQ[passo] if passo < len(SEQ) else None
            inclinado = (alvo_p is None or (not alvo_p["guinada"] or abs(d[4]) >= 0.09) and (not alvo_p["arfagem"] or abs(d[3]) >= 0.06))
            if not no_lugar and time.time() - t_ult_vista >= 1.5:
                situacao, nivel = "Fora do lugar pedido. Leve o tabuleiro " + dica_direcao(cx_t, cy_t, reg) + ", até o centro dele entrar no retângulo amarelo.", "aviso"
            elif no_lugar and not inclinado and time.time() - t_ult_vista >= 1.5:
                situacao, nivel = "Incline MAIS o tabuleiro (uns 30°), como mostra a figura de baixo.", "aviso"
            elif parado and novo and no_lugar and inclinado and time.time() - t_ult_vista > 1.0:
                vistas.append(p.copy()); descs.append(d); imagens.append(img.copy())
                passos_das_vistas.append(passo)
                passo = min(passo + 1, len(SEQ))
                t_ult_vista = time.time()
                msg = ""
                situacao, nivel = f"VISTA {len(vistas)} GUARDADA! Vá para a próxima posição.", "ok"
                print(situacao, flush=True)
            elif time.time() - t_ult_vista >= 1.5:
                if not parado:
                    situacao, nivel = "Tabuleiro achado: segure PARADO.", "aviso"
                elif not novo:
                    situacao, nivel = "Posição parecida com uma já guardada: mude mais a posição, a distância ou a inclinação.", "aviso"
        anterior = p
        estado = {"vistas": len(vistas), "alvo": alvo, "situacao": situacao, "nivel": nivel, "mensagem": msg,
                  "passo": SEQ[passo] if passo < len(SEQ) else None, "total_passos": SEQ[-1]["n"],
                  "calibrado": False}
        painel.publicar(vis, estado)


if __name__ == "__main__":
    main()
