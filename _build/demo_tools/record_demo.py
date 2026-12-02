"""Record a scripted screen demo of a project running.

Opens a console on a fixed "stage" region of the screen, types commands into it,
moves the windows the program opens into place (kept on top), and records only
the stage region with ffmpeg gdigrab. Usage:

    python record_demo.py scenario.json
"""
import ctypes
import json
import subprocess
import sys
import time
from pathlib import Path

ctypes.windll.user32.SetProcessDPIAware()
import imageio_ffmpeg  # noqa: E402
import pyautogui  # noqa: E402
import pygetwindow as gw  # noqa: E402

user32 = ctypes.windll.user32
from ctypes import wintypes  # noqa: E402
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.GetForegroundWindow.restype = wintypes.HWND
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
HWND_TOPMOST = -1
SWP_SHOWWINDOW = 0x0040
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


class KEY_EVENT_RECORD(ctypes.Structure):
    _fields_ = [("bKeyDown", wintypes.BOOL), ("wRepeatCount", wintypes.WORD), ("wVirtualKeyCode", wintypes.WORD),
                ("wVirtualScanCode", wintypes.WORD), ("UnicodeChar", wintypes.WCHAR), ("dwControlKeyState", wintypes.DWORD)]


class _EVENT(ctypes.Union):
    _fields_ = [("KeyEvent", KEY_EVENT_RECORD), ("_pad", ctypes.c_byte * 16)]


class INPUT_RECORD(ctypes.Structure):
    _fields_ = [("EventType", wintypes.WORD), ("Event", _EVENT)]


def keep_awake():
    """Press F15, a key no application uses, so the session does not lock while recording."""
    user32.keybd_event(0x7E, 0, 0, 0)
    user32.keybd_event(0x7E, 0, 2, 0)  # KEYEVENTF_KEYUP


def console_type(win, text, interval=0.035, enter=True):
    """Type text into a console window's input buffer.

    The keys go straight to that console, so the text is complete even when
    another window has the keyboard focus.
    """
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(win._hWnd, ctypes.byref(pid))
    kernel32.FreeConsole()
    if not kernel32.AttachConsole(pid.value):
        raise OSError(ctypes.get_last_error(), "AttachConsole failed for process %d" % pid.value)
    handle = kernel32.CreateFileW("CONIN$", 0xC0000000, 3, None, 3, 0, None)
    try:
        keys = [(ch, 0) for ch in text] + ([("\r", 0x0D)] if enter else [])
        for ch, vk in keys:
            records = (INPUT_RECORD * 2)()
            for i, down in enumerate((1, 0)):
                records[i].EventType = 1  # KEY_EVENT
                key = records[i].Event.KeyEvent
                key.bKeyDown, key.wRepeatCount, key.wVirtualKeyCode, key.UnicodeChar = down, 1, vk, ch
            written = wintypes.DWORD()
            if not kernel32.WriteConsoleInputW(handle, records, 2, ctypes.byref(written)):
                raise OSError(ctypes.get_last_error(), "WriteConsoleInput failed")
            time.sleep(interval)
    finally:
        kernel32.CloseHandle(handle)
        kernel32.FreeConsole()


def place(win, x, y, w=None, h=None, topmost=True):
    """Move (and resize, when w and h are given) a window and keep it on top."""
    win.restore() if win.isMinimized else None
    flags = SWP_SHOWWINDOW | (SWP_NOSIZE if w is None else 0)
    user32.SetWindowPos(win._hWnd, HWND_TOPMOST if topmost else 0, x, y, w or 0, h or 0, flags)


