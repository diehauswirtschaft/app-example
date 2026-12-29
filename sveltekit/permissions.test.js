import assert from 'node:assert/strict'
import { randomBytes } from 'node:crypto'
import { mkdtemp, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import test from 'node:test'
import { AuthError } from '@diehauswirtschaft/app-kit/oidc'
import { getAuth, getServices } from './src/lib/server/auth.js'
import { actions, load } from './src/routes/[[section]]/+page.server.js'
import { GET } from './src/routes/auth/[action]/+server.js'

test('protected page and action require a session, role and valid action CSRF', async (t) => {
  const dir = await mkdtemp(join(tmpdir(), 'sso-reference-'))
  t.after(() => rm(dir, { recursive: true, force: true }))
  const clientSecret = join(dir, 'client')
  const sessionKey = join(dir, 'session-key')
  await Promise.all([clientSecret, sessionKey].map((path) =>
    writeFile(path, randomBytes(32).toString('base64url'), { mode: 0o600 })))
  const origin = 'https://app.example.invalid'
  Object.assign(process.env, {
    APP_MODE: 'sso', APP_ORIGIN: origin, APP_PROTECTED_ROLE: 'app-action',
    OIDC_ISSUER: 'https://issuer.example.invalid', OIDC_CLIENT_ID: 'example-web',
    OIDC_ADMISSION_ROLE: 'app-entry', OIDC_CLIENT_SECRET_FILE: clientSecret,
    OIDC_SESSION_KEY_FILE: sessionKey, SESSION_STORE: 'sqlite',
    SESSION_SQLITE_PATH: join(dir, 'unused.sqlite3')
  })
  delete process.env.APP_DIRECTORY_MODE
  const auth = getAuth()
  assert.equal(getServices().directory, null)
  const read = () => load({
    params: { section: 'geschuetzt' }, request: new Request(`${origin}/geschuetzt`), setHeaders() {}
  })
  const write = (value) => actions.default({
    params: { section: 'geschuetzt' },
    request: new Request(`${origin}/geschuetzt`, { method: 'POST', body: new URLSearchParams({ _csrf: value }) })
  })
  auth.authenticate = async () => null
  await assert.rejects(read, { status: 303, location: '/auth/login?bereich=geschuetzt' })
  const login = t.mock.method(auth, 'loginResponse', async () => new Response())
  for (const [query, expected] of [['?bereich=geschuetzt', '/geschuetzt'], ['?next=//other.example', '/'], ['', '/']]) {
    await GET({ params: { action: 'login' }, request: new Request(`${origin}/auth/login${query}`) })
    assert.deepEqual(login.mock.calls.at(-1).arguments, [{ returnTo: expected }])
  }
  await assert.rejects(() => write('form-value'), { status: 401 })
  const session = { identity: { name: 'Beispiel', roles: new Set(['app-entry']) }, csrf: 'form-value' }
  auth.authenticate = async () => session
  await assert.rejects(read, { status: 403 })
  await assert.rejects(() => write('form-value'), { status: 403 })
  session.identity.roles.add('app-action')
  const page = await read()
  assert.equal(page.isProtected, true)
  assert.equal(page.groupSummary, undefined)
  auth.requireCsrf = (_request, value, expected) => {
    assert.equal(expected, session.csrf)
    if (value !== expected) throw new AuthError()
  }
  await assert.rejects(() => write('wrong'), { status: 403 })
  assert.deepEqual(await write('form-value'), { confirmed: true })
})
