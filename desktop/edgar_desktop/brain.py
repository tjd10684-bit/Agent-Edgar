"""The chat model behind Edgar's desktop window.

Runs the Copilot SDK on a background asyncio thread. Both providers use an explicit
allowlist of Edgar's tools, with no shell or file tools. Events and
confirmation requests go to the window's thread through ``ui_queue``.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import os
import queue
import threading
from pathlib import Path

from copilot import CopilotClient, RuntimeConnection
from copilot.rpc import PermissionDecisionApproveOnce, PermissionDecisionReject
from copilot.session_events import (
    AssistantMessageData,
    AssistantMessageDeltaData,
    PermissionRequestCustomTool,
    SessionErrorData,
    SessionIdleData,
    ToolExecutionCompleteData,
)
from copilot.tools import Tool, ToolResult

from .approvals import APPROVALS_FILE, LOCAL, Approvals
from .tools import SPECS_BY_NAME, Toolbox, ToolError, load_tool_definitions, system_prompt

COPILOT = "copilot"
OPENAI_COMPATIBLE = "openai"


def data_directory() -> Path:
    return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Edgar"


def chat_directory() -> str:
    path = data_directory() / "copilot"
    path.mkdir(parents=True, exist_ok=True)
    return str(path)


def session_options(provider: dict) -> dict:
    """create_session options for the chosen provider: GitHub Copilot or an OpenAI-compatible server."""
    if provider.get("kind") == OPENAI_COMPATIBLE:
        if not provider.get("base_url") or not provider.get("model"):
            raise ValueError("Enter the server URL and model name for your OpenAI-compatible server.")
        server = {"name": "edgar", "type": "openai", "base_url": provider["base_url"]}
        if provider.get("api_key"):
            server["api_key"] = provider["api_key"]
        return {
            "model": provider["model"],
            "github": {"capi": {"enabled": False}},
            "inference": {"default_provider": "edgar", "providers": [server]},
        }
    # The signed-in client needs the CLI's home for account discovery, not for chat storage.
    # Explicitly opt out of coding features that empty mode normally disables for us.
    base = chat_directory()
    return {
        "model": provider.get("model") or "auto",
        "config_directory": base,
        "working_directory": base,
        "enable_config_discovery": False,
        "github": {"telemetry_enabled": False},
        "instructions": {"skip_custom_instructions": True, "on_demand_discovery": False},
        "hooks": {"enable_repository_hooks": False, "enable_host_hooks": False},
        "git": {"enable_host_git_operations": False, "coauthor_enabled": False},
        "skills": {"enabled": False, "included_builtin_skills": []},
        "agents": {"local_discovery_only": True, "included_builtin_agents": []},
        "extensions": {"enabled": False},
        "experiments": {"enable_experimental_mode": False},
        "mcp": {"servers": {}, "enable_apps": False, "oauth_token_storage": "in-memory"},
        "state": {
            "enable_cross_session_store": False, "memory": {"enabled": False},
            "skip_embedding_retrieval": True, "embedding_cache_storage": "in-memory",
        },
    }


class EdgarBrain:
    def __init__(self, toolbox: Toolbox, ui_queue: queue.Queue, approvals: Approvals | None = None):
        self.toolbox = toolbox
        self.ui_queue = ui_queue
        self.approvals = approvals if approvals is not None else Approvals(data_directory() / APPROVALS_FILE)
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, name="edgar-brain", daemon=True)
        self._thread.start()
        self._clients: dict[str, CopilotClient] = {}
        self._session = None

    def _submit(self, coroutine) -> concurrent.futures.Future:
        return asyncio.run_coroutine_threadsafe(coroutine, self._loop)

    def start_chat(self, provider: dict) -> concurrent.futures.Future:
        return self._submit(self._start_chat(provider))

    def send(self, text: str, display: str | None = None) -> concurrent.futures.Future:
        return self._submit(self._send(text, display))

    def stop_reply(self) -> concurrent.futures.Future:
        return self._submit(self._abort())

    def list_models(self) -> concurrent.futures.Future:
        return self._submit(self._list_models())

    def shutdown(self, timeout: float = 10.0) -> None:
        try:
            self._submit(self._close()).result(timeout)
        except Exception:
            pass
        self._loop.call_soon_threadsafe(self._loop.stop)

    async def _ensure_client(self, kind: str) -> CopilotClient:
        if kind not in self._clients:
            if kind == OPENAI_COMPATIBLE:
                client = CopilotClient(
                    mode="empty", runtime=RuntimeConnection.for_default(base_directory=chat_directory()),
                    github={"use_logged_in_user": False},
                )
            elif kind == COPILOT:
                # Empty mode disables the Windows credential store, even after `copilot login`.
                client = CopilotClient(mode="coding-agent")
            else:
                raise ValueError("Choose GitHub Copilot or an OpenAI-compatible server in Settings.")
            self._clients[kind] = client
        client = self._clients[kind]
        if kind == COPILOT and not (await client.get_auth_status()).is_authenticated:
            raise RuntimeError("Sign in to GitHub Copilot with `copilot login`, then restart Edgar.")
        return client

    async def _list_models(self) -> list[str]:
        client = await self._ensure_client(COPILOT)
        return [model.id for model in await client.list_models()]

    async def _start_chat(self, provider: dict) -> None:
        options = session_options(provider)
        if self._session is not None:
            session, self._session = self._session, None
            await session.disconnect()
        self.approvals.new_chat()
        client = await self._ensure_client(provider.get("kind", COPILOT))
        definitions = load_tool_definitions()
        tools = [
            Tool(
                name=definition["name"],
                description=definition["description"],
                parameters=definition["parameters"],
                handler=self._run_tool,
                # Local tools such as the screen guide run without asking, as in VS Code.
                skip_permission=SPECS_BY_NAME[definition["name"]].approval == LOCAL,
            )
            for definition in definitions
        ]
        session = await client.create_session(
            system_message={"mode": "replace", "content": system_prompt()},
            tools={
                "definitions": tools, "available_tools": [f"custom:{tool.name}" for tool in tools],
                "manage_schedule_enabled": False,
            },
            permissions={"on_request": self._on_permission},
            events={"streaming": True},
            client_name="edgar-desktop",
            **options,
        )
        session.on(self._on_event)
        self._session = session

    async def _send(self, text: str, display: str | None) -> None:
        if self._session is None:
            raise RuntimeError("Edgar's chat isn't ready yet.")
        await self._session.send(text, display_prompt=display)

    async def _abort(self) -> None:
        if self._session is not None:
            await self._session.abort()

    async def _close(self) -> None:
        if self._session is not None:
            session, self._session = self._session, None
            await session.disconnect()
        await asyncio.gather(*(client.stop() for client in self._clients.values()))
        self._clients.clear()

    async def _run_tool(self, invocation) -> ToolResult:
        args = invocation.arguments if isinstance(invocation.arguments, dict) else {}
        self.ui_queue.put(("activity", self.toolbox.activity(invocation.tool_name, args)))
        try:
            text = await asyncio.to_thread(self.toolbox.execute, invocation.tool_name, args)
        except ToolError as error:
            return ToolResult(text_result_for_llm=str(error), result_type="failure", error=str(error))
        return ToolResult(text_result_for_llm=text)

    async def _on_permission(self, request, invocation):
        if not isinstance(request, PermissionRequestCustomTool):
            return PermissionDecisionReject(feedback="Only Edgar's Open ERP tools are available here.")
        args = request.args if isinstance(request.args, dict) else {}
        try:
            confirmation = self.toolbox.confirmation(request.tool_name, args)
            site = self.toolbox.website(request.tool_name, args)
        except ToolError as error:
            return PermissionDecisionReject(feedback=str(error))
        if confirmation is None:
            return PermissionDecisionApproveOnce()
        spec = SPECS_BY_NAME.get(request.tool_name)
        kind = spec.approval if spec else None
        database = self.toolbox.database
        if self.approvals.remembered(request.tool_name, kind, database, site):
            return PermissionDecisionApproveOnce()
        answer: concurrent.futures.Future = concurrent.futures.Future()
        scopes = self.approvals.scopes(kind, database, site)
        self.ui_queue.put(("confirm", confirmation[0], confirmation[1], scopes, answer))
        choice = await asyncio.wrap_future(answer)
        if choice is None:
            return PermissionDecisionReject(feedback="The user declined this action.")
        self.approvals.remember(request.tool_name, kind, choice, database, site)
        return PermissionDecisionApproveOnce()

    def _on_event(self, event) -> None:
        if event.agent_id:
            return
        data = event.data
        if isinstance(data, AssistantMessageDeltaData):
            self.ui_queue.put(("delta", data.message_id, data.delta_content or ""))
        elif isinstance(data, AssistantMessageData):
            self.ui_queue.put(("message", data.message_id, data.content or ""))
        elif isinstance(data, ToolExecutionCompleteData) and not data.success:
            message = getattr(data.error, "message", None) or str(data.error or "The tool did not run.")
            self.ui_queue.put(("tool_failed", message))
        elif isinstance(data, SessionErrorData):
            self.ui_queue.put(("error", data.message))
        elif isinstance(data, SessionIdleData):
            self.ui_queue.put(("idle",))
