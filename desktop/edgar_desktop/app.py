"""Edgar's desktop chat window, in Open ERP's plain Tkinter/ttk style."""

from __future__ import annotations

import json
import queue
import re
import tkinter as tk
from tkinter import messagebox, ttk

from .docking import Docker
from .theme import ThemeFollower
from .tools import Toolbox

SETTINGS_FILE = "desktop-settings.json"
DEFAULT_SETTINGS = {
    "endpoint": "",
    "provider": "copilot",
    "model": "auto",
    "base_url": "http://localhost:11434/v1",
    "server_model": "",
    "docked": True,
}
_INLINE = re.compile(r"\*\*(.+?)\*\*|`([^`]+)`|\[([^\]]+)\]\([^)]+\)")


def markdown_segments(text: str) -> list[tuple[str, tuple[str, ...]]]:
    """Split simple Markdown into (text, tags) runs for a Tk Text widget."""
    segments: list[tuple[str, tuple[str, ...]]] = []
    in_code_block = False
    for line in text.split("\n"):
        if line.strip().startswith("```"):
            in_code_block = not in_code_block
            continue
        if in_code_block:
            segments.append((line + "\n", ("code",)))
            continue
        base: tuple[str, ...] = ()
        heading = re.match(r"#{1,6}\s+(.*)", line)
        bullet = re.match(r"(\s*)[-*]\s+(.*)", line)
        if heading:
            line, base = heading.group(1), ("heading",)
        elif bullet:
            segments.append((bullet.group(1) + "• ", ()))
            line = bullet.group(2)
        position = 0
        for match in _INLINE.finditer(line):
            if match.start() > position:
                segments.append((line[position:match.start()], base))
            if match.group(1) is not None:
                segments.append((match.group(1), base + ("bold",)))
            elif match.group(2) is not None:
                segments.append((match.group(2), base + ("code",)))
            else:
                segments.append((match.group(3), base))
            position = match.end()
        segments.append((line[position:] + "\n", base))
    return segments


def load_settings() -> dict:
    from .brain import data_directory

    path = data_directory() / SETTINGS_FILE
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        saved = {}
    return {key: saved.get(key, value) for key, value in DEFAULT_SETTINGS.items()}


def save_settings(settings: dict) -> None:
    from .brain import data_directory

    path = data_directory() / SETTINGS_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    # Only non-secret preferences are saved; API keys and the pairing token stay in memory.
    path.write_text(json.dumps({key: settings[key] for key in DEFAULT_SETTINGS}, indent=2), encoding="utf-8")


