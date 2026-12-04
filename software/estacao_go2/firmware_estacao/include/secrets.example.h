// COPIE este arquivo para include/secrets.h e preencha. O secrets.h fica FORA do git (.gitignore).
#pragma once

#define WIFI_NOME "nome-da-rede-2.4GHz"   // o ESP32 só enxerga redes de 2,4 GHz
#define WIFI_SENHA "senha-da-rede"
#define TOKEN_API "troque-por-um-token"    // exigido (cabeçalho X-Token) nas rotas que movem o servo; o mesmo vai no config.yaml do PC
#define OTA_SENHA "troque-por-uma-senha"   // senha para gravar o firmware pelo Wi-Fi
