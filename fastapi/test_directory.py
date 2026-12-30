"""AP-10: local configuration and page boundary, no live store or service."""

import os
import secrets
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from uuid import UUID

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from app_kit.auth import AuthError, AuthUnavailable
from app_kit.directory import DirectoryRejected, DirectoryUnavailable, Group

with patch.dict(os.environ, {"APP_MODE": "preview"}, clear=True):
    import main


class DirectoryTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        client, key = root / "client", root / "key"
        for path, value in ((client, secrets.token_urlsafe(32).encode()), (key, Fernet.generate_key())):
            path.touch(mode=0o600)
            path.write_bytes(value)
        self.enterContext(patch.dict(os.environ, {
            "APP_MODE": "sso", "APP_ORIGIN": "https://app.example.invalid",
            "OIDC_ISSUER": "https://issuer.example.invalid/realms/example", "OIDC_CLIENT_ID": "example-web",
            "OIDC_ADMISSION_ROLE": "entry", "APP_PROTECTED_ROLE": "action",
            "OIDC_CLIENT_SECRET_FILE": str(client), "OIDC_SESSION_KEY_FILE": str(key),
            "APP_DIRECTORY_MODE": "groups", "MEMBER_API_ORIGIN": "https://directory.example.invalid",
        }, clear=True))
        self.enterContext(patch.object(main, "open_store", return_value=(Mock(), None)))
        self.client = TestClient(main.app)

    def configure(self):
        auth, _, role, directory = main.local_auth()
        self.enterContext(patch.multiple(main, auth=auth, protected_role=role, directory=directory))
        auth.authenticate = AsyncMock(side_effect=self.authenticate)
        return auth, directory

    @staticmethod
    async def authenticate(request):
        request.state.csrf = "form-value"
        return SimpleNamespace(name="Beispiel", roles={"entry", "action"})

    def test_default_and_off_have_no_grant_or_summary(self):
        del os.environ["APP_DIRECTORY_MODE"]
        for mode in (None, "off"):
            if mode:
                os.environ["APP_DIRECTORY_MODE"] = mode
            auth, directory = self.configure()
            self.assertIsNone(directory)
            self.assertFalse(auth.settings.exchange_targets)
            response = self.client.get("/geschuetzt")
            self.assertEqual(response.status_code, 200)
            self.assertNotIn("Gremien", response.text)
        os.environ["APP_MODE"] = "preview"
        self.assertIsNone(main.local_auth()[-1])

    def test_invalid_configuration_fails_at_startup(self):
        for mode in ("", "GROUPS", "groups ", " off", "members"):
            with patch.dict(os.environ, APP_DIRECTORY_MODE=mode), self.assertRaisesRegex(ValueError, "APP_DIRECTORY_MODE"):
                main.local_auth()
        with patch.dict(os.environ, APP_MODE="preview"), self.assertRaisesRegex(ValueError, "APP_MODE=sso"):
            main.local_auth()
        del os.environ["MEMBER_API_ORIGIN"]
        with self.assertRaisesRegex(ValueError, "MEMBER_API_ORIGIN"):
            main.local_auth()
        for origin in ("http://host", "https://host/", "https://host?q=x", "https://user@host"):
            with patch.dict(os.environ, MEMBER_API_ORIGIN=origin), self.assertRaisesRegex(ValueError, "MEMBER_API_ORIGIN"):
                main.local_auth()

    def test_only_authorized_get_reads_once_and_renders_count_only(self):
        auth, directory = self.configure()
        self.assertEqual(auth.settings.exchange_targets, {("dhw-member-api", "directory:read")})
        directory.groups = AsyncMock(return_value=(Group("ag-haus", "Private label"),))
        with patch.object(auth, "authenticate", AsyncMock(return_value=None)):
            self.assertEqual(self.client.get("/geschuetzt", follow_redirects=False).status_code, 303)
        with patch.object(auth, "authenticate", AsyncMock(return_value=SimpleNamespace(roles={"entry"}))):
            self.assertEqual(self.client.get("/geschuetzt").status_code, 403)
        self.assertEqual(self.client.get("/suche?q=Gremien").status_code, 200)
        self.client.head("/geschuetzt")
        directory.groups.assert_not_awaited()
        response = self.client.get("/geschuetzt?q=ignored", headers={"X-Request-ID": "browser"})
        directory.groups.assert_awaited_once()
        call = directory.groups.await_args
        self.assertIs(call.args[0], auth.authenticate.await_args.args[0])
        self.assertEqual(UUID(call.kwargs["request_id"]).version, 4)
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertIn("Anzahl der Gremien: 1.", response.text)
        self.assertNotRegex(response.text, "ag-haus|Private label|" + call.kwargs["request_id"])

    def test_rejection_and_outage_do_not_break_action_or_expose_errors(self):
        auth, directory = self.configure()
        auth.require_csrf = Mock()
        for error in (DirectoryRejected(403), DirectoryUnavailable("private diagnostic")):
            with patch.object(directory, "groups", AsyncMock(side_effect=error)) as groups:
                self.assert_safe_failure()
                response = self.client.post("/geschuetzt", data={"_csrf": "form-value"})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["cache-control"], "no-store")
                auth.require_csrf.assert_called_with(auth.authenticate.await_args.args[0], "form-value")
                groups.assert_awaited_once()
        # Stop the real client at the exchange to verify the OIDC and request binding.
        for error in (AuthError("private diagnostic"), AuthUnavailable("private diagnostic")):
            with patch.object(auth, "exchange", AsyncMock(side_effect=error)) as exchange:
                self.assert_safe_failure()
                exchange.assert_awaited_once_with(auth.authenticate.await_args.args[0],
                                                  audience="dhw-member-api", scope="directory:read")

    def test_only_401_and_403_are_reported_as_access_denials(self):
        _, directory = self.configure()
        for status in (400, 401, 403, 404):
            with patch.object(directory, "groups", AsyncMock(side_effect=DirectoryRejected(status))):
                response = self.client.get("/geschuetzt")
                message = ("Kein Zugriff auf den Gremienkatalog." if status in (401, 403)
                           else "Gremienzahl derzeit nicht verfügbar.")
                self.assertIn(message, response.text)

    def assert_safe_failure(self):
        response = self.client.get("/geschuetzt")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertRegex(response.text, "Gremienzahl derzeit nicht verfügbar|Kein Zugriff auf den Gremienkatalog")
        self.assertIn('name="_csrf"', response.text)
        self.assertNotRegex(response.text, "Anzahl der Gremien|private diagnostic|Directory rejected")
