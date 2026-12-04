"""Câmera frontal do Go2.

A placa principal do robô transmite a câmera frontal em H.264 (RTP) por multicast na
rede interna (230.1.1.1:1720). Aqui o GStreamer recebe, decodifica e entrega a imagem
mais recente em BGR, pronta para o OpenCV. Precisa rodar com a rede do host
(docker --network host) e com a interface ligada à rede interna (eth0 no Orin).
"""
import threading
import time

import numpy as np
import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

PIPELINE = (
    "udpsrc address={endereco} port={porta} multicast-iface={iface} "
    "! application/x-rtp,media=video,encoding-name=H264 "
    "! rtph264depay ! h264parse ! avdec_h264 ! videoconvert "
    "! video/x-raw,format=BGR ! appsink name=saida max-buffers=1 drop=true sync=false"
)


class Camera:
    def __init__(self, iface="eth0", endereco="230.1.1.1", porta=1720):
        Gst.init(None)
        self._pipe = Gst.parse_launch(PIPELINE.format(endereco=endereco, porta=porta, iface=iface))
        self._sink = self._pipe.get_by_name("saida")
        self._cond = threading.Condition()
        self.imagem = None
        self.instante = 0.0
        self.quadros = 0
        self._rodando = True
        self._pipe.set_state(Gst.State.PLAYING)
        self._thread = threading.Thread(target=self._laco, daemon=True)
        self._thread.start()

    def _laco(self):
        while self._rodando:
            amostra = self._sink.emit("try-pull-sample", Gst.SECOND // 2)
            if amostra is None:
                continue
            buf = amostra.get_buffer()
            est = amostra.get_caps().get_structure(0)
            w, h = est.get_value("width"), est.get_value("height")
            ok, info = buf.map(Gst.MapFlags.READ)
            if not ok:
                continue
            try:
                dados = np.frombuffer(info.data, np.uint8)
                passo = len(dados) // h
                img = dados[: passo * h].reshape(h, passo)[:, : w * 3].reshape(h, w, 3).copy()
            finally:
                buf.unmap(info)
            with self._cond:
                self.imagem, self.instante = img, time.time()
                self.quadros += 1
                self._cond.notify_all()

    def ler(self, depois_de=0.0, espera=3.0):
        """Devolve (instante, imagem) mais nova que `depois_de`, ou (None, None) se não chegar nada."""
        fim = time.time() + espera
        with self._cond:
            while self.instante <= depois_de:
                resta = fim - time.time()
                if resta <= 0:
                    return None, None
                self._cond.wait(resta)
            return self.instante, self.imagem

    def fechar(self):
        self._rodando = False
        self._pipe.set_state(Gst.State.NULL)
