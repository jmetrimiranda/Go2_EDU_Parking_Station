// Testes da lógica do mecanismo com um servo e um botão SIMULADOS (rodam no PC: pio test -e native).
#include <math.h>
#include <string.h>
#include <unity.h>

#include "mecanismo.h"
#include "protocolo.h"

// ---------------------------------------------------------------- simulação
struct ServoSimulado : IServo {
  float pos = 400;
  int alvo = 400, vel = 0, limite = 1000, carga = 0;
  bool torque_on = false, torque_ja_ligou = false, travado = false, responde = true;
  bool tem_botao = true;
  int botao = 3600;      // passo em que a ponta encosta no botão
  int lado = +1;         // +1: o botão bloqueia passos acima dele (avançar = crescente); -1: abaixo
  float tensao = 12.0f;
  int temp = 30;
  int temp_glitch_em = -1;  // número da leitura que volta com temperatura absurda (uma vez só)
  int leituras = 0;
  // registro dos toques (carga acima de 200 = apertando)
  int toques = 0;
  uint32_t t = 0, inicio_toque = 0, duracao_toque[8] = {0};
  bool apertando = false;
  uint32_t sobrecarga_ms = 0;  // proteção do STS3215: carga >= 800 por 2 s → cai para 200

  bool torque(bool l) override {
    if (!responde) return false;
    torque_on = l;
    torque_ja_ligou |= l;
    return true;
  }
  bool limite_torque(int v) override { return responde && (limite = v, true); }
  bool ir_para(int p, int v, int) override {
    if (!responde) return false;
    alvo = p;
    vel = v;
    return true;
  }
  bool ler(LeituraServo& l) override {
    if (!responde) return false;
    l.pos = (int)lroundf(pos);
    l.carga = carga;
    l.corrente_mA = torque_on ? 150 + carga : 10;
    l.tensao_V = tensao;
    l.temp_C = (leituras++ == temp_glitch_em) ? 150 : temp;
    l.movendo = fabsf(alvo - pos) > 1.0f && torque_on && !travado;
    return true;
  }
  void avancar(uint32_t dt) {
    t += dt;
    carga = 0;
    if (torque_on && !travado) {
      float maximo = vel * dt / 1000.0f, d = alvo - pos;
      float nova = pos + (fabsf(d) <= maximo ? d : (d > 0 ? maximo : -maximo));
      if (fabsf(d) > 1.0f) carga = 30;  // carga de andar livre
      if (tem_botao && (nova - botao) * lado > 0) {  // passou do botão: a mola segura (penetra 0–2 passos)
        float empurro = (alvo - botao) * lado;
        nova = botao + lado * (empurro > 2 ? 2.0f : (empurro > 0 ? empurro : 0));
        if (empurro > 0) carga = limite;  // satura no limite de torque
      }
      pos = nova;
    }
    sobrecarga_ms = carga >= 800 ? sobrecarga_ms + dt : 0;
    if (sobrecarga_ms > 2000) carga = 200;
    bool aperta = carga >= 200;
    if (aperta && !apertando) inicio_toque = t;
    if (!aperta && apertando && toques < 8) duracao_toque[toques++] = t - inicio_toque;
    apertando = aperta;
  }
};

struct RelogioSimulado : IRelogio {
  ServoSimulado* s;
  uint32_t t = 0;
  volatile bool* cancelar = nullptr;
  uint32_t cancelar_em = 0;
  float* tensao_cai = nullptr;
  uint32_t tensao_cai_em = 0;
  explicit RelogioSimulado(ServoSimulado* sv) : s(sv) {}
  uint32_t ms() override { return t; }
  void esperar(uint32_t dt) override {
    t += dt;
    s->avancar(dt);
    if (cancelar && cancelar_em && t >= cancelar_em) *cancelar = true;
    if (tensao_cai && tensao_cai_em && t >= tensao_cai_em) *tensao_cai = 9.5f;
  }
};

static ServoSimulado* sv;
static RelogioSimulado* rel;
static ConfigEstacao* cfg;
static volatile bool cancelar;
static Mecanismo* mec;

