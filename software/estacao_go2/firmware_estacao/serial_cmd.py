"""Manda comandos ao console serial do ESP32 e mostra a resposta (sem terminal interativo).
Uso (dentro do contêiner do pio):  python serial_cmd.py /dev/ttyUSB0 "status" "scan" ...
Espera alguns segundos depois de cada comando (scan e movimentos levam mais tempo)."""
import sys
import time

import serial

ESPERA = {"scan": 4.0, "posicionar": 6.0, "jog": 6.0, "recolher": 6.0, "encostar": 25.0}

porta, cmds = sys.argv[1], sys.argv[2:]
s = serial.Serial()
s.port, s.baudrate, s.timeout = porta, 115200, 0.2
s.dtr = False
s.rts = False  # não reinicia o ESP32 ao abrir a porta
s.open()
time.sleep(0.3)


def ler(segundos):
    fim = time.time() + segundos
    while time.time() < fim:
        dados = s.read(4096)
        if dados:
            sys.stdout.write(dados.decode("utf-8", "replace"))
            sys.stdout.flush()


ler(1.0)
for c in cmds:
    print(f"\n>>> {c}", flush=True)
    s.write((c + "\n").encode())
    ler(ESPERA.get(c.split()[0], 2.0))
s.close()
