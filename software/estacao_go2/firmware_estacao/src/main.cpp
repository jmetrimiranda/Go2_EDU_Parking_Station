// Firmware da estação de liga/desliga do Go2 (especificação: pt-BR/estacao_go2/parte4_software_mecanismo).
// ESP32 DevKit + Waveshare Bus Servo Adapter (A) (jumpers em A; GPIO17 TX2 -> TX, GPIO16 RX2 -> RX) + STS3215.
//
// Segurança: ao ligar NÃO move nada (só lê e desliga o torque); um comando por vez (os outros recebem 409);
// PARAR funciona a qualquer momento (HTTP sem token, console ou durante a sequência); rotas que movem exigem X-Token
// quando EXIGIR_TOKEN = 1 (na fase de testes está 0).
// Os comandos que movem rodam numa tarefa separada; o PC acompanha por /api/status e lê /api/resultado no fim.
#include <Arduino.h>
#include <ArduinoJson.h>
#include <ArduinoOTA.h>
#include <ESPmDNS.h>
#include <WebServer.h>
#include <WiFi.h>

#if __has_include("secrets.h")
#include "secrets.h"
#else
#error "Falta include/secrets.h: copie include/secrets.example.h para include/secrets.h e preencha (Wi-Fi, token, OTA)."
#endif

#include "config_nvs.h"
#include "mecanismo.h"
#include "protocolo.h"
#include "servo_sts.h"

static const char* VERSAO = "1.0.0";
static const char* NOME_REDE = "estacao-go2";
static const int PINO_RX = 16, PINO_TX = 17;
static const uint32_t TORQUE_OCIOSO_MS = 60000;  // depois de posicionar/jog, solta o torque após 1 min parado

class RelogioArduino : public IRelogio {
 public:
  uint32_t ms() override { return millis(); }
  void esperar(uint32_t m) override { delay(m); }
};

ServoSTS servo;
RelogioArduino relogio;
ConfigEstacao cfg;
volatile bool cancelar = false;
// A WebServer do Arduino atende uma conexão por vez e espera até 5 s (HTTP_MAX_DATA_WAIT, fixo na biblioteca)
// por um pedido numa conexão aberta e calada. Chrome e celular abrem conexões "de reserva" assim, e a página ficava
// em "enviando…" (02/12/2026). Aqui a conexão calada é fechada depois de ESPERA_PEDIDO_MS.
const uint32_t ESPERA_PEDIDO_MS = 500;
class ServidorWeb : public WebServer {
 public:
  using WebServer::WebServer;
  void handleClient() override {
    if (_currentStatus == HC_WAIT_READ && !_currentClient.available() && millis() - _statusChange > ESPERA_PEDIDO_MS) {
      _currentClient.stop();
      _currentClient = WiFiClient();
      _currentStatus = HC_NONE;
    }
    WebServer::handleClient();
  }
};
ServidorWeb web(80);

// ---------------------------------------------------------------- registro (últimos 50 eventos)
struct Evento {
  uint32_t ms;
  char txt[256];
};
static Evento eventos[50];
static int ev_ini = 0, ev_n = 0;
static portMUX_TYPE mux_log = portMUX_INITIALIZER_UNLOCKED;

void registrar(const char* t) {
  portENTER_CRITICAL(&mux_log);
  int i = (ev_ini + ev_n) % 50;
  if (ev_n == 50) ev_ini = (ev_ini + 1) % 50; else ev_n++;
  eventos[i].ms = millis();
  strncpy(eventos[i].txt, t, sizeof eventos[i].txt - 1);
  eventos[i].txt[sizeof eventos[i].txt - 1] = 0;
  portEXIT_CRITICAL(&mux_log);
  Serial.printf("[%lu] %s\n", (unsigned long)millis(), t);
}

Mecanismo mec(servo, relogio, cfg, cancelar, registrar);

// ---------------------------------------------------------------- comandos (fila de 1 + tarefa do mecanismo)
enum Tipo {
  C_LIGA_DESLIGA, C_ENCOSTAR, C_POSICIONAR, C_JOG, C_RECOLHER, C_CAL_RECOLHIDO, C_CAL_CONTATO,
  C_CAL_SENTIDO, C_CAL_SENTIDO_RESP, C_SCAN, C_DEFINIR_ID, C_FORCA
};
static const char* NOMES[] = {"liga_desliga", "encostar", "posicionar", "jog", "recolher", "calibrar recolhido",
                              "calibrar contato", "calibrar sentido", "calibrar sentido (resposta)", "scan", "definir_id",
                              "teste de força"};
