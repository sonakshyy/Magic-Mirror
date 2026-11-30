"""
features/photobooth.py — Core photobooth logic (NO GUI).

Provides three reusable, GUI-agnostic classes:

  TemplateLoader   — scans assets/images for temp_*.png/jpg, detects
                     lime-green (#04FF00) slot regions, erases green.
  CameraHandler    — opens webcam in a background thread, always
                     serves the latest flipped frame via get_frame().
  FrameCompositor  — blits camera frame(s) into template slot(s).

These are imported by ui/screens/photobooth_screen.py which owns all
Qt/display concerns.  This file has zero Qt or tkinter imports.
"""

from __future__ import annotations

import logging
import os
import re
import subprocess
import threading
import time

import cv2
import numpy as np

logger = logging.getLogger(__name__)

# ── Configuration ──────────────────────────────────────────────────────────────
MIN_SLOT_AREA  = 5_000


# ── Camera auto-detection ────────────────────────────────────────────────

# Keywords used to recognise USB / external webcams in v4l2-ctl output
_USB_CAM_KEYWORDS = [
    "emeet", "zebronics", "uvc", "usb", "webcam",
    "hd cam", "hd camera", "logitech", "trust", "genius",
    "c270", "c310", "c920", "full hd",
]


def _list_windows_camera_names() -> list[str]:
    """
    Return an ordered list of camera display-names as Windows sees them
    (index 0 in this list == cv2 index 0, etc.).

    Tries three methods in order:
      A) pygrabber   (pip install pygrabber)  — most reliable
      B) powershell  Get-PnpDevice           — no extra deps
      C) wmi / win32com                       — classic fallback
    Each returns an empty list on failure so the caller can try the next.
    """
    # ── A: pygrabber ──────────────────────────────────────────────────────────
    try:
        from pygrabber.dshow_graph import FilterGraph
        graph = FilterGraph()
        names = graph.get_input_devices()   # returns list[str] in cv2 order
        if names:
            logger.debug("pygrabber camera list: %s", names)
            return [n.lower() for n in names]
    except Exception as exc:
        logger.debug("pygrabber probe failed: %s", exc)

    # ── B: PowerShell PnP (no extra packages needed) ──────────────────────────
    try:
        ps_cmd = (
            "Get-PnpDevice -Class Camera -Status OK "
            "| Select-Object -ExpandProperty FriendlyName"
        )
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=6,
        )
        names = [ln.strip().lower() for ln in out.splitlines() if ln.strip()]
        if names:
            logger.debug("PowerShell camera list: %s", names)
            return names
    except Exception as exc:
        logger.debug("PowerShell camera probe failed: %s", exc)

    # ── C: WMI / win32com ─────────────────────────────────────────────────────
    try:
        import win32com.client
        wmi = win32com.client.GetObject("winmgmts:")
        names = []
        for dev in wmi.InstancesOf("Win32_PnPEntity"):
            n = (dev.Name or "").lower()
            if "camera" in n or "webcam" in n or any(kw in n for kw in _USB_CAM_KEYWORDS):
                names.append(n)
        if names:
            logger.debug("WMI camera list: %s", names)
            return names
    except Exception as exc:
        logger.debug("WMI camera probe failed: %s", exc)

    return []