void setUp() {
  sv = new ServoSimulado();
  rel = new RelogioSimulado(sv);
  cfg = new ConfigEstacao();
  cancelar = false;
  mec = new Mecanismo(*sv, *rel, *cfg, cancelar);
}
void tearDown() {
  delete mec;
  delete cfg;
  delete rel;
  delete sv;
}
static void calibrado_em(int contato) {
  cfg->pos_contato = contato;
  cfg->limiar_carga = 120;
}

// ---------------------------------------------------------------- testes
void test_nao_calibrado_nao_move() {
  TEST_ASSERT_FALSE(mec->liga_desliga());
  TEST_ASSERT_FALSE(sv->torque_ja_ligou);
  TEST_ASSERT_NOT_NULL(strstr(mec->mensagem(), "não calibrado"));
}

void test_sequencia_completa() {
  calibrado_em(3600);
  TEST_ASSERT_TRUE_MESSAGE(mec->liga_desliga(), mec->mensagem());
  TEST_ASSERT_EQUAL(2, sv->toques);
  TEST_ASSERT_INT_WITHIN(60, 300, sv->duracao_toque[0]);    // toque curto
  TEST_ASSERT_INT_WITHIN(60, cfg->toque_longo_ms, sv->duracao_toque[1]);   // toque longo (> 3 s)
  TEST_ASSERT_INT_WITHIN(8, 400, (int)lroundf(sv->pos));    // terminou recolhido
  TEST_ASSERT_FALSE(sv->torque_on);                          // e sem torque
  TEST_ASSERT_INT_WITHIN(10, 3600, mec->medicoes().pos_contato);
}

void test_botao_mais_perto_que_o_calibrado() {  // robô 3 mm mais perto: encosta na aproximação rápida
  calibrado_em(3600);
  sv->botao = 3600 - mecanica::mm_para_passos(8.0f);
  TEST_ASSERT_TRUE_MESSAGE(mec->liga_desliga(), mec->mensagem());
  TEST_ASSERT_EQUAL(2, sv->toques);
}

void test_sem_botao_recolhe_e_falha() {
  calibrado_em(3600);
  sv->tem_botao = false;
  TEST_ASSERT_FALSE(mec->liga_desliga());
  TEST_ASSERT_NOT_NULL(strstr(mec->mensagem(), "não encontrou o botão"));
  TEST_ASSERT_INT_WITHIN(8, 400, (int)lroundf(sv->pos));
  TEST_ASSERT_FALSE(sv->torque_on);
  TEST_ASSERT_EQUAL(0, sv->toques);
}

void test_tensao_baixa_aborta_e_recolhe() {
  calibrado_em(3600);
  rel->tensao_cai = &sv->tensao;
  rel->tensao_cai_em = 1500;  // cai no meio da aproximação
  TEST_ASSERT_FALSE(mec->liga_desliga());
  TEST_ASSERT_NOT_NULL(strstr(mec->mensagem(), "tensão baixa"));
  TEST_ASSERT_INT_WITHIN(8, 400, (int)lroundf(sv->pos));
  TEST_ASSERT_FALSE(sv->torque_on);
}

void test_temperatura_alta_aborta() {
  calibrado_em(3600);
  sv->temp = 70;
  TEST_ASSERT_FALSE(mec->liga_desliga());
  TEST_ASSERT_NOT_NULL(strstr(mec->mensagem(), "temperatura alta"));
  TEST_ASSERT_FALSE(sv->torque_on);
}

void test_leitura_ruim_isolada_nao_aborta() {  // 02/12/2026: 150 °C numa leitura só, servo a 40 °C
  calibrado_em(3600);
  sv->temp_glitch_em = 40;
  TEST_ASSERT_TRUE_MESSAGE(mec->liga_desliga(), mec->mensagem());
  TEST_ASSERT_EQUAL(2, sv->toques);
}

void test_servo_travado_nao_vira_contato() {  // travado longe do botão: erro, não "toque"
  calibrado_em(3600);
  sv->travado = true;
  TEST_ASSERT_FALSE(mec->liga_desliga());
  TEST_ASSERT_NOT_NULL(strstr(mec->mensagem(), "antes do contato calibrado"));
  TEST_ASSERT_EQUAL(0, sv->toques);
  TEST_ASSERT_FALSE(sv->torque_on);
}

