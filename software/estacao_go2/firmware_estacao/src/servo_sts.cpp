#include "servo_sts.h"

namespace {
const uint32_t TIMEOUT_RESPOSTA_MS = 12;
}

void ServoSTS::iniciar(HardwareSerial& serial, int rx, int tx, uint8_t id) {
  s_ = &serial;
  id_ = id;
  if (!mutex_) mutex_ = xSemaphoreCreateMutex();
  s_->begin(1000000, SERIAL_8N1, rx, tx);
  s_->setTimeout(TIMEOUT_RESPOSTA_MS);
}

bool ServoSTS::transacao(uint8_t id, uint8_t instr, const uint8_t* params, uint8_t n, sts::Resposta* r) {
  if (!s_) return false;
  uint8_t pacote[48];
  size_t tam = sts::montar(id, instr, params, n, pacote, sizeof pacote);
  if (!tam) return false;
  xSemaphoreTake(mutex_, portMAX_DELAY);
  while (s_->available()) s_->read();  // descarta lixo antigo
  s_->write(pacote, tam);
  s_->flush();
  bool ok = false;
  if (id == sts::ID_BROADCAST || r == nullptr) {
    ok = true;
  } else {
    uint8_t buf[96];
    size_t len = 0, ini = 0;
    uint32_t t0 = millis();
    while (millis() - t0 < TIMEOUT_RESPOSTA_MS && !ok) {
      while (s_->available() && len < sizeof buf) buf[len++] = (uint8_t)s_->read();
      sts::Resposta tmp;
      while (ini < len && sts::analisar(buf + ini, len - ini, tmp)) {
        // ignora o eco do próprio pacote (caso o adaptador devolva o que foi enviado)
        bool eco = tmp.consumidos >= tam && memcmp(buf + ini + tmp.consumidos - tam, pacote, tam) == 0;
        ini += tmp.consumidos;
        if (!eco && tmp.id == id) {
          *r = tmp;
          ok = true;
          break;
        }
      }
      if (!ok) delayMicroseconds(200);
    }
  }
  xSemaphoreGive(mutex_);
  return ok;
}

bool ServoSTS::escrever(uint8_t endereco, const uint8_t* dados, uint8_t n, uint8_t id) {
  uint8_t p[sts::MAX_PARAMS];
  if (n + 1 > (int)sts::MAX_PARAMS) return false;
  p[0] = endereco;
  memcpy(p + 1, dados, n);
  sts::Resposta r;
  return transacao(id, sts::WRITE, p, (uint8_t)(n + 1), &r) && r.erro == 0;
}

bool ServoSTS::ler_regs(uint8_t endereco, uint8_t n, uint8_t* saida) {
  uint8_t p[2] = {endereco, n};
  sts::Resposta r;
  if (!transacao(id_, sts::READ, p, 2, &r) || r.n != n) return false;
  memcpy(saida, r.params, n);
  return true;
}

bool ServoSTS::ping(uint8_t id) {
  sts::Resposta r;
  return transacao(id, sts::PING, nullptr, 0, &r);
}

int ServoSTS::scan(uint8_t* achados, int maximo) {
  int k = 0;
  for (int id = 0; id <= 253 && k < maximo; id++) {
    if (ping((uint8_t)id)) achados[k++] = (uint8_t)id;
  }
  return k;
}

bool ServoSTS::mudar_id(uint8_t novo) {
  uint8_t zero = 0, um = 1;
  if (!escrever(sts::REG_TRAVA, &zero, 1, id_)) return false;
  if (!escrever(sts::REG_ID, &novo, 1, id_)) return false;
  delay(20);
  bool ok = escrever(sts::REG_TRAVA, &um, 1, novo);
  if (ok) id_ = novo;
  return ok;
}

bool ServoSTS::torque(bool ligado) {
  uint8_t v = ligado ? 1 : 0;
  return escrever(sts::REG_TORQUE, &v, 1, id_);
}

bool ServoSTS::torque_ligado(bool& ligado) {
  uint8_t v;
  if (!ler_regs(sts::REG_TORQUE, 1, &v)) return false;
  ligado = v != 0;
  return true;
}

bool ServoSTS::modo(uint8_t& m) { return ler_regs(sts::REG_MODO, 1, &m); }

bool ServoSTS::limite_torque(int valor) {
  uint8_t d[2];
  sts::escrever_u16(d, (uint16_t)constrain(valor, 0, 1000));
  return escrever(sts::REG_LIM_TORQUE, d, 2, id_);
}

bool ServoSTS::ir_para(int passo, int velocidade, int aceleracao) {
  // igual ao WritePosEx da SCServo: aceleração (41), posição (42), tempo = 0 (44), velocidade (46)
  uint8_t d[7];
  d[0] = (uint8_t)constrain(aceleracao, 0, 254);
  sts::escrever_u16(d + 1, (uint16_t)constrain(passo, 0, 4095));
  sts::escrever_u16(d + 3, 0);
  sts::escrever_u16(d + 5, (uint16_t)constrain(velocidade, 0, 3400));
  return escrever(sts::REG_ACEL, d, 7, id_);
}

bool ServoSTS::ler(LeituraServo& l) {
  uint8_t r[15];  // registradores 56..70
  if (!ler_regs(sts::REG_POS, 15, r)) {
    falhas_com_++;
    return false;
  }
  LeituraServo n;
  n.pos = sts::u16(r + 0) & 0x0FFF;
  n.carga = sts::sinal_magnitude(sts::u16(r + 4), 10);
  n.tensao_V = r[6] / 10.0f;
  n.temp_C = r[7];
  n.movendo = r[10] != 0;
  n.corrente_mA = (int)(abs(sts::sinal_magnitude(sts::u16(r + 13), 15)) * 6.5f);
  // leitura impossível = pacote corrompido que passou no checksum (visto em 02/12/2026: 77 e 150 °C com o
  // servo a 40 °C); descarta como falha de leitura
  if (n.temp_C > 100 || n.tensao_V < 3.0f || n.tensao_V > 16.0f || abs(n.carga) > 1000) {
    leituras_ruins_++;
    return false;
  }
  l = n;
  return true;
}
