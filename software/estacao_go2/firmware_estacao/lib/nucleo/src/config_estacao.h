// Parâmetros da estação (salvos na memória do ESP32 pelo firmware). Valores padrão da especificação, seção 4.2.
#pragma once

struct ConfigEstacao {
  int servo_id = 1;              // descoberto pelo "scan"
  bool uart_trocado = false;     // true: RX = 17 e TX = 16 (corrige TX/RX invertidos sem mexer nos fios)
  int sentido = 1;               // +1 se avançar = passo crescente; -1 se decrescente ("calibrar sentido")
  int pos_recolhido = 400;       // passo do êmbolo recolhido ("calibrar recolhido")
  int pos_contato = -1;          // passo em que a ponta encosta no botão ("calibrar contato"); -1 = não calibrado
  float profundidade_mm = 3.0f;  // quanto empurrar além do contato
  int limite_torque = 400;       // 0–1000. 40% ≈ 49 N na ponta (25% ficou fraco na bancada, 02/12/2026). Travado
                                 // puxa ~1,1 A do nobreak de 1 A: a tensão é vigiada (aborta abaixo de 10,5 V)
  int aceleracao = 50;           // unidade do servo
  int vel_rapida = 1500;         // passos/s
  int vel_lenta = 300;           // passos/s (aproximação do botão e toques: devagar para sentir o contato)
  int vel_manual = 1000;         // passos/s (~37 mm/s) para jog e posicionar
  int limiar_carga = -1;         // carga (0–1000) que caracteriza "encostou"; -1 = não calibrado
  int toque_curto_ms = 300;
  int intervalo_ms = 400;
  int toque_longo_ms = 3500;     // manual da bateria Go2: "more than 3 seconds" (o do robô diz 2 s)
  float tensao_minima_v = 10.5f;
  int temp_maxima_c = 60;

  bool calibrado() const { return pos_contato >= 0 && limiar_carga > 0; }
};
