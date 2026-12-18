import assert from 'node:assert/strict'
import { randomBytes } from 'node:crypto'
import { mkdtemp, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import test from 'node:test'
import { DirectoryRejected, DirectoryUnavailable } from '@diehauswirtschaft/app-kit/directory'
import { AuthError, AuthUnavailable } from '@diehauswirtschaft/app-kit/oidc'
import { getAuth, getServices } from './src/lib/server/auth.js'
import { actions, load } from './src/routes/[[section]]/+page.server.js'

const origin = 'https://app.example.invalid'
const session = { identity: { name: 'Beispiel', roles: new Set(['entry', 'action']) }, csrf: 'form-value' }

function event(section = 'geschuetzt', method = 'GET') {
  const url = new URL(`/${section}?q=ignored`, origin)
  const request = new Request(url, {
    method, headers: { 'X-Request-ID': 'browser' },
    body: method === 'POST' ? new URLSearchParams({ _csrf: session.csrf }) : undefined,
  })
  const headers = {}
  return { params: { section }, request, url, headers, setHeaders(values) { Object.assign(headers, values) } }
}

const dir = await mkdtemp(join(tmpdir(), 'directory-reference-'))
test.after(() => rm(dir, { recursive: true, force: true }))
test.before(async () => {
  const client = join(dir, 'client')
  const key = join(dir, 'key')
  for (const path of [client, key]) await writeFile(path, randomBytes(32).toString('base64url'), { mode: 0o600 })
  Object.assign(process.env, {
    APP_MODE: 'sso', APP_ORIGIN: origin, APP_PROTECTED_ROLE: 'action',
    OIDC_ISSUER: 'https://issuer.example.invalid/realms/example', OIDC_CLIENT_ID: 'example-web',
    OIDC_ADMISSION_ROLE: 'entry', OIDC_CLIENT_SECRET_FILE: client, OIDC_SESSION_KEY_FILE: key,
    SESSION_STORE: 'sqlite', SESSION_SQLITE_PATH: join(dir, 'unused.sqlite3'),
    APP_DIRECTORY_MODE: 'groups', MEMBER_API_ORIGIN: 'https://directory.example.invalid',
  })
})

test('startup rejects invalid modes, preview with groups and missing or unsafe origins', async () => {
  const { getAuth: initialize } = await import('./src/lib/server/auth.js?startup')
  const { APP_MODE, APP_DIRECTORY_MODE, MEMBER_API_ORIGIN } = process.env
  try {
    for (const mode of ['', 'GROUPS', 'groups ', ' off', 'members']) {
      process.env.APP_DIRECTORY_MODE = mode
      assert.throws(initialize, /APP_DIRECTORY_MODE/)
    }
    process.env.APP_DIRECTORY_MODE = 'groups'
    process.env.APP_MODE = 'preview'
    assert.throws(initialize, /APP_MODE=sso/)
    process.env.APP_MODE = 'sso'
    delete process.env.MEMBER_API_ORIGIN
    assert.throws(initialize, /MEMBER_API_ORIGIN/)
    for (const value of ['http://host', 'https://host/', 'https://host?q=x', 'https://user@host']) {
      process.env.MEMBER_API_ORIGIN = value
      assert.throws(initialize, /MEMBER_API_ORIGIN/)
    }
  } finally {
    Object.assign(process.env, { APP_MODE, APP_DIRECTORY_MODE, MEMBER_API_ORIGIN })
  }
})

test('only an authorized GET reads once and page data contains only the count', async (t) => {
  const { auth, directory } = getServices()
  const groups = t.mock.method(directory, 'groups', async () => [{ key: 'ag-haus', label: 'Private label' }])
  const authenticate = t.mock.method(auth, 'authenticate', async () => null)
  await assert.rejects(load(event()), { status: 303 })
  authenticate.mock.mockImplementation(async () => ({ identity: { roles: new Set(['entry']) } }))
  await assert.rejects(load(event()), { status: 403 })
  authenticate.mock.mockImplementation(async () => session)
  await load(event('suche'))
  await load(event('geschuetzt', 'HEAD'))
  assert.equal(groups.mock.callCount(), 0)
  const page = event()
  const data = await load(page)
  assert.equal(page.headers['cache-control'], 'no-store')
  assert.equal(groups.mock.callCount(), 1)
  const [request, { requestId }] = groups.mock.calls[0].arguments
  assert.equal(request, authenticate.mock.calls.at(-1).arguments[0])
  assert.match(requestId, /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/)
  assert.equal(data.groupSummary, 'Anzahl der Gremien: 1.')
  assert.doesNotMatch(JSON.stringify(data), new RegExp(`ag-haus|Private label|${requestId}`))
})

test('directory errors leave the action independent, including load after POST', async (t) => {
  const { auth, directory } = getServices()
  t.mock.method(auth, 'authenticate', async () => session)
  const csrf = t.mock.method(auth, 'requireCsrf', () => {})
  const groups = t.mock.method(directory, 'groups', async () => { throw new DirectoryRejected(403) })
  assert.equal((await load(event())).groupSummary, 'Kein Zugriff auf den Gremienkatalog.')
  groups.mock.mockImplementation(async () => { throw new DirectoryUnavailable('private diagnostic') })
  const page = event()
  const data = await load(page)
  assert.equal(page.headers['cache-control'], 'no-store')
  assert.equal(data.groupSummary, 'Gremienzahl derzeit nicht verfügbar.')
  assert.doesNotMatch(JSON.stringify(data), /private diagnostic/)
  const post = event('geschuetzt', 'POST')
  assert.deepEqual(await actions.default(post), { confirmed: true })
  assert.deepEqual(csrf.mock.calls[0].arguments, [post.request, session.csrf, session.csrf])
  assert.equal((await load(post)).groupSummary, undefined)
  assert.equal(groups.mock.callCount(), 2)
})

test('a bad request or missing route is not reported as a permission problem', async (t) => {
  const { auth, directory } = getServices()
  t.mock.method(auth, 'authenticate', async () => session)
  const groups = t.mock.method(directory, 'groups')
  for (const status of [400, 404]) {
    groups.mock.mockImplementation(async () => { throw new DirectoryRejected(status) })
    assert.equal((await load(event())).groupSummary, 'Gremienzahl derzeit nicht verfügbar.')
  }
})

test('the client uses the authenticating OIDC and request; exchange errors stay local', async (t) => {
  const auth = getAuth()
  const authenticate = t.mock.method(auth, 'authenticate', async () => session)
  const exchange = t.mock.method(auth, 'exchange', async () => { throw new AuthError('private diagnostic') })
  assert.equal((await load(event())).groupSummary, 'Gremienzahl derzeit nicht verfügbar.')
  exchange.mock.mockImplementation(async () => { throw new AuthUnavailable('private diagnostic') })
  assert.equal((await load(event())).groupSummary, 'Gremienzahl derzeit nicht verfügbar.')
  assert.equal(exchange.mock.callCount(), 2)
  for (const [i, call] of exchange.mock.calls.entries()) {
    assert.equal(call.arguments[0], authenticate.mock.calls[i].arguments[0])
    assert.equal(call.arguments[1], 'directory')
  }
})
