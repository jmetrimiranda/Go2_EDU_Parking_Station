#include "mecanismo.h"

#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>

#include "protocolo.h"

namespace {
const uint32_t PASSO_MS = 20;            // período de leitura do servo
const uint32_t IGNORAR_INICIO_MS = 200;  // ignora o pico de carga da aceleração
const uint32_t PARADO_MS = 400;          // sem andar por isso, com o alvo adiante = encostou (ou travou)
const int TOL_CHEGOU = 6;                // passos (~0,2 mm)
const float BUSCA_MAX_MM = 125.0f;       // curso útil é 121 mm
const int MARGEM_LIMIAR = 100;           // limiar = maior carga livre + 10%
const int LIMIAR_MIN = 120;
const float ESPALHAMENTO_MAX_MM = 2.0f;  // as 3 encostadas da calibração têm de cair dentro disso
const float ANTES_MAX_MM = 15.0f;         // encostar mais cedo que isso (vs. o calibrado) = erro, não contato
const uint32_t ESPERA_CONTATO_MS = 1500; // no toque: tempo máximo esperando a ponta encostar de novo
const uint32_t FORCA_MS = 3500;          // teste de força: tanto quanto o toque longo
const int SEGUIDAS_PARA_ABORTAR = 3;     // tensão baixa / temperatura alta só valem se repetirem (filtra leitura ruim)

// Faixa segura de passos. Perto de 0/4095 o servo passa pela "virada" da volta (e o offset de fábrica
// desloca essa virada): em 02/12/2026 um jog com alvo cortado em 4095 seguiu girando e estourou o tempo.
// O curso útil (recolhido ~400 + 121 mm ≈ 3700) cabe com folga.
const int PASSO_MIN = mecanica::PASSO_MIN;
const int PASSO_MAX = mecanica::PASSO_MAX;

int limitar(int v, int a, int b) { return v < a ? a : (v > b ? b : v); }
bool na_faixa(int p) { return p >= PASSO_MIN && p <= PASSO_MAX; }
const float CURSO_MIN_MM = 60.0f;  // recolhido que deixa menos que isso para a frente não serve
}  // namespace

Mecanismo::Mecanismo(IServo& servo, IRelogio& relogio, ConfigEstacao& cfg, volatile bool& cancelar, FuncaoLog log)
    : servo_(servo), relogio_(relogio), cfg_(cfg), cancelar_(cancelar), log_(log) {
  msg_[0] = 0;
}

void Mecanismo::falar(const char* fmt, ...) {
  va_list ap;
  va_start(ap, fmt);
  vsnprintf(msg_, sizeof msg_, fmt, ap);
  va_end(ap);
  if (log_) log_(msg_);
}

const char* Mecanismo::nome(Fim f) {
  switch (f) {
    case CHEGOU: return "chegou";
    case CONTATO: return "encostou";
    case TEMPO: return "tempo esgotado (watchdog)";
    case CANCELADO: return "cancelado pelo parar";
    case TENSAO: return "tensão baixa";
    case TEMPERATURA: return "temperatura alta";
    default: return "sem resposta do servo";
  }
}

int Mecanismo::alvo_mm(int base, float mm) const {
  return limitar(base + cfg_.sentido * mecanica::mm_para_passos(mm), PASSO_MIN, PASSO_MAX);
}

bool Mecanismo::preparar() {
  if (!servo_.limite_torque(cfg_.limite_torque)) {
    falar("sem resposta do servo (limite de torque): confira o scan, os fios TX/RX e os 12 V");
    return false;
  }
  if (!servo_.torque(true)) {
    falar("sem resposta do servo (ligar o torque)");
    return false;
  }
  return true;
}

