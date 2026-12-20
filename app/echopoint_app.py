"""EchoPoint AI - desktop application (Tkinter).

Run from the project folder:
    python app/echopoint_app.py
"""

import datetime as dt
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import matplotlib
matplotlib.use("TkAgg")
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from PIL import Image, ImageTk

sys.path.insert(0, str(Path(__file__).resolve().parent))
from auth import create_account, reset_password, session_is_current, sign_in  # noqa: E402
from features import RAW_COLUMNS, ROOT  # noqa: E402
from predictor import history, models, predict, tips  # noqa: E402

INDIGO = "#1E2A47"
INDIGO_2 = "#2C3B60"
ORANGE = "#E07A3F"
BG = "#F5F7FB"
CARD = "#FFFFFF"
TEXT = "#1C2333"
MUTED = "#5B657A"
BORDER = "#E1E6EF"
RISK = {"High": ("#FDECEA", "#B3261E"), "Medium": ("#FFF4E5", "#9A5B00"), "Low": ("#E6F4EA", "#137333")}
FONT = "Segoe UI"


# ------------------------------------------------------------------ helpers
class Scrollable(ttk.Frame):
    """A frame with a vertical scrollbar, used for every page."""

    def __init__(self, parent):
        super().__init__(parent, style="Page.TFrame")
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0)
        bar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas, style="Page.TFrame", padding=(32, 24))
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.window, width=e.width))
        self.canvas.configure(yscrollcommand=bar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        self.bind_all("<MouseWheel>", self._wheel)

    def _wheel(self, event):
        if self.winfo_exists():
            self.canvas.yview_scroll(int(-event.delta / 120), "units")


def card(parent, padding=20):
    frame = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    inner = tk.Frame(frame, bg=CARD)
    inner.pack(fill="both", expand=True, padx=padding, pady=padding)
    return frame, inner


def label(parent, text, size=11, bold=False, color=TEXT, bg=CARD, **kw):
    return tk.Label(parent, text=text, font=(FONT, size, "bold" if bold else "normal"),
                    fg=color, bg=bg, **kw)


def stat(parent, value, caption, color=INDIGO):
    frame, inner = card(parent, padding=16)
    label(inner, caption, 10, color=MUTED).pack(anchor="w")
    label(inner, value, 22, True, color).pack(anchor="w")
    return frame


def table(parent, frame_df, height=10, widths=None):
    holder = tk.Frame(parent, bg=CARD)
    cols = list(frame_df.columns)
    tree = ttk.Treeview(holder, columns=cols, show="headings", height=height)
    for c in cols:
        tree.heading(c, text=c)
        tree.column(c, width=(widths or {}).get(c, 90), minwidth=50, stretch=True, anchor="w" if frame_df[c].dtype == object else "e")
    for row in frame_df.itertuples(index=False):
        tree.insert("", "end", values=[f"{v:.3f}" if isinstance(v, float) else v for v in row])
    bar = ttk.Scrollbar(holder, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=bar.set)
    tree.pack(side="left", fill="both", expand=True)
    bar.pack(side="right", fill="y")
    return holder


def image(parent, name, width, bg=CARD):
    img = Image.open(ROOT / "figures" / name)
    img = img.resize((width, int(img.height * width / img.width)), Image.LANCZOS)
    photo = ImageTk.PhotoImage(img)
    lbl = tk.Label(parent, image=photo, bg=bg)
    lbl.image = photo  # keep a reference
    return lbl


# ------------------------------------------------------------------ application
class EchoPointApp(tk.Tk):
    def __init__(self):
        if sys.platform == "win32":
            try:  # sharp text on high-DPI Windows screens
                import ctypes
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except (AttributeError, OSError):
                pass
        super().__init__()
        self.title("EchoPoint AI – Garment Team Productivity")
        self.geometry("1240x800")
        self.minsize(1050, 680)
        self.configure(bg=BG)
        self.identity = None
        self.page = None
        self._styles()
        self.body = tk.Frame(self, bg=BG)
        self.body.pack(fill="both", expand=True)
        self.show_welcome()

    def _styles(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", font=(FONT, 10))
        s.configure("Page.TFrame", background=BG)
        s.configure("TEntry", padding=6, fieldbackground="white", bordercolor=BORDER)
        s.configure("TCombobox", padding=5)
        s.configure("TSpinbox", padding=5)
        s.configure("Primary.TButton", font=(FONT, 11, "bold"), padding=(18, 9),
                    background=INDIGO, foreground="white", borderwidth=0)
        s.map("Primary.TButton", background=[("active", INDIGO_2)])
        s.configure("Secondary.TButton", font=(FONT, 11), padding=(18, 9),
                    background="white", foreground=INDIGO, bordercolor=BORDER)
        s.map("Secondary.TButton", background=[("active", "#EEF1F7")])
        s.configure("Link.TButton", font=(FONT, 10, "underline"), padding=2,
                    background=CARD, foreground=INDIGO, borderwidth=0)
        s.map("Link.TButton", background=[("active", CARD)], foreground=[("active", ORANGE)])
        s.configure("Nav.TButton", font=(FONT, 11), padding=(18, 10), anchor="w",
                    background=INDIGO, foreground="#D9E2F0", borderwidth=0)
        s.map("Nav.TButton", background=[("active", INDIGO_2)], foreground=[("active", "white")])
        s.configure("NavActive.TButton", font=(FONT, 11, "bold"), padding=(18, 10), anchor="w",
                    background=INDIGO_2, foreground="white", borderwidth=0)
        s.configure("Treeview", rowheight=26, font=(FONT, 10), fieldbackground="white")
        s.configure("Treeview.Heading", font=(FONT, 10, "bold"), background="#EEF1F7")
        s.configure("TCheckbutton", background=CARD, font=(FONT, 10))
        s.configure("TNotebook", background=BG, borderwidth=0)
        s.configure("TNotebook.Tab", font=(FONT, 10), padding=(14, 6))

    def clear(self):
        for w in self.body.winfo_children():
            w.destroy()

    # ============================================================ visitor pages
    def visitor_card(self, heading, subtitle=None, width=440):
        self.clear()
        self.identity = None
        outer = tk.Frame(self.body, bg=BG)
        outer.place(relx=0.5, rely=0.5, anchor="center")
        brand = tk.Frame(outer, bg=BG)
        brand.pack(pady=(0, 16))
        tk.Canvas(brand, width=18, height=18, bg=BG, highlightthickness=0).pack(side="left")
        dot = brand.winfo_children()[0]
        dot.create_oval(2, 2, 16, 16, fill=ORANGE, outline="")
        label(brand, " EchoPoint AI", 16, True, INDIGO, bg=BG).pack(side="left")
        frame, inner = card(outer, padding=30)
        frame.pack()
        inner.configure(width=width)
        label(inner, heading, 20, True, INDIGO).pack(anchor="w")
        if subtitle:
            label(inner, subtitle, 10, color=MUTED, wraplength=width, justify="left").pack(anchor="w", pady=(4, 0))
        return inner

    def field(self, parent, text, show=None):
        label(parent, text, 10, color=MUTED).pack(anchor="w", pady=(12, 2))
        entry = ttk.Entry(parent, width=44, show=show, font=(FONT, 11))
        entry.pack(fill="x")
        return entry

    def error_label(self, parent):
        lbl = label(parent, "", 10, color="#B3261E", wraplength=420, justify="left")
        lbl.pack(anchor="w", pady=(10, 0))
        return lbl

    def show_welcome(self):
        inner = self.visitor_card("Garment Team Productivity",
                                  "Plan team productivity and review how actual output compares with targets.")
        row = tk.Frame(inner, bg=CARD)
        row.pack(fill="x", pady=(24, 0))
        ttk.Button(row, text="Log in", style="Primary.TButton", command=self.show_login).pack(
            side="left", expand=True, fill="x", padx=(0, 6))
        ttk.Button(row, text="Create account", style="Secondary.TButton", command=self.show_signup).pack(
            side="left", expand=True, fill="x", padx=(6, 0))

    def show_login(self, info=None):
        inner = self.visitor_card("Log in", info)
        email = self.field(inner, "Email")
        password = self.field(inner, "Password", show="•")
        err = self.error_label(inner)

        def submit(_=None):
            self.config(cursor="watch"); self.update()
            identity = sign_in(email.get(), password.get())
            self.config(cursor="")
            password.delete(0, "end")
            if identity is None:
                err.config(text="The email or password did not match.")
            else:
                self.identity = identity
                self.show_main("Welcome")

        ttk.Button(inner, text="Log in", style="Primary.TButton", command=submit).pack(fill="x", pady=(14, 8))
        links = tk.Frame(inner, bg=CARD)
        links.pack(fill="x")
        ttk.Button(links, text="Create account", style="Link.TButton", command=self.show_signup).pack(side="left")
        ttk.Button(links, text="Forgot password?", style="Link.TButton", command=self.show_reset).pack(side="right")
        email.focus_set()
        self.bind("<Return>", submit)

    def show_signup(self):
        inner = self.visitor_card("Sign up", "Use a password with 15 to 128 characters.")
        name = self.field(inner, "Name")
        email = self.field(inner, "Email")
        password = self.field(inner, "New password", show="•")
        confirm = self.field(inner, "Confirm password", show="•")
        err = self.error_label(inner)

        def submit(_=None):
            try:
                self.config(cursor="watch"); self.update()
                code = create_account(name.get(), email.get(), password.get(), confirm.get())
            except ValueError as e:
                err.config(text=str(e))
            else:
                self.show_recovery("Account created.", code)
            finally:
                self.config(cursor="")

        ttk.Button(inner, text="Create account", style="Primary.TButton", command=submit).pack(fill="x", pady=(14, 8))
        ttk.Button(inner, text="Back to login", style="Link.TButton", command=self.show_login).pack(anchor="w")
        name.focus_set()
        self.bind("<Return>", submit)

    def show_reset(self):
        inner = self.visitor_card("Reset password", "Use a password with 15 to 128 characters.")
        email = self.field(inner, "Email")
        code = self.field(inner, "Recovery code", show="•")
        password = self.field(inner, "New password", show="•")
        confirm = self.field(inner, "Confirm password", show="•")
        err = self.error_label(inner)

        def submit(_=None):
            try:
                self.config(cursor="watch"); self.update()
                new_code = reset_password(email.get(), code.get(), password.get(), confirm.get())
            except ValueError as e:
                err.config(text=str(e))
            else:
                self.show_recovery("Password reset successfully.", new_code)
            finally:
                self.config(cursor="")

        ttk.Button(inner, text="Reset password", style="Primary.TButton", command=submit).pack(fill="x", pady=(14, 8))
        ttk.Button(inner, text="Back to login", style="Link.TButton", command=self.show_login).pack(anchor="w")
        email.focus_set()
        self.bind("<Return>", submit)

    def show_recovery(self, heading, code):
        self.unbind("<Return>")
        inner = self.visitor_card(heading, "Save your new recovery code somewhere safe. "
                                           "The next password reset requires this code.", width=520)
        box = tk.Frame(inner, bg="#E6F4EA", highlightbackground="#B7DFC2", highlightthickness=1)
        box.pack(fill="x", pady=(16, 8))
        entry = tk.Entry(box, font=("Consolas", 12), relief="flat", bg="#E6F4EA", fg="#137333",
                         readonlybackground="#E6F4EA", width=46)
        entry.insert(0, code)
        entry.config(state="readonly")
        entry.pack(fill="x", padx=12, pady=12)

        def copy():
            self.clipboard_clear(); self.clipboard_append(code)
            copy_btn.config(text="Copied ✓")

        copy_btn = ttk.Button(inner, text="Copy code", style="Secondary.TButton", command=copy)
        copy_btn.pack(anchor="w")
        ttk.Button(inner, text="I saved the code · Go to login", style="Primary.TButton",
                   command=self.show_login).pack(fill="x", pady=(14, 0))

    # ============================================================ signed-in layout
    NAV = ["Welcome", "Prediction", "Historical data", "Batch prediction", "Model results", "Work profiles"]

    def show_main(self, page):
        if self.identity is None or not session_is_current(self.identity):
            self.show_login("Your session ended. Log in again to continue.")
            return
        self.unbind("<Return>")
        self.clear()
        self.page = page
        side = tk.Frame(self.body, bg=INDIGO, width=260)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        label(side, "ECHOPOINT AI", 10, True, ORANGE, bg=INDIGO).pack(anchor="w", padx=20, pady=(24, 2))
        label(side, "Garment team productivity", 9, color="#AEB9CF", bg=INDIGO).pack(anchor="w", padx=20)
        label(side, self.identity.name, 12, True, "white", bg=INDIGO, wraplength=220, justify="left").pack(
            anchor="w", padx=20, pady=(18, 18))
        for name in self.NAV:
            ttk.Button(side, text=name, style="NavActive.TButton" if name == page else "Nav.TButton",
                       command=lambda n=name: self.show_main(n)).pack(fill="x")
        ttk.Button(side, text="Log out", style="Nav.TButton", command=self.logout).pack(side="bottom", fill="x", pady=16)

        content = Scrollable(self.body)
        content.pack(side="left", fill="both", expand=True)
        pages = {"Welcome": self.page_welcome, "Prediction": self.page_prediction,
                 "Historical data": self.page_history, "Batch prediction": self.page_batch,
                 "Model results": self.page_models, "Work profiles": self.page_profiles}
        pages[page](content.inner)

    def logout(self):
        self.identity = None
        self.show_welcome()

    def header(self, parent, title, subtitle=None):
        label(parent, title, 22, True, INDIGO, bg=BG).pack(anchor="w")
        if subtitle:
            label(parent, subtitle, 11, color=MUTED, bg=BG, wraplength=900, justify="left").pack(anchor="w", pady=(2, 16))

    # ------------------------------------------------------------ welcome
    def page_welcome(self, p):
        data = history()
        meta = models()[3]
        best = next(r for r in meta["classification_results"] if r["model"] == meta["best_classifier"])
        self.header(p, f"Welcome back, {self.identity.name.split()[0]}",
                    "Estimate productivity for an upcoming team plan or compare historical targets with actual results.")
        row = tk.Frame(p, bg=BG)
        row.pack(fill="x")
        for i, (v, c, col) in enumerate([(f"{len(data):,}", "Team-days in the data", INDIGO),
                                          (f"{data['met_target'].mean():.0%}", "Target met", INDIGO),
                                          (f"{data['actual_productivity'].mean():.2f}", "Average productivity", INDIGO),
                                          (f"{best['roc_auc']:.2f}", f"ROC-AUC · {meta['best_classifier']}", ORANGE)]):
            stat(row, v, c, col).grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0))
            row.columnconfigure(i, weight=1)
        btns = tk.Frame(p, bg=BG)
        btns.pack(fill="x", pady=20)
        ttk.Button(btns, text="Open prediction", style="Primary.TButton",
                   command=lambda: self.show_main("Prediction")).pack(side="left", padx=(0, 8))
        ttk.Button(btns, text="View historical data", style="Secondary.TButton",
                   command=lambda: self.show_main("Historical data")).pack(side="left")
        frame, inner = card(p)
        frame.pack(fill="x")
        label(inner, "Daily average – target vs actual", 13, True, INDIGO).pack(anchor="w")
        daily = data.groupby("date")[["targeted_productivity", "actual_productivity"]].mean() * 100
        self.line_chart(inner, daily)

    def line_chart(self, parent, daily, height=3.2):
        fig = Figure(figsize=(9.5, height), dpi=96)
        ax = fig.add_subplot(111)
        ax.plot(daily.index, daily["targeted_productivity"], color="#1F77B4", lw=2, label="Target")
        ax.plot(daily.index, daily["actual_productivity"], color="#D62728", lw=2, label="Actual")
        ax.fill_between(daily.index, daily["targeted_productivity"], daily["actual_productivity"],
                        where=daily["actual_productivity"] < daily["targeted_productivity"],
                        color="#D62728", alpha=.15)
        ax.set_ylabel("Average productivity (%)")
        ax.grid(alpha=.3); ax.legend(frameon=False)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        fig.autofmt_xdate(); fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="x", pady=(8, 0))

    # ------------------------------------------------------------ prediction
    def page_prediction(self, p):
        self.header(p, "Estimate a team’s productivity",
                    "Enter the plan for one team and day. EchoPoint AI estimates the chance that the team "
                    "reaches its target and the productivity it will probably achieve.")
        frame, form = card(p)
        frame.pack(fill="x")
        v = {}
        specs = [
            ("date", "Date (YYYY-MM-DD)", "entry", "2015-03-02"),
            ("department", "Department", ("sewing", "finishing"), "sewing"),
            ("team", "Team", (1, 12), 3),
            ("target", "Productivity target (%)", (30, 100), 80),
            ("smv", "Standard minutes per task (SMV)", "entry", "22.52"),
            ("workers", "Planned team size", (2, 90), 56),
            ("wip", "Work in progress (WIP)", "entry", "1000"),
            ("over_time", "Overtime (minutes)", "entry", "6960"),
            ("incentive", "Incentive (BDT)", "entry", "50"),
            ("style", "Style changes", ("0", "1", "2"), "0"),
            ("idle_time", "Idle time (minutes)", "entry", "0"),
            ("idle_men", "Idle workers", (0, 45), 0),
        ]
        for i, (key, text, kind, default) in enumerate(specs):
            cell = tk.Frame(form, bg=CARD)
            cell.grid(row=i // 3, column=i % 3, sticky="ew", padx=8, pady=6)
            form.columnconfigure(i % 3, weight=1)
            label(cell, text, 10, color=MUTED).pack(anchor="w")
            var = tk.StringVar(value=str(default))
            if kind == "entry":
                w = ttk.Entry(cell, textvariable=var, font=(FONT, 11))
            elif isinstance(kind[0], str):
                w = ttk.Combobox(cell, textvariable=var, values=kind, state="readonly", font=(FONT, 11))
            else:
                w = ttk.Spinbox(cell, textvariable=var, from_=kind[0], to=kind[1], font=(FONT, 11))
            w.pack(fill="x")
            v[key] = var

        result = tk.Frame(p, bg=BG)

        def estimate():
            try:
                date = dt.datetime.strptime(v["date"].get().strip(), "%Y-%m-%d").date()
                row = pd.DataFrame([{
                    "date": date, "department": v["department"].get(), "team": int(v["team"].get()),
                    "targeted_productivity": float(v["target"].get()) / 100, "smv": float(v["smv"].get()),
                    "wip": float(v["wip"].get()), "over_time": float(v["over_time"].get()),
                    "incentive": float(v["incentive"].get()), "idle_time": float(v["idle_time"].get()),
                    "idle_men": int(v["idle_men"].get()), "no_of_style_change": int(v["style"].get()),
                    "no_of_workers": float(v["workers"].get())}])
                if not 1 <= row.at[0, "team"] <= 12 or row.at[0, "no_of_workers"] <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("EchoPoint AI", "Please check the inputs: numbers only, date as YYYY-MM-DD, "
                                                     "team 1–12 and a team size above 0.")
                return
            self.show_result(result, row)

        ttk.Button(form, text="Estimate productivity", style="Primary.TButton", command=estimate).grid(
            row=4, column=0, columnspan=3, sticky="ew", padx=8, pady=(14, 0))
        result.pack(fill="x", pady=(18, 0))

    def show_result(self, holder, row):
        for w in holder.winfo_children():
            w.destroy()
        res = predict(row).iloc[0]
        target = row.at[0, "targeted_productivity"]
        prob, prod = res["probability_met_target"], res["predicted_productivity"]
        if pd.Timestamp(row.at[0, "date"]).day_name() == "Friday":
            label(holder, "Note: the factory does not work on Fridays, so this estimate is less reliable.",
                  10, color="#9A5B00", bg=BG).pack(anchor="w", pady=(0, 8))
        stats = tk.Frame(holder, bg=BG)
        stats.pack(fill="x")
        gap = (prod - target) * 100
        for i, (val, cap, col) in enumerate([(f"{prob:.0%}", "Chance to meet the target", INDIGO),
                                             (f"{prod:.1%}", "Estimated productivity", INDIGO),
                                             (f"{gap:+.1f} pp", "Gap to target", "#137333" if gap >= 0 else "#B3261E")]):
            stat(stats, val, cap, col).grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0))
            stats.columnconfigure(i, weight=1)
        bgc, fgc = RISK[res["risk"]]
        banner = tk.Frame(holder, bg=bgc)
        banner.pack(fill="x", pady=12)
        label(banner, f"{res['risk']} risk of missing the target of {target:.0%}   ·   "
                      f"Work profile (K-Means): {res['work_profile']}", 11, True, fgc, bg=bgc).pack(
            anchor="w", padx=14, pady=10)
        frame, inner = card(holder)
        frame.pack(fill="x")
        label(inner, "What to watch", 13, True, INDIGO).pack(anchor="w", pady=(0, 6))
        for t in tips(row.iloc[0]):
            label(inner, "•  " + t, 10, wraplength=850, justify="left").pack(anchor="w", pady=2)
        label(inner, "Estimate based on historical team data (Random Forest). Use it for planning review.",
              9, color=MUTED).pack(anchor="w", pady=(10, 0))

    # ------------------------------------------------------------ history
    def page_history(self, p):
        data = history()
        self.header(p, "Historical target vs actual", "Filter the team records and compare targets with results.")
        frame, f = card(p)
        frame.pack(fill="x")
        dept = {d: tk.BooleanVar(value=True) for d in ("finishing", "sewing")}
        label(f, "Departments", 10, color=MUTED).grid(row=0, column=0, sticky="w")
        for i, d in enumerate(dept):
            ttk.Checkbutton(f, text=d, variable=dept[d]).grid(row=1, column=i, sticky="w", padx=(0, 12))
        start = tk.StringVar(value=str(data["date"].min().date()))
        end = tk.StringVar(value=str(data["date"].max().date()))
        label(f, "From", 10, color=MUTED).grid(row=0, column=2, sticky="w", padx=(24, 0))
        ttk.Entry(f, textvariable=start, width=14).grid(row=1, column=2, sticky="w", padx=(24, 0))
        label(f, "To", 10, color=MUTED).grid(row=0, column=3, sticky="w", padx=(12, 0))
        ttk.Entry(f, textvariable=end, width=14).grid(row=1, column=3, sticky="w", padx=(12, 0))
        out = tk.Frame(p, bg=BG)

        def apply():
            for w in out.winfo_children():
                w.destroy()
            try:
                a, b = pd.Timestamp(start.get()), pd.Timestamp(end.get())
            except ValueError:
                messagebox.showerror("EchoPoint AI", "Select a start and end date as YYYY-MM-DD.")
                return
            chosen = [d for d, var in dept.items() if var.get()]
            visible = data[data["department"].isin(chosen) & data["date"].between(a, b)]
            stat(out, str(len(visible)), "Matching team records").pack(anchor="w")
            if visible.empty:
                label(out, "No team records match the selected filters.", 11, color=MUTED, bg=BG).pack(anchor="w", pady=10)
                return
            fr, inner = card(out)
            fr.pack(fill="x", pady=12)
            daily = visible.groupby("date")[["targeted_productivity", "actual_productivity"]].mean() * 100
            self.line_chart(inner, daily)
            fr2, inner2 = card(out, padding=10)
            fr2.pack(fill="x")
            show = visible[["date", "department", "team", "targeted_productivity", "actual_productivity"]] \
                .sort_values("date", ascending=False).copy()
            show["date"] = show["date"].dt.date.astype(str)
            table(inner2, show, height=12).pack(fill="x")

        ttk.Button(f, text="Apply filters", style="Primary.TButton", command=apply).grid(
            row=1, column=4, padx=(24, 0))
        out.pack(fill="x", pady=(14, 0))
        apply()

    # ------------------------------------------------------------ batch
    def page_batch(self, p):
        self.header(p, "Batch prediction", "Load a CSV in the original UCI format (one row per team-day). "
                                           "Required columns: " + ", ".join(RAW_COLUMNS))
        bar = tk.Frame(p, bg=BG)
        bar.pack(fill="x")
        out = tk.Frame(p, bg=BG)
        state = {}

        def run(df):
            for w in out.winfo_children():
                w.destroy()
            try:
                res = predict(df)
            except (ValueError, KeyError) as e:
                messagebox.showerror("EchoPoint AI", str(e))
                return
            state["res"] = res
            label(out, f"{len(res)} rows predicted – {(res['risk'] == 'High').sum()} with high risk.",
                  11, True, INDIGO, bg=BG).pack(anchor="w", pady=(12, 8))
            names = {"date": "Date", "department": "Department", "team": "Team",
                     "targeted_productivity": "Target", "probability_met_target": "P(met)",
                     "predicted_productivity": "Predicted", "actual_productivity": "Actual",
                     "risk": "Risk", "work_profile": "Work profile"}
            view = res[[c for c in names if c in res]].rename(columns=names)
            view["Department"] = view["Department"].astype(str).str.strip().replace("sweing", "sewing")
            fr, inner = card(out, padding=10)
            fr.pack(fill="x")
            table(inner, view, height=16, widths={"Work profile": 200, "Date": 95, "Risk": 75, "Team": 60,
                                                  "Department": 100}).pack(fill="x")

        def open_csv():
            path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv")])
            if path:
                run(pd.read_csv(path))

        def save():
            if "res" not in state:
                messagebox.showinfo("EchoPoint AI", "Run a prediction first.")
                return
            path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="echopoint_predictions.csv")
            if path:
                state["res"].to_csv(path, index=False)
                messagebox.showinfo("EchoPoint AI", f"Saved to {path}")

        ttk.Button(bar, text="Open CSV file…", style="Primary.TButton", command=open_csv).pack(side="left")
        ttk.Button(bar, text="Use sample (last 40 records)", style="Secondary.TButton",
                   command=lambda: run(pd.read_csv(ROOT / "data" / "garment.csv").tail(40))).pack(side="left", padx=8)
        ttk.Button(bar, text="Save results…", style="Secondary.TButton", command=save).pack(side="left")
        out.pack(fill="x")

    # ------------------------------------------------------------ models
    def page_models(self, p):
        meta = models()[3]
        self.header(p, "Model results", f"Trained on 70 % of the data and tested on 360 team-days. Used in the app: "
                                        f"{meta['best_classifier']} (classification) and {meta['best_regressor']} (regression).")
        nb = ttk.Notebook(p)
        nb.pack(fill="x")
        tabs = {}
        for name in ("Classification", "Regression", "Feature importance", "Experiments"):
            tabs[name] = tk.Frame(nb, bg=CARD, padx=14, pady=14)
            nb.add(tabs[name], text=name)
        cls = pd.DataFrame(meta["classification_results"])
        table(tabs["Classification"], cls, height=8, widths={"model": 200}).pack(fill="x")
        image(tabs["Classification"], "10_classifier_comparison.png", 900).pack(pady=10)
        image(tabs["Classification"], "09_confusion_matrices.png", 760).pack()
        reg = pd.DataFrame(meta["regression_results"])
        table(tabs["Regression"], reg, height=6, widths={"model": 240}).pack(fill="x")
        image(tabs["Regression"], "13_regression_results.png", 900).pack(pady=10)
        image(tabs["Feature importance"], "14_feature_importance.png", 900).pack()
        label(tabs["Experiments"], "Feature sets (5-fold CV)", 12, True, INDIGO).pack(anchor="w")
        table(tabs["Experiments"], pd.DataFrame(meta["feature_set_experiment"]), height=6,
              widths={"feature set": 200}).pack(fill="x", pady=(4, 14))
        label(tabs["Experiments"], "Neural network – size and regularisation", 12, True, INDIGO).pack(anchor="w")
        table(tabs["Experiments"], pd.DataFrame(meta["mlp_experiment"]), height=5).pack(fill="x", pady=4)

    # ------------------------------------------------------------ profiles
    def page_profiles(self, p):
        meta = models()[3]
        from predictor import CLUSTER_NAMES
        self.header(p, "Team work profiles", "K-Means (k = 4) grouped the team-days by SMV, team size, overtime, "
                                             "incentive, WIP, idle time and style changes – without using the target.")
        prof = pd.DataFrame(meta["cluster_profile"])
        view = pd.DataFrame({
            "Cluster": prof["cluster"], "Profile": prof["cluster"].map(CLUSTER_NAMES), "Days": prof["records"],
            "Workers": prof["workers"].round(0).astype(int), "SMV": prof["smv"].round(1).astype(str),
            "Style changes": prof["style_changes"].round(2).astype(str),
            "Idle min": prof["idle_time"].round(1).astype(str), "Avg actual": prof["actual"].round(2).astype(str),
            "Met target": (prof["met_target_rate"] * 100).round(0).astype(int).astype(str) + " %"})
        fr, inner = card(p, padding=10)
        fr.pack(fill="x")
        table(inner, view, height=4, widths={"Profile": 210, "Cluster": 60}).pack(fill="x")
        fr2, inner2 = card(p)
        fr2.pack(fill="x", pady=12)
        image(inner2, "17_kmeans_clusters.png", 900).pack()


if __name__ == "__main__":
    EchoPointApp().mainloop()
