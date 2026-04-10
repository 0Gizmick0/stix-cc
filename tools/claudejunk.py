#!/usr/bin/env python3
"""
claudejunk — STIX Audit Log Manager
Compresses old audit sessions into single summary lines.
No data deleted. Provenance preserved. Bootstrap stays lean.

Call from anywhere: claudejunk
"""

import tkinter as tk
from tkinter import ttk, messagebox
import re
import time
from datetime import datetime
from pathlib import Path

FORGE_DB = Path(__file__).resolve().parent.parent / "data" / "projects"
POLL_MS   = 2000


class ClaudeJunk:

    def __init__(self, root):
        self.root = root
        self.root.title("claudejunk — STIX Audit Manager")
        self.root.geometry("1100x720")
        self.root.configure(bg="#1e1e1e")

        self.audit_files   = {}
        self.file_sizes    = {}
        self.sessions_cache = []
        self.selected_idx  = None

        self._build_ui()
        self._load_all_audits()
        self._start_watcher()

    # ------------------------------------------------------------------ UI --

    def _build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")

        # ── top bar ──────────────────────────────────────────────────────────
        top = tk.Frame(self.root, bg="#111", height=40)
        top.pack(fill=tk.X)

        try:
            from PIL import Image, ImageTk
            _img = Image.open(Path(__file__).parent / "claude_icon.png").resize((32, 32), Image.NEAREST)
            self._icon = ImageTk.PhotoImage(_img)
            tk.Label(top, image=self._icon, bg="#111").pack(side=tk.LEFT, padx=(12, 4), pady=6)
        except Exception:
            pass
        tk.Label(top, text="claudejunk", fg="#e67e22", bg="#111",
                 font=("Courier", 18, "bold")).pack(side=tk.LEFT, padx=(0, 12), pady=6)

        self.live_var = tk.StringVar(value="● WATCHING")
        tk.Label(top, textvariable=self.live_var, fg="#2ecc71", bg="#111",
                 font=("Courier", 10)).pack(side=tk.RIGHT, padx=12)

        # ── main pane ─────────────────────────────────────────────────────────
        pane = tk.PanedWindow(self.root, orient=tk.HORIZONTAL, bg="#1e1e1e",
                               sashwidth=4, sashrelief=tk.FLAT)
        pane.pack(fill=tk.BOTH, expand=True)

        # left panel
        left = tk.Frame(pane, bg="#252526", width=280)
        pane.add(left, minsize=220)

        tk.Label(left, text="PROJECT", fg="#888", bg="#252526",
                 font=("Courier", 9)).pack(anchor=tk.W, padx=10, pady=(10, 2))

        self.project_var = tk.StringVar()
        self.project_combo = ttk.Combobox(left, textvariable=self.project_var,
                                           state="readonly", font=("Courier", 10))
        self.project_combo.pack(fill=tk.X, padx=10, pady=(0, 8))
        self.project_combo.bind("<<ComboboxSelected>>", self._on_project_change)

        tk.Label(left, text="SESSIONS", fg="#888", bg="#252526",
                 font=("Courier", 9)).pack(anchor=tk.W, padx=10)

        lb_frame = tk.Frame(left, bg="#252526")
        lb_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)

        sb = tk.Scrollbar(lb_frame, bg="#333")
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        self.session_list = tk.Listbox(lb_frame, yscrollcommand=sb.set,
                                        bg="#1e1e1e", fg="#d4d4d4",
                                        selectbackground="#e67e22",
                                        selectforeground="#fff",
                                        font=("Courier", 10),
                                        relief=tk.FLAT, borderwidth=0)
        self.session_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.config(command=self.session_list.yview)
        self.session_list.bind("<<ListboxSelect>>", self._on_session_select)

        # buttons
        btn_cfg = dict(bg="#e67e22", fg="white", font=("Courier", 10, "bold"),
                       relief=tk.FLAT, padx=6, pady=6, cursor="hand2")

        tk.Button(left, text="COMPRESS SELECTED",
                  command=self._compress_session, **btn_cfg).pack(
                  fill=tk.X, padx=10, pady=(8, 3))

        tk.Button(left, text="COMPRESS ALL OLD  (keep latest)",
                  command=self._compress_all_old,
                  **{**btn_cfg, "bg": "#c0392b"}).pack(
                  fill=tk.X, padx=10, pady=(0, 10))

        # right panel
        right = tk.Frame(pane, bg="#1e1e1e")
        pane.add(right, minsize=500)

        hdr = tk.Frame(right, bg="#252526")
        hdr.pack(fill=tk.X)

        self.session_label = tk.Label(hdr, text="select a session",
                                       fg="#d4d4d4", bg="#252526",
                                       font=("Courier", 11, "bold"))
        self.session_label.pack(side=tk.LEFT, padx=12, pady=8)

        self.size_label = tk.Label(hdr, text="", fg="#888", bg="#252526",
                                    font=("Courier", 9))
        self.size_label.pack(side=tk.RIGHT, padx=12)

        txt_frame = tk.Frame(right, bg="#1e1e1e")
        txt_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        sb2 = tk.Scrollbar(txt_frame)
        sb2.pack(side=tk.RIGHT, fill=tk.Y)

        self.entry_text = tk.Text(txt_frame, yscrollcommand=sb2.set,
                                   wrap=tk.WORD, font=("Courier", 10),
                                   bg="#1e1e1e", fg="#d4d4d4",
                                   insertbackground="#d4d4d4",
                                   relief=tk.FLAT, state=tk.DISABLED,
                                   padx=8, pady=8)
        self.entry_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb2.config(command=self.entry_text.yview)

        # status bar
        self.status_var = tk.StringVar(value="ready")
        tk.Label(self.root, textvariable=self.status_var, anchor=tk.W,
                 bg="#007acc", fg="white", font=("Courier", 9),
                 padx=8).pack(fill=tk.X, side=tk.BOTTOM)

    # --------------------------------------------------------- data loading --

    def _load_all_audits(self):
        self.audit_files = {}
        projects_dir = FORGE_DB / "projects"
        if not projects_dir.exists():
            self.status_var.set(f"FORGE_DB not found at {FORGE_DB}")
            return

        for p in sorted(projects_dir.iterdir()):
            if p.is_dir():
                log = p / "audit_log.md"
                if log.exists():
                    self.audit_files[p.name] = log
                    self.file_sizes[str(log)] = log.stat().st_size

        names = list(self.audit_files.keys())
        self.project_combo["values"] = names
        if names:
            self.project_combo.set(names[0])
            self._load_sessions(names[0])

    def _load_sessions(self, project):
        self.session_list.delete(0, tk.END)
        self.sessions_cache = []

        log = self.audit_files.get(project)
        if not log:
            return

        content = log.read_text()
        sessions = self._parse_sessions(content)
        self.sessions_cache = sessions

        for s in sessions:
            tag = " [compressed]" if s["compressed"] else ""
            self.session_list.insert(tk.END, f"  {s['date']}{tag}  ({s['line_count']} lines)")

        total_lines = sum(s["line_count"] for s in sessions)
        self.status_var.set(
            f"{project} — {len(sessions)} sessions — {total_lines} lines total — "
            f"{log.stat().st_size} bytes"
        )

    def _parse_sessions(self, content):
        pattern = r'(## (?:\[COMPRESSED\] )?\d{4}-\d{2}-\d{2}[^\n]*\n.*?)(?=\n## (?:\[COMPRESSED\] )?\d{4}-\d{2}-\d{2}|\Z)'
        sessions = []
        for m in re.finditer(pattern, content, re.DOTALL):
            block = m.group(1).strip()
            lines = block.split("\n")
            header = lines[0]
            date_m = re.search(r'\d{4}-\d{2}-\d{2}', header)
            sessions.append({
                "date":       date_m.group() if date_m else "unknown",
                "header":     header,
                "content":    block,
                "line_count": len(lines),
                "compressed": "[COMPRESSED]" in header,
            })
        return sessions

    # ------------------------------------------------------- session select --

    def _on_project_change(self, _=None):
        self._load_sessions(self.project_var.get())
        self._clear_viewer()

    def _on_session_select(self, _=None):
        sel = self.session_list.curselection()
        if not sel:
            return
        self.selected_idx = sel[0]
        s = self.sessions_cache[self.selected_idx]

        self.session_label.config(text=f"{s['date']} — {s['line_count']} lines")
        self.size_label.config(
            text="compressed" if s["compressed"] else f"{len(s['content'])} chars"
        )

        self.entry_text.config(state=tk.NORMAL)
        self.entry_text.delete(1.0, tk.END)
        self.entry_text.insert(tk.END, s["content"])
        self.entry_text.config(state=tk.DISABLED)

    def _clear_viewer(self):
        self.selected_idx = None
        self.session_label.config(text="select a session")
        self.size_label.config(text="")
        self.entry_text.config(state=tk.NORMAL)
        self.entry_text.delete(1.0, tk.END)
        self.entry_text.config(state=tk.DISABLED)

    # ------------------------------------------------------- summarisation --

    def _summarise(self, session):
        c = session["content"]

        # files touched
        file_ops = re.findall(r'\|\s*[^|]+\|\s*[\w/\.\* ,]+\|\s*(Yes|No)', c)

        # violations cited
        violations = list(dict.fromkeys(re.findall(
            r'\|\s*((?:E|X|F|G|V|C|B)\d+)\s*\|', c)))

        # rules formally added this session
        rules_added = re.findall(
            r'Rule added[:\s]*((?:X|F|E|G|V|C|B)\d+)', c, re.IGNORECASE)

        # open gates count
        gates = re.findall(r'Open gates[:\s]*(\d+)', c, re.IGNORECASE)

        # events
        events = re.findall(r'Event:\s*(.+)', c)

        parts = []
        if events:
            parts.append(f"events: {', '.join(events)}")
        if file_ops:
            parts.append(f"{len(file_ops)} file ops")
        if violations:
            parts.append(f"violations: {', '.join(violations)}")
        if rules_added:
            parts.append(f"rules added: {', '.join(rules_added)}")
        if gates:
            parts.append(f"open gates: {gates[-1]}")

        return " | ".join(parts) if parts else "session recorded — no structured data extracted"

    # ---------------------------------------------------------- compression --

    def _compress_session(self):
        if self.selected_idx is None:
            messagebox.showwarning("No selection", "Select a session first.")
            return

        s = self.sessions_cache[self.selected_idx]
        if s["compressed"]:
            messagebox.showinfo("Already compressed", "This session is already compressed.")
            return

        self._do_compress([s])

    def _compress_all_old(self):
        sessions = self.sessions_cache
        if len(sessions) <= 1:
            messagebox.showinfo("Nothing to compress",
                                "Only one session exists — keeping it intact.")
            return

        targets = [s for s in sessions[:-1] if not s["compressed"]]
        if not targets:
            messagebox.showinfo("Done", "All old sessions already compressed.")
            return

        ok = messagebox.askyesno(
            "Compress old sessions",
            f"Compress {len(targets)} session(s)?\n\n"
            f"Latest session kept intact.\n"
            f"Summaries preserved — nothing deleted."
        )
        if ok:
            self._do_compress(targets)

    def _do_compress(self, targets):
        project = self.project_var.get()
        log = self.audit_files[project]
        content = log.read_text()
        compressed_count = 0

        for s in targets:
            summary = self._summarise(s)
            block = (
                f"## [COMPRESSED] {s['date']}\n"
                f"Summary: {summary}\n"
                f"Original lines: {s['line_count']} | Compressed: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
            )
            content = content.replace(s["content"], block.strip())
            compressed_count += 1

        log.write_text(content)
        self.status_var.set(
            f"Compressed {compressed_count} session(s). "
            f"File: {log.stat().st_size} bytes."
        )
        self._load_sessions(project)
        self._clear_viewer()

    # --------------------------------------------------------- file watcher --

    def _start_watcher(self):
        self.root.after(POLL_MS, self._check_updates)

    def _check_updates(self):
        changed = False
        for path_str, old_size in list(self.file_sizes.items()):
            p = Path(path_str)
            if p.exists():
                new_size = p.stat().st_size
                if new_size != old_size:
                    self.file_sizes[path_str] = new_size
                    changed = True

        if changed:
            project = self.project_var.get()
            if project:
                self._load_sessions(project)
            ts = datetime.now().strftime("%H:%M:%S")
            self.live_var.set(f"● NEW ENTRY {ts}")
            self.root.after(3000, lambda: self.live_var.set("● WATCHING"))

        self.root.after(POLL_MS, self._check_updates)