struct Pedido {
  Tipo tipo;
  int i;
  float f;
};

static QueueHandle_t fila;
static SemaphoreHandle_t mutex_res;
static volatile bool ocupado = false;
static volatile const char* estado = "PARADO";
static String comando_atual = "";
static uint32_t fim_ultimo_cmd = 0;
static volatile bool torque_segurando = false;

struct Resultado {
  String comando;
  bool ok = false;
  String mensagem;
  Medicoes med;
  String extra;  // JSON adicional (ex.: IDs do scan)
  uint32_t fim_ms = 0;
  uint32_t numero = 0;
} ultimo;
static String ultimo_erro = "";

static void guardar_resultado(Tipo t, bool ok, const String& msg, const String& extra) {
  xSemaphoreTake(mutex_res, portMAX_DELAY);
  ultimo.comando = NOMES[t];
  ultimo.ok = ok;
  ultimo.mensagem = msg;
  ultimo.med = mec.medicoes();
  ultimo.extra = extra;
  ultimo.fim_ms = millis();
  ultimo.numero++;
  if (!ok) ultimo_erro = msg;
  comando_atual = "";
  xSemaphoreGive(mutex_res);
}

void tarefa_mecanismo(void*) {
  Pedido p;
  for (;;) {
    if (xQueueReceive(fila, &p, portMAX_DELAY) != pdTRUE) continue;
    ocupado = true;
    cancelar = false;
    torque_segurando = false;
    xSemaphoreTake(mutex_res, portMAX_DELAY);
    comando_atual = NOMES[p.tipo];
    xSemaphoreGive(mutex_res);
    estado = (p.tipo == C_LIGA_DESLIGA || p.tipo == C_ENCOSTAR || p.tipo == C_FORCA) ? "SEQUENCIA"
             : (p.tipo >= C_CAL_RECOLHIDO && p.tipo <= C_CAL_SENTIDO_RESP) ? "CALIBRANDO" : "MOVENDO";
    String extra = "";
    bool ok = false, salvar = false;
    char msg[200] = "";
    switch (p.tipo) {
      case C_LIGA_DESLIGA: ok = mec.liga_desliga(); break;
      case C_ENCOSTAR: {
        int c = -1;
        ok = mec.encostar(c);
        extra = String("{\"contato\":") + c + "}";
        break;
      }
      case C_POSICIONAR: ok = mec.posicionar(p.i); break;
      case C_FORCA: ok = mec.teste_forca(); break;
      case C_JOG: ok = mec.jog(p.f); break;
      case C_RECOLHER: ok = mec.recolher(); break;
      case C_CAL_RECOLHIDO: ok = salvar = mec.calibrar_recolhido(); break;
      case C_CAL_CONTATO: ok = salvar = mec.calibrar_contato(); break;
      case C_CAL_SENTIDO: ok = mec.calibrar_sentido_mover(); break;
      case C_CAL_SENTIDO_RESP: ok = salvar = mec.calibrar_sentido_responder(p.i > 0); break;
      case C_SCAN: {
        uint8_t ids[16];
        int n = servo.scan(ids, 16);
        extra = "{\"ids\":[";
        String lista = "";
        for (int k = 0; k < n; k++) {
          extra += (k ? "," : "") + String(ids[k]);
          lista += (k ? ", " : "") + String(ids[k]);
        }
        extra += "]}";
        ok = n > 0;
        if (n == 1 && ids[0] != cfg.servo_id) {
          cfg.servo_id = ids[0];
          servo.usar_id(ids[0]);
          salvar = true;
        }
        snprintf(msg, sizeof msg, n ? "servo(s) encontrado(s) no(s) ID(s): %s%s" : "nenhum servo respondeu (confira 12 V, jumpers em A, TX/RX)",
                 lista.c_str(), (n == 1) ? " (passou a ser o ID usado)" : "");
        registrar(msg);
        break;
      }
      case C_DEFINIR_ID: {
        ok = servo.mudar_id((uint8_t)p.i);
        if (ok) {
          cfg.servo_id = p.i;
          salvar = true;
        }
        snprintf(msg, sizeof msg, ok ? "ID do servo agora é %d" : "falhou ao mudar o ID para %d", p.i);
        registrar(msg);
        break;
      }
    }
    if (salvar) config_salvar(cfg);
    String m = msg[0] ? String(msg) : String(mec.mensagem());
    guardar_resultado(p.tipo, ok, m, extra);
    torque_segurando = ok && (p.tipo == C_POSICIONAR || p.tipo == C_JOG || p.tipo == C_CAL_SENTIDO);
    fim_ultimo_cmd = millis();
    estado = ok ? "PARADO" : "ERRO";
    Serial.printf("FIM %s: %s — %s\n", NOMES[p.tipo], ok ? "OK" : "ERRO", m.c_str());
    ocupado = false;
  }
}

