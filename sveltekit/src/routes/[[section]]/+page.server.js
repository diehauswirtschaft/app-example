import { error, redirect } from '@sveltejs/kit'
import { AuthError, AuthUnavailable } from '@diehauswirtschaft/app-kit/oidc'
import { pageTitles, tabs } from '../../lib/demo-navigation.js'
import { getAuth } from '../../lib/server/auth.js'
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

export async function load({ params, request, setHeaders, url }) {
  const pathname = `/${params.section ?? ''}`
  const pageTitle = pageTitles.get(pathname)
  if (!pageTitle) error(404, 'Seite nicht gefunden')

  setHeaders({ 'cache-control': 'no-store' })
  const auth = getAuth()
  const isProtected = pathname === '/geschuetzt'
  if (isProtected && !auth) error(404, 'Seite nicht gefunden')
  const session = await getSession(auth, request)
  if (isProtected) {
    if (!session) redirect(303, '/auth/login')
    checkRole(session)
  }
  const query = pathname === '/suche' ? (url.searchParams.get('q') ?? '').trim() : null
  const term = query?.toLocaleLowerCase('de')
  // The demo only searches the public navigation tabs, never protected content.
  const results = term ? tabs.filter(({ label }) => label.toLocaleLowerCase('de').includes(term)) : []
  return { pathname, pageTitle, isProtected, ssoEnabled: auth !== null, query, results,
    name: session?.identity.name ?? null, csrf: session?.csrf ?? null }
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
