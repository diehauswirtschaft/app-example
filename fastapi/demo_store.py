"""AP-01: ephemeral session storage for one local process, not for deployment."""

from app_kit.session_store import LoginState, Session


class DemoStore:
    def __init__(self):
        self.logins: dict[tuple[str, str], LoginState] = {}
        self.sessions: dict[tuple[str, str], Session] = {}

    @staticmethod
    def _put(rows, scope, key, row, now, limit):
        for entry, value in list(rows.items()):
            if min(value.expires, getattr(value, "absolute", value.expires)) <= now:
                del rows[entry]
        if (scope, key) in rows or sum(s == scope for s, _ in rows) >= limit:
            return False
        rows[scope, key] = row
        return True

    # No operation suspends: consume and compare-and-swap are atomic on one event loop.
    async def put_login(self, scope, key, state, *, now, limit):
        return self._put(self.logins, scope, key, state, now, limit)

    async def consume_login(self, scope, key):
        return self.logins.pop((scope, key), None)

    async def put_session(self, scope, key, session, *, now, limit):
        return self._put(self.sessions, scope, key, session, now, limit)

    async def get_session(self, scope, key):
        return self.sessions.get((scope, key))

    async def replace_session(self, scope, key, expected_revision, session):
        row = self.sessions.get((scope, key))
        if row is None or row.revision != expected_revision:
            return False
        self.sessions[scope, key] = session
        return True

    async def delete_session(self, scope, key, *, expected_revision=None):
        row = self.sessions.get((scope, key))
        if row is not None and (expected_revision is None or row.revision == expected_revision):
            del self.sessions[scope, key]
