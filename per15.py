import tkinter as tk
from tkinter import ttk, messagebox
import random
from datetime import datetime
import os
import sys

# ---------------- CONFIG ----------------

PROJECT_FILE_PATH = r"projectinfo"
SESSION_SIZE = 6

# Difficulty weights (base points)
DIFFICULTY_WEIGHTS = {"Easy": 5, "Medium": 10, "Hard": 15}

# Gamification settings
STREAK_BONUS_THRESHOLD = 3   # streak length to get bonus
STREAK_BONUS_POINTS = 5      # bonus points when threshold reached
LEVEL_THRESHOLDS = [40, 80, 120]  # score levels (total score)

BG_MAIN = "#0f172a"
BG_PANEL = "#111827"
BG_BUTTON = "#1f2937"
FG_TEXT = "#f9fafb"
FG_MUTED = "#9ca3af"
ACCENT = "#3b82f6"
ALERT = "#ef4444"


# ------------- AI SCENARIOS -------------

THREAT_TEMPLATES = {
    "Phishing": {
        "openings": [
            "A {role} receives an unexpected email claiming to be from {brand}.",
            "A {role} gets an urgent email asking them to verify their {brand} account."
        ],
        "payloads": [
            "The email contains a shortened link that leads to a fake login page.",
            "An attachment named 'Invoice_{id}.pdf.exe' is included."
        ],
        "brands": ["Office 365", "HR portal", "Payroll system"],
        "roles": ["HR executive", "junior developer", "network admin"]
    },
    "Ransomware": {
        "openings": [
            "A {role} notices that files on a shared drive have the extension '.locked'.",
            "Users report they can no longer open project files."
        ],
        "payloads": [
            "The note demands cryptocurrency payment within 48 hours.",
            "Backups on a connected share also appear to be encrypted."
        ],
        "roles": ["system admin", "IT support engineer", "SOC analyst"]
    },
    "CloudMisconfig": {
        "openings": [
            "A {role} discovers that a storage bucket containing logs is publicly accessible.",
            "External researchers report an open {brand} database on the internet."
        ],
        "payloads": [
            "Several IPs from unknown regions have accessed the bucket.",
            "The database contains configuration backups and credentials."
        ],
        "brands": ["S3 bucket", "Blob storage", "Cloud SQL"],
        "roles": ["cloud engineer", "DevOps engineer", "security architect"]
    }
}


def generate_ai_scenario():
    threat_type = random.choice(list(THREAT_TEMPLATES.keys()))
    tmpl = THREAT_TEMPLATES[threat_type]
    brand = random.choice(tmpl.get("brands", ["Company Portal"]))
    role = random.choice(tmpl.get("roles", ["employee"]))

    opening = random.choice(tmpl["openings"]).format(brand=brand, role=role)
    payload = random.choice(tmpl["payloads"]).format(id=random.randint(1000, 9999))
    description = opening + " " + payload

    difficulty = random.choice(["Easy", "Medium", "Hard"])
    severity = random.choice(["Low", "Medium", "High", "Critical"])
    impact = random.choice(["Limited", "Department", "Organization-wide"])

    if severity == "Critical":
        detection_time = random.randint(5, 30)
        response_time = random.randint(30, 120)
    else:
        detection_time = random.randint(15, 90)
        response_time = random.randint(45, 240)

    if threat_type == "Phishing":
        incident_name = f"Phishing Attack on {brand}"
        options = {
            "A": "Click the link/open the attachment.",
            "B": "Report the email via official channel and delete it.",
            "C": "Forward it to colleagues to ask if it is legit."
        }
        correct = "B"
    elif threat_type == "Ransomware":
        incident_name = "Ransomware Outbreak on File Server"
        options = {
            "A": "Reboot machines and hope note disappears.",
            "B": "Isolate affected hosts and inform incident response.",
            "C": "Pay the ransom quickly to minimize downtime."
        }
        correct = "B"
    else:  # CloudMisconfig
        incident_name = f"Cloud Misconfiguration in {brand}"
        options = {
            "A": "Ignore it because logs are not important.",
            "B": "Restrict access, rotate keys and review access logs.",
            "C": "Delete the resource without investigation."
        }
        correct = "B"

    return {
        "incident_name": incident_name,
        "description": description,
        "options": options,
        "correct_option": correct,
        "meta": {
            "threat_type": threat_type,
            "difficulty": difficulty,
            "severity": severity,
            "impact": impact,
            "detection_time": detection_time,
            "response_time": response_time
        }
    }


