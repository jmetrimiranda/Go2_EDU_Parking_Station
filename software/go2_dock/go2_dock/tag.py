"""Detecção da AprilTag (tag36h11) e cálculo da pose da câmera em relação a ela."""
import math

import cv2
import numpy as np

A = cv2.aruco


class DetectorTag:
    def __init__(self, tamanho_m=0.144, ids=(0,), calibracao=None):
        """`tamanho_m`: lado do quadrado preto. `calibracao`: Calibracao ou None (só pixels)."""
        p = A.DetectorParameters()
        p.cornerRefinementMethod = A.CORNER_REFINE_SUBPIX
        self._det = A.ArucoDetector(A.getPredefinedDictionary(A.DICT_APRILTAG_36h11), p)
        self.tamanho = tamanho_m
        self.ids = set(ids)
        self.calib = calibracao
        s = tamanho_m / 2
        # ordem de cantos do OpenCV: (-s,+s) (+s,+s) (+s,-s) (-s,-s) no referencial da tag
        self._obj = np.array([[-s, s, 0], [s, s, 0], [s, -s, 0], [-s, -s, 0]], np.float64)

    def detectar(self, img):
        cinza = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        cantos, ids, _ = self._det.detectMarkers(cinza)
        saida = []
        if ids is None:
            return saida
        H, W = cinza.shape[:2]
        for c, i in zip(cantos, ids.ravel()):
            i = int(i)
            if self.ids and i not in self.ids:
                continue
            c = c.reshape(4, 2).astype(np.float64)
            lados = [float(np.linalg.norm(c[k] - c[(k + 1) % 4])) for k in range(4)]
            d = {
                "id": i,
                "cantos": c,
                "lado_px": float(np.mean(lados)),
                "centro_px": c.mean(axis=0),
                # folga do quadrado preto até cada borda da imagem (px)
                "folga_px": {"cima": float(c[:, 1].min()), "baixo": float(H - c[:, 1].max()),
                             "esq": float(c[:, 0].min()), "dir": float(W - c[:, 0].max())},
            }
            if self.calib is not None:
                d.update(self._pose(c))
            saida.append(d)
        return saida

    def _pose(self, cantos):
        n = self.calib.normalizar(cantos)  # sem distorção, câmera ideal (K = I)
        # IPPE_SQUARE devolve as DUAS soluções possíveis de uma tag plana (a segunda é o "espelho" da primeira
        # em relação à linha de visão); guardamos as duas para diagnóstico (28/11/2026)
        ret, rvecs, tvecs, erros = cv2.solvePnPGeneric(self._obj, n.reshape(-1, 1, 2), np.eye(3), None,
                                                       flags=cv2.SOLVEPNP_IPPE_SQUARE)
        if not ret:
            return {}
        rvec, tvec = rvecs[0], tvecs[0]
        R, _ = cv2.Rodrigues(rvec)
        t = tvec.ravel()
        cam_na_tag = -R.T @ t          # posição da câmera no referencial da tag (m)
        normal = R @ np.array([0.0, 0.0, 1.0])  # normal da tag vista pela câmera
        guinada = math.degrees(math.atan2(normal[0], -normal[2]))
        alt = {}
        if len(rvecs) > 1:
            R2, _ = cv2.Rodrigues(rvecs[1])
            n2 = R2 @ np.array([0.0, 0.0, 1.0])
            c2 = -R2.T @ tvecs[1].ravel()
            alt = {"guinada_alt_graus": math.degrees(math.atan2(n2[0], -n2[2])), "lateral_alt_m": float(c2[0]),
                   "erro_reproj": [float(e) for e in np.ravel(erros)]}
        return {**alt,
            "rvec": rvec.ravel(), "tvec": t,
            "distancia_m": float(np.linalg.norm(t)),
            "cam_na_tag_m": cam_na_tag,
            # distância da câmera até o plano da tag (m), medida na perpendicular à placa
            "perpendicular_m": float(abs(cam_na_tag[2])),
            "guinada_graus": guinada,
        }


def desenhar(img, deteccoes, calib=None):
    """Desenha contorno, ID e números da tag na imagem (in-place)."""
    for d in deteccoes:
        c = d["cantos"].astype(np.int32)
        cv2.polylines(img, [c], True, (0, 255, 0), 2)
        cx, cy = d["centro_px"].astype(int)
        cv2.drawMarker(img, (cx, cy), (0, 255, 0), cv2.MARKER_CROSS, 18, 2)
        txt = f"ID {d['id']}  {d['lado_px']:.0f}px"
        if "perpendicular_m" in d:
            txt += f"  {d['perpendicular_m'] * 1000:.0f}mm  {d['guinada_graus']:+.1f}graus"
        x0, y0 = int(c[:, 0].min()), int(c[:, 1].min()) - 10
        cv2.putText(img, txt, (x0, max(y0, 20)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(img, txt, (x0, max(y0, 20)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2, cv2.LINE_AA)
    H, W = img.shape[:2]
    cv2.line(img, (W // 2, 0), (W // 2, H), (0, 255, 255), 1)
    cv2.line(img, (0, H // 2), (W, H // 2), (0, 255, 255), 1)
    return img
