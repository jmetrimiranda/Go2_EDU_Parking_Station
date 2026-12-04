"""Página web para acompanhar a câmera de qualquer navegador da rede (feita para celular).

Serve a imagem (MJPEG), o estado (texto em /estado, JSON em /estado.json), arquivos estáticos
(por exemplo as figuras do guia) e recebe ações dos botões numa fila que o programa principal consome.
"""
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2

PAGINA_PADRAO = """<!doctype html>
<html lang="pt-br"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{titulo}</title>
<style>
body{{margin:0;background:#0f1115;color:#e8e8e8;font-family:-apple-system,system-ui,sans-serif;
  padding:calc(env(safe-area-inset-top) + 8px) 10px calc(env(safe-area-inset-bottom) + 12px)}}
h1{{font-size:18px;font-weight:600;margin:4px 0 10px;text-align:center}}
img{{width:100%;height:auto;border-radius:12px;background:#000;display:block}}
#estado{{font-family:ui-monospace,Menlo,monospace;font-size:13px;white-space:pre-wrap;background:#1a1d24;
  border-radius:12px;padding:12px;margin-top:10px;line-height:1.45}}
button{{width:100%;font-size:17px;padding:14px;border-radius:12px;border:0;margin-top:8px;background:#2a2f3a;color:#fff}}
</style></head><body>
<h1>{titulo}</h1>
<img src="/video" alt="câmera">
<div id="estado">carregando…</div>
{botoes}
<script>
async function atualizar(){{
  try{{const r=await fetch('/estado',{{cache:'no-store'}});document.getElementById('estado').textContent=await r.text();}}catch(e){{}}
}}
async function acao(nome){{await fetch('/acao/'+nome,{{method:'POST'}});atualizar();}}
setInterval(atualizar,500);atualizar();
</script></body></html>"""

TIPOS = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}


class Painel:
    def __init__(self, titulo, porta=8095, botoes=(), pagina=None, estaticos=None, largura_max=960):
        """`botoes`: lista de (nome_da_acao, rótulo) para a página padrão.
        `pagina`: HTML próprio (substitui a página padrão).
        `estaticos`: {"/prefixo/": "pasta"} para servir figuras.
        `largura_max`: a imagem é reduzida para esta largura antes de ir para o navegador."""
        self.titulo = titulo
        self.porta = porta
        self.botoes = list(botoes)
        self.pagina = pagina
        self.estaticos = dict(estaticos or {})
        self.largura_max = largura_max
        self._cond = threading.Condition()
        self._jpg = None
        self._seq = 0
        self._estado = ""
        self._acoes = []

    def publicar(self, img, estado):
        """`estado`: texto, ou dicionário (vai como JSON para a página)."""
        if self.largura_max and img.shape[1] > self.largura_max:
            esc = self.largura_max / img.shape[1]
            img = cv2.resize(img, None, fx=esc, fy=esc, interpolation=cv2.INTER_AREA)
        ok, jpg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 80])
        if not ok:
            return
        with self._cond:
            self._jpg, self._estado = jpg.tobytes(), estado
            self._seq += 1
            self._cond.notify_all()

    def pegar_acoes(self):
        with self._cond:
            a, self._acoes = self._acoes, []
        return a

    def _esperar_quadro(self, seq, espera=2.0):
        with self._cond:
            self._cond.wait_for(lambda: self._seq != seq, timeout=espera)
            return self._seq, self._jpg

    def iniciar(self):
        painel = self
        if self.pagina is not None:
            pagina = self.pagina.encode()
        else:
            botoes = "".join(f'<button onclick="acao(\'{n}\')">{r}</button>' for n, r in self.botoes)
            pagina = PAGINA_PADRAO.format(titulo=self.titulo, botoes=botoes).encode()

        class Tratador(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _enviar(self, codigo, tipo, corpo, cache="no-store"):
                self.send_response(codigo)
                self.send_header("Content-Type", tipo)
                self.send_header("Content-Length", str(len(corpo)))
                self.send_header("Cache-Control", cache)
                self.end_headers()
                self.wfile.write(corpo)

            def _estatico(self):
                for prefixo, pasta in painel.estaticos.items():
                    if self.path.startswith(prefixo):
                        nome = os.path.basename(self.path[len(prefixo):].split("?")[0])
                        ext = os.path.splitext(nome)[1].lower()
                        caminho = os.path.join(pasta, nome)
                        if ext in TIPOS and os.path.isfile(caminho):
                            with open(caminho, "rb") as f:
                                self._enviar(200, TIPOS[ext], f.read(), "max-age=3600")
                            return True
                return False

            def do_GET(self):
                caminho = self.path.split("?")[0]
                if caminho == "/":
                    self._enviar(200, "text/html; charset=utf-8", pagina)
                elif caminho in ("/estado", "/estado.json"):
                    with painel._cond:
                        est = painel._estado
                    if caminho == "/estado.json":
                        corpo = json.dumps(est if isinstance(est, dict) else {"texto": est}, ensure_ascii=False)
                        self._enviar(200, "application/json; charset=utf-8", corpo.encode())
                    else:
                        txt = est if isinstance(est, str) else json.dumps(est, ensure_ascii=False, indent=1)
                        self._enviar(200, "text/plain; charset=utf-8", txt.encode())
                elif caminho == "/foto.jpg":
                    _, jpg = painel._esperar_quadro(-1, 0)
                    if jpg:
                        self._enviar(200, "image/jpeg", jpg)
                    else:
                        self._enviar(503, "text/plain", b"sem imagem")
                elif caminho == "/video":
                    self.send_response(200)
                    self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=quadro")
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    seq = -1
                    try:
                        while True:
                            seq, jpg = painel._esperar_quadro(seq)
                            if not jpg:
                                continue
                            self.wfile.write(b"--quadro\r\nContent-Type: image/jpeg\r\n")
                            self.wfile.write(f"Content-Length: {len(jpg)}\r\n\r\n".encode())
                            self.wfile.write(jpg + b"\r\n")
                    except (BrokenPipeError, ConnectionResetError):
                        pass
                elif not self._estatico():
                    self._enviar(404, "text/plain", b"nao encontrado")

            def do_POST(self):
                if self.path.startswith("/acao/"):
                    with painel._cond:
                        painel._acoes.append(self.path[len("/acao/"):])
                    self._enviar(200, "text/plain", b"ok")
                else:
                    self._enviar(404, "text/plain", b"nao encontrado")

        srv = ThreadingHTTPServer(("0.0.0.0", self.porta), Tratador)
        srv.daemon_threads = True
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        return srv
