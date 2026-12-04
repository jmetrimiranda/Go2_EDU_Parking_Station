#!/usr/bin/env python3
"""Programa do PC da estação de liga/desliga do Go2 (fala com o ESP32 pela rede).

  python estacao_go2.py status
  python estacao_go2.py scan
  python estacao_go2.py posicionar 400
  python estacao_go2.py jog 2
  python estacao_go2.py calibrar sentido            (depois: calibrar sentido avancou | recuou)
  python estacao_go2.py calibrar recolhido
  python estacao_go2.py encostar
  python estacao_go2.py calibrar contato
  python estacao_go2.py ligar
  python estacao_go2.py desligar --estou-vendo-o-robo-deitado
  python estacao_go2.py parar
  python estacao_go2.py log
  python estacao_go2.py config [chave=valor ...]

Configuração em config.yaml (copie de config.example.yaml). O ESP32 só aceita um comando por vez; os comandos que
movem são aceitos na hora (202) e este programa acompanha até o fim.
"""
import argparse
import json
import os
import subprocess
import sys
import time

import requests
import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))


class ErroEstacao(Exception):
    pass


class Estacao:
    """Cliente HTTP do firmware (rotas da especificação, seção 4.4)."""

    def __init__(self, url, token, timeout=6.0):
        self.url = url.rstrip("/")
        self.token = token
        self.timeout = timeout

    def get(self, rota):
        r = requests.get(self.url + rota, timeout=self.timeout)
        r.raise_for_status()
        return r.json()

    def post(self, rota, corpo=None):
        r = requests.post(self.url + rota, json=corpo or {}, headers={"X-Token": self.token}, timeout=self.timeout)
        try:
            dados = r.json()
        except ValueError:
            dados = {"erro": r.text}
        return r.status_code, dados

    def executar(self, rota, corpo=None, tempo_max=150.0, ao_esperar=None):
        """Manda um comando que move o servo e espera o resultado (pelo número do resultado)."""
        n0 = self.get("/api/resultado").get("numero", 0)
        status, dados = self.post(rota, corpo)
        if status == 401:
            raise ErroEstacao("token recusado: confira 'token' no config.yaml e TOKEN_API no secrets.h")
        if status == 409:
            raise ErroEstacao(dados.get("erro", "ocupado"))
        if status != 202:
            raise ErroEstacao(f"resposta {status}: {dados}")
        t0 = time.time()
        while time.time() - t0 < tempo_max:
            time.sleep(0.3)
            if ao_esperar:
                ao_esperar()
            res = self.get("/api/resultado")
            if res.get("numero", 0) > n0:
                return res
        raise ErroEstacao(f"sem resultado em {tempo_max:.0f} s (use 'parar' se precisar)")


