"""Comandos de movimento do Go2 pelo SDK oficial (SportClient), com limites de segurança travados.

Só expõe o que o estacionamento precisa: pulsos curtos de velocidade e parar.
Damp (API 1001, desliga os motores) NUNCA é chamado aqui.
Fonte: unitree_sdk2_python/unitree_sdk2py/go2/sport/sport_client.py
(Move(vx, vy, vyaw) é uma chamada sem resposta; StopMove() para).
"""
import threading
import time

from unitree_sdk2py.go2.sport.sport_client import SportClient

from go2_dock.robo import iniciar_dds

# Limites de segurança (não mudar sem conversar: valem para todos os testes)
VX_MAX = 0.30       # m/s, frente/ré (0,10 → 0,20 → 0,30 com OK do usuário em 26/11/2026; 0,3 é a do exemplo oficial)
VY_MAX = 0.30       # m/s, lado (0,08 → 0,20 → 0,30 em 26/11/2026: na chapa de MDF 0,20 quase não anda)
VYAW_MAX = 0.50     # rad/s, giro (0,30 → 0,50 em 26/11/2026, mesmo motivo)
PULSO_MAX = 1.5     # s, duração máxima de um pulso (subido de 0,5 com OK do usuário em 26/11/2026)
TAXA_HZ = 20        # o Move é reenviado nesta taxa durante o pulso
ALTURA_EM_PE_MIN = 0.22  # m: só se move com o corpo nesta altura ou mais (em pé 278–330 mm, deitado 70–77 mm; era 0,28 e recusou em pé a 278 mm)
ALTURA_DEITADO_MAX = 0.12  # m: abaixo disto o robô está deitado (medido: 72–77 mm deitado, 314–330 em pé)


def _limitar(v, lim):
    return max(-lim, min(lim, float(v)))


