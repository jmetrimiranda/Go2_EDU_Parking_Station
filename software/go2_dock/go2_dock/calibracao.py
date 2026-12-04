"""Leitura e gravação da calibração da câmera no formato camera_info do ROS (YAML)."""
import cv2
import numpy as np
import yaml


class Calibracao:
    """Parâmetros intrínsecos. `modelo`: 'plumb_bob' (pinhole + distorção radial/tangencial)
    ou 'equidistant' (olho de peixe do OpenCV)."""

    def __init__(self, K, D, largura, altura, modelo="plumb_bob", rms=None):
        self.K = np.asarray(K, float).reshape(3, 3)
        self.D = np.asarray(D, float).ravel()
        self.largura, self.altura = int(largura), int(altura)
        self.modelo = modelo
        self.rms = rms

    def normalizar(self, pontos):
        """Pixels distorcidos -> coordenadas normalizadas sem distorção (Nx2)."""
        p = np.asarray(pontos, np.float64).reshape(-1, 1, 2)
        if self.modelo == "equidistant":
            return cv2.fisheye.undistortPoints(p, self.K, self.D[:4]).reshape(-1, 2)
        return cv2.undistortPoints(p, self.K, self.D).reshape(-1, 2)

    def mapas_sem_distorcao(self, alfa=0.0):
        """Mapas para cv2.remap: imagem sem distorção (para visualização)."""
        tam = (self.largura, self.altura)
        if self.modelo == "equidistant":
            Kn = cv2.fisheye.estimateNewCameraMatrixForUndistortRectify(self.K, self.D[:4], tam, np.eye(3), balance=alfa)
            return cv2.fisheye.initUndistortRectifyMap(self.K, self.D[:4], np.eye(3), Kn, tam, cv2.CV_16SC2)
        Kn, _ = cv2.getOptimalNewCameraMatrix(self.K, self.D, tam, alfa)
        return cv2.initUndistortRectifyMap(self.K, self.D, np.eye(3), Kn, tam, cv2.CV_16SC2)

    def salvar(self, caminho, nome="go2_frontal"):
        P = np.hstack([self.K, np.zeros((3, 1))])
        dados = {
            "image_width": self.largura,
            "image_height": self.altura,
            "camera_name": nome,
            "camera_matrix": {"rows": 3, "cols": 3, "data": [float(x) for x in self.K.ravel()]},
            "distortion_model": self.modelo,
            "distortion_coefficients": {"rows": 1, "cols": len(self.D), "data": [float(x) for x in self.D]},
            "rectification_matrix": {"rows": 3, "cols": 3, "data": [float(x) for x in np.eye(3).ravel()]},
            "projection_matrix": {"rows": 3, "cols": 4, "data": [float(x) for x in P.ravel()]},
        }
        if self.rms is not None:
            dados["erro_rms_px"] = float(self.rms)
        with open(caminho, "w") as f:
            yaml.safe_dump(dados, f, sort_keys=False)

    @classmethod
    def carregar(cls, caminho):
        with open(caminho) as f:
            d = yaml.safe_load(f)
        return cls(d["camera_matrix"]["data"], d["distortion_coefficients"]["data"],
                   d["image_width"], d["image_height"], d.get("distortion_model", "plumb_bob"),
                   d.get("erro_rms_px"))