// Devolve "" se aceitou, ou o motivo da recusa.
static String enfileirar(Tipo t, int i = 0, float f = 0) {
  if (ocupado) return "ocupado: espere o comando atual terminar (ou PARAR)";
  Pedido p = {t, i, f};
  if (xQueueSend(fila, &p, 0) != pdTRUE) return "ocupado: já há um comando na fila";
  return "";
}

static void parar_ja(const char* origem) {
  cancelar = true;
  servo.torque(false);
  torque_segurando = false;
  char m[80];
  snprintf(m, sizeof m, "PARAR (%s): torque desligado", origem);
  registrar(m);
}

// ---------------------------------------------------------------- status
static void status_json(JsonObject o) {
  o["versao"] = VERSAO;
  o["estado"] = (const char*)estado;
  o["ocupado"] = (bool)ocupado;
  xSemaphoreTake(mutex_res, portMAX_DELAY);
  o["comando"] = comando_atual;
  o["ultimo_erro"] = ultimo_erro;
  o["resultado_numero"] = ultimo.numero;
  xSemaphoreGive(mutex_res);
  LeituraServo l;
  bool resp = servo.ler(l);
  o["servo_responde"] = resp;
  if (resp) {
    o["pos_passos"] = l.pos;
    o["pos_mm"] = roundf(mecanica::passos_para_mm((l.pos - cfg.pos_recolhido) * cfg.sentido) * 10) / 10.0f;
    int frente = cfg.sentido > 0 ? mecanica::PASSO_MAX - l.pos : l.pos - mecanica::PASSO_MIN;
    int tras = cfg.sentido > 0 ? l.pos - mecanica::PASSO_MIN : mecanica::PASSO_MAX - l.pos;
    o["curso_frente_mm"] = (int)mecanica::passos_para_mm(frente > 0 ? frente : 0);
    o["curso_tras_mm"] = (int)mecanica::passos_para_mm(tras > 0 ? tras : 0);
    o["carga"] = l.carga;
    o["corrente_mA"] = l.corrente_mA;
    o["tensao_V"] = l.tensao_V;
    o["temperatura_C"] = l.temp_C;
    o["movendo"] = l.movendo;
    bool tq;
    if (servo.torque_ligado(tq)) o["torque"] = tq;
  }
  o["calibrado"] = cfg.calibrado();
  o["servo_id"] = cfg.servo_id;
  o["sentido"] = cfg.sentido;
  o["pos_recolhido"] = cfg.pos_recolhido;
  o["limite_torque"] = cfg.limite_torque;
  o["pos_contato"] = cfg.pos_contato;
  o["limiar_carga"] = cfg.limiar_carga;
  o["leituras_ruins"] = servo.leituras_ruins();
  o["falhas_comunicacao"] = servo.falhas_comunicacao();
  o["wifi_rssi"] = WiFi.RSSI();
  o["ip"] = WiFi.localIP().toString();
  o["ligado_ha_s"] = millis() / 1000;
}

static void resultado_json(JsonObject o) {
  xSemaphoreTake(mutex_res, portMAX_DELAY);
  o["numero"] = ultimo.numero;
  o["comando"] = ultimo.comando;
  o["ok"] = ultimo.ok;
  o["mensagem"] = ultimo.mensagem;
  o["ha_s"] = ultimo.numero ? (millis() - ultimo.fim_ms) / 1000 : 0;
  JsonObject m = o["medicoes"].to<JsonObject>();
  m["pos_contato"] = ultimo.med.pos_contato;
  m["carga_max"] = ultimo.med.carga_max;
  m["corrente_max_mA"] = ultimo.med.corrente_max_mA;
  m["tensao_min_V"] = ultimo.med.tensao_min_V < 90 ? ultimo.med.tensao_min_V : 0;
  m["temp_max_C"] = ultimo.med.temp_max_C;
  m["duracao_ms"] = ultimo.med.duracao_ms;
  if (ultimo.extra.length()) {
    JsonDocument e;
    if (!deserializeJson(e, ultimo.extra)) o["extra"] = e;
  }
  xSemaphoreGive(mutex_res);
}