class Movimento:
    def __init__(self, estado, iface="eth0"):
        """`estado`: EstadoRobo (para conferir que o robô está em pé antes de mover)."""
        iniciar_dds(iface)
        self.estado = estado
        self._cli = SportClient()
        self._cli.SetTimeout(3.0)
        self._cli.Init()
        self._parar = threading.Event()
        self._ocupado = threading.Lock()

    def pode_mover(self):
        r = self.estado.resumo()
        if r is None or r["idade_s"] > 0.5:
            return False, "sem estado recente do robô"
        if r["altura_corpo_m"] < ALTURA_EM_PE_MIN:
            return False, f"robô não está em pé (corpo a {r['altura_corpo_m'] * 1000:.0f} mm)"
        return True, ""

    def pulso(self, vx=0.0, vy=0.0, vyaw=0.0, duracao=0.3):
        """Manda (vx, vy, vyaw) por `duracao` segundos e para. Devolve (ok, mensagem)."""
        if not self._ocupado.acquire(blocking=False):
            return False, "já existe um movimento em andamento"
        try:
            ok, msg = self.pode_mover()
            if not ok:
                return False, msg
            vx, vy, vyaw = _limitar(vx, VX_MAX), _limitar(vy, VY_MAX), _limitar(vyaw, VYAW_MAX)
            duracao = max(0.0, min(PULSO_MAX, float(duracao)))
            self._parar.clear()
            fim = time.time() + duracao
            while time.time() < fim and not self._parar.is_set():
                self._cli.Move(vx, vy, vyaw)
                time.sleep(1.0 / TAXA_HZ)
            return True, f"pulso vx={vx:+.2f} vy={vy:+.2f} vyaw={vyaw:+.2f} por {duracao:.2f} s"
        finally:
            self.parar()
            self._ocupado.release()

    def comando_continuo(self, vx, vy, vyaw):
        """Um único Move, com os mesmos limites. Para controle contínuo: quem chama deve reenviar a ~10 Hz
        e SEMPRE terminar com parar()."""
        ok, msg = self.pode_mover()
        if not ok:
            self.parar()
            return False, msg
        self._parar.clear()
        self._cli.Move(_limitar(vx, VX_MAX), _limitar(vy, VY_MAX), _limitar(vyaw, VYAW_MAX))
        return True, ""

    def equilibrio(self):
        """BalanceStand (API 1002): põe o robô em pé no modo de equilíbrio. Não é Damp; o robô continua em pé."""
        ok, msg = self.pode_mover()
        if not ok:
            return False, msg
        code = self._cli.BalanceStand()
        return code == 0, f"BalanceStand enviado (código {code})"

    def _imu_guinada(self):
        r = self.estado.resumo()
        return None if r is None else r["rolagem_arfagem_guinada_graus"][2]

    def travar(self):
        """Para e TRAVA em pé (StandUp, API 1004): o tronco se alinha com as patas. Devolve (ok, msg, giro da IMU ao travar)."""
        ok, msg = self.pode_mover()
        if not ok:
            return False, msg, None
        self.parar()
        time.sleep(0.5)
        g0 = self._imu_guinada()
        code = self._cli.StandUp()
        time.sleep(1.2)
        g1 = self._imu_guinada()
        return True, f"travado em pé (StandUp {code})", (g1 - g0) if (g0 is not None and g1 is not None) else None

    def destravar(self):
        """BalanceStand (API 1002): volta ao modo de equilíbrio para poder andar."""
        code = self._cli.BalanceStand()
        time.sleep(0.5)
        return code

    def deitar(self, espera=6.0, travar_antes=True):
        """Deita como o controle remoto: para, TRAVA em pé (StandUp, API 1004), espera 1 s e então StandDown (API 1005).
        (v11, 28/11/2026: deitando direto do modo equilíbrio o robô girava ~7°; pelo controle remoto, < 1°.)
        Devolve (ok, mensagem, giros da IMU em cada etapa)."""
        ok, msg = self.pode_mover()
        if not ok:
            return False, msg, {}
        if travar_antes:          # se já está travado (v12), não manda Move/StopMove de novo
            self.parar()
            time.sleep(0.5)
        imu = {"antes": self._imu_guinada()}
        if travar_antes:
            c_up = self._cli.StandUp()
            time.sleep(1.0)
            imu["travado"] = self._imu_guinada()
        else:
            c_up = None
        code = self._cli.StandDown()
        fim = time.time() + espera
        while time.time() < fim:
            r = self.estado.resumo()
            if r and r["altura_corpo_m"] < ALTURA_DEITADO_MAX:
                time.sleep(0.5)
                imu["deitado"] = self._imu_guinada()
                return True, f"deitado (StandUp {c_up}, StandDown {code})", imu
            time.sleep(0.1)
        return False, f"não deitou em {espera:.0f} s (StandDown, código {code})", imu

    def levantar(self, espera=6.0):
        """StandUp (API 1004) e depois BalanceStand (API 1002), para voltar a poder andar."""
        r = self.estado.resumo()
        if r is None or r["idade_s"] > 0.5:
            return False, "sem estado recente do robô"
        code1 = self._cli.StandUp()
        fim = time.time() + espera
        while time.time() < fim:
            r = self.estado.resumo()
            if r and r["altura_corpo_m"] >= ALTURA_EM_PE_MIN:
                break
            time.sleep(0.1)
        else:
            return False, f"não levantou em {espera:.0f} s (StandUp, código {code1})"
        time.sleep(0.5)
        code2 = self._cli.BalanceStand()
        return True, f"em pé (StandUp {code1}, BalanceStand {code2})"

    def parar(self):
        """Para já (pode ser chamado a qualquer momento, de qualquer thread)."""
        self._parar.set()
        try:
            self._cli.Move(0.0, 0.0, 0.0)
            self._cli.StopMove()
        except Exception as e:  # nunca deixar uma falha aqui esconder o pedido de parar
            print("aviso ao parar:", e, flush=True)
