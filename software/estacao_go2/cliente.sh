#!/bin/bash
# Roda o programa do PC num contêiner Python (nada é instalado no sistema).
#   ./cliente.sh status | scan | ligar | desligar --estou-vendo-o-robo-deitado | ...
set -e
cd "$(dirname "$0")"
IMG=estacao-cliente:1
docker image inspect $IMG >/dev/null 2>&1 || docker build -t $IMG - <<'DOCKER'
FROM python:3.11-slim
RUN pip install --no-cache-dir "requests>=2.28" "pyyaml>=6.0" "pytest>=7.0" && apt-get update \
    && apt-get install -y --no-install-recommends iputils-ping && rm -rf /var/lib/apt/lists/*
DOCKER
TTY=(); [ -t 0 ] && TTY=(-it)
exec docker run --rm "${TTY[@]}" --network host --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "$PWD/cliente_pc:/c" -w /c $IMG python estacao_go2.py "$@"
