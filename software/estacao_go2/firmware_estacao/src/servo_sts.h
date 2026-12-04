// Servo STS3215 pela placa Waveshare Bus Servo Adapter (A), em Serial2 a 1 Mbps. Acesso ao barramento
// protegido por mutex (a tarefa do mecanismo e o servidor web leem o servo ao mesmo tempo).
#pragma once
#include <Arduino.h>

#include "mecanismo.h"
#include "protocolo.h"

class ServoSTS : public IServo {
 public:
  void iniciar(HardwareSerial& serial, int rx, int tx, uint8_t id);
  void usar_id(uint8_t id) { id_ = id; }
  uint8_t id() const { return id_; }

  bool ping(uint8_t id);
  int scan(uint8_t* achados, int maximo);  // PING nos IDs 0–253
  bool mudar_id(uint8_t novo);             // destrava a EEPROM, grava o ID, trava de novo
  bool torque_ligado(bool& ligado);
  bool modo(uint8_t& m);
  bool ler_bloco(uint8_t endereco, uint8_t n, uint8_t* saida) { return ler_regs(endereco, n, saida); }  // diagnóstico

  bool torque(bool ligado) override;
  bool limite_torque(int valor) override;
  bool ir_para(int passo, int velocidade, int aceleracao) override;
  bool ler(LeituraServo& l) override;
  uint32_t leituras_ruins() const { return leituras_ruins_; }
  uint32_t falhas_comunicacao() const { return falhas_com_; }

 private:
  bool transacao(uint8_t id, uint8_t instr, const uint8_t* params, uint8_t n, sts::Resposta* r);
  bool escrever(uint8_t endereco, const uint8_t* dados, uint8_t n, uint8_t id);
  bool ler_regs(uint8_t endereco, uint8_t n, uint8_t* saida);

  HardwareSerial* s_ = nullptr;
  uint8_t id_ = 1;
  SemaphoreHandle_t mutex_ = nullptr;
  volatile uint32_t leituras_ruins_ = 0, falhas_com_ = 0;
};