class EdgarWindow:
    def __init__(self, root: tk.Tk, launch_pairing: tuple[str, str] | None = None):
        from .brain import EdgarBrain

        self.root = root
        self.settings = load_settings()
        self.api_key = ""
        self.events: queue.Queue = queue.Queue()
        self.toolbox = Toolbox()
        self.brain = EdgarBrain(self.toolbox, self.events)
        self.docker = Docker(root)
        self.busy = False
        self.chat_ready = False
        self._turn_started = False
        self._stream_id: str | None = None
        # Ellipsis means the model hasn't been told the connection state yet.
        self._told_connection: object = ...

        root.title("Edgar")
        root.geometry("440x760")
        root.minsize(320, 400)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self._build()
        ThemeFollower(root, self._apply_colors)
        self._refresh_connection()
        self.start_chat()
        if launch_pairing:
            root.after(100, lambda: self._pair_from_launch(*launch_pairing))
        root.after(50, self._drain_events)
        root.after(300, self._dock_tick)

    # ----- layout -----
    def _build(self) -> None:
        frame = ttk.Frame(self.root, padding=10)
        frame.pack(fill=tk.BOTH, expand=True)

        header = ttk.Frame(frame)
        header.pack(fill=tk.X)
        ttk.Label(header, text="Edgar", font=("", 13, "bold")).pack(side=tk.LEFT)
        ttk.Button(header, text="Settings...", command=self.open_settings).pack(side=tk.RIGHT)
        self.connect_button = ttk.Button(header, text="Connect...", command=self.toggle_connection)
        self.connect_button.pack(side=tk.RIGHT, padx=(0, 6))

        self.connection_var = tk.StringVar()
        ttk.Label(frame, textvariable=self.connection_var, style="Hint.TLabel").pack(anchor=tk.W, pady=(4, 0))
        options = ttk.Frame(frame)
        options.pack(fill=tk.X, pady=(2, 8))
        self.docked_var = tk.BooleanVar(value=bool(self.settings["docked"]))
        ttk.Checkbutton(options, text="Dock beside Open ERP", variable=self.docked_var,
                        command=self._dock_changed).pack(side=tk.LEFT)
        self.dock_status_var = tk.StringVar()
        ttk.Label(options, textvariable=self.dock_status_var, style="Hint.TLabel").pack(side=tk.RIGHT)

        history = ttk.Frame(frame)
        history.pack(fill=tk.BOTH, expand=True)
        self.transcript = tk.Text(history, wrap=tk.WORD, state=tk.DISABLED, relief=tk.SOLID, borderwidth=1,
                                  padx=8, pady=6, font=("TkDefaultFont", 10), cursor="arrow")
        scroll = ttk.Scrollbar(history, command=self.transcript.yview)
        self.transcript.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.transcript.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.transcript.tag_configure("speaker", font=("TkDefaultFont", 10, "bold"), spacing1=8)
        self.transcript.tag_configure("bold", font=("TkDefaultFont", 10, "bold"))
        self.transcript.tag_configure("heading", font=("TkDefaultFont", 11, "bold"), spacing1=4)
        self.transcript.tag_configure("code", font=("TkFixedFont", 9))
        self.transcript.tag_configure("note", font=("TkDefaultFont", 9, "italic"))

        entry_row = ttk.Frame(frame)
        entry_row.pack(fill=tk.X, pady=(8, 0))
        buttons = ttk.Frame(entry_row)
        buttons.pack(side=tk.RIGHT, padx=(6, 0))
        # width=1 lets the box shrink so the buttons always fit beside it.
        self.entry = tk.Text(entry_row, height=3, width=1, wrap=tk.WORD, relief=tk.SOLID, borderwidth=1,
                             font=("TkDefaultFont", 10), padx=6, pady=4)
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.entry.bind("<Return>", self._on_enter)
        self.send_button = ttk.Button(buttons, text="Send", command=self.send)
        self.send_button.pack(fill=tk.X)
        self.stop_button = ttk.Button(buttons, text="Stop", command=self.stop_reply, state=tk.DISABLED)
        self.stop_button.pack(fill=tk.X, pady=(4, 0))
        ttk.Button(buttons, text="New Chat", command=self.start_chat).pack(fill=tk.X, pady=(4, 0))
        self.entry.focus_set()

    # ----- transcript -----
    def _apply_colors(self, colors: dict[str, str]) -> None:
        self.transcript.tag_configure("code", background=colors["heading"])
        self.transcript.tag_configure("note", foreground=colors["hint"])
        self.transcript.tag_configure("error", foreground=colors["warning"])

    def _append(self, text: str, tags: tuple[str, ...] = ()) -> None:
        self.transcript.configure(state=tk.NORMAL)
        self.transcript.insert(tk.END, text, tags)
        self.transcript.configure(state=tk.DISABLED)
        self.transcript.see(tk.END)

    def _note(self, text: str, tag: str = "note") -> None:
        if self.transcript.get("end-2c") not in ("\n", ""):
            self._append("\n")
        self._append(text + "\n", (tag,))

    def _start_edgar_reply(self) -> None:
        if not self._turn_started:
            self._turn_started = True
            self._append("Edgar\n", ("speaker",))

    # ----- chat -----
    def provider(self) -> dict:
        if self.settings["provider"] == "openai":
            return {"kind": "openai", "base_url": self.settings["base_url"],
                    "model": self.settings["server_model"], "api_key": self.api_key}
        return {"kind": "copilot", "model": self.settings["model"]}

    def start_chat(self) -> None:
        if self.busy:
            self.stop_reply()
        self.chat_ready = False
        self._told_connection = ...
        self.transcript.configure(state=tk.NORMAL)
        self.transcript.delete("1.0", tk.END)
        self.transcript.configure(state=tk.DISABLED)
        source = "your GitHub Copilot account" if self.settings["provider"] == "copilot" else "your model server"
        self._note(f"Starting a new chat using {source}...")
        future = self.brain.start_chat(self.provider())
        future.add_done_callback(lambda done: self.events.put(("chat_started", done.exception())))

    def _on_enter(self, event) -> str | None:
        if event.state & 0x0001:  # Shift+Enter adds a new line.
            return None
        self.send()
        return "break"

    def send(self) -> None:
        text = self.entry.get("1.0", tk.END).strip()
        if not text or self.busy:
            return
        if not self.chat_ready:
            self._note("The chat is still starting. Try again in a moment.")
            return
        self.entry.delete("1.0", tk.END)
        self._append("You\n", ("speaker",))
        self._append(text + "\n")
        self._set_busy(True)
        self._turn_started = False
        self._stream_id = None
        future = self.brain.send(self._with_connection_note(text), display=text)
        future.add_done_callback(
            lambda done: done.exception() and self.events.put(("error", str(done.exception())))
        )

    def _with_connection_note(self, text: str) -> str:
        """Tell the model when the Open ERP connection changed since its last message."""
        state = self.toolbox.database if self.toolbox.connected else None
        if state == self._told_connection:
            return text
        self._told_connection = state
        if state:
            note = f"[Edgar is now connected to Open ERP ({state}); earlier connection errors no longer apply.]"
        else:
            note = "[Edgar is not connected to Open ERP right now.]"
        return f"{note}\n\n{text}"

    def stop_reply(self) -> None:
        self.brain.stop_reply()

    def _set_busy(self, busy: bool) -> None:
        self.busy = busy
        self.send_button.configure(state=tk.DISABLED if busy else tk.NORMAL)
        self.stop_button.configure(state=tk.NORMAL if busy else tk.DISABLED)

    def _drain_events(self) -> None:
        try:
            while True:
                self._handle(self.events.get_nowait())
        except queue.Empty:
            pass
        self.root.after(50, self._drain_events)

    def _handle(self, event: tuple) -> None:
        kind = event[0]
        if kind == "chat_started":
            if event[1] is None:
                self.chat_ready = True
                self._note("Ready. Ask about Open ERP, or Connect first so Edgar can show you the answer there.")
            else:
                self._note(f"Couldn't start the chat: {event[1]}", "error")
        elif kind == "delta":
            self._start_edgar_reply()
            if self._stream_id != event[1]:
                self._stream_id = event[1]
                self._stream_index = self.transcript.index("end-1c")
            self._append(event[2])
        elif kind == "message":
            if not event[2].strip():
                return
            self._start_edgar_reply()
            self.transcript.configure(state=tk.NORMAL)
            if self._stream_id == event[1]:
                self.transcript.delete(self._stream_index, "end-1c")
            elif self.transcript.get("end-2c") != "\n":
                self.transcript.insert(tk.END, "\n")
            for text, tags in markdown_segments(event[2].strip()):
                self.transcript.insert(tk.END, text, tags)
            self.transcript.configure(state=tk.DISABLED)
            self.transcript.see(tk.END)
            self._stream_id = None
        elif kind == "activity":
            self._start_edgar_reply()
            self._note(f"{event[1]}...")
        elif kind == "tool_failed":
            self._note(event[1], "error")
            self._refresh_connection()
        elif kind == "call":
            event[1]()
        elif kind == "confirm":
            _, title, message, answer = event
            approved = messagebox.askyesno(title, message, parent=self.root)
            if not answer.done():
                answer.set_result(approved)
        elif kind == "error":
            self._note(event[1], "error")
            self._set_busy(False)
        elif kind == "idle":
            self._set_busy(False)
            self._refresh_connection()

    # ----- Open ERP connection -----
    def _refresh_connection(self) -> None:
        if self.toolbox.connected:
            self.connection_var.set(f"Connected to {self.toolbox.database}")
            self.connect_button.configure(text="Disconnect")
        else:
            self.connection_var.set("Not connected to Open ERP")
            self.connect_button.configure(text="Connect...")

    def toggle_connection(self) -> None:
        if self.toolbox.connected:
            try:
                self.toolbox.disconnect()
            except Exception as error:
                messagebox.showwarning(
                    "Disconnect", f"Edgar disconnected, but Open ERP could not be notified: {error}. "
                    "Stop the Agent API in Open ERP to revoke the session.", parent=self.root)
            self._refresh_connection()
            return
        PairingDialog(self)

    def _pair_from_launch(self, endpoint: str, code: str) -> None:
        try:
            info = self.toolbox.pair(endpoint, code)
        except Exception as error:
            self._note(f"Open ERP started Edgar, but pairing failed: {error} Click Connect... to pair by hand.")
            return
        self.settings["endpoint"] = endpoint
        save_settings(self.settings)
        self._refresh_connection()
        self._note(f"Open ERP started Edgar and connected him to {info.get('database_name') or 'Open ERP'}.")

    # ----- docking -----
    def _dock_changed(self) -> None:
        self.settings["docked"] = bool(self.docked_var.get())
        save_settings(self.settings)
        if not self.settings["docked"]:
            self.docker.release()
            self.dock_status_var.set("")

    def _dock_tick(self) -> None:
        if self.docked_var.get():
            try:
                self.dock_status_var.set(self.docker.update())
            except Exception as error:
                self.dock_status_var.set(f"Docking error: {error}")
        self.root.after(300, self._dock_tick)

    # ----- settings -----
    def open_settings(self) -> None:
        SettingsDialog(self)

    def close(self) -> None:
        try:
            self.toolbox.disconnect()
        except Exception:
            pass
        self.brain.shutdown()
        self.root.destroy()


