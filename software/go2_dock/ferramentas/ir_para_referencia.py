#!/usr/bin/env python3
"""Etapa 3, parte 3: o robô vai sozinho, em pulsos, até a posição de referência EM PÉ (sobre o X).

Você aperta "Ir para a referência" na página. A cada passo o programa mede a posição pela tag,
compara com a referência gravada (dados/referencia/referencia.yaml) e dá UM pulso: primeiro corrige
o giro, depois a lateral, depois a distância. Para sozinho quando estiver dentro da tolerância.
Seguranças: máx. 15 pulsos, 90 s, trava de 45 cm para a frente, para se perder a tag, botão PARAR.
Fique com o controle na mão. Página: http://<IP do robô>:8095
"""
import argparse
import json
import math
import os
import threading
import time
from collections import deque

import numpy as np
import yaml

from go2_dock.calibracao import Calibracao
from go2_dock.camera import Camera
from go2_dock.movimento import Movimento
from go2_dock.painel import Painel
from go2_dock.robo import EstadoRobo
from go2_dock.tag import DetectorTag, desenhar

# Fase 2 (ajuste fino em pulsos): tolerâncias do tamanho do passo mínimo do robô (~4 cm, ~4°)
# v16 (01/12/2026): o usuário definiu a precisão da vaga em ±6 cm e ±6° (deitado). Em pé fica uma margem para o
# que muda ao deitar (giro ±0,9°, lateral ±18 mm medidos): lateral 40 mm e giro 4,5° (eram 30 mm e 3°).
TOL_DIST_MM, TOL_LAT_MM, TOL_GIRO_GRAUS = 25.0, 40.0, 4.5
MAX_PULSOS, TEMPO_MAX_S = 14, 90.0          # por tentativa
# Conferência deitado (contra a referência DEITADO) = precisão pedida para a vaga (v16; eram 35 mm, 40 mm, 4°)
TOL_D_DIST_MM, TOL_D_LAT_MM, TOL_D_GIRO_GRAUS = 60.0, 60.0, 6.0
MAX_RETENTATIVAS = 3            # v17: era 2 (a trava de torção negativa custa uma tentativa ~45% das vezes)
TORCAO_MIN_DEITAR_GRAUS = 0.0   # v17: só deita com torção patas×tronco ≥ 0 depois de travar
# v18: resultados que terminam com o robô EM PÉ e merecem um recomeço do ponto de preparação
FALHAS_EM_PE = ("lateral/giro", "torção negativa", "travado fora")
DIST_PREPARACAO_MM = 1100.0     # SAIR: volta de ré até a distância do ponto de preparação (erro de distância vs REF)
SAIR_TEMPO_MAX_S = 14.0
# v9: o StandDown pelo SDK gira o robô ~−6° e o leva ~36 mm para o lado (28/11/2026: −6,0/−5,6/−6,8°; repetível ±0,6°),
# enquanto na gravação da referência (deitado pelo controle remoto) o giro foi +0,1°. No ESTACIONAR, o alvo em pé
# é deslocado de antemão para que, ao deitar, o robô caia na referência DEITADO.
# v10: desligada (o giro ao deitar às vezes vinha +6,5°, às vezes −6°).
# v13 (01/12/2026): 19 deitadas com IMU mostram que o SENTIDO do giro depende do ÚLTIMO movimento antes de parar:
#   - depois de um pulso de GIRO PARADO (vx = 0) o tronco fica torcido sobre as patas e, ao deitar, gira +2,5…+7,7° (IMU)
#   - depois de ANDAR (fase 1 ou pulso com vx ≠ 0) gira −2,8…−6,3° (IMU); na tag: guinada +4,0° (dp 0,9) e lateral
#     −5 mm (dp 18), contra +0,1° e −22 mm na gravação da referência (deitado pelo controle remoto).
# Por isso a v13 proíbe pulsos de giro/lado parados no ESTACIONAR (termina sempre andando) e compensa o alvo em pé.
# v17: refinada com as 18 deitadas de torção ≥ 0 (deitado − travado: giro −0,95°, lateral +13 mm a mais) → −2,9° e −30 mm
COMP_DEITAR_GIRO_GRAUS = -2.9   # alvo em pé = REF − 2,9° (v13–v16: −3,9)
COMP_DEITAR_LAT_MM = -30.0      # alvo em pé = REF − 30 mm (v13–v16: −17)
# Fase 1 (aproximação contínua): anda para a frente corrigindo giro e lateral em movimento
FASE1_ATE_MM = 60.0             # v7: a fase 1 vai até 6 cm (andando é onde o robô corrige melhor)
# v14 (01/12/2026): na SÉRIE 5x (4/5) o fim de cada fase 1 parou com giro −3,3° em média (dp 1,0; 28 aproximações):
# o controle proporcional anda com erro de regime negativo e o parar soma ~−0,7°. A fase 1 passa a mirar a guinada
# 3,0° acima do alvo, para parar perto de zero (a conferência de "fim da fase 1" e a do travado usam o erro verdadeiro).
# RESULTADO v14: SÉRIE 5x deu 1/5 (v13: 4/5). Mirar a guinada andando TORCE o tronco sobre as patas: ao travar o robô
# chegou a pular 5 cm e −7°, e ao deitar girou +3…+5,5° (IMU; na v13 sempre −3…−5,5°). Desligado (0) na v15.
# v15: em vez disso, a conferência TRAVADO usa a mesma tolerância de giro do deitado (4°), já que o giro ao deitar
# é compensado (na v13 a falha foi travado −3,4° com limite 3°; o deitado ficaria ~−3,4 ± 0,9°).
FASE1_GIRO_A_MAIS_GRAUS = 0.0
PERTO_MM, K_LAT_PERTO, VY_MAX_PERTO = 300.0, 1.6, 0.15   # nos últimos 30 cm a lateral corrige mais forte
K_GIRO_PERTO, VYAW_MAX_PERTO = 2.5, 0.30                  # v8: e o giro também (andando a correção é real)
MAX_REAPROX = 3                 # v8: se a lateral/giro ficarem fora, recua e refaz a fase 1 até 3 vezes
K_GIRO_RECUO, K_LAT_RECUO = 2.0, 1.2   # v8: o recuo corrige giro e lateral olhando a tag
# v8: pulsos curtos de giro/lado só torcem o tronco sobre as patas paradas (some ao deitar: 26/11/2026);
# por isso, fora do último recurso, a fase 2 só corrige DISTÂNCIA (pulsos frente/trás dão passos de verdade)
MAX_PULSOS_FINO = 8             # pulsos só para o resto pequeno
VX_MIN, VX_MAX_F1 = 0.20, 0.25  # m/s (v5: a 0,15 contínuo o robô parou de andar na chapa)
FASE1_PARADO_S, FASE1_PARADO_MM = 1.5, 10.0   # se em 1,5 s a distância cair menos que isso, ele parou de andar
FASE1_TEMPO_MAX_S = 25.0
K_VX, K_GIRO, K_LAT = 0.8, 1.5, 0.8   # 1/s (v4: mais suaves que na v3, que zigue-zagueava)
VYAW_MAX_F1, VY_MAX_F1 = 0.25, 0.10
TAG_PERDIDA_S = 0.3      # sem tag por mais que isso: o robô PARA e espera
TAG_ESPERA_MAX_S = 1.5   # se a tag não voltar em até isso, desiste
DIST_MIN_FRENTE_MM = 450.0
CAMERA_A_FRENTE_MM = 300.0      # câmera ~30 cm à frente do centro do robô (trena 296 mm; modelo: frente da cabeça a 332)
ASSENTAR_S, MEDIR_S = 1.2, 0.6

