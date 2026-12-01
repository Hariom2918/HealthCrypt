"""
app.py - HealthCrypt GUI (PBA 2): AES-256 File Encryption Locker.

Dark dashboard layout:
  - left sidebar with navigation (Lock / Unlock / ECB vs CBC) and crypto info
  - right area shows one page at a time, built from "cards"

Run:  python app.py
"""
import os
import time
import tkinter as tk
from tkinter import filedialog

from PIL import Image, ImageTk

import locker_core as core

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- palette (matches the presentation) -----------------------------------------
BG = "#0F141B"        # window background
SIDE = "#151B24"      # sidebar
CARD = "#1C2430"      # cards
FIELD = "#2A3441"     # input fields
TEXT = "#F5F7FA"
MUTED = "#8C97A6"
AMBER = "#F5A524"
RED = "#EF5350"
LIME = "#8BD450"
BLUE = "#5AB0F0"

F = "DejaVu Sans" if os.name != "nt" else "Segoe UI"
MONO = "DejaVu Sans Mono" if os.name != "nt" else "Consolas"


class HealthCryptApp(tk.Tk):
    PAGES = [("Lock file", "Encrypt a patient file"),
             ("Unlock file", "Verify and decrypt"),
             ("ECB vs CBC", "See why the mode matters")]

    def __init__(self):
        super().__init__()
        self.title("HealthCrypt — AES-256 File Encryption Locker")
        self.geometry("980x640")
        self.configure(bg=BG)
        self.resizable(False, False)

        self._build_sidebar()
        self.main = tk.Frame(self, bg=BG)
        self.main.pack(side="left", fill="both", expand=True)
        self.pages = [self._build_lock_page(), self._build_unlock_page(), self._build_compare_page()]
        self.show_page(0)

    # ================================================================ sidebar
    def _build_sidebar(self):
        side = tk.Frame(self, bg=SIDE, width=230)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        logo = tk.Frame(side, bg=SIDE)
        logo.pack(fill="x", padx=20, pady=(24, 4))
        tk.Label(logo, text="●", fg=AMBER, bg=SIDE, font=(F, 18)).pack(side="left")
        tk.Label(logo, text=" HealthCrypt", fg=TEXT, bg=SIDE, font=(F, 17, "bold")).pack(side="left")
        tk.Label(side, text="Patient file locker", fg=MUTED, bg=SIDE,
                 font=(F, 10)).pack(anchor="w", padx=22, pady=(0, 26))

        self.nav = []
        for i, (name, sub) in enumerate(self.PAGES):
            item = tk.Frame(side, bg=SIDE, cursor="hand2")
            item.pack(fill="x", padx=12, pady=3)
            bar = tk.Frame(item, bg=SIDE, width=4)
            bar.pack(side="left", fill="y")
            box = tk.Frame(item, bg=SIDE)
            box.pack(side="left", fill="x", expand=True, padx=12, pady=8)
            t = tk.Label(box, text=f"{i + 1:02d}  {name}", fg=TEXT, bg=SIDE, font=(F, 12, "bold"), anchor="w")
            t.pack(fill="x")
            s = tk.Label(box, text=sub, fg=MUTED, bg=SIDE, font=(F, 9), anchor="w")
            s.pack(fill="x")
            for w in (item, box, t, s):
                w.bind("<Button-1>", lambda _e, k=i: self.show_page(k))
            self.nav.append((item, bar, box, t, s))

        info = tk.Frame(side, bg=SIDE)
        info.pack(side="bottom", fill="x", padx=22, pady=22)
        for label, value, col in (("Cipher", "AES-256-CBC", BLUE), ("Key", "PBKDF2-SHA256", AMBER),
                                  ("Integrity", "HMAC-SHA256", LIME)):
            row = tk.Frame(info, bg=SIDE)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=label, fg=MUTED, bg=SIDE, font=(F, 9), width=9, anchor="w").pack(side="left")
            tk.Label(row, text=value, fg=col, bg=SIDE, font=(MONO, 9, "bold")).pack(side="left")

    def show_page(self, k):
        for i, page in enumerate(self.pages):
            page.pack_forget()
            item, bar, box, t, s = self.nav[i]
            active = i == k
            bg = CARD if active else SIDE
            for w in (item, box, t, s):
                w.configure(bg=bg)
            bar.configure(bg=AMBER if active else SIDE)
        self.pages[k].pack(fill="both", expand=True, padx=24, pady=20)

    # ================================================================ widgets
    def _page(self, title, subtitle):
        page = tk.Frame(self.main, bg=BG)
        tk.Label(page, text=title, fg=TEXT, bg=BG, font=(F, 20, "bold")).pack(anchor="w")
        tk.Label(page, text=subtitle, fg=MUTED, bg=BG, font=(F, 10)).pack(anchor="w", pady=(2, 14))
        return page

    def _card(self, parent, **pack):
        c = tk.Frame(parent, bg=CARD, highlightthickness=0)
        c.pack(fill="x", **pack)
        inner = tk.Frame(c, bg=CARD)
        inner.pack(fill="both", expand=True, padx=18, pady=14)
        return inner

    def _caption(self, parent, text):
        tk.Label(parent, text=text.upper(), fg=MUTED, bg=CARD, font=(F, 8, "bold")).pack(anchor="w", pady=(0, 4))

    def _entry(self, parent, var, show=None, width=40):
        e = tk.Entry(parent, textvariable=var, show=show, width=width, bg=FIELD, fg=TEXT,
                     insertbackground=TEXT, relief="flat", font=(F, 11),
                     highlightthickness=1, highlightbackground=FIELD, highlightcolor=AMBER)
        return e

    def _button(self, parent, text, cmd, primary=True):
        b = tk.Label(parent, text=text, bg=AMBER if primary else FIELD, fg=BG if primary else TEXT,
                     font=(F, 11, "bold"), padx=18, pady=8, cursor="hand2")
        b.bind("<Button-1>", lambda _e: cmd())
        return b

    def _file_picker(self, parent, var, cmd):
        row = tk.Frame(parent, bg=CARD)
        row.pack(fill="x")
        self._entry(row, var, width=58).pack(side="left", ipady=6, fill="x", expand=True)
        self._button(row, "Browse", cmd, primary=False).pack(side="left", padx=(8, 0))

    def _result(self, parent):
        """Status line + monospace details, returned as (status_label, details_text)."""
        card = self._card(parent, pady=(12, 0))
        status = tk.Label(card, text="Ready.", fg=MUTED, bg=CARD, font=(F, 12, "bold"), anchor="w")
        status.pack(fill="x")
        details = tk.Text(card, height=8, bg=CARD, fg="#C9D2DC", relief="flat",
                          font=(MONO, 9), highlightthickness=0, wrap="none")
        details.pack(fill="x", pady=(8, 0))
        return status, details

    @staticmethod
    def _set(status, details, msg, color, lines=()):
        status.configure(text=msg, fg=color)
        details.configure(state="normal")
        details.delete("1.0", "end")
        for key, val in lines:
            details.insert("end", f"{key:<16}", "k")
            details.insert("end", f"{val}\n")
        details.tag_configure("k", foreground=MUTED)
        details.configure(state="disabled")

    # ================================================================ page 1: lock
    def _build_lock_page(self):
        p = self._page("Lock a patient file", "PDF reports, X-rays, Word documents, lab results: any file type.")
        c = self._card(p)
        self._caption(c, "File to lock")
        self.lock_path = tk.StringVar()
        self._file_picker(c, self.lock_path, self._pick_lock)

        pw = tk.Frame(c, bg=CARD)
        pw.pack(fill="x", pady=(14, 0))
        left, right = tk.Frame(pw, bg=CARD), tk.Frame(pw, bg=CARD)
        left.pack(side="left", padx=(0, 16))
        right.pack(side="left")
        self.lock_pw, self.lock_pw2 = tk.StringVar(), tk.StringVar()
        self._caption(left, "Password")
        self._entry(left, self.lock_pw, show="●", width=24).pack(ipady=6)
        self._caption(right, "Confirm password")
        self._entry(right, self.lock_pw2, show="●", width=24).pack(ipady=6)

        meter = tk.Frame(c, bg=CARD)
        meter.pack(fill="x", pady=(12, 0))
        self.meter_bars = []
        for _ in range(3):
            b = tk.Frame(meter, bg=FIELD, width=70, height=6)
            b.pack(side="left", padx=(0, 6))
            self.meter_bars.append(b)
        self.meter_text = tk.Label(meter, text="", fg=MUTED, bg=CARD, font=(F, 9, "bold"))
        self.meter_text.pack(side="left", padx=6)
        self.lock_pw.trace_add("write", self._update_meter)

        self._button(c, "Encrypt & lock", self.do_lock).pack(anchor="w", pady=(16, 0))
        self.lock_status, self.lock_details = self._result(p)
        return p

    def _update_meter(self, *_):
        pw = self.lock_pw.get()
        level = {"Weak": 1, "Medium": 2, "Strong": 3}.get(core.password_strength(pw), 0) if pw else 0
        color = {1: RED, 2: AMBER, 3: LIME}.get(level, FIELD)
        for i, b in enumerate(self.meter_bars):
            b.configure(bg=color if i < level else FIELD)
        self.meter_text.configure(text=["", "Weak", "Medium", "Strong"][level], fg=color)

    def _pick_lock(self):
        p = filedialog.askopenfilename(title="Choose a file to lock")
        if p:
            self.lock_path.set(p)

    def do_lock(self):
        path, pw = self.lock_path.get(), self.lock_pw.get()
        st, dt_ = self.lock_status, self.lock_details
        if not os.path.isfile(path):
            return self._set(st, dt_, "Choose a file that exists.", RED)
        if not pw:
            return self._set(st, dt_, "Enter a password.", RED)
        if pw != self.lock_pw2.get():
            return self._set(st, dt_, "Passwords do not match.", RED)
        self.config(cursor="watch"); self.update()
        t0 = time.perf_counter()
        try:
            out = core.lock_file(path, pw)
        except Exception as e:
            self.config(cursor="")
            return self._set(st, dt_, f"Error: {e}", RED)
        ms = (time.perf_counter() - t0) * 1000
        self.config(cursor="")
        blob = open(out, "rb").read()
        m = len(core.MAGIC)
        self._set(st, dt_, f"✔  Locked  →  {os.path.basename(out)}", LIME, [
            ("Original", f"{os.path.basename(path)}  ({os.path.getsize(path):,} bytes)"),
            ("Locked file", f"{os.path.basename(out)}  ({len(blob):,} bytes)"),
            ("Cipher", "AES-256-CBC, PKCS#7 padding"),
            ("Key", f"PBKDF2-HMAC-SHA256, {core.KDF_ITERATIONS:,} rounds"),
            ("Salt", blob[m:m + 16].hex()),
            ("IV", blob[m + 16:m + 32].hex()),
            ("HMAC tag", blob[-32:].hex()[:48] + "…"),
            ("Time", f"{ms:.0f} ms"),
        ])

    # ================================================================ page 2: unlock
    def _build_unlock_page(self):
        p = self._page("Unlock a file", "The HMAC tag is verified before anything is decrypted.")
        c = self._card(p)
        self._caption(c, "Locked file (.locked)")
        self.unlock_path = tk.StringVar()
        self._file_picker(c, self.unlock_path, self._pick_unlock)
        tk.Frame(c, bg=CARD, height=12).pack()
        self._caption(c, "Password")
        self.unlock_pw = tk.StringVar()
        self._entry(c, self.unlock_pw, show="●", width=24).pack(anchor="w", ipady=6)

        steps = tk.Frame(c, bg=CARD)
        steps.pack(fill="x", pady=(14, 0))
        self.steps = []
        for name in ("Derive key", "Check HMAC", "Decrypt"):
            s = tk.Label(steps, text=f"○  {name}", fg=MUTED, bg=FIELD, font=(F, 10, "bold"), padx=12, pady=5)
            s.pack(side="left", padx=(0, 8))
            self.steps.append(s)

        self._button(c, "Verify & unlock", self.do_unlock).pack(anchor="w", pady=(16, 0))
        self.unlock_status, self.unlock_details = self._result(p)
        return p

    def _pick_unlock(self):
        p = filedialog.askopenfilename(title="Choose a locked file",
                                       filetypes=[("Locked files", "*.locked"), ("All files", "*.*")])
        if p:
            self.unlock_path.set(p)

    def _mark_steps(self, results):
        for lbl, (name, state) in zip(self.steps, results):
            sym, col = {"ok": ("✔", LIME), "fail": ("✘", RED), "skip": ("○", MUTED)}[state]
            lbl.configure(text=f"{sym}  {name}", fg=col)

    def do_unlock(self):
        path, pw = self.unlock_path.get(), self.unlock_pw.get()
        st, dt_ = self.unlock_status, self.unlock_details
        if not os.path.isfile(path):
            return self._set(st, dt_, "Choose a .locked file that exists.", RED)
        self.config(cursor="watch"); self.update()
        try:
            out = core.unlock_file(path, pw)
        except core.LockerError as e:
            self.config(cursor="")
            self._mark_steps([("Derive key", "ok"), ("Check HMAC", "fail"), ("Decrypt", "skip")])
            return self._set(st, dt_, f"✘  {e}", RED, [
                ("Locked file", os.path.basename(path)),
                ("HMAC check", "FAILED"),
                ("Result", "nothing decrypted, no file written"),
            ])
        self.config(cursor="")
        self._mark_steps([("Derive key", "ok"), ("Check HMAC", "ok"), ("Decrypt", "ok")])
        self._set(st, dt_, f"✔  Unlocked  →  {os.path.basename(out)}", LIME, [
            ("Locked file", f"{os.path.basename(path)}  ({os.path.getsize(path):,} bytes)"),
            ("HMAC check", "PASSED: correct password, file unchanged"),
            ("Restored", f"{os.path.basename(out)}  ({os.path.getsize(out):,} bytes)"),
            ("Name", "recovered from inside the ciphertext"),
        ])

    # ================================================================ page 3: compare
    def _build_compare_page(self):
        p = self._page("ECB vs CBC", "The same image encrypted with the same key in two modes.")
        bar = tk.Frame(p, bg=BG)
        bar.pack(fill="x", pady=(0, 10))
        self._button(bar, "Encrypt both ways", self.run_compare).pack(side="left")
        self._button(bar, "Choose image", self._pick_image, primary=False).pack(side="left", padx=8)

        self.cmp_img_path = os.path.join(HERE, "samples", "medicine.png")
        if not os.path.exists(self.cmp_img_path):
            os.makedirs(os.path.dirname(self.cmp_img_path), exist_ok=True)
            core.make_sample_image(self.cmp_img_path)

        row = tk.Frame(p, bg=BG)
        row.pack(fill="x")
        self.panels = []
        for i, (title, color) in enumerate((("Original", BLUE), ("AES-256-ECB", RED), ("AES-256-CBC", LIME))):
            card = tk.Frame(row, bg=CARD)
            card.pack(side="left", padx=(0 if i == 0 else 10, 0))
            tk.Label(card, text=title, fg=color, bg=CARD, font=(F, 11, "bold")).pack(anchor="w", padx=12, pady=(10, 6))
            img = tk.Label(card, bg=FIELD, width=190, height=190)
            img.pack(padx=12)
            stat = tk.Label(card, text=" ", fg=TEXT, bg=CARD, font=(F, 16, "bold"))
            stat.pack(anchor="w", padx=12, pady=(8, 0))
            cap = tk.Label(card, text=" ", fg=MUTED, bg=CARD, font=(F, 9), anchor="w")
            cap.pack(anchor="w", padx=12, pady=(0, 10))
            self.panels.append((img, stat, cap))
        self.cmp_note = tk.Label(p, text="", fg=MUTED, bg=BG, font=(F, 10), wraplength=680, justify="left")
        self.cmp_note.pack(anchor="w", pady=(12, 0))
        self._show_image(0, Image.open(self.cmp_img_path), "", "sample image")
        return p

    def _pick_image(self):
        p = filedialog.askopenfilename(title="Choose an image",
                                       filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp"), ("All", "*.*")])
        if p:
            self.cmp_img_path = p
            self._show_image(0, Image.open(p), "", os.path.basename(p))

    def _show_image(self, i, img, stat, caption, color=TEXT):
        im = img.copy()
        im.thumbnail((190, 190), Image.NEAREST)
        tkimg = ImageTk.PhotoImage(im)
        lbl, st, cap = self.panels[i]
        lbl.configure(image=tkimg, width=190, height=190)
        lbl.image = tkimg
        st.configure(text=stat or " ", fg=color)
        cap.configure(text=caption)

    def run_compare(self):
        src = Image.open(self.cmp_img_path)
        if max(src.size) > 512:
            src.thumbnail((512, 512))
        orig, ecb, cbc, s = core.ecb_vs_cbc_images(src)
        self._show_image(0, orig, f"{s['blocks']:,}", "AES blocks in the image", BLUE)
        self._show_image(1, ecb, f"{s['ecb_repeat_pct']:.1f}%", "repeated: shape leaks", RED)
        self._show_image(2, cbc, f"{s['cbc_repeat_pct']:.1f}%", "repeated: looks random", LIME)
        self.cmp_note.configure(
            text="ECB encrypts each 16-byte block on its own, so equal blocks stay equal and the outline "
                 "survives. CBC mixes every block with the previous ciphertext block, starting from a random IV, "
                 "so the repeats disappear. HealthCrypt therefore uses CBC.")


if __name__ == "__main__":
    HealthCryptApp().mainloop()
