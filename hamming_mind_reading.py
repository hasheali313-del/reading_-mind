# -*- coding: utf-8 -*-
"""
بازی ذهن‌خوانی با کد همینگ (7,4) - tkinter
اجرا:  python hamming_mind_reading.py
(روی لینوکس برای نمایش درست فارسی:  pip install arabic-reshaper python-bidi)

قرارداد جایگاه‌ها: 1 تا 7  ->  p1 p2 d3 p4 d5 d6 d7
"""
import sys
import tkinter as tk

# ---------- فارسی روی لینوکس ----------
fa = lambda t: t
if sys.platform.startswith("linux"):
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        fa = lambda t: get_display(arabic_reshaper.reshape(t))
    except ImportError:
        pass

FONT = "Tahoma"
BG = "#ffffff"
C_PARITY = "#dbeafe"   # آبی: بیت توازن
C_DATA = "#f3f4f6"     # خاکستری: بیت داده
C_BAD = "#fecaca"      # قرمز: بیت خراب (دروغ)
C_FIX = "#bbf7d0"      # سبز: بیت اصلاح‌شده


# ---------- هسته‌ی کد همینگ ----------
def encode(num):
    bits = [(num >> 3) & 1, (num >> 2) & 1, (num >> 1) & 1, num & 1]
    c = [0] * 8
    c[3], c[5], c[6], c[7] = bits
    c[1] = c[3] ^ c[5] ^ c[7]
    c[2] = c[3] ^ c[6] ^ c[7]
    c[4] = c[5] ^ c[6] ^ c[7]
    return c


def syndrome(c):
    s1 = c[1] ^ c[3] ^ c[5] ^ c[7]
    s2 = c[2] ^ c[3] ^ c[6] ^ c[7]
    s4 = c[4] ^ c[5] ^ c[6] ^ c[7]
    return s1 + 2 * s2 + 4 * s4


def correct(c):
    c = c[:]
    pos = syndrome(c)
    if pos:
        c[pos] ^= 1
    return c, pos


def decode(c):
    return c[3] * 8 + c[5] * 4 + c[6] * 2 + c[7]


# ---------- ویجت: ردیف ۷ مربع بیت ----------
class BitRow(tk.Frame):
    W, GAP = 50, 6

    def __init__(self, master, title):
        super().__init__(master, bg=BG)
        tk.Label(self, text=fa(title), font=(FONT, 11), bg=BG, fg="#374151").pack()
        width = 7 * (self.W + self.GAP) + self.GAP
        self.cv = tk.Canvas(self, width=width, height=76, bg=BG, highlightthickness=0)
        self.cv.pack()
        self.set([None] * 8)

    def set(self, bits, bad=(), fixed=()):
        cv = self.cv
        cv.delete("all")
        for i in range(1, 8):
            x0 = self.GAP + (i - 1) * (self.W + self.GAP)
            x1, y0, y1 = x0 + self.W, 20, 70
            parity = i in (1, 2, 4)
            fill = C_PARITY if parity else C_DATA
            if bits[i] is None:
                fill = BG
            if i in bad:
                fill = C_BAD
            if i in fixed:
                fill = C_FIX
            cv.create_rectangle(x0, y0, x1, y1, fill=fill, outline="#6b7280")
            cv.create_text((x0 + x1) / 2, 10, text=("p%d" if parity else "d%d") % i,
                           font=(FONT, 9), fill="#6b7280")
            t = "?" if bits[i] is None else str(bits[i])
            cv.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=t,
                           font=("Arial", 22, "bold"), fill="#111827")