# ------------------------------------------------------------------ headless --

def headless_compress(project_name, max_age_days=7):
    """Compress audit log sessions older than max_age_days for a project.
    No GUI. Returns (compressed_count, remaining_count)."""
    projects_dir = FORGE_DB / "projects"
    project_dir = projects_dir / project_name
    log = project_dir / "audit_log.md"

    if not log.exists():
        print(f"ERROR: No audit_log.md for project '{project_name}' at {log}")
        return (0, 0)

    content = log.read_text()
    # Reuse the parsing logic
    pattern = r'(## (?:\[COMPRESSED\] )?\d{4}-\d{2}-\d{2}[^\n]*\n.*?)(?=\n## (?:\[COMPRESSED\] )?\d{4}-\d{2}-\d{2}|\Z)'
    sessions = []
    for m in re.finditer(pattern, content, re.DOTALL):
        block = m.group(1).strip()
        lines = block.split("\n")
        header = lines[0]
        date_m = re.search(r'\d{4}-\d{2}-\d{2}', header)
        sessions.append({
            "date":       date_m.group() if date_m else "unknown",
            "header":     header,
            "content":    block,
            "line_count": len(lines),
            "compressed": "[COMPRESSED]" in header,
        })

    if len(sessions) <= 1:
        print(f"Only {len(sessions)} session(s) — nothing to compress.")
        return (0, len(sessions))

    # Compress all but the latest session, if older than max_age_days
    cutoff = datetime.now() - __import__('datetime').timedelta(days=max_age_days)
    compressed_count = 0

    for s in sessions[:-1]:  # Keep latest intact
        if s["compressed"]:
            continue
        try:
            session_date = datetime.strptime(s["date"], "%Y-%m-%d")
        except ValueError:
            continue
        if session_date >= cutoff:
            continue

        # Summarise (inline version of ClaudeJunk._summarise)
        c = s["content"]
        events = re.findall(r'Event:\s*(.+)', c)
        file_ops = re.findall(r'\|\s*[^|]+\|\s*[\w/\.\* ,]+\|\s*(Yes|No)', c)
        violations = list(dict.fromkeys(re.findall(r'\|\s*((?:E|X|F|G|V|C|B)\d+)\s*\|', c)))

        parts = []
        if events:
            parts.append(f"events: {', '.join(events)}")
        if file_ops:
            parts.append(f"{len(file_ops)} file ops")
        if violations:
            parts.append(f"violations: {', '.join(violations)}")
        summary = " | ".join(parts) if parts else "session recorded"

        block_new = (
            f"## [COMPRESSED] {s['date']}\n"
            f"Summary: {summary}\n"
            f"Original lines: {s['line_count']} | Compressed: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
        )
        content = content.replace(s["content"], block_new.strip())
        compressed_count += 1

    if compressed_count > 0:
        log.write_text(content)
        print(f"Compressed {compressed_count} session(s) for '{project_name}'. File: {log.stat().st_size} bytes.")
    else:
        print(f"No sessions older than {max_age_days} days to compress.")

    remaining = len([s for s in sessions if not s["compressed"]]) - compressed_count
    return (compressed_count, remaining)


# ------------------------------------------------------------------ entry --

def main():
    import argparse
    parser = argparse.ArgumentParser(description="claudejunk — STIX Audit Log Manager")
    parser.add_argument("--headless", action="store_true",
                        help="Run without GUI. Requires --project.")
    parser.add_argument("--project", type=str, default=None,
                        help="Project name for headless mode.")
    parser.add_argument("--max-age", type=int, default=7,
                        help="Compress sessions older than N days (default: 7).")
    args = parser.parse_args()

    if args.headless:
        if not args.project:
            print("ERROR: --headless requires --project <name>")
            raise SystemExit(1)
        headless_compress(args.project, args.max_age)
    else:
        root = tk.Tk()
        ClaudeJunk(root)
        root.mainloop()


if __name__ == "__main__":
    main()