# Sinais medidos em 26/11/2026: +vx aproxima (distância DESCE); +vy (esquerda) faz a lateral SUBIR;
# +vyaw (anti-horário) faz a guinada DESCER.


def medida(leituras):
    """Média das leituras recentes -> (distância, lateral do CENTRO do robô, guinada). None se poucas."""
    if len(leituras) < 5:
        return None
    a = np.array(leituras)
    d, lat, g = a[:, 0].mean(), a[:, 1].mean(), a[:, 2].mean()
    # o giro leva a câmera para o lado (ela fica à frente do centro): corrige para o centro do robô
    lat_centro = lat + CAMERA_A_FRENTE_MM * math.sin(math.radians(g))
    return float(d), float(lat_centro), float(g)


def comando_fase1(e_dist, e_lat, e_giro):
    """Velocidades contínuas: avança e corrige giro e lateral andando (sinais medidos em 26/11)."""
    vx = min(VX_MAX_F1, max(VX_MIN, K_VX * e_dist / 1000.0))
    vyaw = max(-VYAW_MAX_F1, min(VYAW_MAX_F1, K_GIRO * math.radians(e_giro)))     # guinada acima -> +vyaw
    vy = max(-VY_MAX_F1, min(VY_MAX_F1, -K_LAT * e_lat / 1000.0))                 # lateral acima -> -vy
    return vx, vy, vyaw


HIST_DIST_MM = 40.0   # depois que a distância entrou na tolerância, só volta a corrigir acima disto
K_GIRO_PULSO = 3.0    # vyaw (rad/s) por radiano de erro, somado a cada pulso de passo (v5: 2,0 deixava o giro escorregar)


def escolher_pulso_v3(e_dist, e_lat, e_giro, dist, dist_ok, forte=False, pular_dist=False, so_distancia=False):
    """Fase 2 (v3): um pulso COMBINADO. O passo (frente/trás ou lado) leva junto a correção de giro,
    que funciona porque o passo está engatado; sem passo a dar, gira puro (0,5 rad/s, acima do limiar).
    `dist_ok`: a distância já esteve dentro da tolerância (histerese). Devolve (vx, vy, vyaw, dur, texto) ou None."""
    lim_d = HIST_DIST_MM if dist_ok else TOL_DIST_MM
    vx = vy = 0.0
    partes = []
    if abs(e_dist) > lim_d and not pular_dist:
        # v4: 0,30 m/s só acima de 150 mm (0,30×0,5 s andou 130–170 mm); "forte" = o pulso anterior não andou
        # v5 (chapa de MDF): 0,15–0,20 m/s em pulso muitas vezes não dá passo; o mínimo passa a ser 0,25
        if abs(e_dist) > 150:
            v, dur_d = 0.30, 0.5          # ~130 mm
        elif forte:
            v, dur_d = 0.30, 0.4
        elif abs(e_dist) > 60:
            v, dur_d = 0.25, 0.5
        else:
            v, dur_d = 0.25, 0.3
        vx = v if e_dist > 0 else -v
        if vx > 0 and dist - 60 < DIST_MIN_FRENTE_MM:
            vx = 0.0
        else:
            partes.append(f"{'frente' if vx > 0 else 'trás'} {abs(vx):.2f}")
    elif abs(e_lat) > TOL_LAT_MM and not so_distancia:
        vlat = 0.30 if forte else 0.25
        vy = -vlat if e_lat > 0 else vlat
        partes.append(f"{'direita' if vy < 0 else 'esquerda'} {vlat:.2f}")
    giro_rad = math.radians(e_giro)
    if vx or vy:
        vyaw = max(-0.5, min(0.5, K_GIRO_PULSO * giro_rad)) if abs(e_giro) > 1.0 else 0.0
        dur = dur_d if vx else (0.5 if (abs(e_lat) > 60 or forte) else 0.3)
    elif abs(e_giro) > TOL_GIRO_GRAUS and not so_distancia:
        vyaw = 0.5 if e_giro > 0 else -0.5
        dur = 0.5 if (abs(e_giro) > 7 or forte) else 0.3
    else:
        return None
    if vyaw:
        partes.append(f"girando {'esq' if vyaw > 0 else 'dir'} {abs(vyaw):.2f}")
    return vx, vy, vyaw, dur, " + ".join(partes) + f" ({dur:.1f} s)"


