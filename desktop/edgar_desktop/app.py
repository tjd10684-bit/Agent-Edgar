"""Edgar's desktop chat window, in the style of Open ERP's Qt client."""

from __future__ import annotations

import json
import queue
import re

import shiboken6
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QFont, QFontDatabase, QKeyEvent, QTextBlockFormat, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import (
    QComboBox, QDialog, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox,
    QPlainTextEdit, QPushButton, QRadioButton, QTextEdit, QToolBar, QVBoxLayout, QWidget,
)

from .approvals import ALWAYS, CHAT, DATABASE, ONCE, SCOPE_LABELS
from .docking import Docker
from .theme import DEFAULT_COLORS, ThemeFollower
from .toggle_switch import ToggleSwitch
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
# The docked width at 100% display scaling.
DOCK_WIDTH = 440
_INLINE = re.compile(r"\*\*(.+?)\*\*|`([^`]+)`|\[([^\]]+)\]\([^)]+\)")


def markdown_segments(text: str) -> list[tuple[str, tuple[str, ...]]]:
    """Split simple Markdown into (text, tags) runs for the transcript."""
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


class MessageBox(QPlainTextEdit):
    """Where the person types: Enter sends, Shift+Enter starts a new line."""

    submitted = Signal()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                self.insertPlainText("\n")
            else:
                self.submitted.emit()
            return
        super().keyPressEvent(event)