void Mecanismo::anotar(const LeituraServo& l) {
  int c = abs(l.carga);
  if (c > med_.carga_max) med_.carga_max = c;
  if (l.corrente_mA > med_.corrente_max_mA) med_.corrente_max_mA = l.corrente_mA;
  if (l.tensao_V > 0.5f && l.tensao_V < med_.tensao_min_V) med_.tensao_min_V = l.tensao_V;
  if (l.temp_C > med_.temp_max_C) med_.temp_max_C = l.temp_C;
}

Mecanismo::Fim Mecanismo::mover(int alvo, int vel, bool detectar, int& pos_final, bool vigiar) {
  LeituraServo l;
  int pos0 = -1;
  if (servo_.ler(l)) {
    pos0 = l.pos;
    pos_final = l.pos;
  }
  int dist = pos0 >= 0 ? abs(alvo - pos0) : 4096;
  uint32_t limite = (uint32_t)(1500.0f * dist / (vel > 0 ? vel : 1)) + 1500;  // watchdog: 1,5 × o tempo previsto + 1,5 s
  if (!servo_.ir_para(alvo, vel, cfg_.aceleracao)) return FALHA_COM;
  uint32_t t0 = relogio_.ms(), t_ref = t0;
  int pos_ref = pos0, falhas = 0, perto = 0, n_baixa = 0, n_quente = 0;
  while (true) {
    relogio_.esperar(PASSO_MS);
    uint32_t agora = relogio_.ms();
    if (cancelar_) return CANCELADO;
    if (!servo_.ler(l)) {
      if (++falhas > 5) return FALHA_COM;
      continue;
    }
    falhas = 0;
    anotar(l);
    ult_ = l;
    pos_final = l.pos;
    n_baixa = (vigiar && l.tensao_V > 0.5f && l.tensao_V < cfg_.tensao_minima_v) ? n_baixa + 1 : 0;
    n_quente = (vigiar && l.temp_C > cfg_.temp_maxima_c) ? n_quente + 1 : 0;
    if (n_baixa >= SEGUIDAS_PARA_ABORTAR) return TENSAO;
    if (n_quente >= SEGUIDAS_PARA_ABORTAR) return TEMPERATURA;
    if (abs(alvo - l.pos) <= TOL_CHEGOU) {
      if (++perto >= 2 || !l.movendo) return CHEGOU;
    } else {
      perto = 0;
    }
    if (detectar && agora - t0 > IGNORAR_INICIO_MS) {
      if (cfg_.limiar_carga > 0 && abs(l.carga) >= cfg_.limiar_carga) return CONTATO;
      if (abs(l.pos - pos_ref) >= 3) {
        pos_ref = l.pos;
        t_ref = agora;
      } else if (agora - t_ref > PARADO_MS) {
        return CONTATO;
      }
    }
    if (agora - t0 > limite) return TEMPO;
  }
}

Mecanismo::Fim Mecanismo::segurar(int alvo, uint32_t duracao_ms, bool contar_do_contato) {
  // contar_do_contato: o tempo do toque só começa quando a ponta encosta (carga ≥ limiar); se não sentir
  // carga em ESPERA_CONTATO_MS, começa a contar assim mesmo.
  if (!servo_.ir_para(alvo, cfg_.vel_lenta, cfg_.aceleracao)) return FALHA_COM;
  uint32_t t0 = relogio_.ms(), t_ini = contar_do_contato ? 0 : t0;
  bool comecou = !contar_do_contato;
  LeituraServo l;
  int falhas = 0, n_baixa = 0, n_quente = 0;
  while (true) {
    relogio_.esperar(PASSO_MS);
    uint32_t agora = relogio_.ms();
    if (cancelar_) return CANCELADO;
    if (!servo_.ler(l)) {
      if (++falhas > 5) return FALHA_COM;
      continue;
    }
    falhas = 0;
    anotar(l);
    ult_ = l;
    n_baixa = (l.tensao_V > 0.5f && l.tensao_V < cfg_.tensao_minima_v) ? n_baixa + 1 : 0;
    n_quente = (l.temp_C > cfg_.temp_maxima_c) ? n_quente + 1 : 0;
    if (n_baixa >= SEGUIDAS_PARA_ABORTAR) return TENSAO;
    if (n_quente >= SEGUIDAS_PARA_ABORTAR) return TEMPERATURA;
    if (!comecou && ((cfg_.limiar_carga > 0 && abs(l.carga) >= cfg_.limiar_carga) || agora - t0 > ESPERA_CONTATO_MS)) {
      comecou = true;
      t_ini = agora;
    }
    if (comecou && agora - t_ini >= duracao_ms) return CHEGOU;
  }
}