def escolher_pulso(e_dist, e_lat, e_giro, dist):
    """Fase 2, um pulso por vez: DISTÂNCIA primeiro, depois lateral, depois giro (o giro e a lateral se
    atrapalham, então só se mexe neles quando a distância já está boa). Devolve (vx, vy, vyaw, dur, texto) ou None."""
    if abs(e_dist) > TOL_DIST_MM:
        if abs(e_dist) > 100:
            v, dur = 0.30, 0.5
        elif abs(e_dist) > 45:
            v, dur = 0.20, 0.5
        else:
            v, dur = 0.15, 0.5
        s = 1.0 if e_dist > 0 else -1.0          # mais longe que a referência -> ir para a frente
        if s > 0 and dist - 60 < DIST_MIN_FRENTE_MM:
            return None
        return v * s, 0.0, 0.0, dur, f"ir para {'a frente' if s > 0 else 'trás'} ({v:.2f} m/s, {dur:.1f} s)"
    if abs(e_lat) > TOL_LAT_MM:
        dur = 0.5 if abs(e_lat) > 60 else 0.3
        s = -1.0 if e_lat > 0 else 1.0           # lateral acima da referência = robô à esquerda -> ir para a direita
        return 0.0, 0.20 * s, 0.0, dur, f"ir para a {'esquerda' if s > 0 else 'direita'} ({dur:.1f} s)"
    if abs(e_giro) > TOL_GIRO_GRAUS:
        dur = 0.5 if abs(e_giro) > 7 else 0.3
        s = 1.0 if e_giro > 0 else -1.0          # guinada acima da referência -> girar anti-horário (+vyaw)
        return 0.0, 0.0, 0.5 * s, dur, f"girar para a {'esquerda' if s > 0 else 'direita'} ({dur:.1f} s)"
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
        ref = yaml.safe_load(f)["em_pe"]
    r_c = ref["camera_na_tag_mm"]
    REF = (r_c["perpendicular_z"], r_c["lateral_x"] + CAMERA_A_FRENTE_MM * math.sin(math.radians(ref["guinada_graus"])),
           ref["guinada_graus"])
    with open(a.referencia) as f:
        ref_d = yaml.safe_load(f)["deitado"]
    d_c = ref_d["camera_na_tag_mm"]
    REF_D = (d_c["perpendicular_z"], d_c["lateral_x"] + CAMERA_A_FRENTE_MM * math.sin(math.radians(ref_d["guinada_graus"])),
             ref_d["guinada_graus"])
    ALVO = list(REF)    # alvo em pé desta tentativa (REF puro no "Só ir"; REF + compensação no ESTACIONAR)

    estado = EstadoRobo(a.iface)
    mov = Movimento(estado, a.iface)
    det = DetectorTag(a.tamanho, ids=(0,), calibracao=Calibracao.carregar(a.calib))
    painel = Painel("Go2: estacionar", a.porta,
                    [("parar", "⛔ PARAR"), ("estacionar", "▶ ESTACIONAR (ir + deitar + conferir)"),
                     ("sair", "◀ SAIR (levantar e voltar ao ponto de preparação)"),
                     ("serie5", "▶▶ SÉRIE 5x (estacionar → sair)"), ("serie20", "▶▶ SÉRIE 20x (estacionar → sair)"),
                     ("ir", "▶ Só ir até a referência (em pé)"), ("levantar", "Levantar")])
    painel.iniciar()
    cam = Camera(a.iface)
    os.makedirs(a.saida, exist_ok=True)
    print(f"página em http://<IP do robô>:{a.porta}; referência (dist, lateral do centro, guinada) = {REF}", flush=True)

    trava = threading.Lock()
    leituras = deque(maxlen=12)
    dets = deque(maxlen=15)        # detecções completas recentes (diagnóstico: duas soluções da tag)
    ultima_vista = [0.0]
    st = {"rodando": False, "cancelar": False, "log": [], "msg": "parado. Aperte ▶ para começar."}

    def medir_agora():
        with trava:
            leituras.clear()
        time.sleep(MEDIR_S)
        with trava:
            return medida(list(leituras)), time.time() - ultima_vista[0]

    def fase1(reg, inicio):
        """Aproximação contínua (andando e corrigindo). Devolve "?" se terminou normalmente, ou o motivo da parada."""
        resultado = "?"
        t0 = time.time()           # início DESTA fase 1 (numa reaproximação, o relógio recomeça)
        # ---------- fase 1: aproximação contínua ----------
        mov.equilibrio()
        time.sleep(0.3)
        st["msg"] = "fase 1: aproximando (andando e corrigindo)"
        st["log"].append("FASE 1: aproximação contínua")
        t_log = 0.0
        hist_f1 = deque()        # (instante, erro de distância) para ver se ele ainda está andando
        while True:
            if st["cancelar"]:
                resultado = "cancelado pelo PARAR"
                break
            if time.time() - inicio > TEMPO_MAX_S:
                resultado = "tempo esgotado (90 s)"
                break
            with trava:
                ult = list(leituras)[-5:]
                idade = time.time() - ultima_vista[0]
            if not ult or idade > TAG_PERDIDA_S:
                mov.parar()                       # nunca anda às cegas: para e espera a tag voltar
                if idade > TAG_ESPERA_MAX_S:
                    resultado = f"tag perdida por mais de {TAG_ESPERA_MAX_S:.1f} s na fase 1: parei"
                    break
                st["msg"] = "fase 1: tag sumiu, parado esperando ela voltar…"
                time.sleep(0.05)
                continue
            a_ = np.array(ult).mean(axis=0)
            m = (float(a_[0]), float(a_[1] + CAMERA_A_FRENTE_MM * math.sin(math.radians(a_[2]))), float(a_[2]))
            e = (m[0] - ALVO[0], m[1] - ALVO[1], m[2] - ALVO[2])
            if e[0] <= FASE1_ATE_MM or m[0] - 60 < DIST_MIN_FRENTE_MM:
                break
            agora = time.time()
            hist_f1.append((agora, e[0]))
            while hist_f1 and agora - hist_f1[0][0] > FASE1_PARADO_S:
                hist_f1.popleft()
            if agora - t0 > 2.0 and hist_f1 and agora - hist_f1[0][0] > 0.8 * FASE1_PARADO_S \
                    and hist_f1[0][1] - e[0] < FASE1_PARADO_MM:
                st["log"].append(f"fase 1: o robô parou de andar (faltando {e[0]:.0f} mm) → passando para os pulsos")
                break
            if agora - t0 > FASE1_TEMPO_MAX_S:
                st["log"].append("fase 1: tempo máximo → passando para os pulsos")
                break
            e_cmd = (e[0], e[1], e[2] - FASE1_GIRO_A_MAIS_GRAUS)   # v14: mira a guinada um pouco acima (ver a constante)
            vx, vy, vyaw = comando_fase1(*e_cmd)
            if e[0] < PERTO_MM:    # nos últimos 30 cm, corrige lateral e giro com mais força
                vy = max(-VY_MAX_PERTO, min(VY_MAX_PERTO, -K_LAT_PERTO * e[1] / 1000.0))
                vyaw = max(-VYAW_MAX_PERTO, min(VYAW_MAX_PERTO, K_GIRO_PERTO * math.radians(e_cmd[2])))
            ok, mm = mov.comando_continuo(vx, vy, vyaw)
            if not ok:
                resultado = "comando recusado: " + mm
                break
            if time.time() - t_log > 0.5:
                t_log = time.time()
                reg["fase1"].append({"t": round(time.time() - inicio, 2), "erro": e, "cmd": [vx, vy, vyaw]})
                st["msg"] = f"fase 1: faltam {e[0]:.0f} mm, lateral {e[1]:+.0f}, giro {e[2]:+.1f}° → vx {vx:.2f} vy {vy:+.2f} vyaw {vyaw:+.2f}"
            time.sleep(0.08)
        mov.parar()
        return resultado

    def fase2(reg, inicio, max_pulsos, so_distancia=False):
        """Ajuste fino em pulsos combinados. Devolve o texto do resultado."""
        resultado = "?"
        st["log"].append("FASE 2: ajuste fino em pulsos (combinados)")
        dist_ok = False
        anterior = None          # (erro, eixo) do passo anterior, para ver se o pulso andou
        sem_andar = 0            # pulsos seguidos que não moveram o robô no eixo pedido
        for k in range(max_pulsos + 1):
            if st["cancelar"]:
                resultado = "cancelado pelo PARAR"
                break
            if time.time() - inicio > TEMPO_MAX_S:
                resultado = "tempo esgotado (90 s)"
                break
            m, idade = medir_agora()
            if m is None or idade > 0.5:
                resultado = "tag perdida: parei"
                break
            e = (m[0] - ALVO[0], m[1] - ALVO[1], m[2] - ALVO[2])
            linha = f"{k}. erro: distância {e[0]:+.0f} mm, lateral {e[1]:+.0f} mm, giro {e[2]:+.1f}°"
            if abs(e[0]) <= TOL_DIST_MM:
                dist_ok = True
            if anterior is not None:   # o pulso anterior andou? (5 mm ou 0,8° no eixo que ele mexia)
                e0, eixo = anterior
                i = {"dist": 0, "lat": 1, "giro": 2}[eixo]
                andou = abs(e[i] - e0[i]) >= (0.8 if eixo == "giro" else 5.0)
                sem_andar = 0 if andou else sem_andar + 1
            forte = sem_andar >= 1                    # não andou: próximo pulso mais forte
            pular_dist = sem_andar >= 2 and anterior is not None and anterior[1] == "dist"   # ainda não: tenta outro eixo
            p = escolher_pulso_v3(e[0], e[1], e[2], m[0], dist_ok, forte, pular_dist, so_distancia)
            passo = {"k": k, "medida": m, "erro": e}
            if p is None:
                dentro = abs(e[0]) <= (HIST_DIST_MM if dist_ok else TOL_DIST_MM) and abs(e[1]) <= TOL_LAT_MM and abs(e[2]) <= TOL_GIRO_GRAUS
                resultado = ("CHEGOU (dentro da tolerância)" if dentro else
                             "travado: a distância não muda com os pulsos" if pular_dist else
                             "lateral/giro saíram da tolerância durante o ajuste" if so_distancia else
                             "parei: o próximo passo seria perto demais do poste")
                st["log"].append(linha + "  → " + resultado)
                reg["passos"].append(passo)
                break
            if k == max_pulsos:
                resultado = f"limite de {max_pulsos} pulsos"
                st["log"].append(linha)
                reg["passos"].append(passo)
                break
            vx, vy, vyaw, dur, txt = p
            anterior = (e, "dist" if vx else "lat" if vy else "giro")
            if forte:
                txt += " [mais forte: o anterior não andou]"
            st["log"].append(linha + "  → " + txt)
            st["msg"] = "movendo: " + txt
            passo["pulso"] = [vx, vy, vyaw, dur]
            reg["passos"].append(passo)
            mov.equilibrio()
            time.sleep(0.3)
            ok, mm = mov.pulso(vx, vy, vyaw, dur)
            if not ok:
                resultado = "pulso recusado: " + mm
                break
            time.sleep(ASSENTAR_S)
        return resultado

    def aproximar(reg, inicio, completo=False):
        """v7: anda (fase 1) até perto; se a lateral/giro ficarem fora, recua e refaz andando (até MAX_REAPROX vezes);
        só o resto pequeno vai para os pulsos. Devolve o texto do resultado ("CHEGOU…" se deu certo).
        v13: no ESTACIONAR (completo) nunca dá pulso de giro/lado parado: ele torce o tronco e inverte o giro ao deitar."""
        for volta in range(1 + MAX_REAPROX):
            if volta:
                st["log"].append(f"— reaproximação {volta} —")
            res = fase1(reg, inicio)
            if res != "?":
                return res
            time.sleep(ASSENTAR_S)
            m, idade = medir_agora()
            if m is None or idade > 0.5:
                return "tag perdida: parei"
            e = (m[0] - ALVO[0], m[1] - ALVO[1], m[2] - ALVO[2])
            tor = estado.torcao()
            reg.setdefault("fim_fase1", []).append(e)
            reg.setdefault("torcao_fim_fase1", []).append(tor)
            st["log"].append(f"fim da fase 1: distância {e[0]:+.0f} mm, lateral {e[1]:+.0f} mm, giro {e[2]:+.1f}°"
                             + (f", torção patas×tronco {tor:+.1f}°" if tor is not None else ""))
            if abs(e[0]) <= TOL_DIST_MM and abs(e[1]) <= TOL_LAT_MM and abs(e[2]) <= TOL_GIRO_GRAUS:
                return "CHEGOU (dentro da tolerância)"
            fora = abs(e[1]) > TOL_LAT_MM or abs(e[2]) > TOL_GIRO_GRAUS
            if fora and volta < MAX_REAPROX:
                st["log"].append("lateral/giro fora: recuar (corrigindo) e refazer a aproximação andando")
                st["msg"] = "recuando para refazer a aproximação…"
                recuar(1.0)
                time.sleep(1.0)
                continue
            if fora and completo:
                return "lateral/giro fora depois das reaproximações"
            if fora:
                st["log"].append("FASE 2 (último recurso): pulsos em todos os eixos")
                return fase2(reg, inicio, MAX_PULSOS_FINO)
            st["log"].append("FASE 2: só a distância, em pulsos")
            res2 = fase2(reg, inicio, MAX_PULSOS_FINO, so_distancia=True)
            if res2.startswith("lateral/giro") and volta < MAX_REAPROX and not st["cancelar"]:
                st["log"].append("lateral/giro saíram durante os pulsos: recuar (corrigindo) e refazer andando")
                st["msg"] = "recuando para refazer a aproximação…"
                recuar(1.0)
                time.sleep(1.0)
                continue
            return res2
        return "?"

    def diagnostico():
        """Giro da IMU e as duas soluções da tag (médias das detecções recentes), para entender o deitar."""
        r = estado.resumo()
        with trava:
            ds_ = list(dets)
        g = [x["g"] for x in ds_]
        ga = [x["g_alt"] for x in ds_ if x["g_alt"] is not None]
        errs = [x["err"] for x in ds_ if x["err"]]
        return {"imu_guinada": r["rolagem_arfagem_guinada_graus"][2] if r else None,
                "tag_guinada": float(np.mean(g)) if g else None,
                "tag_guinada_alt": float(np.mean(ga)) if ga else None,
                "erro_reproj_medio": [float(np.mean([e[k] for e in errs])) for k in range(len(errs[0]))] if errs else None}

    def recuar(segundos=1.2, v=0.25):
        """Ré contínua (afastando do poste), corrigindo giro e lateral pela tag enquanto anda (v8)."""
        fim = time.time() + segundos
        while time.time() < fim and not st["cancelar"]:
            vy = vyaw = 0.0
            with trava:
                ult = list(leituras)[-5:]
                idade = time.time() - ultima_vista[0]
            if ult and idade < TAG_PERDIDA_S:
                a_ = np.array(ult).mean(axis=0)
                lat_c = float(a_[1] + CAMERA_A_FRENTE_MM * math.sin(math.radians(a_[2])))
                e_lat, e_giro = lat_c - ALVO[1], float(a_[2]) - ALVO[2]
                vyaw = max(-0.30, min(0.30, K_GIRO_RECUO * math.radians(e_giro)))
                vy = max(-0.15, min(0.15, -K_LAT_RECUO * e_lat / 1000.0))
            ok, _ = mov.comando_continuo(-v, vy, vyaw)
            if not ok:
                break
            time.sleep(0.1)
        mov.parar()

    def controlar(completo=False):
        """completo=False: só vai até a referência em pé. completo=True: vai, deita, confere deitado e,
        se ficou fora da tolerância, levanta, recua e tenta de novo (no máximo MAX_RETENTATIVAS vezes)."""
        st.update(rodando=True, cancelar=False, log=[])
        inicio = time.time()
        ALVO[:] = [REF[0], REF[1] + (COMP_DEITAR_LAT_MM if completo else 0.0), REF[2] + (COMP_DEITAR_GIRO_GRAUS if completo else 0.0)]
        if completo and (COMP_DEITAR_LAT_MM or COMP_DEITAR_GIRO_GRAUS):
            st["log"].append(f"alvo em pé compensado para o deitar: lateral {ALVO[1]:+.0f} mm, giro {ALVO[2]:+.1f}°")
        registro = {"inicio": time.strftime("%Y-%m-%d %H:%M:%S"), "referencia": REF, "referencia_deitado": REF_D, "alvo": list(ALVO),
                    "completo": completo, "tentativas": [], "fase1": [], "passos": []}
        resultado = "?"
        try:
            for tentativa in range(1 + (MAX_RETENTATIVAS if completo else 0)):
                reg = {"fase1": [], "passos": []}
                registro["tentativas"].append(reg)
                registro["fase1"], registro["passos"] = reg["fase1"], reg["passos"]
                if tentativa:
                    st["log"].append(f"— tentativa {tentativa + 1} —")
                resultado = aproximar(reg, time.time(), completo)
                reg["resultado_em_pe"] = resultado
                if (completo and resultado.startswith("lateral/giro") and tentativa < MAX_RETENTATIVAS
                        and not st["cancelar"]):
                    st["log"].append("lateral/giro fora (sem pulso de giro parado na v13): recuar e começar outra tentativa")
                    recuar()
                    time.sleep(1.0)
                    continue
                if not resultado.startswith("CHEGOU") or not completo:
                    break
                # v12: TRAVA em pé antes de decidir (o tronco se alinha com as patas) e mede de novo pela tag
                tor_antes = estado.torcao()
                st["msg"] = "travando em pé para conferir o alinhamento real…"
                ok, mm, giro_travar = mov.travar()
                if not ok:
                    resultado = "não travou: " + mm
                    break
                time.sleep(0.6)
                with trava:
                    leituras.clear()
                time.sleep(0.8)
                with trava:
                    m_pe = medida(list(leituras))
                reg["travado"] = {"medida": m_pe, "torcao_antes": tor_antes, "imu_giro_ao_travar": giro_travar}
                if m_pe is None:
                    resultado = "travado, mas a câmera não vê a tag"
                    break
                et = (m_pe[0] - ALVO[0], m_pe[1] - ALVO[1], m_pe[2] - ALVO[2])
                reg["travado"]["erro"] = et
                st["log"].append(f"TRAVADO: erro distância {et[0]:+.0f} mm, lateral {et[1]:+.0f} mm, giro {et[2]:+.1f}° "
                                 + (f"(IMU girou {giro_travar:+.1f}° ao travar; torção era {tor_antes:+.1f}°)" if giro_travar is not None and tor_antes is not None else ""))
                dentro_t = abs(et[0]) <= TOL_DIST_MM + 10 and abs(et[1]) <= TOL_LAT_MM and abs(et[2]) <= TOL_GIRO_GRAUS + 0.5  # v16: 5°
                if not dentro_t:
                    if tentativa == MAX_RETENTATIVAS:
                        resultado = "travado fora da tolerância (o alinhamento real não fechou)"
                        break
                    st["log"].append("travado FORA: destravar, recuar e refazer")
                    mov.destravar()
                    time.sleep(0.5)
                    recuar()
                    time.sleep(1.0)
                    continue
                # v17: a torção patas×tronco depois de travar PREVÊ o giro ao deitar (29 deitadas em 01/12/2026):
                # torção ≥ 0 → giro muda −1,0° (dp 1,6); torção < 0 → −7,5° (dp 0,9), sempre fora. Com torção negativa
                # não deita: destrava, recua e refaz andando (o passo muda o apoio das patas).
                tors = []
                for _ in range(5):
                    tv = estado.torcao()
                    if tv is not None:
                        tors.append(tv)
                    time.sleep(0.1)
                tor_d = float(np.mean(tors)) if tors else None
                reg["torcao_travado"] = tor_d
                if tor_d is not None and tor_d < TORCAO_MIN_DEITAR_GRAUS:
                    st["log"].append(f"torção travado {tor_d:+.1f}° (negativa): deitar giraria ~−7,5° → recuar e refazer")
                    if tentativa == MAX_RETENTATIVAS:
                        resultado = "torção negativa em todas as tentativas (não deitou)"
                        break
                    mov.destravar()
                    time.sleep(0.5)
                    recuar()
                    time.sleep(1.0)
                    continue
                reg["antes_de_deitar"] = {"medida": m_pe, "torcao": estado.torcao(), "diag": diagnostico()}
                st["msg"] = "deitando…"
                ok, mm, imu_d = mov.deitar(travar_antes=False)
                reg["imu_deitar"] = imu_d
                st["log"].append("DEITAR: " + mm)
                if imu_d.get("antes") is not None:
                    partes = []
                    if imu_d.get("travado") is not None:
                        partes.append(f"ao travar {imu_d['travado'] - imu_d['antes']:+.1f}°")
                    if imu_d.get("deitado") is not None:
                        partes.append(f"no total {imu_d['deitado'] - imu_d['antes']:+.1f}°")
                    st["log"].append("IMU ao deitar: " + ", ".join(partes))
                if not ok:
                    resultado = "não deitou: " + mm
                    break
                time.sleep(1.5)
                with trava:
                    leituras.clear()
                time.sleep(1.0)
                with trava:
                    md = medida(list(leituras))
                if md is None:
                    resultado = "deitado, mas a câmera não vê a tag"
                    break
                ed = (md[0] - REF_D[0], md[1] - REF_D[1], md[2] - REF_D[2])
                reg["deitado_medida"], reg["deitado_erro"] = md, ed
                reg["deitado_diag"] = diagnostico()
                if reg["antes_de_deitar"]["diag"]["imu_guinada"] is not None and reg["deitado_diag"]["imu_guinada"] is not None:
                    gi = reg["deitado_diag"]["imu_guinada"] - reg["antes_de_deitar"]["diag"]["imu_guinada"]
                    reg["imu_giro_ao_deitar_graus"] = gi
                    st["log"].append(f"IMU: ao deitar o robô girou {gi:+.1f}° de verdade")
                if m_pe:
                    reg["giro_ao_deitar_graus"] = md[2] - m_pe[2]
                    tor = reg["antes_de_deitar"]["torcao"]
                    st["log"].append(f"ao deitar o giro mudou {md[2] - m_pe[2]:+.1f}° (torção antes de deitar: "
                                     + (f"{tor:+.1f}°)" if tor is not None else "sem leitura)"))
                dentro = abs(ed[0]) <= TOL_D_DIST_MM and abs(ed[1]) <= TOL_D_LAT_MM and abs(ed[2]) <= TOL_D_GIRO_GRAUS
                st["log"].append(f"DEITADO: erro distância {ed[0]:+.0f} mm, lateral {ed[1]:+.0f} mm, giro {ed[2]:+.1f}° "
                                 f"→ {'DENTRO' if dentro else 'FORA'} da tolerância (±{TOL_D_DIST_MM:.0f}, ±{TOL_D_LAT_MM:.0f}, ±{TOL_D_GIRO_GRAUS:.0f}°)")
                if dentro:
                    resultado = f"ESTACIONADO (tentativa {tentativa + 1})"
                    break
                if tentativa == MAX_RETENTATIVAS:
                    resultado = f"deitado fora da tolerância depois de {tentativa + 1} tentativas"
                    break
                st["msg"] = "fora da tolerância deitado: levantando para tentar de novo…"
                ok, mm = mov.levantar()
                st["log"].append("LEVANTAR: " + mm)
                if not ok or st["cancelar"]:
                    resultado = "não levantou: " + mm if not ok else "cancelado pelo PARAR"
                    break
                time.sleep(1.0)
                recuar()
                time.sleep(1.0)
        finally:
            mov.parar()
            registro.update(fim=time.strftime("%H:%M:%S"), resultado=resultado, duracao_s=time.time() - inicio)
            with open(os.path.join(a.saida, time.strftime("aproximacao_%Y%m%d_%H%M%S.json")), "w") as f:
                json.dump(registro, f, indent=1, ensure_ascii=False)
            st.update(rodando=False, msg=f"FIM: {resultado} ({time.time() - inicio:.0f} s)")
            print(st["msg"], flush=True)
        return registro

    def sair():
        """Levanta (se estiver deitado) e volta de ré até o ponto de preparação, corrigindo giro e lateral pela tag."""
        r = estado.resumo()
        if r and r["altura_corpo_m"] < 0.20:
            st["msg"] = "SAIR: levantando…"
            ok, mm = mov.levantar()
            if not ok:
                return "não levantou: " + mm
        else:
            mov.destravar()
        time.sleep(1.0)
        st["msg"] = "SAIR: voltando de ré ao ponto de preparação…"
        mov.equilibrio()
        time.sleep(0.3)
        t0, sem_tag = time.time(), None
        resultado = "tempo esgotado no SAIR"
        try:
            while not st["cancelar"] and time.time() - t0 < SAIR_TEMPO_MAX_S:
                with trava:
                    ult = list(leituras)[-5:]
                    idade = time.time() - ultima_vista[0]
                if not ult or idade > TAG_PERDIDA_S:
                    mov.parar()
                    sem_tag = sem_tag or time.time()
                    if time.time() - sem_tag > TAG_ESPERA_MAX_S:
                        resultado = "tag perdida no SAIR: parei"
                        break
                    time.sleep(0.05)
                    continue
                sem_tag = None
                a_ = np.array(ult).mean(axis=0)
                lat_c = float(a_[1] + CAMERA_A_FRENTE_MM * math.sin(math.radians(a_[2])))
                e = (float(a_[0]) - REF[0], lat_c - REF[1], float(a_[2]) - REF[2])
                if e[0] >= DIST_PREPARACAO_MM:
                    resultado = "no ponto de preparação"
                    break
                vyaw = max(-0.30, min(0.30, K_GIRO_RECUO * math.radians(e[2])))
                vy = max(-0.15, min(0.15, -K_LAT_RECUO * e[1] / 1000.0))
                ok, _ = mov.comando_continuo(-0.25, vy, vyaw)
                if not ok:
                    resultado = "comando recusado no SAIR"
                    break
                time.sleep(0.1)
            if st["cancelar"]:
                resultado = "cancelado pelo PARAR"
        finally:
            mov.parar()
        st["msg"] = "SAIR: " + resultado
        return resultado

    def estacionar():
        """v18: ESTACIONAR com UM recomeço. Na SÉRIE 20x da v17 (16/20) as 16 deitadas ficaram todas dentro da
        tolerância e as 4 falhas terminaram com o robô EM PÉ (lateral/giro fora ou torção negativa em todas as
        tentativas). Nesses casos volta ao ponto de preparação (SAIR) e faz tudo de novo uma vez."""
        t0 = time.time()
        reg = controlar(completo=True)
        res0 = reg["resultado"]
        if res0.startswith(FALHAS_EM_PE) and not st["cancelar"]:
            st["rodando"] = True
            st["msg"] = f"falhou em pé ({res0}): voltando ao ponto de preparação para recomeçar…"
            res_s = sair()
            st["rodando"] = False
            if res_s.startswith("no ponto") and not st["cancelar"]:
                time.sleep(1.0)
                reg = controlar(completo=True)
                reg["resultado"] += " [depois de recomeçar]"
                st["msg"] = f"FIM: {reg['resultado']} ({time.time() - t0:.0f} s)"
        reg["recomeco_de"] = res0 if reg["resultado"].endswith("[depois de recomeçar]") else None
        reg["duracao_s"] = time.time() - t0
        return reg

    def so_sair():
        st["rodando"] = True
        try:
            sair()
        finally:
            st["rodando"] = False

    def serie(n):
        """Repete n vezes: ESTACIONAR → 3 s deitado → SAIR. Grava um resumo de cada tentativa."""
        st["cancelar"] = False
        linhas, resumo = [], []
        arq = os.path.join(a.saida, time.strftime("serie_%Y%m%d_%H%M%S.json"))
        for k in range(1, n + 1):
            if st["cancelar"]:
                break
            st["serie"] = linhas + [f"série: estacionamento {k} de {n}…"]
            reg = estacionar()
            ult = reg["tentativas"][-1] if reg["tentativas"] else {}
            item = {"n": k, "resultado": reg["resultado"], "duracao_s": round(reg["duracao_s"], 1),
                    "tentativas": len(reg["tentativas"]),
                    "erro_travado": (ult.get("travado") or {}).get("erro"), "erro_deitado": ult.get("deitado_erro")}
            resumo.append(item)
            ed = item["erro_deitado"]
            linhas.append(f"{k:2d}. {reg['resultado'][:28]:28s} {item['duracao_s']:5.0f} s"
                          + (f"  deitado: {ed[0]:+.0f} mm, {ed[1]:+.0f} mm, {ed[2]:+.1f}°" if ed else ""))
            ok_n = sum(1 for x in resumo if x["resultado"].startswith("ESTACIONADO"))
            st["serie"] = linhas + [f"ESTACIONADO: {ok_n} de {len(resumo)}"]
            with open(arq, "w") as f:
                json.dump({"n": n, "estacionados": ok_n, "tentativas": resumo}, f, indent=1, ensure_ascii=False)
            if st["cancelar"] or k == n:
                break
            time.sleep(3.0)
            st["rodando"] = True
            res_s = sair()
            st["rodando"] = False
            if not res_s.startswith("no ponto"):
                st["serie"] = linhas + [f"série interrompida: SAIR → {res_s}"]
                break
            time.sleep(2.0)
        st["rodando"] = False

    def so_levantar():
        st["rodando"] = True
        try:
            ok, mm = mov.levantar()
            st["msg"] = "LEVANTAR: " + mm
        finally:
            st["rodando"] = False

    ultimo = 0.0
    while True:
        t, img = cam.ler(ultimo)
        if img is None:
            continue
        ultimo = t
        ds = det.detectar(img)
        if ds and "perpendicular_m" in ds[0]:
            d = ds[0]
            with trava:
                leituras.append((d["perpendicular_m"] * 1000, d["cam_na_tag_m"][0] * 1000, d["guinada_graus"]))
                dets.append({"g": d["guinada_graus"], "g_alt": d.get("guinada_alt_graus"), "err": d.get("erro_reproj")})
                ultima_vista[0] = time.time()
        for acao in painel.pegar_acoes():
            if acao == "parar":
                st["cancelar"] = True
                mov.parar()
                st["msg"] = "PARAR enviado."
            elif acao == "estacionar" and not st["rodando"]:
                threading.Thread(target=estacionar, daemon=True).start()
            elif acao == "ir" and not st["rodando"]:
                threading.Thread(target=controlar, args=(False,), daemon=True).start()
            elif acao == "sair" and not st["rodando"]:
                st["cancelar"] = False
                threading.Thread(target=so_sair, daemon=True).start()
            elif acao in ("serie5", "serie20") and not st["rodando"]:
                threading.Thread(target=serie, args=(5 if acao == "serie5" else 20,), daemon=True).start()
            elif acao == "levantar" and not st["rodando"]:
                threading.Thread(target=so_levantar, daemon=True).start()
        with trava:
            m = medida(list(leituras))
        ok, porque = mov.pode_mover()
        tor = estado.torcao()
        linhas = ["ESTACIONAR — fique com o controle na mão.",
                  "torção patas×tronco: " + (f"{tor:+.1f}°" if tor is not None else "sem leitura"),
                  f"pode mover: {'SIM' if ok else 'NÃO (' + porque + ')'}",
                  f"alvo em pé: distância {ALVO[0]:.0f} mm, lateral {ALVO[1]:+.0f} mm, giro {ALVO[2]:+.1f}°"
                  + ("  (compensado para o deitar)" if ALVO != list(REF) else ""),
                  f"tolerância: ±{TOL_DIST_MM:.0f} mm, ±{TOL_LAT_MM:.0f} mm, ±{TOL_GIRO_GRAUS:.1f}° em pé; deitado ±{TOL_D_DIST_MM:.0f} mm, ±{TOL_D_LAT_MM:.0f} mm, ±{TOL_D_GIRO_GRAUS:.0f}°"]
        if m:
            e = (m[0] - ALVO[0], m[1] - ALVO[1], m[2] - ALVO[2])
            linhas.append(f"AGORA erro: distância {e[0]:+.0f} mm, lateral {e[1]:+.0f} mm, giro {e[2]:+.1f}°")
        else:
            linhas.append("AGORA: tag não encontrada")
        linhas += ["", st["msg"], ""] + st.get("serie", [])[-24:] + [""] + st["log"][-12:]
        painel.publicar(desenhar(img.copy(), ds), "\n".join(linhas))


if __name__ == "__main__":
    main()
