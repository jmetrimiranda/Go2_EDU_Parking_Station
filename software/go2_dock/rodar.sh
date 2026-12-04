#!/bin/bash
# Uso (no Orin, dentro desta pasta):
#   ./rodar.sh construir            monta a imagem Docker go2-dock:dev
#   ./rodar.sh ver                  página com a câmera e a tag   -> http://<IP do robô>:8095
#   ./rodar.sh calibrar [opções]    calibração com o tabuleiro    -> http://<IP do robô>:8095
#   ./rodar.sh referencia           etapa 2: grava a referência (em pé e deitado sobre o X)
#   ./rodar.sh repeticao            teste: quanto o robô se desloca ao deitar e levantar
#   ./rodar.sh estado               etapa 3: estado do robô pelo SDK oficial (só leitura)
#   ./rodar.sh movimento            etapa 3: teste de movimento (o robô SÓ se move pelo botão da página)
#   ./rodar.sh ir                   etapa 3: ir sozinho até a referência em pé (pelo botão da página)
#   ./rodar.sh parar                para o que estiver rodando
#   ./rodar.sh registro             mostra a saída do programa
# Tudo roda dentro do contêiner "go2_dock"; nada é instalado no sistema do robô.
set -e
cd "$(dirname "$(readlink -f "$0")")"
IMAGEM=go2-dock:dev
NOME=go2_dock
mkdir -p dados
case "$1" in
  construir)
    docker build -t "$IMAGEM" . ;;
  ver|calibrar|referencia|repeticao|estado|movimento|ir)
    prog="$1"; shift
    case "$prog" in ver) arquivo=ver_camera ;; referencia) arquivo=gravar_referencia ;; repeticao) arquivo=teste_repeticao ;; estado) arquivo=estado_robo ;; movimento) arquivo=teste_movimento ;; ir) arquivo=ir_para_referencia ;; *) arquivo="$prog" ;; esac
    docker rm -f "$NOME" >/dev/null 2>&1 || true
    docker run -d --name "$NOME" --network host --user "$(id -u):$(id -g)" \
      -v "$PWD":/ws:ro -v "$PWD/dados":/dados "$IMAGEM" python3 "/ws/ferramentas/$arquivo.py" "$@" >/dev/null
    echo "rodando: $prog  (abra http://<IP do robô>:8095)" ;;
  parar)
    docker rm -f "$NOME" >/dev/null 2>&1 && echo "parado" || echo "nada rodando" ;;
  registro)
    docker logs --tail 60 "$NOME" ;;
  *)
    sed -n 2,8p "$0" ;;
esac