bool Mecanismo::tratar(Fim f, const char* etapa) {
  if (f == CANCELADO) {  // PARAR: só desliga o torque, não recolhe
    servo_.torque(false);
    falar("PARADO pelo comando parar (%s): torque desligado", etapa);
    return false;
  }
  LeituraServo q = ult_;  // leitura que causou a falha (diagnóstico)
  int p = -1;
  Fim r = mover(cfg_.pos_recolhido, cfg_.vel_rapida, false, p, false);  // recolhe mesmo com tensão baixa
  servo_.torque(false);
  falar("ERRO em %s: %s [passo %d, carga %d, %.1f V, %d °C]; %s", etapa, nome(f), q.pos, q.carga, q.tensao_V, q.temp_C,
        r == CHEGOU ? "êmbolo recolhido" : "NÃO conseguiu recolher");
  return false;
}

bool Mecanismo::recolher_e_falhar(const char* motivo) {
  int p = -1;
  Fim r = mover(cfg_.pos_recolhido, cfg_.vel_rapida, false, p, false);
  servo_.torque(false);
  falar("ERRO: %s; %s", motivo, r == CHEGOU ? "êmbolo recolhido" : "NÃO conseguiu recolher");
  return false;
}

bool Mecanismo::achar_contato(int& contato) {
  int pos = -1;
  Fim f;
  contato = -1;
  if (cfg_.pos_contato >= 0) {
    f = mover(alvo_mm(cfg_.pos_contato, -5.0f), cfg_.vel_rapida, true, pos);
    if (f == CONTATO) {
      float antes_mm = mecanica::passos_para_mm(abs(cfg_.pos_contato - pos));
      if (antes_mm > ANTES_MAX_MM) {  // longe demais do contato calibrado: êmbolo travado ou algo no caminho
        char m[96];
        snprintf(m, sizeof m, "encostou ou travou %.1f mm antes do contato calibrado", antes_mm);
        return recolher_e_falhar(m);
      }
      contato = pos;
      if (log_) log_("aviso: encostou antes do esperado (o robô pode estar mais perto)");
      return true;
    }
    if (f != CHEGOU) return tratar(f, "aproximação rápida");
    f = mover(alvo_mm(cfg_.pos_contato, 8.0f), cfg_.vel_lenta, true, pos);
    if (f == CONTATO) {
      contato = pos;
      return true;
    }
    if (f == CHEGOU) return recolher_e_falhar("não encontrou o botão (até 8 mm além do contato calibrado)");
    return tratar(f, "aproximação lenta");
  }
  f = mover(alvo_mm(cfg_.pos_recolhido, BUSCA_MAX_MM), cfg_.vel_lenta, true, pos);
  if (f == CONTATO) {
    contato = pos;
    return true;
  }
  if (f == CHEGOU) return recolher_e_falhar("não encostou em nada no curso inteiro");
  return tratar(f, "busca do contato");
}

