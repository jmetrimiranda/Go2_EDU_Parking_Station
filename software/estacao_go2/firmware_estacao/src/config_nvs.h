// Guarda a ConfigEstacao na memória não volátil do ESP32 (Preferences) e converte de/para JSON.
#pragma once
#include <ArduinoJson.h>

#include "config_estacao.h"

void config_carregar(ConfigEstacao& c);
void config_salvar(const ConfigEstacao& c);
void config_para_json(const ConfigEstacao& c, JsonObject o);
// Aplica os campos presentes em `o` (com validação). Devolve "" se deu certo, ou a mensagem de erro.
String config_aplicar_json(ConfigEstacao& c, JsonObjectConst o);
// Muda um campo por nome (console: "set chave valor").
String config_definir(ConfigEstacao& c, const String& chave, const String& valor);
