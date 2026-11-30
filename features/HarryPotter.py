import cv2
import numpy as np
import time
import sys
import re


# ─────────────────────────── HSV helpers ─────────────────────────

def hex_to_hsv_center(hex_color: str):
    """Return the HSV center (h, s, v) for a hex color."""
    hex_color = hex_color.lstrip('#')
    r, g, b = (int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    bgr_pixel = np.uint8([[[b, g, r]]])
    hsv_pixel = cv2.cvtColor(bgr_pixel, cv2.COLOR_BGR2HSV)[0][0]
    return int(hsv_pixel[0]), int(hsv_pixel[1]), int(hsv_pixel[2])


def build_mask(hsv_frame, h_center, s_center, v_center, tols):
    h_tol, s_tol, v_tol = tols

    s_lo = max(0,   s_center - s_tol)
    s_hi = min(255, s_center + s_tol)
    v_lo = max(30,  v_center - v_tol)
    v_hi = min(255, v_center + v_tol)

    if h_center - h_tol < 0:
        lower_a = np.array([0,           s_lo, v_lo])
        upper_a = np.array([h_center + h_tol, s_hi, v_hi])
        lower_b = np.array([180 + (h_center - h_tol), s_lo, v_lo])
        upper_b = np.array([179, s_hi, v_hi])
        mask = cv2.inRange(hsv_frame, lower_a, upper_a) | \
               cv2.inRange(hsv_frame, lower_b, upper_b)
    elif h_center + h_tol > 179:
        lower_a = np.array([h_center - h_tol, s_lo, v_lo])
        upper_a = np.array([179, s_hi, v_hi])
        lower_b = np.array([0, s_lo, v_lo])
        upper_b = np.array([(h_center + h_tol) - 180, s_hi, v_hi])
        mask = cv2.inRange(hsv_frame, lower_a, upper_a) | \
               cv2.inRange(hsv_frame, lower_b, upper_b)
    else:
        lower = np.array([h_center - h_tol, s_lo, v_lo])
        upper = np.array([h_center + h_tol, s_hi, v_hi])
        mask = cv2.inRange(hsv_frame, lower, upper)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,   kernel, iterations=1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_DILATE, kernel, iterations=2)
    mask = cv2.GaussianBlur(mask, (11, 11), 0)

    return mask


def capture_background(cap, n_frames=60):
    print(f"  Capturing {n_frames} frames — keep the cloak out of view...")
    frames = []
    for i in range(n_frames):
        ret, frame = cap.read()
        if ret:
            frames.append(frame.astype(np.float32))
        remaining = n_frames - i - 1
        if remaining % 20 == 0 and remaining > 0:
            print(f"  {remaining} frames left...")
    background = np.median(frames, axis=0).astype(np.uint8)
    print("  Done.\n")
    return background


# ─────────────────────────── color picker ────────────────────────

PRESETS = {
    "1": ("#C21888", "Magenta-pink"),
    "2": ("#FF0000", "Red"),
    "3": ("#0000FF", "Blue"),
    "4": ("#00FF00", "Green"),
    "5": ("#FFFF00", "Yellow"),
    "6": ("#FF6600", "Orange"),
    "7": ("#7A0055", "Deep purple"),
    "8": ("#00FFFF", "Cyan"),
}


def pick_color() -> str:
    print("\n╔══════════════════════════════════════╗")
    print("║      Harry Potter Invisible Cloak    ║")
    print("╚══════════════════════════════════════╝\n")
    for key, (hex_val, label) in PRESETS.items():
        print(f"  [{key}] {hex_val}  —  {label}")
    print("  [9] Custom hex code\n")

    while True:
        choice = input("Your choice: ").strip()
        if choice in PRESETS:
            h, label = PRESETS[choice]
            print(f"\n  Using: {h} ({label})")
            return h
        elif choice == "9":
            raw = input("  Enter hex (e.g. #FF3399): ").strip().lstrip('#')
            if re.fullmatch(r'[0-9A-Fa-f]{6}', raw):
                print(f"\n  Using: #{raw}")
                return f"#{raw}"
            print("  Invalid hex. Try again.")
        else:
            print("  Enter 1–9.")


# ─────────────────────────── HUD drawing ─────────────────────────

BAR_X, BAR_Y0, BAR_W, BAR_H, BAR_GAP = 8, 38, 120, 10, 16
LABELS = ["H", "S", "V"]
MAX_TOLS = [30, 80, 80]