bool Mecanismo::liga_desliga() {
  med_.zerar();
  uint32_t t0 = relogio_.ms();
  if (!cfg_.calibrado()) {
    falar("não calibrado: rode 'calibrar contato' antes");
    return false;
  }
  if (!preparar()) return false;
  int contato = -1, pos = -1;
  if (!achar_contato(contato)) return false;
  med_.pos_contato = contato;
  for (int k = 0; k < 2; k++) {  // toque curto e, logo depois, toque longo
    uint32_t dur = k == 0 ? (uint32_t)cfg_.toque_curto_ms : (uint32_t)cfg_.toque_longo_ms;
    Fim f = segurar(alvo_mm(contato, cfg_.profundidade_mm), dur, true);
    if (f != CHEGOU) return tratar(f, k == 0 ? "toque curto" : "toque longo");
    f = mover(alvo_mm(contato, -2.0f), cfg_.vel_lenta, false, pos);
    if (f != CHEGOU) return tratar(f, "soltar o botão");
    if (k == 0) {
      f = segurar(alvo_mm(contato, -2.0f), (uint32_t)cfg_.intervalo_ms, false);
      if (f != CHEGOU) return tratar(f, "intervalo entre os toques");
    }
  }
  Fim f = mover(cfg_.pos_recolhido, cfg_.vel_rapida, false, pos);
  if (f != CHEGOU) return tratar(f, "recolher no fim");
  servo_.torque(false);
  med_.duracao_ms = relogio_.ms() - t0;
  falar("OK: contato no passo %d (%.1f mm do recolhido); carga máx %d; corrente máx %d mA; tensão mín %.1f V; %lu ms",
        contato, mecanica::passos_para_mm(abs(contato - cfg_.pos_recolhido)), med_.carga_max, med_.corrente_max_mA,
        med_.tensao_min_V, (unsigned long)med_.duracao_ms);
  return true;
}

bool Mecanismo::encostar(int& contato) {
  med_.zerar();
  if (!preparar()) return false;
  if (!achar_contato(contato)) return false;
  med_.pos_contato = contato;
  int carga_contato = med_.carga_max, pos = -1;
  Fim f = mover(cfg_.pos_recolhido, cfg_.vel_rapida, false, pos);
  if (f != CHEGOU) return tratar(f, "recolher");
  servo_.torque(false);
  falar("encostou no passo %d (%.1f mm do recolhido); carga no contato %d", contato,
        mecanica::passos_para_mm(abs(contato - cfg_.pos_recolhido)), carga_contato);
  return true;
}

bool Mecanismo::teste_forca() {
  // Encosta no que estiver na frente (busca no curso inteiro, sem depender da calibração), empurra
  // profundidade_mm além do contato por FORCA_MS e mede. A carga do servo (‰ do torque máximo) vira força pela
  // especificação (30 kg·cm, raio 24 mm). O servo tem proteção própria: acima de 80% por 2 s ele cai para 20%.
  med_.zerar();
  if (!preparar()) return false;
  int contato = -1, pos = -1;
  int guarda = cfg_.pos_contato;
  cfg_.pos_contato = -1;
  bool achou = achar_contato(contato);
  cfg_.pos_contato = guarda;
  if (!achou) return false;
  med_.zerar();  // daqui em diante: só o empurrão
  med_.pos_contato = contato;
  Fim f = segurar(alvo_mm(contato, cfg_.profundidade_mm), FORCA_MS, false);
  int carga_fim = abs(ult_.carga);
  if (f != CHEGOU) return tratar(f, "teste de força");
  f = mover(cfg_.pos_recolhido, cfg_.vel_rapida, false, pos);
  if (f != CHEGOU) return tratar(f, "recolher");
  servo_.torque(false);
  bool caiu = carga_fim * 2 < med_.carga_max;
  falar("força: máx %d‰ do torque (≈ %.0f N), no fim %d‰ (≈ %.0f N)%s; corrente máx %d mA; tensão mín %.1f V; "
        "limite %d‰; contato no passo %d",
        med_.carga_max, med_.carga_max / 1000.0f * mecanica::FORCA_MAX_N, carga_fim,
        carga_fim / 1000.0f * mecanica::FORCA_MAX_N,
        caiu ? " — CAIU: proteção do servo (>80% por 2 s) ou fonte fraca" : "", med_.corrente_max_mA,
        med_.tensao_min_V, cfg_.limite_torque, contato);
  return true;
}