class EdgarWindow(QMainWindow):
    def __init__(self, launch_pairing: tuple[str, str] | None = None, *, brain=None):
        super().__init__()
        self.settings = load_settings()
        self.api_key = ""
        self.events: queue.Queue = queue.Queue()
        self.toolbox = Toolbox()
        if brain is None:
            from .brain import EdgarBrain

            brain = EdgarBrain(self.toolbox, self.events)
        self.brain = brain
        self.docker = Docker(lambda: int(self.winId()))
        self.busy = False
        self.chat_ready = False
        self._turn_started = False
        self._stream_id: str | None = None
        self._stream_start = (0, 0)
        # The transcript as (text, tags) runs, so it can be redrawn in new colors.
        self._segments: list[tuple[str, tuple[str, ...]]] = []
        self._colors = DEFAULT_COLORS
        self._approval: ApprovalDialog | None = None
        # Ellipsis means the model hasn't been told the connection state yet.
        self._told_connection: object = ...

        self.setWindowTitle("Edgar")
        self.resize(DOCK_WIDTH, 760)
        self.setMinimumSize(320, 400)
        self._build()
        self.theme = ThemeFollower(self, self._apply_colors)
        self._refresh_connection()
        self.start_chat()
        if launch_pairing:
            QTimer.singleShot(100, lambda: self._pair_from_launch(*launch_pairing))
        self.event_timer = QTimer(self)
        self.event_timer.timeout.connect(self._drain_events)
        self.event_timer.start(50)
        self.dock_timer = QTimer(self)
        self.dock_timer.timeout.connect(self._dock_tick)
        self.dock_timer.start(300)

    # ----- layout -----
    def _build(self) -> None:
        toolbar = QToolBar("Edgar")
        toolbar.setMovable(False)
        toolbar.toggleViewAction().setVisible(False)
        self.addToolBar(toolbar)
        self.connect_action = QAction("Connect", self)
        self.connect_action.triggered.connect(self.toggle_connection)
        toolbar.addAction(self.connect_action)
        new_chat = QAction("New Chat", self)
        new_chat.triggered.connect(self.start_chat)
        toolbar.addAction(new_chat)
        settings = QAction("Settings", self)
        settings.triggered.connect(self.open_settings)
        toolbar.addAction(settings)

        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(12, 10, 12, 12)
        layout.setSpacing(8)
        header = QHBoxLayout()
        brand = QLabel("Edgar")
        brand.setObjectName("brand")
        header.addWidget(brand)
        header.addStretch()
        self.dock_switch = ToggleSwitch("Dock beside Open ERP")
        self.dock_switch.setAccessibleName("Dock beside Open ERP")
        self.dock_switch.setChecked(bool(self.settings["docked"]))
        self.dock_switch.toggled.connect(self._dock_changed)
        header.addWidget(self.dock_switch)
        layout.addLayout(header)
        self.connection_label = QLabel()
        self.connection_label.setObjectName("hint")
        layout.addWidget(self.connection_label)

        self.transcript = QTextEdit()
        self.transcript.setObjectName("transcript")
        self.transcript.setReadOnly(True)
        self.transcript.setUndoRedoEnabled(False)
        self.transcript.setAccessibleName("Chat with Edgar")
        font = self.transcript.font()
        font.setPointSize(10)
        self.transcript.setFont(font)
        layout.addWidget(self.transcript, 1)

        entry_row = QHBoxLayout()
        self.entry = MessageBox()
        self.entry.setPlaceholderText("Ask Edgar about Open ERP")
        self.entry.setAccessibleName("Message to Edgar")
        self.entry.setTabChangesFocus(True)
        self.entry.setFixedHeight(self.entry.fontMetrics().lineSpacing() * 3 + 16)
        self.entry.submitted.connect(self.send)
        entry_row.addWidget(self.entry, 1)
        buttons = QVBoxLayout()
        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self.send)
        buttons.addWidget(self.send_button)
        self.stop_button = QPushButton("Stop")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop_reply)
        buttons.addWidget(self.stop_button)
        buttons.addStretch()
        entry_row.addLayout(buttons)
        layout.addLayout(entry_row)
        self.setCentralWidget(body)

        self.dock_status = QLabel()
        self.dock_status.setObjectName("hint")
        self.dock_status.setContentsMargins(8, 0, 0, 0)
        self.statusBar().addWidget(self.dock_status)
        self.entry.setFocus()

    # ----- transcript -----
    def _apply_colors(self, colors: dict[str, str]) -> None:
        self._colors = colors
        self._redraw()

    def _char_format(self, tags: tuple[str, ...]) -> QTextCharFormat:
        text_format = QTextCharFormat()
        if {"speaker", "bold", "heading"} & set(tags):
            text_format.setFontWeight(QFont.Weight.Bold)
        if "heading" in tags:
            text_format.setFontPointSize(self.transcript.font().pointSizeF() + 1)
        if "code" in tags:
            text_format.setFontFamilies([QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family()])
            text_format.setBackground(QColor(self._colors["heading"]))
        if "note" in tags:
            text_format.setFontItalic(True)
            text_format.setForeground(QColor(self._colors["hint"]))
        if "error" in tags:
            text_format.setForeground(QColor(self._colors["warning"]))
        return text_format

    def _insert(self, cursor: QTextCursor, text: str, tags: tuple[str, ...]) -> None:
        if cursor.atBlockStart() and ("speaker" in tags or "heading" in tags):
            spacing = QTextBlockFormat()
            spacing.setTopMargin(8 if "speaker" in tags else 4)
            cursor.setBlockFormat(spacing)
        cursor.insertText(text, self._char_format(tags))
        if text.endswith("\n"):
            # Otherwise the next line inherits a speaker's or heading's spacing.
            cursor.setBlockFormat(QTextBlockFormat())

    def _end_cursor(self) -> QTextCursor:
        cursor = QTextCursor(self.transcript.document())
        cursor.movePosition(QTextCursor.MoveOperation.End)
        return cursor

    def _redraw(self) -> None:
        self.transcript.clear()
        cursor = self._end_cursor()
        for text, tags in self._segments:
            self._insert(cursor, text, tags)
        self._scroll_to_end()

    def _scroll_to_end(self) -> None:
        bar = self.transcript.verticalScrollBar()
        # After the new text has been laid out.
        QTimer.singleShot(0, lambda: shiboken6.isValid(bar) and bar.setValue(bar.maximum()))

    def _append(self, text: str, tags: tuple[str, ...] = ()) -> None:
        if not text:
            return
        self._segments.append((text, tags))
        self._insert(self._end_cursor(), text, tags)
        self._scroll_to_end()

    def _ends_line(self) -> bool:
        return not self._segments or self._segments[-1][0].endswith("\n")

    def _note(self, text: str, tag: str = "note") -> None:
        if not self._ends_line():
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
        self._stream_id = None
        self._segments.clear()
        self.transcript.clear()
        source = "your GitHub Copilot account" if self.settings["provider"] == "copilot" else "your model server"
        self._note(f"Starting a new chat using {source}...")
        future = self.brain.start_chat(self.provider())
        future.add_done_callback(lambda done: self.events.put(("chat_started", done.exception())))

    def send(self) -> None:
        text = self.entry.toPlainText().strip()
        if not text or self.busy:
            return
        if not self.chat_ready:
            self._note("The chat is still starting. Try again in a moment.")
            return
        self.entry.clear()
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
        self.send_button.setEnabled(not busy)
        self.stop_button.setEnabled(busy)

    def _drain_events(self) -> None:
        try:
            # Like a message box, an open approval holds later events until it's answered.
            while self._approval is None:
                self._handle(self.events.get_nowait())
        except queue.Empty:
            pass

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
                self._stream_start = (len(self._segments), self._end_cursor().position())
            self._append(event[2])
        elif kind == "message":
            if not event[2].strip():
                return
            self._start_edgar_reply()
            if self._stream_id == event[1]:
                index, position = self._stream_start
                del self._segments[index:]
                cursor = self._end_cursor()
                cursor.setPosition(position, QTextCursor.MoveMode.KeepAnchor)
                cursor.removeSelectedText()
            elif not self._ends_line():
                self._append("\n")
            for text, tags in markdown_segments(event[2].strip()):
                self._append(text, tags)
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
            _, title, message, scopes, answer = event
            self._approval = ApprovalDialog(self, title, message, scopes,
                                            lambda choice: self._approval_answered(answer, choice))
            self._approval.open()
        elif kind == "error":
            self._note(event[1], "error")
            self._set_busy(False)
        elif kind == "idle":
            self._set_busy(False)
            self._refresh_connection()

    def _approval_answered(self, answer, choice: str | None) -> None:
        self._approval = None
        if not answer.done():
            answer.set_result(choice)

    # ----- Open ERP connection -----
    def _refresh_connection(self) -> None:
        if self.toolbox.connected:
            self.connection_label.setText(f"Connected to {self.toolbox.database}")
            self.connect_action.setText("Disconnect")
        else:
            self.connection_label.setText("Not connected to Open ERP")
            self.connect_action.setText("Connect")

    def toggle_connection(self) -> None:
        if self.toolbox.connected:
            try:
                self.toolbox.disconnect()
            except Exception as error:
                QMessageBox.warning(
                    self, "Disconnect", f"Edgar disconnected, but Open ERP could not be notified: {error}. "
                    "Stop the Agent API in Open ERP to revoke the session.")
            self._refresh_connection()
            return
        PairingDialog(self).open()

    def _pair_from_launch(self, endpoint: str, code: str) -> None:
        try:
            info = self.toolbox.pair(endpoint, code)
        except Exception as error:
            self._note(f"Open ERP started Edgar, but pairing failed: {error} Click Connect to pair by hand.")
            return
        self.settings["endpoint"] = endpoint
        save_settings(self.settings)
        self._refresh_connection()
        self._note(f"Open ERP started Edgar and connected him to {info.get('database_name') or 'Open ERP'}.")

    # ----- docking -----
    def _dock_changed(self, docked: bool) -> None:
        self.settings["docked"] = docked
        save_settings(self.settings)
        if not docked:
            self.docker.release()
            self.dock_status.setText("")

    def _dock_tick(self) -> None:
        if self.dock_switch.isChecked():
            # Docking works in physical pixels, so scale the width with the display.
            self.docker.width = round(DOCK_WIDTH * self.devicePixelRatioF())
            try:
                self.dock_status.setText(self.docker.update())
            except Exception as error:
                self.dock_status.setText(f"Docking error: {error}")

    # ----- settings -----
    def open_settings(self) -> None:
        SettingsDialog(self).open()

    def closeEvent(self, event) -> None:
        if self._approval is not None:
            self._approval.finish(None)
        self.event_timer.stop()
        self.dock_timer.stop()
        try:
            self.toolbox.disconnect()
        except Exception:
            pass
        self.brain.shutdown()
        super().closeEvent(event)