class _Dialog:
    def __init__(self, owner: EdgarWindow, title: str):
        self.owner = owner
        self.window = tk.Toplevel(owner.root)
        self.window.title(title)
        self.window.transient(owner.root)
        self.window.resizable(False, False)
        self.frame = ttk.Frame(self.window, padding=14)
        self.frame.pack(fill=tk.BOTH, expand=True)

    def buttons(self, ok_text: str, ok) -> None:
        row = ttk.Frame(self.frame)
        row.pack(fill=tk.X, pady=(12, 0))
        ttk.Button(row, text="Cancel", command=self.window.destroy).pack(side=tk.RIGHT)
        ttk.Button(row, text=ok_text, command=ok).pack(side=tk.RIGHT, padx=(0, 6))
        self.window.bind("<Escape>", lambda _: self.window.destroy())
        self.window.grab_set()


class PairingDialog(_Dialog):
    def __init__(self, owner: EdgarWindow):
        super().__init__(owner, "Connect Edgar to Open ERP")
        ttk.Label(self.frame, text="Connect to Open ERP", font=("", 12, "bold")).pack(anchor=tk.W)
        ttk.Label(self.frame, wraplength=360, justify=tk.LEFT, text=(
            "In Open ERP, open Database > Agent API and start it. Enter the endpoint and one-time code it shows."
        )).pack(anchor=tk.W, pady=(4, 8))
        ttk.Label(self.frame, text="Endpoint").pack(anchor=tk.W)
        self.endpoint = ttk.Entry(self.frame, width=40)
        self.endpoint.insert(0, owner.settings["endpoint"] or "http://127.0.0.1:")
        self.endpoint.pack(fill=tk.X)
        ttk.Label(self.frame, text="Pairing code").pack(anchor=tk.W, pady=(6, 0))
        self.code = ttk.Entry(self.frame, width=40, show="*")
        self.code.pack(fill=tk.X)
        ttk.Label(self.frame, wraplength=360, justify=tk.LEFT, style="Hint.TLabel", text=(
            "Check in Open ERP that its database is your training snapshot, not the live database. "
            "Edgar asks before each read or show, and results are sent to your chat model."
        )).pack(anchor=tk.W, pady=(8, 0))
        self.buttons("Pair with Open ERP", self.pair)
        self.window.bind("<Return>", lambda _: self.pair())
        (self.code if owner.settings["endpoint"] else self.endpoint).focus_set()

    def pair(self) -> None:
        endpoint = self.endpoint.get().strip()
        code = self.code.get().strip()
        if not code:
            messagebox.showwarning("Pairing code", "Enter the one-time code shown in Open ERP.", parent=self.window)
            return
        try:
            info = self.owner.toolbox.pair(endpoint, code)
        except Exception as error:
            messagebox.showerror("Couldn't connect", str(error), parent=self.window)
            return
        self.owner.settings["endpoint"] = endpoint
        save_settings(self.owner.settings)
        self.owner._refresh_connection()
        self.owner._note(f"Connected to {info.get('database_name') or 'Open ERP'}.")
        self.window.destroy()