// Registradores do servo (diagnóstico): EEPROM 0–39 e RAM 40–70, valores brutos por endereço.
static bool registros_json(JsonObject o) {
  uint8_t r[71];
  if (!servo.ler_bloco(0, 32, r) || !servo.ler_bloco(32, 32, r + 32) || !servo.ler_bloco(64, 7, r + 64)) return false;
  JsonObject raw = o["bruto"].to<JsonObject>();
  for (int k = 0; k < 71; k++) raw[String(k)] = r[k];
  auto u16 = [&](int a) { return (int)(r[a] | (r[a + 1] << 8)); };
  JsonObject d = o["decodificado"].to<JsonObject>();
  d["versao_firmware"] = String(r[0]) + "." + String(r[1]);
  d["id"] = r[5];
  d["baud_codigo"] = r[6];
  d["angulo_min"] = u16(9);
  d["angulo_max"] = u16(11);
  d["temp_max_servo_C"] = r[13];
  d["tensao_max_V"] = r[14] / 10.0f;
  d["tensao_min_V"] = r[15] / 10.0f;
  d["torque_max_eeprom"] = u16(16);
  d["protecoes_ligadas"] = r[19];
  d["protecoes_led"] = r[20];
  d["offset"] = u16(31);
  d["modo"] = r[33];
  d["torque_ligado"] = r[40];
  d["limite_torque_ram"] = u16(48);
  d["trava_eeprom"] = r[55];
  d["posicao"] = u16(56) & 0x0FFF;
  d["carga"] = sts::sinal_magnitude(u16(60), 10);
  d["tensao_V"] = r[62] / 10.0f;
  d["temperatura_C"] = r[63];
  int st = r[65];
  d["status_bits"] = st;
  JsonArray e = d["erros_do_servo"].to<JsonArray>();
  const char* nomes[] = {"tensão", "sensor", "temperatura", "corrente", "ângulo", "sobrecarga"};
  for (int b = 0; b < 6; b++)
    if (st & (1 << b)) e.add(nomes[b]);
  d["movendo"] = r[66];
  d["corrente_bruta"] = u16(69);
  return true;
}

// ---------------------------------------------------------------- HTTP
static void enviar(int codigo, JsonDocument& d) {
  String s;
  serializeJson(d, s);
  web.send(codigo, "application/json", s);
}
static void enviar_msg(int codigo, const String& chave, const String& texto) {
  JsonDocument d;
  d[chave] = texto;
  enviar(codigo, d);
}
// EXIGIR_TOKEN 0: fase de testes na bancada (pedido do usuário, 02/12/2026) — qualquer um na rede move a estação.
// VOLTAR PARA 1 antes de levar para o local definitivo.
#ifndef EXIGIR_TOKEN
#define EXIGIR_TOKEN 0
#endif
#if EXIGIR_TOKEN
#define CAMPO_TOKEN \
  "<fieldset><legend>Token (está no secrets.h; fica salvo neste navegador)</legend>" \
  "<input id=\"tok\" type=\"password\" size=\"26\" oninput=\"localStorage.tok=this.value\"></fieldset>"
#else
#define CAMPO_TOKEN ""
#endif

static bool token_ok() {
  if (!EXIGIR_TOKEN || web.header("X-Token") == TOKEN_API) return true;
  enviar_msg(401, "erro", "token inválido (cabeçalho X-Token)");
  return false;
}
static bool corpo(JsonDocument& d) {
  if (!web.hasArg("plain") || web.arg("plain").length() == 0) return true;  // corpo vazio = {}
  if (deserializeJson(d, web.arg("plain"))) {
    enviar_msg(400, "erro", "JSON inválido");
    return false;
  }
  return true;
}
static void aceitar(Tipo t, int i = 0, float f = 0) {
  uint32_t antes = ultimo.numero;  // lido ANTES de enfileirar: a página espera o número mudar
  String r = enfileirar(t, i, f);
  if (r.length()) {
    enviar_msg(409, "erro", r);
    return;
  }
  JsonDocument d;
  d["aceito"] = true;
  d["comando"] = NOMES[t];
  d["resultado_anterior"] = antes;
  d["acompanhe"] = "/api/status (ocupado) e depois /api/resultado";
  enviar(202, d);
}