class _Dialog(QDialog):
    def __init__(self, owner: EdgarWindow, title: str, heading: str | None = None):
        super().__init__(owner)
        self.owner = owner
        self.setWindowTitle(title)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setMinimumWidth(400)
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(16, 14, 16, 14)
        self.body.setSpacing(8)
        if heading:
            self.label(heading).setObjectName("dialogTitle")

    def label(self, text: str, hint: bool = False) -> QLabel:
        label = QLabel(text)
        # Plain text, so tool details are shown exactly as given.
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        if hint:
            label.setObjectName("hint")
        self.body.addWidget(label)
        return label

    def buttons(self, ok_text: str, ok) -> QPushButton:
        row = QHBoxLayout()
        row.setContentsMargins(0, 6, 0, 0)
        row.addStretch()
        ok_button = QPushButton(ok_text)
        ok_button.setDefault(True)
        ok_button.clicked.connect(ok)
        row.addWidget(ok_button)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        row.addWidget(cancel)
        self.body.addLayout(row)
        return ok_button


class ApprovalDialog(_Dialog):
    """Asks before a tool runs, like VS Code chat's approval prompt.

    The remember buttons are enabled only for the scopes in ``scopes``, which is empty while
    remembering approvals is switched off. ``answer`` receives ONCE, a remembered scope, or None.
    """

    def __init__(self, owner: EdgarWindow, title: str, message: str, scopes: tuple[str, ...], answer):
        super().__init__(owner, title, title)
        self._answer = answer
        self.label(message)
        remember = QHBoxLayout()
        remember.setContentsMargins(0, 6, 0, 0)
        self.scope_buttons: dict[str, QPushButton] = {}
        for scope in (CHAT, DATABASE, ALWAYS):
            button = QPushButton(SCOPE_LABELS[scope])
            button.setEnabled(scope in scopes)
            button.clicked.connect(lambda _=False, scope=scope: self.finish(scope))
            remember.addWidget(button)
            self.scope_buttons[scope] = button
        remember.addStretch()
        self.body.addLayout(remember)
        if not owner.brain.approvals.enabled:
            self.label("Remembering approvals isn't switched on yet.", hint=True)
        row = QHBoxLayout()
        row.setContentsMargins(0, 6, 0, 0)
        row.addStretch()
        # Enter presses the focused button, as in a message box; Escape or closing means Don't Allow.
        self.allow_button = QPushButton("Allow")
        self.allow_button.clicked.connect(lambda: self.finish(ONCE))
        row.addWidget(self.allow_button)
        deny = QPushButton("Don't Allow")
        deny.clicked.connect(lambda: self.finish(None))
        row.addWidget(deny)
        self.body.addLayout(row)
        self.finished.connect(lambda _: self._reply(None))
        self.allow_button.setFocus()

    def finish(self, choice: str | None) -> None:
        self._reply(choice)
        self.close()

    def _reply(self, choice: str | None) -> None:
        if self._answer is None:
            return
        answer, self._answer = self._answer, None
        answer(choice)


