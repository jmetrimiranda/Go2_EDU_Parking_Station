#include "config_nvs.h"

#include <Preferences.h>

namespace {
Preferences prefs;
const char* NS = "estacao";

struct CampoInt {
  const char* nome;
  int ConfigEstacao::*ptr;
  int minimo, maximo;
};
struct CampoFloat {
  const char* nome;
  float ConfigEstacao::*ptr;
  float minimo, maximo;
};
// nomes de até 15 letras (limite das chaves do Preferences)
const CampoInt INTS[] = {
    {"servo_id", &ConfigEstacao::servo_id, 0, 253},
    {"sentido", &ConfigEstacao::sentido, -1, 1},
    {"pos_recolhido", &ConfigEstacao::pos_recolhido, 0, 4095},
    {"pos_contato", &ConfigEstacao::pos_contato, -1, 4095},
    {"limite_torque", &ConfigEstacao::limite_torque, 50, 1000},
    {"aceleracao", &ConfigEstacao::aceleracao, 0, 254},
    {"vel_rapida", &ConfigEstacao::vel_rapida, 50, 3400},
    {"vel_lenta", &ConfigEstacao::vel_lenta, 20, 1500},
    {"vel_manual", &ConfigEstacao::vel_manual, 50, 3000},
    {"limiar_carga", &ConfigEstacao::limiar_carga, -1, 1000},
    {"toque_curto_ms", &ConfigEstacao::toque_curto_ms, 50, 2000},
    {"intervalo_ms", &ConfigEstacao::intervalo_ms, 50, 3000},
    {"toque_longo_ms", &ConfigEstacao::toque_longo_ms, 2000, 8000},
    {"temp_maxima_c", &ConfigEstacao::temp_maxima_c, 30, 80},
};
const CampoFloat FLOATS[] = {
    {"profundidade_mm", &ConfigEstacao::profundidade_mm, 0.5f, 8.0f},
    {"tensao_minima_v", &ConfigEstacao::tensao_minima_v, 6.0f, 12.5f},
};
}  // namespace

void config_carregar(ConfigEstacao& c) {
  prefs.begin(NS, false);  // leitura e escrita: cria o espaço na 1ª vez (só leitura dava "nvs_open failed: NOT_FOUND")
  if (!prefs.isKey("servo_id")) {  // 1º boot: grava os padrões (ler chaves inexistentes enche o console de avisos)
    prefs.end();
    config_salvar(c);
    return;
  }
  bool falta = false;  // campo novo numa versão nova do firmware: fica o padrão e é gravado
  for (const auto& f : INTS) {
    if (prefs.isKey(f.nome)) c.*f.ptr = prefs.getInt(f.nome, c.*f.ptr);
    else falta = true;
  }
  for (const auto& f : FLOATS) {
    if (prefs.isKey(f.nome)) c.*f.ptr = prefs.getFloat(f.nome, c.*f.ptr);
    else falta = true;
  }
  c.uart_trocado = prefs.getBool("uart_trocado", c.uart_trocado);
  prefs.end();
  if (c.sentido == 0) c.sentido = 1;
  if (falta) config_salvar(c);
}

void config_salvar(const ConfigEstacao& c) {
  prefs.begin(NS, false);
  for (const auto& f : INTS) prefs.putInt(f.nome, c.*f.ptr);
  for (const auto& f : FLOATS) prefs.putFloat(f.nome, c.*f.ptr);
  prefs.putBool("uart_trocado", c.uart_trocado);
  prefs.end();
}

void config_para_json(const ConfigEstacao& c, JsonObject o) {
  for (const auto& f : INTS) o[f.nome] = c.*f.ptr;
  for (const auto& f : FLOATS) o[f.nome] = c.*f.ptr;
  o["uart_trocado"] = c.uart_trocado;
  o["calibrado"] = c.calibrado();
}

String config_aplicar_json(ConfigEstacao& c, JsonObjectConst o) {
  ConfigEstacao nova = c;
  for (JsonPairConst kv : o) {
    String chave = kv.key().c_str();
    String valor = kv.value().as<String>();
    if (kv.value().is<bool>()) valor = kv.value().as<bool>() ? "1" : "0";
    String erro = config_definir(nova, chave, valor);
    if (erro.length()) return erro;
  }
  c = nova;
  return "";
}

String config_definir(ConfigEstacao& c, const String& chave, const String& valor) {
  for (const auto& f : INTS) {
    if (chave == f.nome) {
      long v = valor.toInt();
      if (v < f.minimo || v > f.maximo) return chave + " fora de " + f.minimo + ".." + f.maximo;
      if (chave == "sentido" && v == 0) return "sentido deve ser +1 ou -1";
      c.*f.ptr = (int)v;
      return "";
    }
  }
  for (const auto& f : FLOATS) {
    if (chave == f.nome) {
      float v = valor.toFloat();
      if (v < f.minimo || v > f.maximo) return chave + " fora de " + String(f.minimo) + ".." + String(f.maximo);
      c.*f.ptr = v;
      return "";
    }
  }
  if (chave == "uart_trocado") {
    c.uart_trocado = valor == "1" || valor == "true" || valor == "sim";
    return "";
  }
  return "parâmetro desconhecido: " + chave;
}