void test_timeout_no_posicionar() {
  sv->travado = true;
  TEST_ASSERT_FALSE(mec->posicionar(2000));
  TEST_ASSERT_NOT_NULL(strstr(mec->mensagem(), "tempo esgotado"));
  TEST_ASSERT_FALSE(sv->torque_on);
}

void test_parar_so_desliga_o_torque() {
  calibrado_em(3600);
  rel->cancelar = &cancelar;
  rel->cancelar_em = 1000;
  TEST_ASSERT_FALSE(mec->liga_desliga());
  TEST_ASSERT_NOT_NULL(strstr(mec->mensagem(), "PARADO"));
  TEST_ASSERT_FALSE(sv->torque_on);
  TEST_ASSERT_TRUE(sv->pos > 600);  // não recolheu: ficou onde estava
}

void test_servo_sem_resposta() {
  calibrado_em(3600);
  sv->responde = false;
  TEST_ASSERT_FALSE(mec->liga_desliga());
  TEST_ASSERT_NOT_NULL(strstr(mec->mensagem(), "sem resposta"));
}

void test_calibrar_contato() {
  sv->botao = 3500;
  TEST_ASSERT_TRUE_MESSAGE(mec->calibrar_contato(), mec->mensagem());
  TEST_ASSERT_INT_WITHIN(10, 3500, cfg->pos_contato);
  TEST_ASSERT_TRUE(cfg->limiar_carga >= 120);
  TEST_ASSERT_TRUE(cfg->calibrado());
  TEST_ASSERT_INT_WITHIN(8, 400, (int)lroundf(sv->pos));
  TEST_ASSERT_FALSE(sv->torque_on);
}

void test_sentido_invertido() {  // avançar = passo decrescente
  cfg->sentido = -1;
  cfg->pos_recolhido = 3690;
  sv->pos = 3690;
  sv->alvo = 3690;
  sv->botao = 500;
  sv->lado = -1;
  calibrado_em(500);
  TEST_ASSERT_TRUE_MESSAGE(mec->liga_desliga(), mec->mensagem());
  TEST_ASSERT_EQUAL(2, sv->toques);
  TEST_ASSERT_INT_WITHIN(8, 3690, (int)lroundf(sv->pos));
}

void test_encostar_sem_calibrar_busca_no_curso() {
  sv->botao = 3200;
  int c = -1;
  TEST_ASSERT_TRUE_MESSAGE(mec->encostar(c), mec->mensagem());
  TEST_ASSERT_INT_WITHIN(10, 3200, c);
  TEST_ASSERT_TRUE(sv->toques <= 1);  // no máximo um encosto, sem apertar de novo
  TEST_ASSERT_FALSE(sv->torque_on);
}

void test_sentido_pergunta_e_resposta() {
  TEST_ASSERT_TRUE(mec->calibrar_sentido_mover());
  TEST_ASSERT_INT_WITHIN(8, 400 + mecanica::mm_para_passos(2.0f), (int)lroundf(sv->pos));
  TEST_ASSERT_TRUE(mec->calibrar_sentido_responder(false));
  TEST_ASSERT_EQUAL(-1, cfg->sentido);
  TEST_ASSERT_INT_WITHIN(8, 400, (int)lroundf(sv->pos));
}

void test_jog_fora_da_faixa_recusa_sem_mover() {  // 02/12/2026: jog +20 mm a partir do passo 3736
  sv->pos = 3736;
  sv->alvo = 3736;
  TEST_ASSERT_FALSE(mec->jog(20.0f));
  TEST_ASSERT_NOT_NULL(strstr(mec->mensagem(), "faixa segura"));
  TEST_ASSERT_FALSE(sv->torque_ja_ligou);
  TEST_ASSERT_INT_WITHIN(1, 3736, (int)lroundf(sv->pos));
}

void test_jog_dentro_da_faixa() {
  TEST_ASSERT_TRUE_MESSAGE(mec->jog(20.0f), mec->mensagem());
  TEST_ASSERT_INT_WITHIN(8, 400 + mecanica::mm_para_passos(20.0f), (int)lroundf(sv->pos));
}

