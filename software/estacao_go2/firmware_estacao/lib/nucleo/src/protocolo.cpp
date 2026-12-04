#include "protocolo.h"

#include <math.h>

namespace sts {

uint8_t checksum(const uint8_t* desde_id, size_t n) {
  unsigned soma = 0;
  for (size_t i = 0; i < n; i++) soma += desde_id[i];
  return (uint8_t)(~soma & 0xFF);
}

size_t montar(uint8_t id, uint8_t instr, const uint8_t* params, uint8_t n_params, uint8_t* saida, size_t capacidade) {
  size_t total = (size_t)n_params + 6;
  if (total > capacidade || n_params > MAX_PARAMS) return 0;
  saida[0] = 0xFF;
  saida[1] = 0xFF;
  saida[2] = id;
  saida[3] = (uint8_t)(n_params + 2);
  saida[4] = instr;
  for (uint8_t i = 0; i < n_params; i++) saida[5 + i] = params[i];
  saida[5 + n_params] = checksum(saida + 2, (size_t)n_params + 3);
  return total;
}

bool analisar(const uint8_t* buf, size_t len, Resposta& r) {
  for (size_t i = 0; i + 1 < len; i++) {
    if (buf[i] != 0xFF || buf[i + 1] != 0xFF) continue;
    size_t ini = i + 2;
    if (ini < len && buf[ini] == 0xFF) continue;  // três 0xFF seguidos: o cabeçalho começa adiante
    if (ini + 2 >= len) return false;             // ainda não chegou o tamanho
    uint8_t n_len = buf[ini + 1];
    if (n_len < 2 || n_len - 2 > (int)MAX_PARAMS) continue;
    size_t fim = ini + 2 + n_len;  // índice do checksum = ini + 1 + n_len
    if (fim > len) return false;   // pacote incompleto
    size_t idx_chk = ini + 1 + n_len;
    if (checksum(buf + ini, (size_t)n_len + 1) != buf[idx_chk]) continue;
    r.id = buf[ini];
    r.erro = buf[ini + 2];
    r.n = (uint8_t)(n_len - 2);
    for (uint8_t k = 0; k < r.n; k++) r.params[k] = buf[ini + 3 + k];
    r.consumidos = idx_chk + 1;
    return true;
  }
  return false;
}

int sinal_magnitude(uint16_t v, uint8_t bit_sinal) {
  uint16_t mascara = (uint16_t)(1u << bit_sinal);
  int modulo = (int)(v & (mascara - 1));
  return (v & mascara) ? -modulo : modulo;
}

}  // namespace sts

namespace mecanica {
int mm_para_passos(float mm) { return (int)lroundf(mm * PASSOS_POR_MM); }
float passos_para_mm(int passos) { return (float)passos / PASSOS_POR_MM; }
}  // namespace mecanica