static const char PAGINA[] PROGMEM = R"HTML(<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Estação Go2</title>
<style>body{font-family:sans-serif;margin:12px;max-width:760px}pre{background:#f3f3f3;padding:8px;font-size:12px;white-space:pre-wrap}
button{font-size:16px;padding:10px 14px;margin:3px;border-radius:8px;border:1px solid #888;background:#eef}
#parar{font-size:24px;padding:16px 30px;background:#c0392b;color:#fff;border:0;width:100%}
fieldset{margin:8px 0;border-radius:8px}#msg{font-weight:bold;padding:6px}input{font-size:16px;padding:6px}</style></head>
<body><h2>Estação de liga/desliga do Go2</h2>
<button id="parar" onclick="post('/api/parar')">⛔ PARAR (solta o torque)</button>
<div id="msg"></div>
)HTML" CAMPO_TOKEN R"HTML(
<fieldset><legend>Testes da bancada</legend>
<button onclick="post('/api/scan')">Scan (achar o servo)</button>
<input id="passo" type="number" value="400" style="width:80px"><button onclick="post('/api/posicionar',{passo:+passo.value})">Posicionar no passo</button><br>
Jog: <button onclick="jog(-5)">−5 mm</button><button onclick="jog(5)">+5 mm</button> &nbsp; <select id="jmm" style="font-size:16px;padding:6px"><option value="10">10 mm</option><option value="20" selected>20 mm</option><option value="30">30 mm</option><option value="40">40 mm</option><option value="50">50 mm</option><option value="60">60 mm</option><option value="70">70 mm</option><option value="80">80 mm</option><option value="90">90 mm</option><option value="100">100 mm</option><option value="110">110 mm</option><option value="120">120 mm</option><option value="130">130 mm</option></select><button onclick="jog(+jmm.value)">▶ Avançar</button><button onclick="jog(-jmm.value)">◀ Recuar</button><br><span id="curso" style="color:#555"></span><br>
<button onclick="post('/api/recolher')">Recolher</button>
<button onclick="post('/api/encostar')">Encostar (para ao tocar)</button>
<button onclick="if(confirm('Empurrar o que estiver na frente por 3,5 s com o torque atual?'))post('/api/forca')">Teste de força (empurra 3,5 s)</button><br>
Torque: <input id="torq" type="number" min="5" max="100" step="5" style="width:70px"> %
<button onclick="torque()">Aplicar torque</button> <span id="torqv"></span></fieldset>
<fieldset><legend>Calibração</legend>
<button onclick="post('/api/calibrar/recolhido')">Posição atual = recolhido</button>
<button onclick="post('/api/calibrar/sentido')">Testar sentido (+2 mm)</button>
<button onclick="post('/api/calibrar/sentido',{resposta:'avancou'})">… avançou</button>
<button onclick="post('/api/calibrar/sentido',{resposta:'recuou'})">… recuou</button>
<button onclick="post('/api/calibrar/contato')">Calibrar contato (3 encostadas)</button></fieldset>
<fieldset><legend>Robô</legend><button onclick="if(confirm('Apertar o botão da bateria (toque curto + longo)?'))post('/api/sequencia/liga_desliga')">Liga / desliga (aperta o botão)</button></fieldset>
<h3>Último resultado</h3><pre id="r">...</pre><h3>Status</h3><pre id="s">...</pre>
<script>const tok=document.getElementById('tok')||{value:''};tok.value=localStorage.tok||'';
function jog(mm){post('/api/jog',{mm:mm})}
async function torque(){const v=Math.round(+torq.value*10);try{const r=await fetch('/api/config',{method:'POST',headers:{'X-Token':tok.value,'Content-Type':'application/json'},body:JSON.stringify({limite_torque:v})});const j=await r.json();
msg.textContent=r.ok?('✔ torque = '+j.limite_torque/10+'% (≈ '+Math.round(j.limite_torque*0.1225)+' N na ponta)'):('✖ '+(j.erro||JSON.stringify(j)));msg.style.color=r.ok?'#1f8a4c':'#c0392b';a()}catch(e){msg.textContent='sem resposta do ESP32';msg.style.color='#c0392b'}}
let torqIni=false;
async function post(u,b){msg.textContent='enviando…';msg.style.color='#555';try{const r=await fetch(u,{method:'POST',signal:AbortSignal.timeout(8000),headers:{'X-Token':tok.value,'Content-Type':'application/json'},body:JSON.stringify(b||{})});
const j=await r.json();if(r.status==202){esperando=j.resultado_anterior;msg.textContent='executando: '+j.comando+'…';msg.style.color='#555';a()}else{msg.textContent=(j.erro||j.mensagem||JSON.stringify(j));msg.style.color=r.ok?'#1f8a4c':'#c0392b'}}catch(e){msg.textContent='sem resposta do ESP32 (tente de novo)';msg.style.color='#c0392b'}}
let lendo=false,ocup=false,esperando=false;
async function a(){if(lendo)return;lendo=true;try{const s=await (await fetch('/api/status',{signal:AbortSignal.timeout(4000)})).json();const r=await (await fetch('/api/resultado',{signal:AbortSignal.timeout(4000)})).json();
ocup=s.ocupado;if(!torqIni&&s.limite_torque){torq.value=s.limite_torque/10;torqIni=true}torqv.textContent='(agora: '+s.limite_torque/10+'%)';if(s.curso_frente_mm!==undefined)curso.textContent='curso que resta: '+s.curso_frente_mm+' mm para a frente, '+s.curso_tras_mm+' mm para trás (posição '+s.pos_mm+' mm do recolhido)';document.getElementById('s').textContent=JSON.stringify(s,null,1);document.getElementById('r').textContent=(r.ok?'OK: ':'ERRO: ')+r.comando+' — '+r.mensagem;
if(esperando!==false&&r.numero!=esperando&&!s.ocupado){esperando=false;msg.textContent=(r.ok?'✔ ':'✖ ')+r.mensagem;msg.style.color=r.ok?'#1f8a4c':'#c0392b'}}catch(e){}lendo=false}
async function ciclo(){await a();setTimeout(ciclo,(ocup||esperando!==false)?300:1500)}ciclo()</script></body></html>)HTML";

static void rotas() {
  const char* cabecalhos[] = {"X-Token"};
  web.collectHeaders(cabecalhos, 1);
  web.on("/", HTTP_GET, [] { web.send_P(200, "text/html; charset=utf-8", PAGINA); });
  web.on("/api/status", HTTP_GET, [] {
    JsonDocument d;
    status_json(d.to<JsonObject>());
    enviar(200, d);
  });
  web.on("/api/resultado", HTTP_GET, [] {
    JsonDocument d;
    resultado_json(d.to<JsonObject>());
    enviar(200, d);
  });
  web.on("/api/registros", HTTP_GET, [] {
    JsonDocument d;
    if (!registros_json(d.to<JsonObject>())) return enviar_msg(503, "erro", "sem resposta do servo");
    enviar(200, d);
  });
  web.on("/api/log", HTTP_GET, [] {
    JsonDocument d;
    JsonArray a = d.to<JsonArray>();
    portENTER_CRITICAL(&mux_log);
    int n = ev_n, ini = ev_ini;
    portEXIT_CRITICAL(&mux_log);
    for (int k = 0; k < n; k++) {
      const Evento& e = eventos[(ini + k) % 50];
      JsonObject o = a.add<JsonObject>();
      o["s"] = e.ms / 1000.0f;
      o["txt"] = e.txt;
    }
    enviar(200, d);
  });
  web.on("/api/config", HTTP_GET, [] {
    JsonDocument d;
    config_para_json(cfg, d.to<JsonObject>());
    enviar(200, d);
  });
  web.on("/api/config", HTTP_POST, [] {
    if (!token_ok()) return;
    if (ocupado) return enviar_msg(409, "erro", "ocupado");
    JsonDocument d;
    if (!corpo(d)) return;
    String erro = config_aplicar_json(cfg, d.as<JsonObjectConst>());
    if (erro.length()) return enviar_msg(400, "erro", erro);
    config_salvar(cfg);
    servo.usar_id((uint8_t)cfg.servo_id);
    JsonDocument r;
    config_para_json(cfg, r.to<JsonObject>());
    enviar(200, r);
  });
  web.on("/api/parar", HTTP_POST, [] {  // sem token: parar tem de ser fácil
    parar_ja("HTTP");
    enviar_msg(200, "mensagem", "torque desligado");
  });
  web.on("/api/sequencia/liga_desliga", HTTP_POST, [] { if (token_ok()) aceitar(C_LIGA_DESLIGA); });
  web.on("/api/encostar", HTTP_POST, [] { if (token_ok()) aceitar(C_ENCOSTAR); });
  web.on("/api/forca", HTTP_POST, [] { if (token_ok()) aceitar(C_FORCA); });
  web.on("/api/recolher", HTTP_POST, [] { if (token_ok()) aceitar(C_RECOLHER); });
  web.on("/api/posicionar", HTTP_POST, [] {
    if (!token_ok()) return;
    JsonDocument d;
    if (!corpo(d)) return;
    if (!d["passo"].is<int>()) return enviar_msg(400, "erro", "informe {\"passo\": N}");
    aceitar(C_POSICIONAR, d["passo"].as<int>());
  });
  web.on("/api/jog", HTTP_POST, [] {
    if (!token_ok()) return;
    JsonDocument d;
    if (!corpo(d)) return;
    float mm = d["mm"] | 0.0f;
    if (mm == 0 || fabsf(mm) > 130) return enviar_msg(400, "erro", "informe {\"mm\": valor} entre -130 e 130");
    aceitar(C_JOG, 0, mm);
  });
  web.on("/api/calibrar/recolhido", HTTP_POST, [] { if (token_ok()) aceitar(C_CAL_RECOLHIDO); });
  web.on("/api/calibrar/contato", HTTP_POST, [] { if (token_ok()) aceitar(C_CAL_CONTATO); });
  web.on("/api/calibrar/sentido", HTTP_POST, [] {
    if (!token_ok()) return;
    JsonDocument d;
    if (!corpo(d)) return;
    String r = d["resposta"] | "";
    if (r == "avancou") aceitar(C_CAL_SENTIDO_RESP, 1);
    else if (r == "recuou") aceitar(C_CAL_SENTIDO_RESP, -1);
    else aceitar(C_CAL_SENTIDO);
  });
  web.on("/api/scan", HTTP_GET, [] { aceitar(C_SCAN); });
  web.on("/api/scan", HTTP_POST, [] { aceitar(C_SCAN); });
  web.on("/api/definir_id", HTTP_POST, [] {
    if (!token_ok()) return;
    JsonDocument d;
    if (!corpo(d)) return;
    int id = d["id"] | -1;
    if (id < 0 || id > 253) return enviar_msg(400, "erro", "informe {\"id\": 0..253}");
    aceitar(C_DEFINIR_ID, id);
  });
  web.onNotFound([] { enviar_msg(404, "erro", "rota desconhecida"); });
}

// ---------------------------------------------------------------- console serial (115200)
static void imprimir_json(JsonDocument& d) {
  serializeJsonPretty(d, Serial);
  Serial.println();
}

static void comando_console(String linha) {
  linha.trim();
  if (!linha.length()) return;
  int esp = linha.indexOf(' ');
  String cmd = esp < 0 ? linha : linha.substring(0, esp);
  String resto = esp < 0 ? "" : linha.substring(esp + 1);
  resto.trim();
  String r = "";
  if (cmd == "ajuda" || cmd == "help") {
    Serial.println("comandos: status | regs | config | set CHAVE VALOR | log | resultado | scan | definir_id N | posicionar N |\n"
                   "  jog MM | recolher | encostar | forca | liga_desliga | parar |\n"
                   "  calibrar recolhido | calibrar contato | calibrar sentido [avancou|recuou]");
  } else if (cmd == "status") {
    JsonDocument d;
    status_json(d.to<JsonObject>());
    imprimir_json(d);
  } else if (cmd == "config") {
    JsonDocument d;
    config_para_json(cfg, d.to<JsonObject>());
    imprimir_json(d);
  } else if (cmd == "regs") {
    JsonDocument d;
    if (registros_json(d.to<JsonObject>())) {
      d.remove("bruto");
      imprimir_json(d);
    } else {
      r = "sem resposta do servo";
    }
  } else if (cmd == "resultado") {
    JsonDocument d;
    resultado_json(d.to<JsonObject>());
    imprimir_json(d);
  } else if (cmd == "log") {
    portENTER_CRITICAL(&mux_log);
    int n = ev_n, ini = ev_ini;
    portEXIT_CRITICAL(&mux_log);
    for (int k = 0; k < n; k++) Serial.printf("%8.1f s  %s\n", eventos[(ini + k) % 50].ms / 1000.0f, eventos[(ini + k) % 50].txt);
  } else if (cmd == "set") {
    int e2 = resto.indexOf(' ');
    if (ocupado) r = "ocupado";
    else if (e2 < 0) r = "uso: set CHAVE VALOR";
    else {
      r = config_definir(cfg, resto.substring(0, e2), resto.substring(e2 + 1));
      if (!r.length()) {
        config_salvar(cfg);
        servo.usar_id((uint8_t)cfg.servo_id);
        Serial.println("salvo (uart_trocado só vale depois de reiniciar o ESP32)");
      }
    }
  } else if (cmd == "parar") {
    parar_ja("console");
  } else if (cmd == "scan") r = enfileirar(C_SCAN);
  else if (cmd == "definir_id") r = enfileirar(C_DEFINIR_ID, resto.toInt());
  else if (cmd == "posicionar") r = enfileirar(C_POSICIONAR, resto.toInt());
  else if (cmd == "jog") r = enfileirar(C_JOG, 0, resto.toFloat());
  else if (cmd == "recolher") r = enfileirar(C_RECOLHER);
  else if (cmd == "encostar") r = enfileirar(C_ENCOSTAR);
  else if (cmd == "forca") r = enfileirar(C_FORCA);
  else if (cmd == "liga_desliga" || cmd == "sequencia") r = enfileirar(C_LIGA_DESLIGA);
  else if (cmd == "calibrar") {
    if (resto == "recolhido") r = enfileirar(C_CAL_RECOLHIDO);
    else if (resto == "contato") r = enfileirar(C_CAL_CONTATO);
    else if (resto == "sentido") r = enfileirar(C_CAL_SENTIDO);
    else if (resto == "sentido avancou") r = enfileirar(C_CAL_SENTIDO_RESP, 1);
    else if (resto == "sentido recuou") r = enfileirar(C_CAL_SENTIDO_RESP, -1);
    else r = "uso: calibrar recolhido | contato | sentido [avancou|recuou]";
  } else {
    r = "comando desconhecido (digite ajuda)";
  }
  if (r.length()) Serial.println("NÃO: " + r);
}

static void ler_console() {
  static String linha;
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      if (linha.length()) comando_console(linha);
      linha = "";
    } else if (linha.length() < 120) {
      linha += c;
    }
  }
}