bool Mecanismo::posicionar(int passo) {
  if (!na_faixa(passo)) {
    falar("passo fora da faixa segura %d–%d", PASSO_MIN, PASSO_MAX);
    return false;
  }
  if (!preparar()) return false;
  int pos = -1;
  Fim f = mover(passo, cfg_.vel_manual, false, pos);
  if (f != CHEGOU) return tratar(f, "posicionar");
  falar("no passo %d (torque ligado; 'parar' solta)", pos);
  return true;
}

bool Mecanismo::jog(float mm) {
  LeituraServo l;
  if (!servo_.ler(l)) {
    falar("sem leitura do servo");
    return false;
  }
  int alvo = l.pos + cfg_.sentido * mecanica::mm_para_passos(mm), pos = -1;
  if (!na_faixa(alvo)) {
    falar("jog recusado: o alvo (passo %d) sai da faixa segura %d–%d; está no passo %d", alvo, PASSO_MIN, PASSO_MAX,
          l.pos);
    return false;
  }
  if (!preparar()) return false;
  Fim f = mover(alvo, cfg_.vel_manual, false, pos);
  if (f != CHEGOU) return tratar(f, "jog");
  falar("andou %.1f mm: agora no passo %d (torque ligado)", mm, pos);
  return true;
}

bool Mecanismo::recolher() {
  if (!preparar()) return false;
  int pos = -1;
  Fim f = mover(cfg_.pos_recolhido, cfg_.vel_rapida, false, pos);
  if (f != CHEGOU) return tratar(f, "recolher");
  servo_.torque(false);
  falar("recolhido (passo %d); torque desligado", pos);
  return true;
}

void Mecanismo::parar() {
  servo_.torque(false);
  falar("torque desligado (parar)");
}

bool Mecanismo::calibrar_recolhido() {
  LeituraServo l;
  if (!servo_.ler(l)) {
    falar("sem leitura do servo");
    return false;
  }
  if (!na_faixa(l.pos)) {
    falar("recolhido recusado: passo %d fora da faixa segura %d–%d (gire o horn no servo e monte de novo)", l.pos,
          PASSO_MIN, PASSO_MAX);
    return false;
  }
  float frente = curso_frente_mm(l.pos);
  if (frente < CURSO_MIN_MM) {
    falar("recolhido recusado: do passo %d só sobram %.0f mm para a frente (sentido %+d). Com a cremalheira FORA do "
          "pinhão, Posicionar %d e repita",
          l.pos, frente, cfg_.sentido, cfg_.sentido > 0 ? 400 : 3700);
    return false;
  }
  cfg_.pos_recolhido = l.pos;
  falar("recolhido = passo %d (%.0f mm de curso para a frente)", l.pos, frente);
  return true;
}

float Mecanismo::curso_frente_mm(int passo) const {
  int r = cfg_.sentido > 0 ? PASSO_MAX - passo : passo - PASSO_MIN;
  return r > 0 ? mecanica::passos_para_mm(r) : 0.0f;
}

