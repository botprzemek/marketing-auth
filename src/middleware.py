from __future__ import annotations

from typing import Callable

from starlette.types import ASGIApp, Receive, Scope, Send


class EnvBinderMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        env = scope.get("env")
        if env is not None:
            state = scope.setdefault("state", {})
            state["env"] = env
        await self.app(scope, receive, send)
