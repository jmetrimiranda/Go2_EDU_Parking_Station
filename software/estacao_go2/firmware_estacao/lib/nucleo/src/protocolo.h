// Protocolo serial dos servos Feetech da série STS (STS3215) e conversões da mecânica do êmbolo.
// Código puro (sem Arduino): compila no ESP32 e no PC, para os testes de unidade.
//
// Pacote enviado:  0xFF 0xFF ID LEN INSTR PARAMS... CHECKSUM   (LEN = nº de params + 2)
// Resposta:        0xFF 0xFF ID LEN ERRO  PARAMS... CHECKSUM
// CHECKSUM = ~(ID + LEN + INSTR/ERRO + soma dos params) & 0xFF
// Endereços conferidos com SMS_STS.h (biblioteca SCServo da Feetech/Waveshare). Série STS: little-endian.
#pragma once
#include <stddef.h>
#include <stdint.h>

namespace sts {

enum Instrucao : uint8_t { PING = 0x01, READ = 0x02, WRITE = 0x03 };

enum Registrador : uint8_t {
  REG_ID = 5,
  REG_MODO = 33,         // 0 = posição
  REG_TORQUE = 40,       // 0 desliga, 1 liga
  REG_ACEL = 41,
  REG_POS_ALVO = 42,     // 2 bytes
  REG_TEMPO_ALVO = 44,   // 2 bytes
  REG_VEL_ALVO = 46,     // 2 bytes
  REG_LIM_TORQUE = 48,   // 2 bytes, RAM, 0–1000
  REG_TRAVA = 55,        // trava da EEPROM (0 destrava, 1 trava)
  REG_POS = 56,          // 2 bytes
  REG_VEL = 58,          // 2 bytes, sinal no bit 15
  REG_CARGA = 60,        // 2 bytes, sinal no bit 10, módulo 0–1000
  REG_TENSAO = 62,       // 1 byte, ×0,1 V
  REG_TEMPERATURA = 63,  // 1 byte, °C
  REG_MOVENDO = 66,      // 1 byte
  REG_CORRENTE = 69,     // 2 bytes, sinal no bit 15, ~6,5 mA por unidade
};

const uint8_t ID_BROADCAST = 0xFE;
const size_t MAX_PARAMS = 32;

// Soma de verificação sobre os bytes a partir do ID (sem os dois 0xFF e sem o próprio checksum).
uint8_t checksum(const uint8_t* desde_id, size_t n);

// Monta um pacote em `saida`. Devolve o tamanho, ou 0 se não couber.
size_t montar(uint8_t id, uint8_t instr, const uint8_t* params, uint8_t n_params, uint8_t* saida, size_t capacidade);

struct Resposta {
  uint8_t id = 0;
  uint8_t erro = 0;
  uint8_t n = 0;
  uint8_t params[MAX_PARAMS] = {0};
  size_t consumidos = 0;  // bytes do buffer até o fim deste pacote
};

// Procura um pacote válido em `buf` (cabeçalho, tamanho e checksum). Devolve true se achou.
bool analisar(const uint8_t* buf, size_t len, Resposta& r);

// Decodifica valores "sinal + módulo" do servo (bit de sinal em `bit_sinal`).
int sinal_magnitude(uint16_t v, uint8_t bit_sinal);

inline uint16_t u16(const uint8_t* p) { return (uint16_t)p[0] | ((uint16_t)p[1] << 8); }
inline void escrever_u16(uint8_t* p, uint16_t v) {
  p[0] = (uint8_t)(v & 0xFF);
  p[1] = (uint8_t)(v >> 8);
}

}  // namespace sts

namespace mecanica {
// Pinhão de 32 dentes, módulo 1,5: 150,8 mm por volta = 4096 passos do servo.
const float PASSOS_POR_VOLTA = 4096.0f;
const float MM_POR_VOLTA = 150.79645f;  // pi * 1,5 * 32
const float PASSOS_POR_MM = PASSOS_POR_VOLTA / MM_POR_VOLTA;  // ~27,16
// STS3215 12 V: 30 kg·cm = 2,94 N·m travado (Waveshare). No raio primitivo de 24 mm: ~122 N com 100% de carga.
const float FORCA_MAX_N = 2.94f / 0.024f;
// Faixa segura de passos (longe da virada 4095→0 da volta): ~130 mm de curso a partir do recolhido ~400.
const int PASSO_MIN = 150;
const int PASSO_MAX = 3950;
int mm_para_passos(float mm);
float passos_para_mm(int passos);
}  // namespace mecanica
