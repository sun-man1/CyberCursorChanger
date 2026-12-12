import os, ctypes, winreg, tkinter as tk
from ctypes import wintypes
from tkinter import filedialog

BG_DARK, BG_PANEL, NEON_CYAN, NEON_PINK, NEON_PURPLE, BTN_BG = "#0a0a12", "#121224", "#00f3ff", "#ff007f", "#9d00ff", "#16162d"
ICON_CACHE = []
CURSOR_ROLES = {
    "Arrow": ["normal", "arrow", "pointer", "default", "select"], "Help": ["help", "question"],
    "AppStarting": ["working", "background", "appstarting", "progress"], "Wait": ["busy", "wait", "loading"],
    "Crosshair": ["precision", "cross", "crosshair"], "IBeam": ["text", "beam", "ibeam"],
    "NWPen": ["handwriting", "pen", "nwpen"], "No": ["unavailable", "no", "unavail", "forbidden"],
    "SizeNS": ["vertical", "ns", "sizens", "updown"], "SizeWE": ["horizontal", "we", "sizewe", "leftright"],
    "SizeNWSE": ["diagonal1", "nwse", "sizenwse", "dgn1"], "SizeNESW": ["diagonal2", "nesw", "sizenesw", "dgn2"],
    "SizeAll": ["move", "sizeall", "all"], "UpArrow": ["alternate", "up", "uparrow", "alt"], "Hand": ["link", "hand", "finger"]
}

class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD), ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]