// ---------------------------------------------------------------- setup / loop
static bool rede_pronta = false;
static uint32_t ultima_tentativa_wifi = 0;

void setup() {
  Serial.begin(115200);
  delay(300);
  Serial.printf("\nEstação Go2 — firmware %s\n", VERSAO);
  config_carregar(cfg);
  int rx = cfg.uart_trocado ? PINO_TX : PINO_RX, tx = cfg.uart_trocado ? PINO_RX : PINO_TX;
  servo.iniciar(Serial2, rx, tx, (uint8_t)cfg.servo_id);
  fila = xQueueCreate(1, sizeof(Pedido));
  mutex_res = xSemaphoreCreateMutex();

  // NÃO move nada: desliga o torque e só informa a posição
  LeituraServo l;
  char m[160];
  bool servo_ok = false;
  for (int k = 0; k < 15 && !servo_ok; k++) {  // com o conversor, ESP32 e servo ligam juntos e o servo demora mais
    servo_ok = servo.torque(false) && servo.ler(l);
    if (!servo_ok) delay(200);
  }
  if (servo_ok) {
    float longe = mecanica::passos_para_mm(abs(l.pos - cfg.pos_recolhido));
    snprintf(m, sizeof m, "servo ID %d: passo %d, %.1f V, %d °C%s", cfg.servo_id, l.pos, l.tensao_V, l.temp_C,
             longe > 5 ? " — AVISO: longe do recolhido (use 'recolher')" : "");
  } else {
    snprintf(m, sizeof m, "servo ID %d não respondeu: confira 12 V, jumpers em A e TX/RX; depois rode 'scan'", cfg.servo_id);
  }
  registrar(m);
  xTaskCreatePinnedToCore(tarefa_mecanismo, "mecanismo", 8192, nullptr, 2, nullptr, 1);

  WiFi.mode(WIFI_STA);
  WiFi.setHostname(NOME_REDE);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_NOME, WIFI_SENHA);
  rotas();
  web.begin();
  ArduinoOTA.setHostname(NOME_REDE);
  ArduinoOTA.setPassword(OTA_SENHA);
  ArduinoOTA.onStart([] { parar_ja("atualização OTA"); });
  Serial.println("digite 'ajuda' para ver os comandos");
}

void loop() {
  if (WiFi.status() == WL_CONNECTED) {
    if (!rede_pronta) {
      rede_pronta = true;
      MDNS.begin(NOME_REDE);
      MDNS.addService("http", "tcp", 80);
      ArduinoOTA.begin();
      char m[96];
      snprintf(m, sizeof m, "Wi-Fi ok: http://%s.local  (IP %s)", NOME_REDE, WiFi.localIP().toString().c_str());
      registrar(m);
    }
    ArduinoOTA.handle();
  } else if (millis() - ultima_tentativa_wifi > 15000) {
    ultima_tentativa_wifi = millis();
    if (rede_pronta) registrar("Wi-Fi caiu: tentando reconectar");
    rede_pronta = false;
    WiFi.reconnect();
  }
  web.handleClient();
  ler_console();
  if (!ocupado && torque_segurando && millis() - fim_ultimo_cmd > TORQUE_OCIOSO_MS) {
    torque_segurando = false;
    servo.torque(false);
    registrar("torque desligado depois de 1 min parado");
  }
  delay(2);
}