class SettingsDialog(_Dialog):
    def __init__(self, owner: EdgarWindow):
        super().__init__(owner, "Edgar Settings")
        settings = owner.settings
        ttk.Label(self.frame, text="Chat model", font=("", 12, "bold")).pack(anchor=tk.W)
        self.provider = tk.StringVar(value=settings["provider"])
        ttk.Radiobutton(self.frame, text="GitHub Copilot (your signed-in account)", value="copilot",
                        variable=self.provider).pack(anchor=tk.W, pady=(6, 0))
        row = ttk.Frame(self.frame)
        row.pack(fill=tk.X, padx=(20, 0))
        ttk.Label(row, text="Model").pack(side=tk.LEFT)
        self.model = ttk.Combobox(row, values=[settings["model"]], width=28)
        self.model.set(settings["model"])
        self.model.pack(side=tk.LEFT, padx=(6, 0))
        owner.brain.list_models().add_done_callback(self._models_loaded)

        ttk.Radiobutton(self.frame, text="OpenAI-compatible server (Ollama, LM Studio, vLLM...)",
                        value="openai", variable=self.provider).pack(anchor=tk.W, pady=(10, 0))
        server = ttk.Frame(self.frame)
        server.pack(fill=tk.X, padx=(20, 0))
        self.base_url = self._field(server, "Server URL", settings["base_url"], 0)
        self.server_model = self._field(server, "Model", settings["server_model"], 1)
        self.api_key = self._field(server, "API key", owner.api_key, 2, show="*")
        ttk.Label(server, text="Optional; kept only until Edgar closes.", style="Hint.TLabel").grid(
            row=3, column=1, sticky=tk.W)
        ttk.Label(self.frame, wraplength=380, justify=tk.LEFT, style="Hint.TLabel",
                  text="Saving starts a new chat.").pack(anchor=tk.W, pady=(10, 0))
        self.buttons("Save", self.save)

    @staticmethod
    def _field(parent, label: str, value: str, row: int, show: str = "") -> ttk.Entry:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky=tk.W, pady=2)
        entry = ttk.Entry(parent, width=34, show=show)
        entry.insert(0, value)
        entry.grid(row=row, column=1, sticky=tk.W, padx=(6, 0), pady=2)
        return entry

    def _models_loaded(self, future) -> None:
        # Runs on the chat thread, so hand the update to the Tk thread.
        if future.exception() is None:
            models = future.result()
            self.owner.events.put(("call", lambda: self.model.winfo_exists() and self.model.configure(values=models)))

    def save(self) -> None:
        settings = self.owner.settings
        settings["provider"] = self.provider.get()
        settings["model"] = self.model.get().strip() or "auto"
        settings["base_url"] = self.base_url.get().strip()
        settings["server_model"] = self.server_model.get().strip()
        if settings["provider"] == "openai" and not (settings["base_url"] and settings["server_model"]):
            messagebox.showwarning("Model server", "Enter the server URL and model name.", parent=self.window)
            return
        self.owner.api_key = self.api_key.get().strip()
        save_settings(settings)
        self.window.destroy()
        self.owner.start_chat()