def get_cursor_photoimage(path, size=24):
    u32, g32 = ctypes.windll.user32, ctypes.windll.gdi32
    u32.LoadImageW.restype, g32.CreateCompatibleDC.restype, g32.CreateDIBSection.restype = wintypes.HANDLE, wintypes.HDC, wintypes.HBITMAP
    u32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
    u32.DrawIconEx.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.HANDLE, ctypes.c_int, ctypes.c_int, wintypes.UINT, wintypes.HBRUSH, wintypes.UINT]
    u32.DestroyCursor.argtypes, g32.DeleteObject.argtypes, g32.DeleteDC.argtypes = [wintypes.HANDLE], [wintypes.HGDIOBJ], [wintypes.HDC]
    g32.CreateCompatibleDC.argtypes, g32.SelectObject.argtypes = [wintypes.HDC], [wintypes.HDC, wintypes.HGDIOBJ]
    g32.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.c_void_p, wintypes.UINT, ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD]
    hcur = u32.LoadImageW(None, os.path.abspath(path), 2, 0, 0, 0x0010)
    if not hcur: return None
    hdc = g32.CreateCompatibleDC(None)
    bmi = BITMAPINFOHEADER(biSize=ctypes.sizeof(BITMAPINFOHEADER), biWidth=size, biHeight=-size, biPlanes=1, biBitCount=32)
    bits = ctypes.c_void_p()
    hbmp = g32.CreateDIBSection(hdc, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
    if not hbmp: g32.DeleteDC(hdc); u32.DestroyCursor(hcur); return None
    old = g32.SelectObject(hdc, hbmp)
    ctypes.memset(bits, 0, size * size * 4)
    u32.DrawIconEx(hdc, 0, 0, hcur, size, size, 0, None, 0x0003)
    raw = (ctypes.c_ubyte * (size * size * 4)).from_address(bits.value)
    photo = tk.PhotoImage(width=size, height=size)
    rows = []
    for y in range(size):
        row = []
        for x in range(size):
            i = (y * size + x) * 4
            row.append(f"#{raw[i+2]:02x}{raw[i+1]:02x}{raw[i]:02x}" if raw[i+3] > 20 else "#16162d")
        rows.append("{" + " ".join(row) + "}")
    photo.put(" ".join(rows))
    for y in range(size):
        for x in range(size):
            if raw[(y * size + x) * 4 + 3] <= 20: photo.transparency_set(x, y, True)
    g32.SelectObject(hdc, old); g32.DeleteObject(hbmp); g32.DeleteDC(hdc); u32.DestroyCursor(hcur)
    ICON_CACHE.append(photo)
    return photo

def reg_apply(mapping):
    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Cursors", 0, winreg.KEY_SET_VALUE)
    for role, val in mapping.items(): winreg.SetValueEx(key, role, 0, winreg.REG_SZ, val)
    winreg.CloseKey(key)
    ctypes.windll.user32.SystemParametersInfoW(0x0057, 0, None, 0x02)

def apply_cursor_pack(folder):
    files = [f for f in os.listdir(folder) if f.lower().endswith((".cur", ".ani"))]
    if not files: status_label.config(text="✖ В ПАПКЕ НЕТ ФАЙЛОВ .CUR/.ANI", fg=NEON_PINK); return
    mapping, count = {}, 0
    for role, kws in CURSOR_ROLES.items():
        m = next((os.path.abspath(os.path.join(folder, f)) for f in files if any(kw in os.path.splitext(f)[0].lower() for kw in kws)), "")
        mapping[role] = m
        if m: count += 1
    if not mapping["Arrow"]: mapping["Arrow"] = os.path.abspath(os.path.join(folder, files[0])); count = max(count, 1)
    reg_apply(mapping)
    status_label.config(text=f"⚡ ПАК '{os.path.basename(folder)}' ({count} КУРСОРОВ)", fg=NEON_CYAN)

def make_neon_button(parent, text, color, cmd, icon=None, left=False):
    border = tk.Frame(parent, bg=color, padx=1, pady=1)
    kw = {"text": f"  {text}" if icon else text, "bg": BTN_BG, "fg": "white", "activebackground": color, "activeforeground": "black", "font": ("Consolas", 10, "bold"), "relief": "flat", "cursor": "hand2", "pady": 6, "padx": 12, "command": cmd}
    if icon: kw.update({"image": icon, "compound": "left"})
    if left: kw["anchor"] = "w"
    btn = tk.Button(border, **kw)
    btn.pack(fill="both", expand=True)
    btn.bind("\x3cEnter\x3e", lambda e: btn.config(bg=color, fg="black"))
    btn.bind("\x3cLeave\x3e", lambda e: btn.config(bg=BTN_BG, fg="white"))
    return border

def load_packs():
    for w in scrollable_frame.winfo_children(): w.destroy()
    ICON_CACHE.clear(); os.makedirs("packs", exist_ok=True); found = False
    for entry in sorted(os.listdir("packs")):
        path = os.path.join("packs", entry)
        if os.path.isdir(path):
            cfs = [f for f in os.listdir(path) if f.lower().endswith((".cur", ".ani"))]
            if cfs:
                found = True
                prev = next((f for f in cfs if any(kw in os.path.splitext(f)[0].lower() for kw in CURSOR_ROLES["Arrow"])), cfs[0])
                make_neon_button(scrollable_frame, f"ПАК: {entry} ({len(cfs)} шт.)", NEON_CYAN, lambda p=path: apply_cursor_pack(p), get_cursor_photoimage(os.path.join(path, prev)), True).pack(pady=4, padx=10, fill="x")
        elif entry.lower().endswith((".cur", ".ani")):
            found = True
            make_neon_button(scrollable_frame, f"ФАЙЛ: {entry}", NEON_PURPLE, lambda p=path, n=entry: (reg_apply({"Arrow": os.path.abspath(p)}), status_label.config(text=f"⚡ ПРИМЕНЁН: {n}", fg=NEON_CYAN)), get_cursor_photoimage(path), True).pack(pady=4, padx=10, fill="x")
    if not found: tk.Label(scrollable_frame, text="ПАПКА PACKS ПОКА ПУСТА.\nЗАКИНЬ ТУДА ПАПКУ С ПАКОМ\nИЛИ ФАЙЛЫ .CUR / .ANI!", bg=BG_PANEL, fg="#6c6c9c", font=("Consolas", 9)).pack(pady=45, padx=20)

app = tk.Tk(); app.geometry("470x530"); app.title("CYBER CURSOR // CHANGER v2.1"); app.configure(bg=BG_DARK)
mb = tk.Frame(app, bg=NEON_CYAN, padx=2, pady=2); mb.pack(fill="both", expand=True, padx=8, pady=8)
cont = tk.Frame(mb, bg=BG_DARK); cont.pack(fill="both", expand=True)
tk.Label(cont, text="◈ CURSOR CHANGER v2.1 ◈", font=("Consolas", 16, "bold"), bg=BG_DARK, fg=NEON_CYAN).pack(pady=(14, 8))
lb = tk.Frame(cont, bg=NEON_PURPLE, padx=1, pady=1); lb.pack(pady=5, padx=18, fill="both", expand=True)
canvas = tk.Canvas(lb, bg=BG_PANEL, highlightthickness=0); sb = tk.Scrollbar(lb, orient="vertical", command=canvas.yview)
scrollable_frame = tk.Frame(canvas, bg=BG_PANEL)
scrollable_frame.bind("\x3cConfigure\x3e", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
cw = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
canvas.bind("\x3cConfigure\x3e", lambda e: canvas.itemconfig(cw, width=e.width)); canvas.configure(yscrollcommand=sb.set)
canvas.bind_all("\x3cMouseWheel\x3e", lambda e: canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))
canvas.pack(side="left", fill="both", expand=True); sb.pack(side="right", fill="y")
make_neon_button(cont, "↻ ОБНОВИТЬ СПИСОК PACKS", NEON_CYAN, load_packs).pack(pady=5, padx=18, fill="x")
make_neon_button(cont, "+ ВЫБРАТЬ ОДИНОЧНЫЙ ФАЙЛ", NEON_PURPLE, lambda: (p := filedialog.askopenfilename(filetypes=[("Курсоры", "*.cur *.ani")])) and (reg_apply({"Arrow": os.path.abspath(p)}), status_label.config(text=f"⚡ ПРИМЕНЁН: {os.path.basename(p)}", fg=NEON_CYAN))).pack(pady=5, padx=18, fill="x")
make_neon_button(cont, "✖ СБРОСИТЬ НА СТАНДАРТНЫЙ", NEON_PINK, lambda: (reg_apply({r: "" for r in CURSOR_ROLES}), status_label.config(text="⚡ СТАНДАРТНЫЕ КУРСОРЫ ВОССТАНОВЛЕНЫ", fg=NEON_PINK))).pack(pady=5, padx=18, fill="x")
status_label = tk.Label(cont, text="СИСТЕМА ГОТОВА // ПРЕВЬЮ КУРСОРОВ АКТИВНО", bg=BG_DARK, fg="#8888b8", font=("Consolas", 8, "bold")); status_label.pack(pady=10)
load_packs(); app.mainloop()
