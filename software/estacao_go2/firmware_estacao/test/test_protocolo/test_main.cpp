// Testes do protocolo STS e das conversões mm <-> passos (rodam no PC: pio test -e native).
#include <string.h>
#include <unity.h>

#include "protocolo.h"

void setUp() {}
void tearDown() {}

void test_ping_id1() {
  uint8_t out[16];
  size_t n = sts::montar(1, sts::PING, nullptr, 0, out, sizeof out);
  const uint8_t esperado[] = {0xFF, 0xFF, 0x01, 0x02, 0x01, 0xFB};  // ~(1+2+1) = 0xFB
  TEST_ASSERT_EQUAL(6, n);
  TEST_ASSERT_EQUAL_UINT8_ARRAY(esperado, out, 6);
}

void test_ler_posicao() {
  uint8_t params[] = {sts::REG_POS, 2};
  uint8_t out[16];
  size_t n = sts::montar(1, sts::READ, params, 2, out, sizeof out);
  const uint8_t esperado[] = {0xFF, 0xFF, 0x01, 0x04, 0x02, 0x38, 0x02, 0xBE};  // ~(1+4+2+0x38+2) = 0xBE
  TEST_ASSERT_EQUAL(8, n);
  TEST_ASSERT_EQUAL_UINT8_ARRAY(esperado, out, 8);
}

void test_capacidade_insuficiente() {
  uint8_t params[4] = {0};
  uint8_t out[5];
  TEST_ASSERT_EQUAL(0, sts::montar(1, sts::WRITE, params, 4, out, sizeof out));
}

void test_analisar_resposta_com_lixo_antes() {
  // resposta do servo 1 à leitura da posição = 2048 (0x0800, little-endian: 00 08), erro 0
  uint8_t r[] = {0x00, 0x13, 0xFF, 0xFF, 0x01, 0x04, 0x00, 0x00, 0x08, 0x00};
  r[9] = sts::checksum(r + 4, 5);
  sts::Resposta res;
  TEST_ASSERT_TRUE(sts::analisar(r, sizeof r, res));
  TEST_ASSERT_EQUAL(1, res.id);
  TEST_ASSERT_EQUAL(0, res.erro);
  TEST_ASSERT_EQUAL(2, res.n);
  TEST_ASSERT_EQUAL(2048, sts::u16(res.params));
  TEST_ASSERT_EQUAL(sizeof r, res.consumidos);
}

void test_analisar_rejeita_checksum_errado() {
  uint8_t r[] = {0xFF, 0xFF, 0x01, 0x04, 0x00, 0x00, 0x08, 0x00};
  r[7] = (uint8_t)(sts::checksum(r + 2, 5) + 1);
  sts::Resposta res;
  TEST_ASSERT_FALSE(sts::analisar(r, sizeof r, res));
}

void test_analisar_incompleto() {
  uint8_t r[] = {0xFF, 0xFF, 0x01, 0x04, 0x00, 0x00};
  sts::Resposta res;
  TEST_ASSERT_FALSE(sts::analisar(r, sizeof r, res));
}

void test_sinal_magnitude() {
  TEST_ASSERT_EQUAL(100, sts::sinal_magnitude(100, 10));
  TEST_ASSERT_EQUAL(-100, sts::sinal_magnitude((1 << 10) | 100, 10));
  TEST_ASSERT_EQUAL(-300, sts::sinal_magnitude(0x8000 | 300, 15));
}

void test_mm_passos() {
  TEST_ASSERT_INT_WITHIN(1, 4096, mecanica::mm_para_passos(150.79645f));
  TEST_ASSERT_INT_WITHIN(1, 27, mecanica::mm_para_passos(1.0f));
  TEST_ASSERT_INT_WITHIN(2, 3286, mecanica::mm_para_passos(121.0f));
  TEST_ASSERT_FLOAT_WITHIN(0.05f, 121.0f, mecanica::passos_para_mm(mecanica::mm_para_passos(121.0f)));
  TEST_ASSERT_EQUAL(-81, mecanica::mm_para_passos(-3.0f));
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_ping_id1);
  RUN_TEST(test_ler_posicao);
  RUN_TEST(test_capacidade_insuficiente);
  RUN_TEST(test_analisar_resposta_com_lixo_antes);
  RUN_TEST(test_analisar_rejeita_checksum_errado);
  RUN_TEST(test_analisar_incompleto);
  RUN_TEST(test_sinal_magnitude);
  RUN_TEST(test_mm_passos);
  return UNITY_END();
}
