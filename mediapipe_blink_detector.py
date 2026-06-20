"""
mediapipe_blink_detector.py
===========================
Détection de clignements ultra-robuste grâce au nouveau MediaPipe Tasks API.
Utilise FaceLandmarker + Eye Aspect Ratio (EAR).
Insensible aux mouvements de la tête !

Nécessite le fichier 'face_landmarker.task' dans le même dossier.
"""

import math
import os
import threading
import time
from typing import Callable, Optional, Tuple

import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision
from mediapipe.tasks.python.vision.core.vision_task_running_mode import VisionTaskRunningMode


RIGHT_EYE = [33, 160, 158, 133, 153, 144]
LEFT_EYE  = [362, 385, 387, 263, 373, 380]

NOSE_TIP  = 1
MOUTH_LIP = 14
CHIN      = 152
RIGHT_EYE_OUTER = 33
LEFT_EYE_OUTER  = 263


def _ear(eye_indices: list, landmarks, w: int, h: int) -> float:
    """Calcule l'Eye Aspect Ratio (EAR) à partir des landmarks."""
    pts = []
    for idx in eye_indices:
        lm = landmarks[idx]
        pts.append((lm.x * w, lm.y * h))

    d_v1 = math.hypot(pts[1][0] - pts[5][0], pts[1][1] - pts[5][1])
    d_v2 = math.hypot(pts[2][0] - pts[4][0], pts[2][1] - pts[4][1])
    d_h  = math.hypot(pts[0][0] - pts[3][0], pts[0][1] - pts[3][1])

    return (d_v1 + d_v2) / (2.0 * d_h) if d_h > 1e-6 else 0.0


