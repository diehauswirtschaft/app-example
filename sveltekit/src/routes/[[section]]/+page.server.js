import { error } from '@sveltejs/kit'
import { AuthUnavailable } from '@diehauswirtschaft/app-kit/oidc'
import { pageTitles } from '../../lib/demo-navigation.js'
import { getAuth } from '../../lib/server/auth.js'

export async function load({ params, request, setHeaders }) {
  const pathname = `/${params.section ?? ''}`
  const pageTitle = pageTitles.get(pathname)
  if (!pageTitle) error(404, 'Seite nicht gefunden')

  setHeaders({ 'cache-control': 'no-store' })
  const auth = getAuth()
  try {
    const session = await auth?.authenticate(request)
    return { pathname, pageTitle, ssoEnabled: auth !== null, name: session?.identity.name ?? null, csrf: session?.csrf ?? null }
  } catch (cause) {
    if (cause instanceof AuthUnavailable) error(503, 'Anmeldung derzeit nicht verfügbar')
    throw cause
  }
}
