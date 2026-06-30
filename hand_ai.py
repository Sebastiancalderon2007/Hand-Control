"""
Hand AI - Controla tu PC con gestos de mano
Gestos: Mover mouse | Click | Volumen | Alt+Tab | Mostrar escritorio
Guarda conteo de clicks en clicks.json
"""
import cv2
import mediapipe as mp
import numpy as np
import pyautogui
import time
import math
import os
import json
from pycaw.pycaw import AudioUtilities

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0

# ─── MediaPipe ────────────────────────────────────────────────────────────────
BaseOptions       = mp.tasks.BaseOptions
HandLandmarker    = mp.tasks.vision.HandLandmarker
HandLandmarkerOpt = mp.tasks.vision.HandLandmarkerOptions
VisionRunMode     = mp.tasks.vision.RunningMode

MODEL_PATH = os.path.join(os.path.dirname(__file__), "hand_landmarker.task")

options = HandLandmarkerOpt(
    base_options=BaseOptions(model_asset_path=MODEL_PATH),
    running_mode=VisionRunMode.VIDEO,
    num_hands=1,
    min_hand_detection_confidence=0.6,
    min_hand_presence_confidence=0.6,
    min_tracking_confidence=0.6,
)
detector = HandLandmarker.create_from_options(options)

CONNECTIONS = [
    (0,1),(1,2),(2,3),(3,4),
    (0,5),(5,6),(6,7),(7,8),
    (5,9),(9,10),(10,11),(11,12),
    (9,13),(13,14),(14,15),(15,16),
    (13,17),(17,18),(18,19),(19,20),(0,17),
]

# ─── Audio ────────────────────────────────────────────────────────────────────
devices   = AudioUtilities.GetSpeakers()
volume    = devices.EndpointVolume
vol_range = volume.GetVolumeRange()
VOL_MIN, VOL_MAX = vol_range[0], vol_range[1]

# ─── Pantalla ─────────────────────────────────────────────────────────────────
SCR_W, SCR_H = pyautogui.size()
CAM_W, CAM_H = 1280, 720

# ─── Contador de clicks ───────────────────────────────────────────────────────
CLICKS_FILE = os.path.join(os.path.dirname(__file__), "clicks.json")

def load_clicks():
    if os.path.exists(CLICKS_FILE):
        with open(CLICKS_FILE, "r") as f:
            return json.load(f).get("total", 0)
    return 0

def save_clicks(total):
    with open(CLICKS_FILE, "w") as f:
        json.dump({"total": total}, f)

# ─── Estado ───────────────────────────────────────────────────────────────────
click_count = load_clicks()
click_cd    = 0
gesture_cd  = 0
prev_mx     = SCR_W // 2
prev_my     = SCR_H // 2

# ─── Helpers ──────────────────────────────────────────────────────────────────

def dist(p1, p2):
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])

def lerp(a, b, t):
    return a + (b - a) * t

def get_pts(result, w, h):
    lm = result.hand_landmarks[0]
    return [(int(lm[i].x * w), int(lm[i].y * h)) for i in range(21)]

def fingers_up(pts):
    """[pulgar, indice, medio, anular, meñique]"""
    up = [pts[4][0] < pts[3][0]]  # pulgar espejado
    for tip, joint in [(8,6),(12,10),(16,14),(20,18)]:
        up.append(pts[tip][1] < pts[joint][1])
    return up

def draw_hand(frame, pts):
    for a, b in CONNECTIONS:
        cv2.line(frame, pts[a], pts[b], (80, 80, 80), 2)
    for i, p in enumerate(pts):
        r = 6 if i in (4, 8, 12, 16, 20) else 4
        cv2.circle(frame, p, r, (0, 200, 255), -1)

def draw_volume_bar(frame, vol_norm):
    bx1, by1, bx2, by2 = 30, 150, 65, 500
    fy = int(np.interp(vol_norm, [0, 1], [by2, by1]))
    cv2.rectangle(frame, (bx1, by1), (bx2, by2), (50, 50, 50), -1)
    cv2.rectangle(frame, (bx1, fy),  (bx2, by2), (0, 255, 100), -1)
    cv2.rectangle(frame, (bx1, by1), (bx2, by2), (200, 200, 200), 2)
    pct = int(vol_norm * 100)
    cv2.putText(frame, f"{pct}%", (10, fy - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 100), 2)