class MediaPipeBlinkDetector:
    """
    Détecteur de clignements robuste basé sur MediaPipe FaceLandmarker (Tasks API).

    Paramètres
    ----------
    camera_index : int
        Index de la webcam (0 par défaut).
    model_path : str
        Chemin vers 'face_landmarker.task'.
    consec_frames : int
        Nombre d'images consécutives sous le seuil EAR pour valider un clignement.
    ear_threshold : float
        Seuil d'EAR en dessous duquel l'œil est considéré fermé (~0.20).
    on_blink : callable, optionnel
        Fonction appelée à chaque clignement : on_blink(blink_count).
    on_frame : callable, optionnel
        Fonction appelée pour chaque image traitée : on_frame(frame, info).
    show_window : bool
        Afficher la fenêtre de prévisualisation OpenCV.
    """

    def __init__(
        self,
        camera_index: int = 0,
        model_path: str = "face_landmarker.task",
        hand_model_path: str = "hand_landmarker.task",
        consec_frames: int = 2,
        ear_threshold: float = 0.20,
        on_blink: Optional[Callable] = None,
        on_frame: Optional[Callable] = None,
        show_window: bool = True,
    ):
        self.camera_index  = camera_index
        self.consec_frames = consec_frames
        self.ear_threshold = ear_threshold
        self.on_blink      = on_blink
        self.on_frame      = on_frame
        self.show_window   = show_window

        self.blink_count   = 0
        self.frame_count   = 0
        self.is_eye_closed = False
        self.fps           = 0.0
        self._running      = False
        self._cap: Optional[cv2.VideoCapture] = None

        self._latest_result = None
        self._latest_hand_result = None
        self._result_lock   = threading.Lock()
        self._hand_result_lock = threading.Lock()

        self.prev_nose_pos = None
        self.movement_threshold = 0.015
        self.movement_cooldown = 0
        self.movement_cooldown_max = 10
        self.camera_ready = False
        
        self.last_flashlight_angle = 0.0
        self.hand_timeout_frames = 0
        self.hand_confirm_frames = 0
        self.hand_confirm_threshold = 2
        self.face_chin_y = None
        self.face_center_x = None
        self.face_width = None

        if not os.path.isfile(model_path):
            raise FileNotFoundError(
                f"Modèle introuvable : '{model_path}'\n"
                "Téléchargez-le avec :\n"
                "  python -c \"import urllib.request; urllib.request.urlretrieve("
                "'https://storage.googleapis.com/mediapipe-models/face_landmarker/"
                "face_landmarker/float16/1/face_landmarker.task', 'face_landmarker.task')\""
            )

        def _result_callback(result, output_image, timestamp_ms):
            with self._result_lock:
                self._latest_result = result

        base_options = mp_python.BaseOptions(model_asset_path=model_path)
        options = mp_vision.FaceLandmarkerOptions(
            base_options=base_options,
            running_mode=VisionTaskRunningMode.LIVE_STREAM,
            num_faces=1,
            min_face_detection_confidence=0.80,
            min_face_presence_confidence=0.80,
            min_tracking_confidence=0.80,
            result_callback=_result_callback,
        )
        self._landmarker = mp_vision.FaceLandmarker.create_from_options(options)

        if not os.path.isfile(hand_model_path):
            raise FileNotFoundError(
                f"Modèle introuvable : '{hand_model_path}'. "
                "Téléchargez-le d'abord !"
            )

        def _hand_result_callback(result, output_image, timestamp_ms):
            with self._hand_result_lock:
                self._latest_hand_result = result

        hand_base_options = mp_python.BaseOptions(model_asset_path=hand_model_path)
        hand_options = mp_vision.HandLandmarkerOptions(
            base_options=hand_base_options,
            running_mode=VisionTaskRunningMode.LIVE_STREAM,
            num_hands=1,
            min_hand_detection_confidence=0.45,
            min_hand_presence_confidence=0.45,
            min_tracking_confidence=0.45,
            result_callback=_hand_result_callback,
        )
        self._hand_landmarker = mp_vision.HandLandmarker.create_from_options(hand_options)


    def run(self):
        """Ouvre la caméra et tourne en boucle jusqu'à 'q' ou stop()."""
        self._running = True
        import sys
        if sys.platform == "win32":
            self._cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
        else:
            self._cap = cv2.VideoCapture(self.camera_index)
        if not self._cap.isOpened():
            raise RuntimeError(
                f"Impossible d'ouvrir la caméra {self.camera_index}. "
                "Vérifiez qu'elle est branchée et disponible."
            )
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        t_prev = time.perf_counter()
        ts_ms  = 0

        try:
            while self._running:
                ret, frame = self._cap.read()
                if not ret:
                    continue
                self.camera_ready = True

                t_now      = time.perf_counter()
                self.fps   = 1.0 / max(t_now - t_prev, 1e-6)
                t_prev     = t_now
                ts_ms     += int(1000 / max(self.fps, 1))

                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                mp_image = mp.Image(
                    image_format=mp.ImageFormat.SRGB,
                    data=rgb
                )
                self._landmarker.detect_async(mp_image, ts_ms)
                self._hand_landmarker.detect_async(mp_image, ts_ms)

                with self._result_lock:
                    result = self._latest_result
                with self._hand_result_lock:
                    hand_result = self._latest_hand_result

                annotated, info = self._process_result(frame, result, hand_result)

                if self.on_frame:
                    self.on_frame(annotated, info)

                if self.show_window:
                    cv2.imshow(
                        "Detecteur de Clignements (MediaPipe) | Q pour quitter",
                        annotated
                    )
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break
        finally:
            self.stop()

    def run_async(self) -> threading.Thread:
        """Lance le détecteur dans un thread d'arrière-plan."""
        t = threading.Thread(target=self.run, daemon=True)
        t.start()
        return t

    def stop(self):
        """Arrête la boucle et libère les ressources."""
        self._running = False
        if self._cap and self._cap.isOpened():
            self._cap.release()
        try:
            self._landmarker.close()
            self._hand_landmarker.close()
        except Exception:
            pass
        cv2.destroyAllWindows()

    def reset_count(self):
        """Remet le compteur de clignements à zéro."""
        self.blink_count = 0


    def _process_result(
        self, frame: np.ndarray, result, hand_result
    ) -> Tuple[np.ndarray, dict]:
        h, w = frame.shape[:2]
        info = {
            "blink_count":   self.blink_count,
            "eye_closed":    self.is_eye_closed,
            "fps":           self.fps,
            "face_detected": False,
            "ear":           0.0,
            "fast_movement": False,
            "invalid_face":  False,
            "flashlight_active": False,
            "flashlight_angle": 0.0,
        }
        annotated = frame.copy()

        if result and result.face_landmarks:
            landmarks = result.face_landmarks[0]

            for i, lm in enumerate(landmarks):
                px, py = int(lm.x * w), int(lm.y * h)
                cv2.circle(annotated, (px, py), 1, (200, 200, 200), -1)

            eye_left = landmarks[LEFT_EYE_OUTER]
            eye_right = landmarks[RIGHT_EYE_OUTER]
            nose = landmarks[NOSE_TIP]
            mouth = landmarks[MOUTH_LIP]
            chin = landmarks[CHIN]
            
            eye_dist = math.hypot(eye_left.x - eye_right.x, eye_left.y - eye_right.y)

            self.face_chin_y = chin.y
            self.face_center_x = (eye_left.x + eye_right.x) / 2.0
            self.face_width = eye_dist * 2.5
            nose_mouth_dist = math.hypot(nose.x - mouth.x, nose.y - mouth.y)
            
            if eye_dist > 1e-6:
                ratio = nose_mouth_dist / eye_dist
                if ratio < 0.3 or ratio > 1.2:
                    info["invalid_face"] = True

            if self.prev_nose_pos is not None:
                movement = math.hypot(nose.x - self.prev_nose_pos[0], nose.y - self.prev_nose_pos[1])
                if movement > self.movement_threshold:
                    info["fast_movement"] = True
            
            self.prev_nose_pos = (nose.x, nose.y)

            nx, ny = int(nose.x * w), int(nose.y * h)
            mx, my = int(mouth.x * w), int(mouth.y * h)

            if info["invalid_face"]:
                pass
            elif info["fast_movement"]:
                self.frame_count = 0
                self.is_eye_closed = False
                self.movement_cooldown = self.movement_cooldown_max
                info["face_detected"] = True
            elif self.movement_cooldown > 0:
                self.movement_cooldown -= 1
                self.frame_count = 0
                self.is_eye_closed = False
                info["face_detected"] = True
                info["ear"] = 0.0
            else:
                info["face_detected"] = True
                left_ear  = _ear(LEFT_EYE,  landmarks, w, h)
                right_ear = _ear(RIGHT_EYE, landmarks, w, h)
                avg_ear   = (left_ear + right_ear) / 2.0
                info["ear"] = avg_ear

                pass

                if avg_ear < self.ear_threshold:
                    self.frame_count  += 1
                    self.is_eye_closed = True
                else:
                    if self.is_eye_closed and self.frame_count >= self.consec_frames:
                        self.blink_count += 1
                        if self.on_blink:
                            self.on_blink(self.blink_count)
                    self.frame_count   = 0
                    self.is_eye_closed = False
        else:
            self.prev_nose_pos = None

        info["eye_closed"]    = self.is_eye_closed
        info["blink_count"]   = self.blink_count

        hand_valid_this_frame = False
        if hand_result and hand_result.hand_landmarks:
            hand_lms = hand_result.hand_landmarks[0]
            
            wrist = hand_lms[0]
            knuckle = hand_lms[9]
            
            hand_center_x = (wrist.x + knuckle.x) / 2.0
            hand_center_y = (wrist.y + knuckle.y) / 2.0
            
            hand_overlaps_face = False
            if self.face_chin_y is not None and self.face_center_x is not None:
                face_w = self.face_width if self.face_width else 0.15
                in_face_x = abs(hand_center_x - self.face_center_x) < face_w * 0.5
                above_chin = hand_center_y < self.face_chin_y - 0.03
                if in_face_x and above_chin:
                    hand_overlaps_face = True
            
            hand_span = math.hypot(wrist.x - knuckle.x, wrist.y - knuckle.y)
            hand_too_small = hand_span < 0.02
            
            if not hand_overlaps_face and not hand_too_small:
                hand_valid_this_frame = True
                
                dy = knuckle.y - wrist.y
                dx = knuckle.x - wrist.x
                angle_from_horiz = math.degrees(math.atan2(-dy, dx))
                
                deviation = abs(angle_from_horiz - 90.0)
                
                pointing_up = deviation < 40.0
                
                target_angle = 90.0 if pointing_up else 0.0
                
                self.hand_confirm_frames += 1
                
                if self.hand_confirm_frames >= self.hand_confirm_threshold:
                    self.hand_timeout_frames = 20
                    
                    info["flashlight_active"] = True
                    info["flashlight_angle"] = target_angle
                    info["flashlight_pointing_up"] = pointing_up
        
        if not hand_valid_this_frame:
            self.hand_confirm_frames = 0
            
            if self.hand_timeout_frames > 0:
                self.hand_timeout_frames -= 1
                info["flashlight_active"] = True
                info["flashlight_angle"] = self.last_flashlight_angle
            else:
                info["flashlight_active"] = False
                info["flashlight_angle"] = 0.0

        return annotated, info

    @staticmethod
    def _draw_hud(frame, info: dict, w: int, h: int):
        panel_w, panel_h = 330, 185
        overlay = frame.copy()
        cv2.rectangle(overlay, (10, 10), (10 + panel_w, 10 + panel_h), (15, 15, 25), -1)
        cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)
        cv2.rectangle(frame, (10, 10), (10 + panel_w, 10 + panel_h), (255, 120, 0), 1)

        font   = cv2.FONT_HERSHEY_SIMPLEX
        GREEN  = (0, 255, 160)
        WHITE  = (230, 230, 230)
        YELLOW = (0, 210, 255)
        RED    = (60,  60, 255)
        ORANGE = (50, 150, 255)

        def put(text, x, y, color=WHITE, scale=0.55, thick=1):
            cv2.putText(frame, text, (x, y), font, scale, color, thick, cv2.LINE_AA)

        put("DETECTEUR ROBUSTE  (MediaPipe)", 20, 38, ORANGE, 0.60, 2)
        put(f"FPS        : {info['fps']:.1f}", 20, 68)
        
        face_status = "OUI"
        face_color = GREEN
        if not info["face_detected"]:
            if info["invalid_face"]:
                face_status = "FAUX POSITIF"
                face_color = YELLOW
            else:
                face_status = "NON"
                face_color = RED
        elif info["fast_movement"]:
            face_status = "MOUVEMENT RAPIDE"
            face_color = YELLOW

        put(f"Visage     : {face_status}", 20, 93, face_color)
        
        eye_label = "FERMES" if info["eye_closed"] else "OUVERTS"
        eye_color = RED if info["eye_closed"] else GREEN
        put(f"Yeux       : {eye_label}", 20, 118, eye_color)
        put(f"EAR        : {info['ear']:.3f}", 20, 143)
        put(f"Clignements: {info['blink_count']}", 20, 168, YELLOW, 0.65, 2)

        if info["eye_closed"]:
            bh     = 52
            banner = frame.copy()
            cv2.rectangle(banner, (0, h - bh), (w, h), (0, 0, 160), -1)
            cv2.addWeighted(banner, 0.55, frame, 0.45, 0, frame)
            cv2.putText(
                frame, "CLIGNEMENT !",
                (w // 2 - 120, h - 15),
                font, 0.9, (255, 255, 255), 2, cv2.LINE_AA
            )