def raise_all(wins):
    """Put the windows back on top of the backdrop without moving, resizing or focusing them.

    Args:
        wins: pygetwindow windows to raise, in order (the last one ends up on top).
    """
    for win in wins:
        try:
            user32.SetWindowPos(win._hWnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
        except Exception:
            pass


def find(title, timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        ws = [w for w in gw.getAllWindows() if (w.title.strip() == title or w.title.startswith(title + " - "))
              and w.visible and w.width > 100]
        if ws:
            return ws[0]
        time.sleep(0.2)
    raise TimeoutError(title)


def focus(win):
    """Bring win to the foreground; refuse to continue if another window keeps the focus."""
    for _ in range(6):
        pyautogui.press("alt")  # lifts the foreground lock for this process
        user32.SetForegroundWindow(win._hWnd)
        time.sleep(0.25)
        if user32.GetForegroundWindow() == win._hWnd:
            return
        pyautogui.click(win.left + win.width // 2, win.top + 12)  # click the title bar
        time.sleep(0.3)
        if user32.GetForegroundWindow() == win._hWnd:
            return
    raise RuntimeError("console did not get the focus; not typing")


def main(cfg_path):
    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    sx, sy, sw, sh = cfg["stage"]
    out = Path(cfg["output"])
    out.parent.mkdir(parents=True, exist_ok=True)
    marks = []
    t0 = None

    def mark(name):
        marks.append({"name": name, "t": round(time.time() - t0, 2)})

    # backdrop window so nothing else shows inside the stage
    # keep the display on (and avoid the idle lock) while recording
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000002 | 0x00000001)
    # A mouse parked in a screen corner would trip the pyautogui fail-safe on the first step.
    pyautogui.FAILSAFE = False
    pyautogui.moveTo(sx + sw + 100, sy + sh // 2)  # off the stage, so the cursor is not recorded
    pyautogui.FAILSAFE = True
    backdrop = subprocess.Popen([sys.executable, str(Path(__file__).with_name("backdrop.py")), str(sx), str(sy), str(sw), str(sh), cfg.get("backdrop", "#1b1c1e")] + (["keep"] if cfg.get("backdrop_on_top") else []))
    time.sleep(1.0)

    consoles = {}
    placed = {}
    for c in cfg["consoles"]:
        subprocess.Popen(["conhost.exe", "cmd", "/k", "title %s& prompt %s$G$S& color %s& %scls" % (c["title"], c.get("prompt", c["title"]), c.get("color", "0F"), (c["init"] + "& ") if c.get("init") else "")],
                         cwd=c["cwd"], creationflags=subprocess.CREATE_NEW_CONSOLE)
        win = find(c["title"], 20)
        x, y, w, h = c["rect"]
        place(win, sx + x, sy + y, w, h)
        consoles[c["title"]] = win
    time.sleep(1.0)
    raise_all(list(consoles.values()))  # the backdrop may have become topmost after the consoles were placed

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    rec = subprocess.Popen([ffmpeg, "-y", "-loglevel", "error", "-f", "gdigrab", "-framerate", str(cfg.get("fps", 20)),
                            "-offset_x", str(sx), "-offset_y", str(sy), "-video_size", "%dx%d" % (sw, sh),
                            "-draw_mouse", str(cfg.get("draw_mouse", 0)), "-i", "desktop", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "16",
                            "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    t0 = time.time()
    time.sleep(1.0)

    try:
      for step in cfg["steps"]:
          kind = step["do"]
          if kind == "type":
              win = consoles[step["console"]]
              mark("type:" + step.get("label", "")); print("step", step.get("label"), flush=True)
              raise_all([win])
              console_type(win, step["text"], step.get("interval", 0.035), step.get("enter", True))
          elif kind == "window":
              win = find(step["title"], step.get("timeout", 300))
              mark("window:" + step["title"])
              x, y, *size = step["rect"]  # [x, y] keeps the window's own size
              place(win, sx + x, sy + y, *size)
              placed[step["title"]] = (sx + x, sy + y, *size)
          elif kind == "wait_gone":
              end = time.time() + step.get("timeout", 900)
              last_key = time.time()
              last_raise = 0.0
              while time.time() < end and gw.getWindowsWithTitle(step["title"]):
                  time.sleep(0.3)
                  if time.time() - last_raise > 2 and step["title"] in placed:
                      # keep the demo window and the consoles above the backdrop, and put a window that was
                      # re-created (new handle, default position) back where the scenario placed it
                      try:
                          win = find(step["title"], 1)
                          px, py, *psize = placed[step["title"]]
                          if (win.left, win.top) != (px, py):
                              place(win, px, py, *psize)
                          raise_all(list(consoles.values()) + [win])
                      except Exception:
                          pass
                      last_raise = time.time()
                  if time.time() - last_key > 30:
                      keep_awake()
                      last_key = time.time()
              mark("gone:" + step["title"])
          elif kind == "sleep":
              end = time.time() + step["s"]
              while time.time() < end:
                  time.sleep(min(30.0, max(0.0, end - time.time())))
                  keep_awake()
          elif kind == "mark":
              mark(step["name"])
          elif kind == "key":
              win = find(step["title"], step.get("timeout", 60))
              focus(win)
              pyautogui.press(step["key"])
              mark("key:" + step["key"])
          elif kind == "click":
              pyautogui.click(sx + step["x"], sy + step["y"])
              mark("click:" + step.get("label", ""))

    except Exception as e:
        print("STEP FAILED:", repr(e), flush=True)
        mark("error")
    time.sleep(cfg.get("tail", 2.0))
    mark("end")
    rec.communicate(b"q", timeout=60)
    for win in consoles.values():
        try:
            win.close()
        except Exception:
            pass
    backdrop.terminate()
    Path(str(out) + ".marks.json").write_text(json.dumps(marks, indent=1), encoding="utf-8")
    print(json.dumps(marks))


if __name__ == "__main__":
    main(sys.argv[1])