def _resolve_camera_index() -> int:
    """
    Return the cv2.VideoCapture index for the photobooth camera.

    Resolution order
    ────────────────
    1.  CAMERA_INDEX env/config value ≥ 0  →  use it directly (manual override).
    2.  Windows: enumerate camera names via pygrabber / PowerShell / WMI.
        Match name against USB keywords (emeet, zebronics, uvc, usb, webcam …).
        Use MSMF backend (cv2.CAP_MSMF) which supports index-based open on Win.
    3.  v4l2-ctl --list-devices (Linux only)  →  scan for USB/UVC keyword match.
    4.  Scan cv2 indices 0-9 with default backend; return highest working index.
    5.  Hard fallback: index 0.
    """
    from core.config import CAMERA_INDEX as _ENV_IDX

    # 1. Explicit env override
    if _ENV_IDX >= 0:
        logger.info("Photobooth camera: using explicit CAMERA_INDEX=%d", _ENV_IDX)
        return _ENV_IDX

    import platform
    if platform.system() == "Windows":
        # 2a. Name-based detection (most accurate)
        names = _list_windows_camera_names()
        for idx, name in enumerate(names):
            if any(kw in name for kw in _USB_CAM_KEYWORDS):
                logger.info(
                    "Photobooth camera: matched '%s' at index %d (MSMF)", name, idx
                )
                return idx

        # 2b. Windows index-scan fallback using MSMF (safe for index-based open)
        working = []
        for idx in range(10):
            cap = cv2.VideoCapture(idx, cv2.CAP_MSMF)
            if cap.isOpened():
                ret, _ = cap.read()
                cap.release()
                if ret:
                    working.append(idx)
            else:
                cap.release()

        if working:
            chosen = max(working)   # USB webcam typically gets a higher index
            logger.info("Photobooth camera (Win/MSMF scan): index %d", chosen)
            return chosen

    # 3. v4l2-ctl name detection (Linux / Raspberry Pi)
    try:
        out = subprocess.check_output(
            ["v4l2-ctl", "--list-devices"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=3,
        )
        current_name = ""
        for line in out.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            if not stripped.startswith("/dev/video"):
                current_name = stripped.lower()
            else:
                if any(kw in current_name for kw in _USB_CAM_KEYWORDS):
                    m = re.search(r"/dev/video(\d+)", stripped)
                    if m:
                        idx = int(m.group(1))
                        logger.info(
                            "Photobooth camera: found USB cam '%s' at index %d",
                            current_name.strip(), idx,
                        )
                        return idx
    except FileNotFoundError:
        pass  # v4l2-ctl not installed (Windows / macOS)
    except Exception as exc:
        logger.debug("v4l2-ctl probe failed: %s", exc)

    # 4. Generic index scan
    working = []
    for idx in range(10):
        cap = cv2.VideoCapture(idx)
        if cap.isOpened():
            ret, _ = cap.read()
            cap.release()
            if ret:
                working.append(idx)
        else:
            cap.release()

    if working:
        chosen = max(working)
        logger.info("Photobooth camera: auto-selected index %d", chosen)
        return chosen

    # 5. Hard fallback
    logger.warning("Photobooth camera: no camera found, defaulting to index 0")
    return 0

# HSV range for lime-green (#04FF00 → H≈61 in OpenCV 0-180 scale)
GREEN_HSV_LO = np.array([38, 120, 120], dtype=np.uint8)
GREEN_HSV_HI = np.array([92, 255, 255], dtype=np.uint8)
GREEN_DILATE = 4   # px to expand mask to eat anti-alias fringe


# ══════════════════════════════════════════════════════════════════════════════
# TemplateLoader
# ══════════════════════════════════════════════════════════════════════════════

class TemplateLoader:
    """Load temp_*.png/jpg files, detect green slots, erase green."""

    SUPPORTED = {".png", ".jpg", ".jpeg", ".bmp"}

    def __init__(self, folder: str):
        self.folder = folder

    def load(self) -> dict:
        """
        Returns dict:
          { "temp_1": {"image": np.ndarray (BGR, green erased),
                       "path":  str,
                       "slots": [(x, y, w, h), ...]}, ... }
        """
        if not os.path.isdir(self.folder):
            raise FileNotFoundError(
                f"Template folder '{self.folder}' not found.\n"
                "Place temp_1.png ... temp_N.png there and re-run."
            )
        templates = {}
        for fname in sorted(os.listdir(self.folder)):
            name, ext = os.path.splitext(fname)
            if ext.lower() not in self.SUPPORTED:
                continue
            if not name.lower().startswith("temp"):
                continue
            path = os.path.join(self.folder, fname)
            img  = self._read_image(path)
            if img is None:
                print(f"[warn] could not read {path}")
                continue
            slots = self._detect_green_slots(img)
            if not slots:
                h, w  = img.shape[:2]
                slots = [(w // 4, h // 4, w // 2, h // 2)]
                print(f"[info] {fname}: no green slot - centre fallback")
            else:
                print(f"[info] {fname}: {len(slots)} slot(s) -> {slots}")
            clean = self._erase_green(img)
            templates[name] = {"image": clean, "path": path, "slots": slots}
        return templates

    # ── image read ─────────────────────────────────────────────────────────────

    @staticmethod
    def _read_image(path: str):
        img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        if img is None:
            return None
        if img.ndim == 2:
            img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        elif img.shape[2] == 4:
            alpha = img[:, :, 3]
            bgr   = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
            bgr[alpha < 30] = [0, 255, 4]   # transparent -> green slot
            img = bgr
        return img

    # ── green helpers ──────────────────────────────────────────────────────────

    @staticmethod
    def _green_mask(img, dilate: int = 0):
        hsv  = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, GREEN_HSV_LO, GREEN_HSV_HI)
        k    = np.ones((14, 14), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  k)
        if dilate > 0:
            dk   = np.ones((dilate * 2 + 1, dilate * 2 + 1), np.uint8)
            mask = cv2.dilate(mask, dk, iterations=1)
        return mask

    def _detect_green_slots(self, img) -> list:
        mask = self._green_mask(img)
        contours, _ = cv2.findContours(
            mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        ih, iw = img.shape[:2]
        slots  = []
        for cnt in contours:
            if cv2.contourArea(cnt) < MIN_SLOT_AREA:
                continue
            x, y, w, h = cv2.boundingRect(cnt)
            if w >= iw * 0.95 and h >= ih * 0.95:
                continue
            if w < 30 or h < 30:
                continue
            pad = GREEN_DILATE
            x   = max(0, x - pad)
            y   = max(0, y - pad)
            w   = min(iw - x, w + pad * 2)
            h   = min(ih - y, h + pad * 2)
            slots.append((x, y, w, h))
        slots.sort(key=lambda r: (r[1] // 60, r[0]))
        return slots

    def _erase_green(self, img):
        out  = img.copy()
        mask = self._green_mask(img, dilate=GREEN_DILATE)
        out[mask > 0] = [0, 0, 0]
        return out


# ══════════════════════════════════════════════════════════════════════════════
# CameraHandler
# ══════════════════════════════════════════════════════════════════════════════

class CameraHandler:
    """Background-thread webcam reader. Thread-safe get_frame()."""

    def __init__(self, index: int | None = None):
        self.index   = index if index is not None else _resolve_camera_index()
        self.cap     = None
        self.frame   = None
        self.running = False
        self._lock   = threading.Lock()
        self._thread = None

    def start(self):
        import platform
        backend = cv2.CAP_MSMF if platform.system() == "Windows" else cv2.CAP_ANY
        self.cap = cv2.VideoCapture(self.index, backend)
        if not self.cap.isOpened():
            raise RuntimeError(f"Cannot open camera (index {self.index}).")
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self.running = False
        if self._thread:
            self._thread.join(timeout=2)
        if self.cap:
            self.cap.release()
        self.cap   = None
        self.frame = None

    def get_frame(self):
        with self._lock:
            return self.frame.copy() if self.frame is not None else None

    def _loop(self):
        while self.running:
            ret, frame = self.cap.read()
            if ret:
                with self._lock:
                    self.frame = cv2.flip(frame, 1)   # mirror
            else:
                time.sleep(0.005)


# ══════════════════════════════════════════════════════════════════════════════
# FrameCompositor
# ══════════════════════════════════════════════════════════════════════════════

class FrameCompositor:
    """Composite camera frame(s) into template slot(s)."""

    @staticmethod
    def fit_frame(frame, sw: int, sh: int):
        """Scale-to-fill (crop-centre) camera frame into slot (sw x sh)."""
        fh, fw = frame.shape[:2]
        scale  = max(sw / fw, sh / fh)
        nw     = int(fw * scale + 0.5)
        nh     = int(fh * scale + 0.5)
        scaled = cv2.resize(frame, (nw, nh), interpolation=cv2.INTER_LINEAR)
        cx     = (nw - sw) // 2
        cy     = (nh - sh) // 2
        return scaled[cy: cy + sh, cx: cx + sw]

    @staticmethod
    def compose(template, slots: list, frames: list):
        """
        Returns a BGR image the same size as template with:
          - camera frames painted into each slot region
          - template overlay on top (non-black pixels win)
        """
        h, w   = template.shape[:2]
        canvas = np.zeros((h, w, 3), dtype=np.uint8)

        for i, (x, y, sw, sh) in enumerate(slots):
            if i >= len(frames) or frames[i] is None:
                continue
            canvas[y: y + sh, x: x + sw] = FrameCompositor.fit_frame(
                frames[i], sw, sh
            )

        # Template overlay — non-black pixels overwrite the camera
        gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
        canvas[gray > 10] = template[gray > 10]
        return canvas