bool Mecanismo::calibrar_contato() {
  med_.zerar();
  if (!preparar()) return false;
  int pos = -1;
  Fim f = mover(cfg_.pos_recolhido, cfg_.vel_rapida, false, pos);
  if (f != CHEGOU) return tratar(f, "ir ao recolhido");
  med_.zerar();  // carga livre: anda 20 mm devagar, sem encostar em nada
  f = mover(alvo_mm(cfg_.pos_recolhido, 20.0f), cfg_.vel_lenta, false, pos);
  if (f != CHEGOU) return tratar(f, "medir a carga livre");
  int livre = med_.carga_max;
  int limiar = livre + MARGEM_LIMIAR;
  if (limiar < LIMIAR_MIN) limiar = LIMIAR_MIN;
  f = mover(cfg_.pos_recolhido, cfg_.vel_rapida, false, pos);
  if (f != CHEGOU) return tratar(f, "voltar ao recolhido");

  int guarda_contato = cfg_.pos_contato, guarda_limiar = cfg_.limiar_carga;
  cfg_.pos_contato = -1;  // força a busca pelo curso inteiro
  cfg_.limiar_carga = limiar;
  int c[3];
  for (int k = 0; k < 3; k++) {
    if (!encostar(c[k])) {
      cfg_.pos_contato = guarda_contato;
      cfg_.limiar_carga = guarda_limiar;
      return false;
    }
  }
  int mn = c[0], mx = c[0];
  for (int k = 1; k < 3; k++) {
    if (c[k] < mn) mn = c[k];
    if (c[k] > mx) mx = c[k];
  }
  float espalhamento = mecanica::passos_para_mm(mx - mn);
  if (espalhamento > ESPALHAMENTO_MAX_MM) {
    cfg_.pos_contato = guarda_contato;
    cfg_.limiar_carga = guarda_limiar;
    falar("contato variou %.1f mm entre as 3 encostadas (máx %.1f): confira a fixação e repita", espalhamento,
          ESPALHAMENTO_MAX_MM);
    return false;
  }
  cfg_.pos_contato = (c[0] + c[1] + c[2]) / 3;
  cfg_.limiar_carga = limiar;
  falar("calibrado: contato no passo %d (%.1f mm do recolhido; variação %.1f mm); limiar de carga %d (livre %d)%s",
        cfg_.pos_contato, mecanica::passos_para_mm(abs(cfg_.pos_contato - cfg_.pos_recolhido)), espalhamento, limiar,
        livre, limiar >= cfg_.limite_torque ? "; ATENÇÃO: limiar >= limite de torque, o contato será só por parada" : "");
  return true;
}

bool Mecanismo::calibrar_sentido_mover() {
  if (!preparar()) return false;
  LeituraServo l;
  if (!servo_.ler(l)) {
    falar("sem leitura do servo");
    return false;
  }
  pos_antes_sentido_ = l.pos;
  int pos = -1;
  Fim f = mover(limitar(l.pos + mecanica::mm_para_passos(2.0f), PASSO_MIN, PASSO_MAX), cfg_.vel_lenta, false, pos);
  if (f != CHEGOU) return tratar(f, "teste de sentido");
  falar("andou +2 mm em passos crescentes. O êmbolo AVANÇOU (saiu da torre) ou RECUOU? "
        "Responda 'calibrar sentido avancou' ou 'calibrar sentido recuou'");
  return true;
}

bool Mecanismo::calibrar_sentido_responder(bool avancou) {
  if (pos_antes_sentido_ < 0) {
    falar("rode 'calibrar sentido' primeiro");
    return false;
  }
  int novo = avancou ? 1 : -1;
  if (novo != cfg_.sentido) cfg_.pos_contato = -1;  // o contato calibrado valia para o outro sentido
  cfg_.sentido = novo;
  int pos = -1;
  if (!preparar()) return false;
  Fim f = mover(pos_antes_sentido_, cfg_.vel_lenta, false, pos);
  pos_antes_sentido_ = -1;
  if (f != CHEGOU) return tratar(f, "voltar do teste de sentido");
  servo_.torque(false);
  float frente = curso_frente_mm(cfg_.pos_recolhido);
  if (frente < CURSO_MIN_MM) {
    falar("sentido = %+d (avançar = passo %s). ATENÇÃO: o recolhido (passo %d) agora deixa só %.0f mm para a frente: "
          "com a cremalheira FORA do pinhão, Posicionar %d e 'Posição atual = recolhido'",
          cfg_.sentido, avancou ? "crescente" : "decrescente", cfg_.pos_recolhido, frente, avancou ? 400 : 3700);
  } else {
    falar("sentido = %+d (avançar = passo %s)", cfg_.sentido, avancou ? "crescente" : "decrescente");
  }
  return true;
}
