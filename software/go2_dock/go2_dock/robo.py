"""Conversa com o Go2 pelo SDK oficial da Unitree (unitree_sdk2_python, DDS na rede interna).

Este módulo só LÊ o estado (tópicos oficiais "rt/lf/sportmodestate" e "rt/lf/lowstate", 20 Hz).
Não cria cliente de comandos: nada aqui move o robô.
Fontes: unitree_sdk2/example/go2/go2_sport_client.cpp (TOPIC_HIGHSTATE "rt/sportmodestate");
unitree_sdk2_python/unitree_sdk2py/idl/unitree_go/msg/dds_/_SportModeState_.py.
"""
import math
import threading
import time

from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelSubscriber
from unitree_sdk2py.idl.unitree_go.msg.dds_ import LowState_, SportModeState_

_iniciado = False

# Cinemática das pernas do Go2 (MuJoCo Menagerie, derivado do URDF oficial; conferida em 28/11/2026: ±1,5 mm)
QUADRIL = {"FR": (0.1934, -0.0465), "FL": (0.1934, 0.0465), "RR": (-0.1934, -0.0465), "RL": (-0.1934, 0.0465)}
L_OFF, L_COXA, L_CANELA = 0.0955, 0.213, 0.213
ORDEM = ("FR", "FL", "RR", "RL")          # ordem dos motores no LowState (quadril, coxa, canela por perna)
NOMINAL = {p: (QUADRIL[p][0], QUADRIL[p][1] + (L_OFF if p[1] == "L" else -L_OFF)) for p in ORDEM}


def pes_no_tronco(q):
    """Posição (x, y) de cada pata no referencial do tronco, a partir dos 12 ângulos dos motores."""
    out = {}
    for i, p in enumerate(ORDEM):
        q0, q1, q2 = q[3 * i:3 * i + 3]
        s = 1.0 if p[1] == "L" else -1.0
        x = -L_COXA * math.sin(q1) - L_CANELA * math.sin(q1 + q2)
        z = -L_COXA * math.cos(q1) - L_CANELA * math.cos(q1 + q2)
        y = s * L_OFF * math.cos(q0) - z * math.sin(q0)
        out[p] = (QUADRIL[p][0] + x, QUADRIL[p][1] + y)
    return out


def torcao_graus(q):
    """Giro das patas em relação ao tronco (graus), pelo melhor ajuste de rotação (2D) entre a posição
    nominal das patas e a medida. Positivo = patas giradas no sentido anti-horário em relação ao tronco."""
    pes = pes_no_tronco(q)
    ax = sum(pes[p][0] for p in ORDEM) / 4; ay = sum(pes[p][1] for p in ORDEM) / 4
    nx = sum(NOMINAL[p][0] for p in ORDEM) / 4; ny = sum(NOMINAL[p][1] for p in ORDEM) / 4
    num = den = 0.0
    for p in ORDEM:
        xn, yn = NOMINAL[p][0] - nx, NOMINAL[p][1] - ny
        xa, ya = pes[p][0] - ax, pes[p][1] - ay
        num += xn * ya - yn * xa
        den += xn * xa + yn * ya
    return math.degrees(math.atan2(num, den))


def iniciar_dds(iface="eth0", dominio=0):
    """Liga o DDS na interface da rede interna do robô (uma vez por processo)."""
    global _iniciado
    if not _iniciado:
        ChannelFactoryInitialize(dominio, iface)
        _iniciado = True


class EstadoRobo:
    """Guarda a última mensagem de rt/sportmodestate."""

    def __init__(self, iface="eth0"):
        iniciar_dds(iface)
        self._lock = threading.Lock()
        self.msg = None
        self.instante = 0.0
        self.contagem = 0
        self.q = None
        self.instante_q = 0.0
        # versões de baixa frequência (20 Hz) dos tópicos oficiais: suficiente e pesa menos no Orin
        self._sub = ChannelSubscriber("rt/lf/sportmodestate", SportModeState_)
        self._sub.Init(self._chegou, 10)
        self._sub_low = ChannelSubscriber("rt/lf/lowstate", LowState_)
        self._sub_low.Init(self._chegou_low, 10)

    def _chegou_low(self, msg):
        q = [float(msg.motor_state[i].q) for i in range(12)]
        with self._lock:
            self.q, self.instante_q = q, time.time()

    def torcao(self):
        """Torção patas × tronco (graus) com os ângulos mais recentes, ou None se não há leitura recente."""
        with self._lock:
            q, t = self.q, self.instante_q
        if q is None or time.time() - t > 0.5:
            return None
        return torcao_graus(q)

    def _chegou(self, msg):
        with self._lock:
            self.msg, self.instante = msg, time.time()
            self.contagem += 1

    def resumo(self):
        """Dicionário simples com o que interessa ao estacionamento (ou None se nada chegou)."""
        with self._lock:
            m, t = self.msg, self.instante
        if m is None:
            return None
        rpy = list(m.imu_state.rpy)
        return {
            "idade_s": time.time() - t,
            "modo": int(m.mode),
            "progresso": float(m.progress),
            "marcha": int(m.gait_type),
            "altura_corpo_m": float(m.body_height),
            "posicao_m": [float(v) for v in m.position],
            "velocidade_ms": [float(v) for v in m.velocity],
            "giro_rads": float(m.yaw_speed),
            "rolagem_arfagem_guinada_graus": [v * 57.29578 for v in rpy],
            "forca_pes": [int(v) for v in m.foot_force],
            "obstaculo_m": [float(v) for v in m.range_obstacle],
        }
