import { randomUUID } from 'node:crypto'
import { error, redirect } from '@sveltejs/kit'
import { DirectoryError, DirectoryRejected } from '@diehauswirtschaft/app-kit/directory'
import { AuthError, AuthUnavailable } from '@diehauswirtschaft/app-kit/oidc'
import { pageTitles, tabs } from '../../lib/demo-navigation.js'
import { getAuth, getServices } from '../../lib/server/auth.js'
import { required } from '../../lib/server/sessions.js'

function checkRole(session) {
  // AP-01: admission to sign in does not grant permission to this route.
  if (!session.identity.roles.has(required('APP_PROTECTED_ROLE'))) error(403, 'Zugriff verweigert')
}

async function getSession(auth, request) {
  try {
    return await auth?.authenticate(request)
  } catch (cause) {
    if (cause instanceof AuthUnavailable) error(503, 'Anmeldung derzeit nicht verfügbar')
    throw cause
  }
}

async function groupSummary(directory, request) {
  try {
    const groups = await directory.groups(request, { requestId: randomUUID() })
    return `Anzahl der Gremien: ${groups.length}.`
  } catch (cause) {
    // AP-09: a malformed request or missing route is not a role denial.
    if (cause instanceof DirectoryRejected && [401, 403].includes(cause.status)) {
      return 'Kein Zugriff auf den Gremienkatalog.'
    }
    if (cause instanceof DirectoryError || cause instanceof AuthError) {
      return 'Gremienzahl derzeit nicht verfügbar.'
    }
    throw cause
  }
}

export async function load({ params, request, setHeaders, url }) {
  const pathname = `/${params.section ?? ''}`
  const pageTitle = pageTitles.get(pathname)
  if (!pageTitle) error(404, 'Seite nicht gefunden')

  setHeaders({ 'cache-control': 'no-store' })
  const { auth, directory } = getServices()
  const isProtected = pathname === '/geschuetzt'
  if (isProtected && !auth) error(404, 'Seite nicht gefunden')
  const session = await getSession(auth, request)
  let summary
  if (isProtected) {
    if (!session) redirect(303, '/auth/login?bereich=geschuetzt')
    checkRole(session)
    // AP-01/AP-09: load also runs after POST. Only an authorized GET may read the catalogue.
    if (directory && request.method === 'GET') summary = await groupSummary(directory, request)
  }
  const query = pathname === '/suche' ? (url.searchParams.get('q') ?? '').trim() : null
  const term = query?.toLocaleLowerCase('de')
  // The demo only searches the public navigation tabs, never protected content.
  const results = term ? tabs.filter(({ label }) => label.toLocaleLowerCase('de').includes(term)) : []
  return { pathname, pageTitle, isProtected, ssoEnabled: auth !== null, query, results,
    name: session?.identity.name ?? null, csrf: session?.csrf ?? null,
    ...(summary && { groupSummary: summary }) }
}

export const actions = {
  default: async ({ params, request }) => {
    const auth = getAuth()
    if (!auth || params.section !== 'geschuetzt') error(404, 'Seite nicht gefunden')
    const session = await getSession(auth, request)
    if (!session) error(401, 'Anmeldung erforderlich')
    checkRole(session)
    const token = (await request.formData()).get('_csrf')
    if (typeof token !== 'string') error(403, 'Ungültiges Formular')
    try {
      auth.requireCsrf(request, token, session.csrf)
    } catch (cause) {
      if (cause instanceof AuthError) error(403, 'Ungültiges Formular')
      throw cause
    }
    return { confirmed: true }
  }
}
