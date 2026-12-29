"""App-level checks; token validation and real stores are tested in app-kit."""

import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from fastapi.responses import Response
from fastapi.testclient import TestClient

from app_kit.auth import AuthError

with patch.dict(os.environ, {"APP_MODE": "preview"}):
    import main


class ProtectedRouteTests(unittest.TestCase):
    def test_preview_does_not_expose_protected_route(self):
        client = TestClient(main.app)
        self.assertEqual(client.get("/geschuetzt").status_code, 404)

    def test_role_then_csrf_on_protected_surface(self):
        client = TestClient(main.app)
        action = "/geschuetzt"
        auth = SimpleNamespace(authenticate=AsyncMock(), require_csrf=Mock())

        async def authenticate_without_role(_request):
            return SimpleNamespace(name="Beispiel", roles={"app-entry"})

        async def authenticate_with_role(request):
            request.state.csrf = "form-value"
            return SimpleNamespace(name="Beispiel", roles={"app-entry", "app-action"})

        with patch.object(main, "auth", auth), patch.object(main, "protected_role", "app-action"):
            auth.authenticate.return_value = None
            start = client.get(action, follow_redirects=False)
            self.assertEqual(start.status_code, 303)
            self.assertEqual(start.headers["location"], "/auth/login?bereich=geschuetzt")
            auth.login = AsyncMock(return_value=Response(status_code=303))
            for query, expected in (("?bereich=geschuetzt", action), ("?next=//other.example", "/"), ("", "/")):
                client.get("/auth/login" + query, follow_redirects=False)
                self.assertEqual(auth.login.await_args.kwargs, {"return_to": expected})
            self.assertEqual(client.post(action, data={"_csrf": "form-value"}).status_code, 401)
            auth.authenticate.side_effect = authenticate_without_role
            self.assertEqual(client.get(action).status_code, 403)
            self.assertEqual(client.post(action, data={"_csrf": "form-value"}).status_code, 403)
            auth.require_csrf.assert_not_called()
            auth.authenticate.side_effect = authenticate_with_role
            self.assertEqual(client.get(action).status_code, 200)
            auth.require_csrf.side_effect = AuthError()
            self.assertEqual(client.post(action, data={"_csrf": "wrong"}).status_code, 403)
            auth.require_csrf.side_effect = None
            self.assertEqual(client.post(action, data={"_csrf": "form-value"}).status_code, 200)
            self.assertEqual(auth.require_csrf.call_args.args[1], "form-value")