class PairingDialog(_Dialog):
    def __init__(self, owner: EdgarWindow):
        super().__init__(owner, "Connect Edgar to Open ERP", "Connect to Open ERP")
        self.label("In Open ERP, open Database > Agent API and start it. Enter the endpoint and one-time code it shows.")
        form = QFormLayout()
        self.endpoint = QLineEdit(owner.settings["endpoint"] or "http://127.0.0.1:")
        form.addRow("Endpoint", self.endpoint)
        self.code = QLineEdit()
        self.code.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Pairing code", self.code)
        self.body.addLayout(form)
        self.label(
            "Check in Open ERP that its database is your training snapshot, not the live database. "
            "Edgar asks before each read or show, and results are sent to your chat model.", hint=True,
        )
        self.buttons("Pair with Open ERP", self.pair)
        (self.code if owner.settings["endpoint"] else self.endpoint).setFocus()

    def pair(self) -> None:
        endpoint = self.endpoint.text().strip()
        code = self.code.text().strip()
        if not code:
            QMessageBox.warning(self, "Pairing code", "Enter the one-time code shown in Open ERP.")
            return
        try:
            info = self.owner.toolbox.pair(endpoint, code)
        except Exception as error:
            QMessageBox.critical(self, "Couldn't connect", str(error))
            return
        self.owner.settings["endpoint"] = endpoint
        save_settings(self.owner.settings)
        self.owner._refresh_connection()
        self.owner._note(f"Connected to {info.get('database_name') or 'Open ERP'}.")
        self.accept()