def draw_hud(frame, hex_color, tols, h_center):
    swatch = tuple(int(c) for c in cv2.cvtColor(
        np.uint8([[[h_center, 200, 200]]]), cv2.COLOR_HSV2BGR)[0][0])
    cv2.rectangle(frame, (8, 8), (26, 26), swatch, -1)
    cv2.rectangle(frame, (8, 8), (26, 26), (255, 255, 255), 1)
    cv2.putText(frame, hex_color, (32, 22),
                cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255, 255, 255), 1, cv2.LINE_AA)

    for i, (label, tol, max_tol) in enumerate(zip(LABELS, tols, MAX_TOLS)):
        y = BAR_Y0 + i * BAR_GAP
        filled = int(BAR_W * tol / max_tol)
        cv2.rectangle(frame, (BAR_X, y), (BAR_X + BAR_W, y + BAR_H), (60, 60, 60), -1)
        cv2.rectangle(frame, (BAR_X, y), (BAR_X + filled, y + BAR_H), (200, 200, 200), -1)
        cv2.putText(frame, f"{label}:{tol:2d}",
                    (BAR_X + BAR_W + 4, y + BAR_H - 1),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.38, (220, 220, 220), 1, cv2.LINE_AA)

    h, w = frame.shape[:2]
    hints = "[H/h] hue  [S/s] sat  [V/v] val  [R] rebg  [F] full  [Q] quit"
    cv2.putText(frame, hints, (8, h - 8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.38, (180, 180, 180), 1, cv2.LINE_AA)


# ──────────────────────────── main ───────────────────────────────

def main():
    hex_color = pick_color()

    h_tol, s_tol, v_tol = 8, 30, 35

    print("\nInitialising camera...")
    cap = cv2.VideoCapture(1)          # EMEET SmartCam 6950 4K (USB)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  3840)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 2160)
    cap.set(cv2.CAP_PROP_FPS, 30)
    if not cap.isOpened():
        print("ERROR: Could not open EMEET SmartCam. Try a different index (2, 3...).")
        sys.exit(1)

    time.sleep(2)
    background = capture_background(cap)

    h_center, s_center, v_center = hex_to_hsv_center(hex_color)
    print(f"  HSV center: H={h_center}  S={s_center}  V={v_center}")

    print("\n──── Runtime controls ────")
    print("  H / h   →  hue tolerance +2 / -2")
    print("  S / s   →  sat tolerance +2 / -2")
    print("  V / v   →  val tolerance +2 / -2")
    print("  R       →  recapture background")
    print("  F       →  fullscreen toggle")
    print("  Q       →  quit\n")

    window = "Invisible Cloak"
    cv2.namedWindow(window, cv2.WINDOW_NORMAL)

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        tols = (h_tol, s_tol, v_tol)
        hsv   = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask  = build_mask(hsv, h_center, s_center, v_center, tols)

        alpha_3 = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR).astype(np.float32) / 255.0

        output = (background.astype(np.float32) * alpha_3 +
                  frame.astype(np.float32)      * (1.0 - alpha_3))
        output = np.clip(output, 0, 255).astype(np.uint8)

        draw_hud(output, hex_color, tols, h_center)
        cv2.imshow(window, output)

        key = cv2.waitKey(1) & 0xFF
        if   key == ord('q'):                         break
        elif key == ord('H'):  h_tol = min(h_tol+2, 30)
        elif key == ord('h'):  h_tol = max(h_tol-2,  2)
        elif key == ord('S'):  s_tol = min(s_tol+5, 80)
        elif key == ord('s'):  s_tol = max(s_tol-5,  5)
        elif key == ord('V'):  v_tol = min(v_tol+5, 80)
        elif key == ord('v'):  v_tol = max(v_tol-5,  5)
        elif key == ord('r'):
            print("Recapturing background...")
            background = capture_background(cap)
        elif key == ord('f'):
            cur = cv2.getWindowProperty(window, cv2.WND_PROP_FULLSCREEN)
            cv2.setWindowProperty(window, cv2.WND_PROP_FULLSCREEN,
                                  cv2.WINDOW_FULLSCREEN if cur == 0 else cv2.WINDOW_NORMAL)

    cap.release()
    cv2.destroyAllWindows()
    print("Done.")


if __name__ == "__main__":
    main()