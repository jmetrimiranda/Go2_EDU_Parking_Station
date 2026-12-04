#!/bin/bash
# Roda o PlatformIO dentro de um contêiner, na pasta firmware_estacao.
#   ./pio.sh test -e native          testes no PC (sem hardware)
#   ./pio.sh run                     compila
#   ./pio.sh run -t upload           grava pela USB (/dev/ttyUSB0)
#   ./pio.sh device monitor          console serial (115200)
# As ferramentas baixadas ficam no volume Docker "estacao-pio" (não vão para o sistema).
set -e
cd "$(dirname "$0")"
IMG=estacao-pio:1
docker image inspect $IMG >/dev/null 2>&1 || docker build -t $IMG -f Dockerfile.pio .
if ! docker volume inspect estacao-pio >/dev/null 2>&1; then  # volume das ferramentas, dono = seu usuário
  docker volume create estacao-pio >/dev/null
  docker run --rm -v estacao-pio:/pio $IMG chown "$(id -u):$(id -g)" /pio
fi
DEV=()
for d in /dev/ttyUSB* /dev/ttyACM*; do [ -e "$d" ] && DEV+=(--device "$d"); done
TTY=(); [ -t 0 ] && TTY=(-it)
exec docker run --rm "${TTY[@]}" "${DEV[@]}" --group-add "$(getent group dialout | cut -d: -f3)" \
  --user "$(id -u):$(id -g)" -e HOME=/tmp -e ESTACAO_OTA_SENHA \
  -v estacao-pio:/pio -v "$PWD/firmware_estacao:/proj" --network host $IMG pio "$@"