# ---------- بازی ذهن‌خوانی ----------
class MindReading(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=BG)
        self.codes = {n: encode(n) for n in range(16)}
        self.q = 0
        self.answers = [None] * 8

        tk.Label(self, bg=BG, font=(FONT, 12), justify="center", wraplength=520,
                 text=fa("یک عدد بین 0 تا 15 در ذهنت انتخاب کن.\n"
                         "به 7 سؤال جواب بده، اما در یکی از آن‌ها عمداً دروغ بگو.\n"
                         "من عدد و دروغت را پیدا می‌کنم!")).pack(pady=(12, 6))

        self.title = tk.Label(self, bg=BG, font=(FONT, 14, "bold"), fg="#1d4ed8")
        self.title.pack(pady=4)

        self.chips = tk.Frame(self, bg=BG)
        self.chips.pack(pady=4)

        btns = tk.Frame(self, bg=BG)
        btns.pack(pady=6)
        self.yes = tk.Button(btns, text=fa("بله ✔"), font=(FONT, 13), width=9,
                             bg="#bbf7d0", command=lambda: self.answer(1))
        self.no = tk.Button(btns, text=fa("خیر ✘"), font=(FONT, 13), width=9,
                            bg="#fecaca", command=lambda: self.answer(0))
        self.yes.pack(side="left", padx=8)
        self.no.pack(side="left", padx=8)

        self.row_ans = BitRow(self, "جواب‌های تو (بیت‌های دریافتی)")
        self.row_ans.pack(pady=4)
        self.row_fix = BitRow(self, "بعد از اصلاح همینگ")
        self.row_fix.pack(pady=4)

        self.result = tk.Label(self, bg=BG, font=(FONT, 13), justify="center")
        self.result.pack(pady=4)
        self.big = tk.Label(self, bg=BG, font=("Arial", 40, "bold"), fg="#15803d")
        self.big.pack()

        self.start_btn = tk.Button(self, text=fa("شروع بازی"), font=(FONT, 13),
                                   command=self.start, width=14)
        self.start_btn.pack(pady=8)
        self.set_buttons(False)

    def set_buttons(self, on):
        st = "normal" if on else "disabled"
        self.yes.config(state=st)
        self.no.config(state=st)

    def clear_chips(self):
        for w in self.chips.winfo_children():
            w.destroy()

    def start(self):
        self.q = 1
        self.answers = [None] * 8
        self.result.config(text="")
        self.big.config(text="")
        self.row_ans.set([None] * 8)
        self.row_fix.set([None] * 8)
        self.start_btn.config(text=fa("از اول"))
        self.set_buttons(True)
        self.show_question()

    def show_question(self):
        self.title.config(text=fa("سؤال %d از 7: آیا عدد تو در این لیست است؟" % self.q))
        self.clear_chips()
        group = [n for n in range(16) if self.codes[n][self.q] == 1]
        for k, n in enumerate(group):
            tk.Label(self.chips, text=str(n), font=("Arial", 20, "bold"), width=3,
                     bg="#fef3c7", relief="ridge").grid(row=k // 4, column=k % 4, padx=4, pady=4)

    def answer(self, yes):
        if not 1 <= self.q <= 7:
            return
        self.answers[self.q] = yes
        self.row_ans.set(self.answers[:])
        self.q += 1
        if self.q <= 7:
            self.show_question()
        else:
            self.finish()

    def finish(self):
        self.set_buttons(False)
        self.clear_chips()
        received = self.answers[:]
        fixed, pos = correct(received)
        self.row_ans.set(received, bad=[pos] if pos else [])
        self.row_fix.set(fixed, fixed=[pos] if pos else [])
        if pos:
            msg = "سندروم = %d  ←  دروغ تو در سؤال شماره‌ی %d بود" % (pos, pos)
        else:
            msg = "سندروم = 0  ←  هیچ دروغی پیدا نشد"
        self.result.config(text=fa(msg))
        self.title.config(text=fa("عدد ذهن تو این بود:"))
        self.big.config(text=str(decode(fixed)))


def main():
    root = tk.Tk()
    root.title(fa("بازی ذهن‌خوانی - کد همینگ"))
    root.configure(bg=BG)
    root.geometry("600x700")
    MindReading(root).pack(fill="both", expand=True)
    root.mainloop()


if __name__ == "__main__":
    main()