# ---------------- CHATBOT ----------------


class SimpleChatbot:
    def __init__(self, app_ref=None):
        self.app = app_ref

    def reply(self, text: str) -> str:
        t = text.lower().strip()

        if t in ("hi", "hello", "hey"):
            return "Hello analyst. Tell me what confuses you in this incident."

        if "what should i do" in t or "next step" in t:
            return ("Start with containment, then collect evidence. "
                    "Pick the option that limits impact without destroying logs.")

        meta = None
        if self.app is not None:
            inc = self.app.incidents[self.app.current_index]
            meta = inc.get("meta", {})

        if "phishing" in t or (meta and meta.get("threat_type") == "Phishing"):
            return ("For phishing: verify sender domain, hover over links, "
                    "check previous communications and report via the phishing channel "
                    "instead of replying or clicking anything.")

        if "ransomware" in t or (meta and meta.get("threat_type") == "Ransomware"):
            return ("For ransomware: immediately isolate affected hosts, "
                    "disable shared drives, notify incident response, "
                    "then preserve volatile evidence before reimaging.")

        if "cloud" in t or "bucket" in t or (meta and meta.get("threat_type") == "CloudMisconfig"):
            return ("For cloud misconfigurations: remove public access, rotate any exposed "
                    "credentials, enable detailed logging and review who accessed the data.")

        if "severity" in t:
            return ("Severity reflects business impact and urgency. High/critical incidents "
                    "should trigger faster response and broader communication.")

        if "mttd" in t or "mttr" in t:
            return ("MTTD is how long you took to detect the incident. "
                    "MTTR is how long you took to fully recover. Lower is better for both.")

        return ("Think like a responder: what action reduces risk fastest "
                "without losing evidence? Compare each option to that principle.")


# ---------------- MAIN APP ----------------


class IRSimulatorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Incident Response Simulator")
        self.root.geometry("1250x700")
        self.root.configure(bg=BG_MAIN)

        self.selected_option = tk.StringVar(master=self.root)
        self.current_view = tk.StringVar(master=self.root, value="Objective")
        self.analysts = ["Analyst A", "Analyst B"]
        self.phase = 1
        self.current_analyst = tk.StringVar(master=self.root, value=self.analysts[0])
        self.scoreboard = {a: 0 for a in self.analysts}
        self.correct_streak = 0
        self.badge_text = tk.StringVar(master=self.root, value="No badge yet")
        self.level_text = tk.StringVar(master=self.root, value="Level 1")
        self.streak_text = tk.StringVar(master=self.root, value="Streak: 0")
        self.total_score = 0
        self.incidents = [generate_ai_scenario() for _ in range(SESSION_SIZE)]
        self.current_index = 0
        self.session_over = False
        self.incident_log = []

        self.used_isolate = False
        self.used_traffic = False

        self.chatbot = SimpleChatbot(app_ref=self)

        self.build_header()
        self.build_body()
        self.load_current_incident()

    # ---------- GUI SECTIONS ----------

    def build_header(self):
        header = tk.Frame(self.root, bg=BG_MAIN)
        header.pack(fill="x", pady=5)

        tk.Label(
            header, text="INCIDENT RESPONSE SIMULATOR",
            bg=BG_MAIN, fg=FG_TEXT,
            font=("Segoe UI", 18, "bold")
        ).pack(side="left", padx=20)

        ttk.Button(header, text="Open Project File",
                   command=self.open_project_file).pack(side="left", padx=10)

        nav = tk.Frame(header, bg=BG_MAIN)
        nav.pack(side="left", padx=40)
        for i, name in enumerate(["Objective", "Incident", "Actions"]):
            tk.Button(
                nav, text=name, width=12,
                command=lambda v=name: self.switch_view(v),
                bg=BG_BUTTON, fg=FG_TEXT, bd=0,
                activebackground=ACCENT, activeforeground=FG_TEXT
            ).grid(row=0, column=i, padx=3)

        right = tk.Frame(header, bg=BG_MAIN)
        right.pack(side="right", padx=10)

        self.meta_label = tk.Label(right, bg=BG_MAIN, fg=FG_MUTED,
                                   font=("Segoe UI", 9))
        self.meta_label.pack(anchor="e")

        self.live_status_var = tk.StringVar(
            master=self.root, value="Status: Analyst A starting Phase 1"
        )
        tk.Label(right, textvariable=self.live_status_var,
                 bg=BG_MAIN, fg=FG_MUTED, font=("Segoe UI", 9)).pack(anchor="e")

        self.progress_var = tk.DoubleVar(master=self.root, value=0)
        ttk.Progressbar(
            right, variable=self.progress_var,
            maximum=2 * SESSION_SIZE, length=220
        ).pack(anchor="e", pady=3)

    def build_body(self):
        body = tk.Frame(self.root, bg=BG_MAIN)
        body.pack(fill="both", expand=True, padx=10, pady=5)

        left = tk.Frame(body, bg=BG_MAIN)
        left.pack(side="left", fill="both", expand=True)

        info = tk.Frame(left, bg=BG_MAIN)
        info.pack(fill="x")
        tk.Label(info, text="Phase:", bg=BG_MAIN, fg=FG_MUTED,
                 font=("Segoe UI", 9)).pack(side="left")
        self.phase_label = tk.Label(
            info, text="Phase 1 – Analyst A",
            bg=BG_MAIN, fg=FG_TEXT, font=("Segoe UI", 9, "bold")
        )
        self.phase_label.pack(side="left", padx=4)
        tk.Label(info, textvariable=self.current_analyst,
                 bg=BG_MAIN, fg=FG_MUTED, font=("Segoe UI", 9)).pack(side="left", padx=15)
        tk.Label(info, textvariable=self.badge_text,
                 bg=BG_MAIN, fg=ACCENT, font=("Segoe UI", 9, "bold")).pack(side="right", padx=10)
        tk.Label(info, textvariable=self.level_text,
                 bg=BG_MAIN, fg=FG_MUTED, font=("Segoe UI", 9)).pack(side="right", padx=10)
        tk.Label(info, textvariable=self.streak_text,
                 bg=BG_MAIN, fg=FG_MUTED, font=("Segoe UI", 9)).pack(side="right", padx=10)

        self.objective_panel = tk.Frame(left, bg=BG_PANEL)
        self.objective_panel.pack(fill="x", pady=(5, 10))

        tk.Label(self.objective_panel, text="OBJECTIVE",
                 bg=BG_PANEL, fg=FG_TEXT,
                 font=("Segoe UI", 14, "bold"),
                 anchor="w").pack(fill="x", padx=15, pady=(10, 4))

        self.incident_name_var = tk.StringVar(master=self.root)
        tk.Label(self.objective_panel, textvariable=self.incident_name_var,
                 bg=BG_PANEL, fg=ACCENT,
                 font=("Segoe UI", 11, "bold"),
                 anchor="w").pack(fill="x", padx=15, pady=(0, 4))

        self.objective_text = tk.Label(
            self.objective_panel, text="",
            bg=BG_PANEL, fg=FG_TEXT,
            font=("Segoe UI", 11),
            anchor="w", justify="left", wraplength=650
        )
        self.objective_text.pack(fill="x", padx=15, pady=(0, 10))

        self.actions_panel = tk.Frame(left, bg=BG_PANEL)
        self.actions_panel.pack(fill="both", expand=True)

        tk.Label(self.actions_panel, text="ACTIONS",
                 bg=BG_PANEL, fg=FG_TEXT,
                 font=("Segoe UI", 14, "bold"),
                 anchor="w").pack(fill="x", padx=15, pady=(10, 4))

        self.action_description = tk.Label(
            self.actions_panel, text="",
            bg=BG_PANEL, fg=FG_TEXT,
            font=("Segoe UI", 11),
            anchor="w", justify="left", wraplength=650
        )
        self.action_description.pack(fill="x", padx=15, pady=(0, 10))

        opt_frame = tk.Frame(self.actions_panel, bg=BG_PANEL)
        opt_frame.pack(fill="x", padx=15, pady=(0, 10))
        self.option_buttons = {}
        for key in ["A", "B", "C"]:
            rb = tk.Radiobutton(
                opt_frame, text="", value=key,
                variable=self.selected_option,
                bg=BG_PANEL, fg=FG_TEXT,
                selectcolor=BG_PANEL,
                activebackground=BG_PANEL,
                activeforeground=ACCENT,
                anchor="w", justify="left"
            )
            rb.pack(fill="x", pady=2, anchor="w")
            self.option_buttons[key] = rb

        bottom_actions = tk.Frame(self.actions_panel, bg=BG_PANEL)
        bottom_actions.pack(fill="x", padx=15, pady=(5, 10))

        self.submit_button = tk.Button(
            bottom_actions, text="Submit Answer",
            bg=BG_BUTTON, fg=FG_TEXT, bd=0,
            width=15, pady=6,
            activebackground=ACCENT, activeforeground=FG_TEXT,
            command=self.submit_answer
        )
        self.submit_button.pack(side="left", padx=(0, 5))

        self.next_button = tk.Button(
            bottom_actions, text="Next Incident",
            bg=BG_BUTTON, fg=FG_TEXT, bd=0,
            width=15, pady=6,
            state="disabled",
            activebackground=ACCENT, activeforeground=FG_TEXT,
            command=self.next_incident
        )
        self.next_button.pack(side="left", padx=5)

        tk.Button(
            bottom_actions, text="Analyze Traffic",
            bg=BG_BUTTON, fg=FG_TEXT, bd=0,
            width=15, pady=6,
            activebackground=ACCENT, activeforeground=FG_TEXT,
            command=self.on_analyze_traffic
        ).pack(side="right", padx=(5, 0))

        tk.Button(
            bottom_actions, text="Isolate System",
            bg=BG_BUTTON, fg=FG_TEXT, bd=0,
            width=15, pady=6,
            activebackground=ALERT, activeforeground=FG_TEXT,
            command=self.on_isolate_system
        ).pack(side="right", padx=5)

        toolbox = ttk.Notebook(left)
        toolbox.pack(fill="x", pady=(5, 0))

        self.tab_scenarios = ttk.Frame(toolbox)
        self.tab_reports = ttk.Frame(toolbox)
        self.tab_settings = ttk.Frame(toolbox)
        toolbox.add(self.tab_scenarios, text="Scenarios")
        toolbox.add(self.tab_reports, text="Reports")
        toolbox.add(self.tab_settings, text="Settings")
        self.build_toolbox()

        right = tk.Frame(body, bg=BG_MAIN)
        right.pack(side="right", fill="y")

        self.build_network_panel(right)
        self.build_chatbot_panel(right)
        self.build_dashboard_panel(right)

    def build_toolbox(self):
        container = tk.Frame(self.tab_scenarios, bg=BG_PANEL)
        container.pack(fill="both", expand=True)

        header = tk.Frame(container, bg=BG_PANEL)
        header.pack(fill="x", padx=8, pady=(6, 2))
        tk.Label(
            header, text="Loaded Incidents",
            bg=BG_PANEL, fg=FG_TEXT,
            font=("Segoe UI", 10, "bold")
        ).pack(side="left")
        tk.Label(
            header,
            text="Select an incident and click Jump to start there.",
            bg=BG_PANEL, fg=FG_MUTED,
            font=("Segoe UI", 8)
        ).pack(side="right")

        list_frame = tk.Frame(container, bg=BG_PANEL)
        list_frame.pack(fill="both", expand=True, padx=8, pady=(0, 6))

        self.scenario_list = tk.Listbox(
            list_frame, height=5,
            bg="#111827", fg=FG_TEXT,
            selectbackground=ACCENT, selectforeground="white",
            relief="flat", activestyle="none"
        )
        self.scenario_list.pack(side="left", fill="both", expand=True)

        for idx, inc in enumerate(self.incidents, 1):
            name = f"{idx}. {inc['incident_name']}"
            self.scenario_list.insert(tk.END, name)
            if idx % 2 == 0:
                self.scenario_list.itemconfig(tk.END, bg="#0b1220")

        scrollbar = tk.Scrollbar(list_frame, command=self.scenario_list.yview)
        scrollbar.pack(side="right", fill="y")
        self.scenario_list.config(yscrollcommand=scrollbar.set)

        btn_row = tk.Frame(container, bg=BG_PANEL)
        btn_row.pack(fill="x", padx=8, pady=(0, 8))
        ttk.Button(btn_row, text="Jump to Selected",
                   command=self.jump_to_selected_incident).pack(side="right")

        tk.Label(self.tab_reports, text="Session Reports",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=8, pady=(8, 2))
        ttk.Button(self.tab_reports, text="Generate Report",
                   command=self.generate_report).pack(pady=4, padx=8, anchor="w")
        ttk.Button(self.tab_reports, text="Open Last Report",
                   command=self.open_report_file).pack(pady=2, padx=8, anchor="w")

        tk.Label(self.tab_settings, text="Game Settings",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=8, pady=(8, 4))
        tk.Label(self.tab_settings,
                 text=f"Difficulty weights: {DIFFICULTY_WEIGHTS}",
                 fg=FG_MUTED).pack(anchor="w", padx=8)
        tk.Label(self.tab_settings,
                 text="Edit these values in code for now.",
                 fg=FG_MUTED, font=("Segoe UI", 8)).pack(anchor="w", padx=8, pady=(0, 8))

    def build_network_panel(self, parent):
        panel = tk.Frame(parent, bg=BG_PANEL, width=260, height=220)
        panel.pack(fill="x", padx=(10, 0), pady=(0, 8))
        panel.pack_propagate(False)
        tk.Label(panel, text="NETWORK",
                 bg=BG_PANEL, fg=FG_TEXT,
                 font=("Segoe UI", 13, "bold")).pack(pady=(8, 4))
        canvas = tk.Canvas(panel, bg=BG_PANEL, highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        cx, cy, r = 130, 90, 24
        canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=ALERT, outline="")
        canvas.create_text(cx, cy, text="!", fill="white", font=("Segoe UI", 16, "bold"))
        coords = [(50, 40), (210, 40), (50, 150), (210, 150)]
        for x, y in coords:
            canvas.create_rectangle(x - 22, y - 14, x + 22, y + 14,
                                    outline=ACCENT, width=2)
            canvas.create_line(cx, cy, x, y, fill="#4b5563")

    def build_chatbot_panel(self, parent):
        frame = tk.Frame(parent, bg=BG_PANEL, width=260, height=230, bd=1, relief="solid")
        frame.pack(fill="x", padx=(10, 0), pady=(0, 8))
        frame.pack_propagate(False)

        tk.Label(
            frame, text="ASSISTANT",
            bg=BG_PANEL, fg=FG_TEXT,
            font=("Segoe UI", 13, "bold")
        ).pack(pady=(6, 2))

        sub = tk.Label(
            frame,
            text="Ask about steps, threat type,\n"
                 "or metrics like MTTD/MTTR.",
            bg=BG_PANEL, fg=FG_MUTED,
            font=("Segoe UI", 8), justify="center"
        )
        sub.pack(pady=(0, 4))

        self.chat_history = tk.Text(
            frame, height=6, bg="#020617", fg=FG_TEXT,
            relief="flat", wrap="word", state="disabled"
        )
        self.chat_history.pack(fill="both", expand=True, padx=8, pady=(0, 4))

        entry_row = tk.Frame(frame, bg=BG_PANEL)
        entry_row.pack(fill="x", padx=8, pady=(0, 8))

        self.chat_entry = tk.Entry(
            entry_row, bg=BG_BUTTON, fg=FG_TEXT,
            relief="flat"
        )
        self.chat_entry.pack(side="left", fill="x", expand=True)
        self.chat_entry.insert(0, "Ask a question about this incident…")

        def clear_placeholder(event):
            if self.chat_entry.get().startswith("Ask a question"):
                self.chat_entry.delete(0, tk.END)
        self.chat_entry.bind("<FocusIn>", clear_placeholder)

        tk.Button(
            entry_row, text="Ask",
            bg=BG_BUTTON, fg=FG_TEXT, bd=0,
            activebackground=ACCENT, activeforeground=FG_TEXT,
            command=self.on_chat_ask
        ).pack(side="left", padx=(4, 0))

    def build_dashboard_panel(self, parent):
        frame = tk.Frame(parent, bg=BG_PANEL, width=260, height=220)
        frame.pack(fill="x", padx=(10, 0), pady=(0, 8))
        frame.pack_propagate(False)
        tk.Label(frame, text="METRICS DASHBOARD",
                 bg=BG_PANEL, fg=FG_TEXT,
                 font=("Segoe UI", 13, "bold")).pack(pady=(8, 4))

        self.total_responses_var = tk.StringVar(master=self.root, value="0")
        self.mttd_var = tk.StringVar(master=self.root, value="0 min")
        self.mttr_var = tk.StringVar(master=self.root, value="0 min")
        self.score_a_var = tk.StringVar(master=self.root, value="0")
        self.score_b_var = tk.StringVar(master=self.root, value="0")
        self.acc_a_var = tk.StringVar(master=self.root, value="0%")
        self.acc_b_var = tk.StringVar(master=self.root, value="0%")

        def row(label, var):
            r = tk.Frame(frame, bg=BG_PANEL)
            r.pack(fill="x", padx=8)
            tk.Label(r, text=label, bg=BG_PANEL, fg=FG_MUTED,
                     font=("Segoe UI", 9)).pack(side="left")
            tk.Label(r, textvariable=var, bg=BG_PANEL, fg=FG_TEXT,
                     font=("Segoe UI", 9, "bold")).pack(side="right")

        row("Responses:", self.total_responses_var)
        row("MTTD:", self.mttd_var)
        row("MTTR:", self.mttr_var)
        row("Score A:", self.score_a_var)
        row("Score B:", self.score_b_var)
        row("Acc A:", self.acc_a_var)
        row("Acc B:", self.acc_b_var)

    # ---------- helpers ----------

    def switch_view(self, view):
        self.current_view.set(view)
        inc = self.incidents[self.current_index]
        meta = inc["meta"]

        if view == "Objective":
            self.objective_text.config(
                text="Detect and contain the incident while minimizing business impact."
            )
            self.action_description.config(text=inc["description"])
        elif view == "Incident":
            self.objective_text.config(
                text=f"Threat: {meta['threat_type']} | Difficulty: {meta['difficulty']}\n"
                     f"Severity: {meta['severity']} | Impact: {meta['impact']}"
            )
            self.action_description.config(
                text="Review alerts, logs and context before deciding the best response."
            )
        else:  # Actions
            self.objective_text.config(
                text="Choose the best first response action from the options below."
            )
            self.action_description.config(text=inc["description"])

    def open_project_file(self):
        path = PROJECT_FILE_PATH
        if not os.path.exists(path):
            for ext in (".pdf", ".html", ".htm", ".docx", ".txt"):
                if os.path.exists(path + ext):
                    path = path + ext
                    break
        if not os.path.exists(path):
            messagebox.showerror("Project file", "projectinfo file not found.")
            return
        try:
            if sys.platform.startswith("win"):
                os.startfile(path)
            elif sys.platform == "darwin":
                os.system(f'open "{path}"')
            else:
                os.system(f'xdg-open "{path}"')
        except Exception as e:
            messagebox.showerror("Project file", str(e))

    def jump_to_selected_incident(self):
        try:
            idx = self.scenario_list.curselection()[0]
        except IndexError:
            return
        self.current_index = idx
        self.phase = 1
        self.current_analyst.set(self.analysts[0])
        self.load_current_incident()

    def open_report_file(self):
        if not os.path.exists("incident_report.txt"):
            messagebox.showinfo("Report", "No report file found yet.")
            return
        try:
            if sys.platform.startswith("win"):
                os.startfile("incident_report.txt")
            elif sys.platform == "darwin":
                os.system('open "incident_report.txt"')
            else:
                os.system('xdg-open "incident_report.txt"')
        except Exception as e:
            messagebox.showerror("Report", str(e))

    # ---------- chatbot ----------

    def on_chat_ask(self):
        text = self.chat_entry.get().strip()
        if not text:
            return
        self.chat_entry.delete(0, tk.END)
        self._append_chat("You", text)

        self._append_chat("Assistant", "…typing", temporary=True)
        self.root.after(400, lambda: self._bot_reply(text))

    def _bot_reply(self, user_text):
        last_index = self.chat_history.index("end-2l")
        last_line = self.chat_history.get(last_index, "end-1c")
        if "…typing" in last_line:
            self.chat_history.config(state="normal")
            self.chat_history.delete(last_index, "end")
            self.chat_history.config(state="disabled")

        reply = self.chatbot.reply(user_text)
        self._append_chat("Assistant", reply)

    def _append_chat(self, who, msg, temporary=False):
        self.chat_history.config(state="normal")
        self.chat_history.insert(tk.END, f"{who}: {msg}\n")
        self.chat_history.config(state="disabled")
        self.chat_history.see(tk.END)

    # ---------- scenario flow ----------

    def load_current_incident(self):
        self.used_isolate = False
        self.used_traffic = False

        inc = self.incidents[self.current_index]
        meta = inc["meta"]
        self.selected_option.set("")
        self.incident_name_var.set(inc["incident_name"])
        self.objective_text.config(
            text="Detect and contain the current incident without causing unnecessary impact."
        )
        self.action_description.config(text=inc["description"])
        for k, btn in self.option_buttons.items():
            btn.config(text=f"{k}) {inc['options'][k]}")

        self.meta_label.config(
            text=f"{meta['threat_type']} | {meta['difficulty']} | "
                 f"Sev: {meta['severity']} | Impact: {meta['impact']}"
        )
        who = "Analyst A" if self.phase == 1 else "Analyst B"
        self.phase_label.config(
            text="Phase 1 – Analyst A" if self.phase == 1 else "Phase 2 – Analyst B"
        )
        self.current_analyst.set(who)
        self.live_status_var.set(
            f"Status: {who} answering incident {self.current_index + 1}/{SESSION_SIZE}"
        )
        self.submit_button.config(state="normal")
        self.next_button.config(state="disabled")

    def on_analyze_traffic(self):
        messagebox.showinfo(
            "Analyze Traffic",
            "Hint: Look for unusual outbound connections, large data transfers, "
            "and new domains contacted after the compromise."
        )
        if not self.used_traffic:
            self.used_traffic = True
            self.total_score += 2
            self.level_text.set(self.level_text.get() + " (log +2)")

    def on_isolate_system(self):
        messagebox.showinfo(
            "Isolate System",
            "Hint: Early containment (isolating affected hosts) helps prevent lateral movement."
        )
        if not self.used_isolate:
            self.used_isolate = True
            self.total_score += 2
            self.level_text.set(self.level_text.get() + " (contain +2)")

    def submit_answer(self):
        if self.session_over:
            return
        choice = self.selected_option.get()
        if not choice:
            messagebox.showwarning("Select option", "Choose a response first.")
            return

        inc = self.incidents[self.current_index]
        meta = inc["meta"]
        correct = inc["correct_option"]
        analyst = self.current_analyst.get()
        is_correct = (choice == correct)

        base_points = DIFFICULTY_WEIGHTS.get(meta["difficulty"], 10)
        points = 0

        if is_correct:
            self.correct_streak += 1
            points += base_points
            if self.correct_streak >= STREAK_BONUS_THRESHOLD:
                points += STREAK_BONUS_POINTS
        else:
            self.correct_streak = 0

        self.scoreboard[analyst] += points
        self.total_score += points

        self.streak_text.set(f"Streak: {self.correct_streak}")

        if self.total_score >= LEVEL_THRESHOLDS[2]:
            self.level_text.set("Level 4: IR Champion")
        elif self.total_score >= LEVEL_THRESHOLDS[1]:
            self.level_text.set("Level 3: Incident Pro")
        elif self.total_score >= LEVEL_THRESHOLDS[0]:
            self.level_text.set("Level 2: First Responder")
        else:
            self.level_text.set("Level 1: Trainee")

        if self.correct_streak >= 5:
            self.badge_text.set("Badge: On Fire (5+ correct)")
        elif self.correct_streak >= STREAK_BONUS_THRESHOLD:
            self.badge_text.set("Badge: Hot Streak")
        elif self.total_score >= 80:
            self.badge_text.set("Badge: Consistent Performer")
        else:
            self.badge_text.set("No badge yet")

        self.incident_log.append({
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "phase": self.phase,
            "incident_number": self.current_index + 1,
            "incident_name": inc["incident_name"],
            "threat_type": meta["threat_type"],
            "difficulty": meta["difficulty"],
            "severity": meta["severity"],
            "impact": meta["impact"],
            "detection_time": meta["detection_time"],
            "response_time": meta["response_time"],
            "user_choice": choice,
            "correct_choice": correct,
            "is_correct": is_correct,
            "analyst": analyst,
            "base_points": base_points,
            "score_awarded": points,
            "description": inc["description"]
        })

        self.progress_var.set(len(self.incident_log))

        self.submit_button.config(state="disabled")
        self.next_button.config(state="normal")
        self.live_status_var.set(f"Status: {analyst} answered. Click Next Incident.")

    def next_incident(self):
        if self.session_over:
            return
        self.current_index += 1
        if self.current_index >= SESSION_SIZE:
            if self.phase == 1:
                self.phase = 2
                self.current_index = 0
                self.load_current_incident()
            else:
                self.session_over = True
                self.update_dashboard()
                messagebox.showinfo("Session complete",
                                    "Both analysts finished. Metrics updated on dashboard.")
        else:
            self.load_current_incident()

    # ---------- metrics & report ----------

    def update_dashboard(self):
        total_responses = len(self.incident_log)
        if total_responses == 0:
            return
        total_det = sum(i["detection_time"] for i in self.incident_log)
        total_resp = sum(i["response_time"] for i in self.incident_log)
        mttd = total_det / total_responses
        mttr = total_resp / total_responses
        self.total_responses_var.set(str(total_responses))
        self.mttd_var.set(f"{mttd:.1f} min")
        self.mttr_var.set(f"{mttr:.1f} min")

        resp_A = [r for r in self.incident_log if r["analyst"] == "Analyst A"]
        resp_B = [r for r in self.incident_log if r["analyst"] == "Analyst B"]
        acc_A = (sum(1 for r in resp_A if r["is_correct"]) / len(resp_A) * 100) if resp_A else 0
        acc_B = (sum(1 for r in resp_B if r["is_correct"]) / len(resp_B) * 100) if resp_B else 0
        self.score_a_var.set(str(self.scoreboard["Analyst A"]))
        self.score_b_var.set(str(self.scoreboard["Analyst B"]))
        self.acc_a_var.set(f"{acc_A:.1f}%")
        self.acc_b_var.set(f"{acc_B:.1f}%")

    def generate_report(self):
        if not self.incident_log:
            messagebox.showinfo("Report", "No responses yet.")
            return
        self.update_dashboard()
        filename = "incident_report.txt"
        total_responses = len(self.incident_log)
        total_det = sum(i["detection_time"] for i in self.incident_log)
        total_resp = sum(i["response_time"] for i in self.incident_log)
        mttd = total_det / total_responses
        mttr = total_resp / total_responses

        resp_A = [r for r in self.incident_log if r["analyst"] == "Analyst A"]
        resp_B = [r for r in self.incident_log if r["analyst"] == "Analyst B"]
        acc_A = (sum(1 for r in resp_A if r["is_correct"]) / len(resp_A) * 100) if resp_A else 0
        acc_B = (sum(1 for r in resp_B if r["is_correct"]) / len(resp_B) * 100) if resp_B else 0

        lines = [
            "CYBERSECURITY INCIDENT TRAINING REPORT",
            f"Generated at: {datetime.now().isoformat(timespec='seconds')}",
            "",
            f"Incidents: {SESSION_SIZE}",
            f"Total responses: {total_responses} (Phase 1: A, Phase 2: B)",
            f"Mean Time To Detect (MTTD): {mttd:.1f} minutes",
            f"Mean Time To Respond (MTTR): {mttr:.1f} minutes",
            "",
            f"Analyst A: {self.scoreboard['Analyst A']} pts, {acc_A:.1f}% correct",
            f"Analyst B: {self.scoreboard['Analyst B']} pts, {acc_B:.1f}% correct",
            f"Total Score: {self.total_score}",
            "",
            "Detailed Responses:",
            "-" * 60
        ]
        for inc in self.incident_log:
            lines.extend([
                f"Incident {inc['incident_number']} (Phase {inc['phase']}): {inc['incident_name']}",
                f"  Time: {inc['timestamp']}",
                f"  Analyst: {inc['analyst']}",
                f"  Threat: {inc['threat_type']} | Difficulty: {inc['difficulty']}",
                f"  Severity: {inc['severity']} | Impact: {inc['impact']}",
                f"  Detection Time: {inc['detection_time']} min",
                f"  Response Time: {inc['response_time']} min",
                f"  Choice: {inc['user_choice']} (correct: {inc['correct_choice']})",
                f"  Correct?: {inc['is_correct']}",
                f"  Score awarded: {inc['score_awarded']}",
                "-" * 60
            ])

        with open(filename, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        messagebox.showinfo("Report", f"Report saved as {filename}.")


def main():
    root = tk.Tk()
    app = IRSimulatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