class Robo:
    """Detecta se o Go2 está ligado (ping no IP do Orin/robô)."""

    def __init__(self, ip):
        self.ip = ip

    def responde(self):
        if not self.ip:
            raise ErroEstacao("configure robo.ip no config.yaml")
        r = subprocess.run(["ping", "-c", "1", "-W", "1", self.ip], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return r.returncode == 0

    def esperar(self, ligado, tempo_s, intervalo=1.0, relogio=None, dormir=None):
        relogio, dormir = relogio or time.time, dormir or time.sleep
        t0 = relogio()
        while relogio() - t0 < tempo_s:
            if self.responde() == ligado:
                return True
            dormir(intervalo)
        return False


def confirmar_desligado(robo, segundos=5, dormir=None):
    """Desligado = nenhuma resposta durante `segundos` (uma tentativa por segundo)."""
    dormir = dormir or time.sleep
    for _ in range(segundos):
        if robo.responde():
            return False
        dormir(1.0)
    return True


def ligar(estacao, robo, cfg, saida=print):
    saida("conferindo se o robô está DESLIGADO (5 s sem resposta)…")
    if not confirmar_desligado(robo, 5):
        saida(f"NÃO executado: o robô responde em {robo.ip}, parece ligado. Apertar agora o DESLIGARIA.")
        return False
    saida("apertando o botão (toque curto + toque longo)…")
    res = estacao.executar("/api/sequencia/liga_desliga")
    saida(("OK: " if res["ok"] else "ERRO: ") + res["mensagem"])
    if not res["ok"]:
        return False
    espera = cfg.get("tempo_ligar_s", 180)
    saida(f"esperando o robô aparecer na rede (até {espera} s; ele leva ~2 min e levanta sozinho)…")
    if robo.esperar(True, espera):
        saida("LIGADO: o robô respondeu.")
        return True
    # NUNCA repetir o aperto aqui: um 2º aperto durante a inicialização pode desligar o robô
    saida(f"o robô NÃO apareceu em {espera} s. Não aperte de novo agora: confira os LEDs da bateria e o Wi-Fi do Orin.")
    return False


def desligar(estacao, robo, cfg, estou_vendo, entrada=input, saida=print):
    if not estou_vendo:
        saida("NÃO executado: use --estou-vendo-o-robo-deitado (desligar em pé faz o robô cair).")
        return False
    if not robo.responde():
        saida(f"NÃO executado: o robô não responde em {robo.ip}; parece já estar desligado.")
        return False
    cmd = cfg.get("comando_soltar_motores", "")
    if cmd:
        saida(f"deitando e soltando os motores (StandDown + Damp): {cmd}")
        if subprocess.run(cmd, shell=True).returncode != 0:
            saida("NÃO executado: o comando de soltar os motores falhou.")
            return False
    else:
        saida("Antes de apertar, o robô precisa estar DEITADO e com os MOTORES SOLTOS (Damp).")
        if entrada("Ele está deitado e com os motores soltos? Digite SIM para continuar: ").strip().upper() != "SIM":
            saida("cancelado.")
            return False
    saida("apertando o botão (toque curto + toque longo)…")
    res = estacao.executar("/api/sequencia/liga_desliga")
    saida(("OK: " if res["ok"] else "ERRO: ") + res["mensagem"])
    if not res["ok"]:
        return False
    espera = cfg.get("tempo_desligar_s", 60)
    saida(f"esperando o robô sumir da rede (até {espera} s)…")
    if robo.esperar(False, espera):
        saida("DESLIGADO.")
        return True
    saida(f"o robô ainda responde depois de {espera} s: confira os LEDs da bateria.")
    return False


def carregar_config(caminho):
    if not os.path.exists(caminho):
        raise ErroEstacao(f"falta {caminho}: copie config.example.yaml para config.yaml e preencha")
    with open(caminho) as f:
        return yaml.safe_load(f) or {}


def mostrar(d):
    print(json.dumps(d, indent=1, ensure_ascii=False))


def resultado(res):
    print(("OK: " if res["ok"] else "ERRO: ") + res["mensagem"])
    if res.get("extra"):
        mostrar(res["extra"])
    return 0 if res["ok"] else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=os.path.join(AQUI, "config.yaml"))
    ap.add_argument("--estou-vendo-o-robo-deitado", action="store_true")
    ap.add_argument("comando")
    ap.add_argument("args", nargs="*")
    a = ap.parse_args(argv)
    try:
        cfg = carregar_config(a.config)
        est = Estacao(cfg["url"], cfg["token"])
        robo = Robo((cfg.get("robo") or {}).get("ip", ""))
        c, args = a.comando, a.args
        if c == "status":
            mostrar(est.get("/api/status"))
        elif c == "log":
            for e in est.get("/api/log"):
                print(f"{e['s']:8.1f} s  {e['txt']}")
        elif c == "resultado":
            mostrar(est.get("/api/resultado"))
        elif c == "parar":
            mostrar(est.post("/api/parar")[1])
        elif c == "scan":
            return resultado(est.executar("/api/scan", tempo_max=30))
        elif c == "posicionar":
            return resultado(est.executar("/api/posicionar", {"passo": int(args[0])}))
        elif c == "jog":
            return resultado(est.executar("/api/jog", {"mm": float(args[0])}))
        elif c == "recolher":
            return resultado(est.executar("/api/recolher"))
        elif c == "encostar":
            return resultado(est.executar("/api/encostar"))
        elif c == "definir_id":
            return resultado(est.executar("/api/definir_id", {"id": int(args[0])}))
        elif c == "calibrar":
            if not args or args[0] not in ("recolhido", "contato", "sentido"):
                raise ErroEstacao("uso: calibrar recolhido | contato | sentido [avancou|recuou]")
            corpo = {"resposta": args[1]} if args[0] == "sentido" and len(args) > 1 else None
            return resultado(est.executar(f"/api/calibrar/{args[0]}", corpo, tempo_max=180))
        elif c == "config":
            if not args:
                mostrar(est.get("/api/config"))
            else:
                mudancas = {}
                for kv in args:
                    k, v = kv.split("=", 1)
                    mudancas[k] = yaml.safe_load(v)
                status, d = est.post("/api/config", mudancas)
                mostrar(d)
                return 0 if status == 200 else 1
        elif c == "ligar":
            return 0 if ligar(est, robo, cfg) else 1
        elif c == "desligar":
            return 0 if desligar(est, robo, cfg, a.estou_vendo_o_robo_deitado) else 1
        else:
            raise ErroEstacao(f"comando desconhecido: {c} (veja --help)")
        return 0
    except (ErroEstacao, requests.RequestException, IndexError, ValueError) as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