class SettingsDialog(_Dialog):
    def __init__(self, owner: EdgarWindow):
        super().__init__(owner, "Edgar Settings")
        settings = owner.settings
        chat_model = QGroupBox("Chat model")
        layout = QVBoxLayout(chat_model)
        layout.setContentsMargins(12, 18, 12, 12)
        self.copilot = QRadioButton("GitHub Copilot (your signed-in account)")
        self.openai = QRadioButton("OpenAI-compatible server (Ollama, LM Studio, vLLM...)")
        (self.openai if settings["provider"] == "openai" else self.copilot).setChecked(True)
        layout.addWidget(self.copilot)
        copilot = QFormLayout()
        copilot.setContentsMargins(20, 0, 0, 6)
        self.model = QComboBox()
        self.model.setEditable(True)
        self.model.addItem(settings["model"])
        copilot.addRow("Model", self.model)
        layout.addLayout(copilot)
        self.copilot.toggled.connect(self._load_models)
        self._load_models(self.copilot.isChecked())
        layout.addWidget(self.openai)
        server = QFormLayout()
        server.setContentsMargins(20, 0, 0, 0)
        self.base_url = QLineEdit(settings["base_url"])
        server.addRow("Server URL", self.base_url)
        self.server_model = QLineEdit(settings["server_model"])
        server.addRow("Model", self.server_model)
        self.api_key = QLineEdit(owner.api_key)
        self.api_key.setEchoMode(QLineEdit.EchoMode.Password)
        server.addRow("API key", self.api_key)
        key_hint = QLabel("Optional; kept only until Edgar closes.")
        key_hint.setObjectName("hint")
        server.addRow("", key_hint)
        layout.addLayout(server)
        self.body.addWidget(chat_model)

        approvals = owner.brain.approvals
        remembered = QGroupBox("Approvals")
        layout = QVBoxLayout(remembered)
        layout.setContentsMargins(12, 18, 12, 12)
        self.forget_button = QPushButton("Forget Approvals")
        self.forget_button.setEnabled(approvals.enabled)
        self.forget_button.clicked.connect(self.forget_approvals)
        layout.addWidget(self.forget_button, alignment=Qt.AlignmentFlag.AlignLeft)
        approvals_hint = QLabel(
            "Edgar will ask again before every Open ERP tool and web page."
            if approvals.enabled else "Remembering approvals isn't switched on yet, so Edgar asks every time."
        )
        approvals_hint.setObjectName("hint")
        approvals_hint.setWordWrap(True)
        layout.addWidget(approvals_hint)
        self.body.addWidget(remembered)
        self.label("Saving starts a new chat.", hint=True)
        self.buttons("Save", self.save)

    def _load_models(self, selected: bool) -> None:
        if selected:
            self.owner.brain.list_models().add_done_callback(
                lambda future: self.owner.events.put(("call", lambda: self._show_models(future)))
            )

    def _show_models(self, future) -> None:
        if not shiboken6.isValid(self.model) or not self.copilot.isChecked():
            return
        if error := future.exception():
            self.owner._note(f"Couldn't list Copilot models: {error}", "error")
            return
        chosen = self.model.currentText()
        self.model.clear()
        self.model.addItems(future.result())
        self.model.setCurrentText(chosen)

    def forget_approvals(self) -> None:
        self.owner.brain.approvals.forget_all()
        self.owner._note("Forgot remembered approvals. Edgar will ask again before each action.")

    def save(self) -> None:
        settings = self.owner.settings
        settings["provider"] = "openai" if self.openai.isChecked() else "copilot"
        settings["model"] = self.model.currentText().strip() or "auto"
        settings["base_url"] = self.base_url.text().strip()
        settings["server_model"] = self.server_model.text().strip()
        if settings["provider"] == "openai" and not (settings["base_url"] and settings["server_model"]):
            QMessageBox.warning(self, "Model server", "Enter the server URL and model name.")
            return
        self.owner.api_key = self.api_key.text().strip()
        save_settings(settings)
        self.accept()
        self.owner.start_chat()
