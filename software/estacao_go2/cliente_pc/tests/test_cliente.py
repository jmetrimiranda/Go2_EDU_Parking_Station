"""Testes do programa do PC sem hardware (rodar: python -m pytest cliente_pc/tests)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import estacao_go2 as e  # noqa: E402


class EstacaoFalsa:
    def __init__(self, ok=True):
        self.ok = ok
        self.chamadas = []

    def executar(self, rota, corpo=None, **_):
        self.chamadas.append(rota)
        return {"ok": self.ok, "mensagem": "simulado"}


class RoboFalso(e.Robo):
    """Responde conforme uma lista de respostas (a última se repete)."""

    def __init__(self, respostas):
        super().__init__("10.0.0.1")
        self.respostas = list(respostas)

    def responde(self):
        return self.respostas.pop(0) if len(self.respostas) > 1 else self.respostas[0]

    def esperar(self, ligado, tempo_s, intervalo=1.0, relogio=None, dormir=None):
        for _ in range(int(tempo_s)):
            if self.responde() == ligado:
                return True
        return False


def nada(*_a, **_k):
    pass


def test_ligar_recusa_se_robo_responde(monkeypatch):
    monkeypatch.setattr(e.time, "sleep", nada)
    est = EstacaoFalsa()
    assert not e.ligar(est, RoboFalso([True]), {}, saida=nada)
    assert est.chamadas == []  # não apertou


def test_ligar_sucesso(monkeypatch):
    monkeypatch.setattr(e.time, "sleep", nada)
    est = EstacaoFalsa()
    robo = RoboFalso([False] * 5 + [False, False, True])
    assert e.ligar(est, robo, {"tempo_ligar_s": 10}, saida=nada)
    assert est.chamadas == ["/api/sequencia/liga_desliga"]


def test_ligar_nunca_repete_o_aperto(monkeypatch):
    monkeypatch.setattr(e.time, "sleep", nada)
    est = EstacaoFalsa()
    assert not e.ligar(est, RoboFalso([False]), {"tempo_ligar_s": 5}, saida=nada)
    assert est.chamadas == ["/api/sequencia/liga_desliga"]  # um único aperto


def test_ligar_para_se_a_sequencia_falha(monkeypatch):
    monkeypatch.setattr(e.time, "sleep", nada)
    est = EstacaoFalsa(ok=False)
    assert not e.ligar(est, RoboFalso([False]), {}, saida=nada)


def test_desligar_exige_confirmacao():
    est = EstacaoFalsa()
    assert not e.desligar(est, RoboFalso([True]), {}, estou_vendo=False, saida=nada)
    assert est.chamadas == []


def test_desligar_pede_motores_soltos():
    est = EstacaoFalsa()
    assert not e.desligar(est, RoboFalso([True]), {}, estou_vendo=True, entrada=lambda _: "nao", saida=nada)
    assert est.chamadas == []


def test_desligar_sucesso():
    est = EstacaoFalsa()
    robo = RoboFalso([True, True, False])
    assert e.desligar(est, robo, {"tempo_desligar_s": 5}, estou_vendo=True, entrada=lambda _: "SIM", saida=nada)
    assert est.chamadas == ["/api/sequencia/liga_desliga"]


def test_desligar_recusa_robo_ja_desligado():
    est = EstacaoFalsa()
    assert not e.desligar(est, RoboFalso([False]), {}, estou_vendo=True, entrada=lambda _: "SIM", saida=nada)
    assert est.chamadas == []


def test_config_ausente(tmp_path):
    assert e.main(["--config", str(tmp_path / "nao_existe.yaml"), "status"]) == 2
