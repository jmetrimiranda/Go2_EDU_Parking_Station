// Lógica do mecanismo (sequência liga/desliga, encostar, calibrações), sem Arduino.
// O servo e o relógio entram por interfaces: no ESP32 são reais; nos testes do PC são simulados.
// Todas as operações são BLOQUEANTES e devem rodar numa tarefa separada; `cancelar` (PARAR) é conferido
// a cada 20 ms. Regras de segurança (especificação, seção 6): nunca move ao iniciar; torque limitado e
// desligado em repouso; toda falha recolhe o êmbolo antes de parar, exceto o PARAR (só desliga o torque).
#pragma once
#include <stdint.h>

#include "config_estacao.h"

struct LeituraServo {
  int pos = 0;          // 0–4095
  int carga = 0;        // −1000..1000 (‰ do torque máximo)
  int corrente_mA = 0;
  float tensao_V = 0;
  int temp_C = 0;
  bool movendo = false;
};

class IServo {
 public:
  virtual ~IServo() {}
  virtual bool torque(bool ligado) = 0;
  virtual bool limite_torque(int valor) = 0;  // 0–1000
  virtual bool ir_para(int passo, int velocidade, int aceleracao) = 0;
  virtual bool ler(LeituraServo& l) = 0;
};

class IRelogio {
 public:
  virtual ~IRelogio() {}
  virtual uint32_t ms() = 0;
  virtual void esperar(uint32_t ms) = 0;
};

struct Medicoes {
  int pos_contato = -1;
  int carga_max = 0;
  int corrente_max_mA = 0;
  float tensao_min_V = 99.0f;
  int temp_max_C = 0;
  uint32_t duracao_ms = 0;
  void zerar() { *this = Medicoes(); }
};

class Mecanismo {
 public:
  typedef void (*FuncaoLog)(const char*);

  Mecanismo(IServo& servo, IRelogio& relogio, ConfigEstacao& cfg, volatile bool& cancelar, FuncaoLog log = nullptr);

  bool liga_desliga();                 // sequência completa: toque curto + toque longo
  bool encostar(int& contato);         // vai até encostar, NÃO aperta, informa o passo e recolhe
  bool teste_forca();                  // encosta, empurra FORCA_MS e mede a carga (força) e a fonte; recolhe
  bool posicionar(int passo);          // vai devagar até o passo (montagem); fica com torque
  bool jog(float mm);                  // anda mm (+ avança, − recua), devagar; fica com torque
  bool recolher();                     // vai ao recolhido e desliga o torque
  void parar();                        // desliga o torque já
  bool calibrar_recolhido();           // posição atual vira o "recolhido"
  bool calibrar_contato();             // mede a carga livre (limiar) e encosta 3 vezes (média)
  bool calibrar_sentido_mover();       // anda +2 mm em passos crescentes e espera a resposta
  bool calibrar_sentido_responder(bool avancou);

  const char* mensagem() const { return msg_; }
  const Medicoes& medicoes() const { return med_; }

 private:
  enum Fim { CHEGOU, CONTATO, TEMPO, CANCELADO, TENSAO, TEMPERATURA, FALHA_COM };

  // vigiar = false: ignora tensão/temperatura (usado só para recolher depois de uma falha)
  Fim mover(int alvo, int vel, bool detectar, int& pos_final, bool vigiar = true);
  Fim segurar(int alvo, uint32_t duracao_ms, bool contar_do_contato);
  bool preparar();
  int alvo_mm(int base, float mm) const;
  bool tratar(Fim f, const char* etapa);          // falha: recolhe (exceto no PARAR) e desliga o torque
  bool recolher_e_falhar(const char* motivo);
  bool achar_contato(int& contato);               // passos 3–4 da sequência (rápido até −5 mm, lento até +8 mm)
  void anotar(const LeituraServo& l);
  void falar(const char* fmt, ...);
  float curso_frente_mm(int passo) const;  // quanto dá para avançar a partir do passo (faixa segura)
  static const char* nome(Fim f);

  IServo& servo_;
  IRelogio& relogio_;
  ConfigEstacao& cfg_;
  volatile bool& cancelar_;
  FuncaoLog log_;
  Medicoes med_;
  char msg_[320];
  int pos_antes_sentido_ = -1;
  LeituraServo ult_;  // última leitura válida (vai na mensagem de erro)
};
