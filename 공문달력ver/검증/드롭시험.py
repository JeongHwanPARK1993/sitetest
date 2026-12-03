"""
바탕화면 위젯 · 목록 위젯에 파일을 '진짜로' 끌어다 놓는 시험 (윈도우 CI 에서 실행)
  python 드롭시험.py <업무보조달력 폴더>
  - 위젯만 켜기(--widget)로 실행하고, OLE 끌어 놓기(DoDragDrop)로 공문 파일을 위젯 한가운데에 떨어뜨린다
  - '공문 추가' 창이 뜨면 통과
"""
import json
import os
import subprocess
import sys
import threading
import time

import pythoncom
import win32api
import win32con
import win32gui
import winerror
from win32com.server.util import wrap
from win32com.shell import shell

app_dir = os.path.abspath(sys.argv[1])
exe = os.path.join(app_dir, "업무보조달력.exe")
DESK = {"mode": "desktop", "x": 40, "y": 40, "w": 520, "h": 420, "theme": "dark", "alpha": 0.9}
LIST = {"x": 640, "y": 60, "w": 300, "h": 420, "topmost": True}
st = {"anchor_date": "", "pattern": [1, 2, 3], "my_team": 0, "skip_prev_data": True, "chick_auto": False,
      "widgets": {"desk": True, "list": True}, "desk_cal": DESK, "widget": LIST, "alerts_on": False}
with open(os.path.join(app_dir, "설정.json"), "w", encoding="utf-8") as f:
    json.dump(st, f, ensure_ascii=False)

sample = os.path.join(os.environ.get("RUNNER_TEMP", app_dir), "드롭시험공문.txt")
with open(sample, "w", encoding="utf-8") as f:
    f.write("제목 드롭 시험 공문\n1. 자료를 2026. 12. 30.(수)까지 제출하여 주시기 바랍니다.\n")


class DropSource:
    _com_interfaces_ = [pythoncom.IID_IDropSource]
    _public_methods_ = ["QueryContinueDrag", "GiveFeedback"]

    def __init__(self):
        self.n = 0

    def QueryContinueDrag(self, escape, keys):
        self.n += 1
        return winerror.DRAGDROP_S_DROP if self.n > 6 else winerror.S_OK

    def GiveFeedback(self, effect):
        return winerror.DRAGDROP_S_USEDEFAULTCURSORS


def data_object(path):
    folder, name = os.path.split(path)
    desktop = shell.SHGetDesktopFolder()
    pidl = desktop.ParseDisplayName(0, None, folder)[1]
    sf = desktop.BindToObject(pidl, None, shell.IID_IShellFolder)
    child = sf.ParseDisplayName(0, None, name)[1]
    obj = sf.GetUIObjectOf(0, [child], pythoncom.IID_IDataObject, 0)
    return obj[1] if isinstance(obj, tuple) else obj


def wiggle(stop):
    while not stop.is_set():                            # 끌기 반복이 돌도록 마우스를 1px 씩 흔든다
        win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, 1, 0)
        time.sleep(0.05)
        win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, -1, 0)
        time.sleep(0.05)


def drag_to(x, y):
    win32api.SetCursorPos((x, y))
    time.sleep(0.5)
    under = win32gui.WindowFromPoint((x, y))
    print("  마우스 아래 창:", hex(under), repr(win32gui.GetClassName(under)))
    stop = threading.Event()
    t = threading.Thread(target=wiggle, args=(stop,), daemon=True)
    t.start()
    try:
        res = pythoncom.DoDragDrop(data_object(sample), wrap(DropSource(), pythoncom.IID_IDropSource), 1)                     # DROPEFFECT_COPY
    except pythoncom.com_error as e:
        res = e
    stop.set()
    print("  DoDragDrop 결과:", res)


def add_dialog():
    return win32gui.FindWindow(None, "공문 추가")


def kill_app():
    subprocess.run(["taskkill", "/F", "/IM", "업무보조달력.exe"], capture_output=True)


def minimize_others():
    """시험 화면을 가리는 창(콘솔 등)을 내린다"""
    def cb(h, _):
        if win32gui.IsWindowVisible(h) and win32gui.GetClassName(h) not in ("Progman", "WorkerW", "Shell_TrayWnd") \
                and win32gui.GetWindowText(h):
            try:
                win32gui.ShowWindow(h, win32con.SW_MINIMIZE)
            except Exception:
                pass
        return True
    win32gui.EnumWindows(cb, None)


pythoncom.OleInitialize()
kill_app()
minimize_others()
p = subprocess.Popen([exe, "--widget"], cwd=app_dir)
time.sleep(12)
fails = []
try:
  for name, cfg, pt in (("바탕화면 달력 위젯", DESK, (DESK["x"] + DESK["w"] // 2, DESK["y"] + DESK["h"] // 2)),
                      ("목록 위젯", LIST, (LIST["x"] + 120, LIST["y"] + 150))):
    print(name)
    drag_to(*pt)
    for _ in range(20):
        if add_dialog():
            break
        time.sleep(0.5)
    h = add_dialog()
    print("  '공문 추가' 창:", bool(h))
    if not h:
        fails.append(name)
    else:
        win32gui.PostMessage(h, win32con.WM_CLOSE, 0, 0)
        time.sleep(2)
finally:
    p.kill()
    kill_app()
print("실패:", fails if fails else "없음")
sys.exit(1 if fails else 0)