void test_posicionar_e_recolhido_fora_da_faixa() {
  TEST_ASSERT_FALSE(mec->posicionar(4095));
  TEST_ASSERT_FALSE(sv->torque_ja_ligou);
  sv->pos = 4050;
  TEST_ASSERT_FALSE(mec->calibrar_recolhido());
  TEST_ASSERT_EQUAL(400, cfg->pos_recolhido);
}

void test_teste_forca_mede_e_recolhe() {
  cfg->limite_torque = 700;
  sv->botao = 3000;
  TEST_ASSERT_TRUE_MESSAGE(mec->teste_forca(), mec->mensagem());
  TEST_ASSERT_EQUAL(700, mec->medicoes().carga_max);
  TEST_ASSERT_NOT_NULL(strstr(mec->mensagem(), "≈ 86 N"));
  TEST_ASSERT_NULL(strstr(mec->mensagem(), "CAIU"));
  TEST_ASSERT_INT_WITHIN(8, 400, (int)lroundf(sv->pos));
  TEST_ASSERT_FALSE(sv->torque_on);
  TEST_ASSERT_EQUAL(-1, cfg->pos_contato);  // não mexe na calibração
}

void test_teste_forca_mostra_protecao_do_servo() {  // torque 100%: o servo corta aos 2 s
  cfg->limite_torque = 1000;
  sv->botao = 3000;
  TEST_ASSERT_TRUE_MESSAGE(mec->teste_forca(), mec->mensagem());
  TEST_ASSERT_NOT_NULL(strstr(mec->mensagem(), "CAIU"));
}

void test_sentido_invertido_avisa_recolhido_errado() {  // 04/12/2026: sentido −1 com recolhido 401 = 9 mm de curso
  TEST_ASSERT_TRUE(mec->calibrar_sentido_mover());
  TEST_ASSERT_TRUE(mec->calibrar_sentido_responder(false));
  TEST_ASSERT_NOT_NULL(strstr(mec->mensagem(), "ATENÇÃO"));
  TEST_ASSERT_NOT_NULL(strstr(mec->mensagem(), "Posicionar 3700"));
  TEST_ASSERT_FALSE(mec->calibrar_recolhido());  // ainda no passo 400: recusa
  TEST_ASSERT_NOT_NULL(strstr(mec->mensagem(), "só sobram"));
  sv->pos = 3700;
  TEST_ASSERT_TRUE_MESSAGE(mec->calibrar_recolhido(), mec->mensagem());
  TEST_ASSERT_EQUAL(3700, cfg->pos_recolhido);
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_nao_calibrado_nao_move);
  RUN_TEST(test_sequencia_completa);
  RUN_TEST(test_botao_mais_perto_que_o_calibrado);
  RUN_TEST(test_sem_botao_recolhe_e_falha);
  RUN_TEST(test_tensao_baixa_aborta_e_recolhe);
  RUN_TEST(test_temperatura_alta_aborta);
  RUN_TEST(test_leitura_ruim_isolada_nao_aborta);
  RUN_TEST(test_servo_travado_nao_vira_contato);
  RUN_TEST(test_timeout_no_posicionar);
  RUN_TEST(test_parar_so_desliga_o_torque);
  RUN_TEST(test_servo_sem_resposta);
  RUN_TEST(test_calibrar_contato);
  RUN_TEST(test_sentido_invertido);
  RUN_TEST(test_encostar_sem_calibrar_busca_no_curso);
  RUN_TEST(test_sentido_pergunta_e_resposta);
  RUN_TEST(test_jog_fora_da_faixa_recusa_sem_mover);
  RUN_TEST(test_jog_dentro_da_faixa);
  RUN_TEST(test_posicionar_e_recolhido_fora_da_faixa);
  RUN_TEST(test_teste_forca_mede_e_recolhe);
  RUN_TEST(test_teste_forca_mostra_protecao_do_servo);
  RUN_TEST(test_sentido_invertido_avisa_recolhido_errado);
  return UNITY_END();
}