def draw_ui(frame, fps, status, click_count):
    h, w = frame.shape[:2]

    # Barra superior
    ov = frame.copy()
    cv2.rectangle(ov, (0, 0), (w, 55), (20, 20, 20), -1)
    cv2.addWeighted(ov, 0.6, frame, 0.4, 0, frame)
    cv2.putText(frame, "HAND AI", (15, 38),
                cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 200, 255), 2)
    cv2.putText(frame, f"FPS {fps:.0f}", (w - 130, 38),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, (200, 200, 200), 2)

    # Estado gesto
    cv2.putText(frame, status, (15, h - 15),
                cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 200, 255), 2)

    # Contador de clicks
    cv2.putText(frame, f"Clicks: {click_count}", (w - 185, h - 15),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 100), 2)

    # Guía de gestos
    ov2 = frame.copy()
    cv2.rectangle(ov2, (w - 310, 65), (w - 5, 240), (20, 20, 20), -1)
    cv2.addWeighted(ov2, 0.55, frame, 0.45, 0, frame)
    guide = [
        ("Solo indice",       "Mover mouse"),
        ("Indice + medio",    "Click (juntar dedos)"),
        ("Pulgar + indice",   "Ajustar volumen"),
        ("Indice + menique",  "Alt + Tab"),
        ("Puno 2s",           "Mostrar escritorio"),
    ]
    for i, (gesto, accion) in enumerate(guide):
        y = 90 + i * 32
        cv2.putText(frame, f"{gesto}:", (w - 305, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.46, (160, 160, 160), 1)
        cv2.putText(frame, accion, (w - 305, y + 14),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.46, (0, 200, 255), 1)

# ─── Lógica de gestos ─────────────────────────────────────────────────────────

def process_gesture(frame, pts, f):
    global prev_mx, prev_my, click_cd, gesture_cd, click_count

    status = ""
    idx = pts[8]
    mid = pts[12]

    # ── Alt+Tab: índice + meñique ──
    if gesture_cd == 0 and not f[0] and f[1] and not f[2] and not f[3] and f[4]:
        pyautogui.hotkey("alt", "tab")
        status = "Alt + Tab"
        gesture_cd = 50
        return status

    if gesture_cd > 0:
        gesture_cd -= 1
        return "Espera..."

    # ── Volumen: pulgar + índice solos ──
    if f[0] and f[1] and not f[2] and not f[3] and not f[4]:
        d        = dist(pts[4], pts[8])
        vol_db   = np.interp(d, [20, 220], [VOL_MIN, VOL_MAX])
        vol_norm = np.interp(d, [20, 220], [0.0, 1.0])
        volume.SetMasterVolumeLevel(vol_db, None)
        draw_volume_bar(frame, vol_norm)
        cv2.line(frame, pts[4], pts[8], (0, 255, 100), 3)
        cv2.circle(frame, pts[4], 10, (0, 255, 100), -1)
        cv2.circle(frame, pts[8], 10, (0, 255, 100), -1)
        status = f"Volumen {int(vol_norm * 100)}%"
        return status

    # ── Mover mouse: solo índice ──
    if f[1] and not f[0] and not f[2] and not f[3] and not f[4]:
        mx = np.interp(idx[0], [int(CAM_W * .2), int(CAM_W * .8)], [0, SCR_W])
        my = np.interp(idx[1], [int(CAM_H * .15), int(CAM_H * .85)], [0, SCR_H])
        prev_mx = lerp(prev_mx, mx, 0.25)
        prev_my = lerp(prev_my, my, 0.25)
        pyautogui.moveTo(prev_mx, prev_my, _pause=False)
        cv2.circle(frame, idx, 12, (0, 200, 255), -1)
        status = "Moviendo mouse"

    # ── Click: índice + medio ──
    elif f[1] and f[2] and not f[0] and not f[3] and not f[4]:
        cv2.line(frame, idx, mid, (0, 255, 100), 2)
        if dist(idx, mid) < 40:
            if click_cd == 0:
                pyautogui.click(_pause=False)
                click_count += 1
                save_clicks(click_count)
                click_cd = 20
                cv2.circle(frame, idx, 18, (0, 255, 0), -1)
                status = f"CLICK! (total: {click_count})"
        else:
            mx = np.interp(idx[0], [int(CAM_W * .2), int(CAM_W * .8)], [0, SCR_W])
            my = np.interp(idx[1], [int(CAM_H * .15), int(CAM_H * .85)], [0, SCR_H])
            prev_mx = lerp(prev_mx, mx, 0.25)
            prev_my = lerp(prev_my, my, 0.25)
            pyautogui.moveTo(prev_mx, prev_my, _pause=False)
            status = "Juntar dedos = click"

    if click_cd > 0:
        click_cd -= 1

    return status

# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    global click_count

    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAM_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_H)
    cap.set(cv2.CAP_PROP_FPS, 60)

    prev_time  = time.time()
    ts_ms      = 0
    fist_start = None

    print("=" * 48)
    print("  Hand AI listo | Q = salir")
    print(f"  Clicks acumulados: {click_count}")
    print("=" * 48)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame  = cv2.flip(frame, 1)
        rgb    = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        ts_ms += 1
        result = detector.detect_for_video(mp_img, ts_ms)

        status = ""

        if result.hand_landmarks:
            pts = get_pts(result, CAM_W, CAM_H)
            f   = fingers_up(pts)
            draw_hand(frame, pts)

            # ── Puño 2s → escritorio ──
            is_fist = not any(f[1:])
            if is_fist:
                if fist_start is None:
                    fist_start = time.time()
                prog = min((time.time() - fist_start) / 2.0, 1.0)
                bx = CAM_W // 2 - 150
                by = CAM_H - 30
                cv2.rectangle(frame, (bx, by), (bx + 300, by + 15), (60, 60, 60), -1)
                cv2.rectangle(frame, (bx, by), (bx + int(prog * 300), by + 15), (200, 200, 0), -1)
                cv2.rectangle(frame, (bx, by), (bx + 300, by + 15), (200, 200, 0), 2)
                if prog >= 1.0:
                    pyautogui.hotkey("win", "d")
                    fist_start = None
                    status = "Mostrando escritorio"
                else:
                    status = "Puno... mostrar escritorio"
            else:
                fist_start = None
                status = process_gesture(frame, pts, f)
        else:
            fist_start = None
            status = "Sin mano detectada"

        now = time.time()
        fps = 1 / (now - prev_time + 1e-9)
        prev_time = now

        draw_ui(frame, fps, status, click_count)
        cv2.imshow("Hand AI", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    save_clicks(click_count)
    print(f"\nSesion terminada. Clicks totales: {click_count}")
    cap.release()
    cv2.destroyAllWindows()
    detector.close()


if __name__ == "__main__":
    main()
