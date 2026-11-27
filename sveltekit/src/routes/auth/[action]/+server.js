import { error, redirect } from '@sveltejs/kit'
import { AuthError, AuthUnavailable } from '@diehauswirtschaft/app-kit/oidc'
import { getAuth } from '../../../lib/server/auth.js'

function fail(cause) {
  if (cause instanceof AuthUnavailable) error(503, 'Anmeldung derzeit nicht verfügbar')
  if (cause instanceof AuthError) error(403, 'Anmeldung fehlgeschlagen')
  throw cause
}

export async function GET({ params, request }) {
  const auth = getAuth()
  if (!auth || !['login', 'callback'].includes(params.action)) error(404)
  try {
    return await (params.action === 'login' ? auth.loginResponse() : auth.callbackResponse(request))
  } catch (cause) {
    fail(cause)
  }
}

export async function POST({ params, request }) {
  const auth = getAuth()
  if (!auth || params.action !== 'logout') error(404)
  try {
    const session = await auth.authenticate(request)
    if (!session) error(401)
    const csrfToken = (await request.formData()).get('_csrf')
    if (typeof csrfToken !== 'string') error(403)
    const { setCookie } = await auth.logout(request, { csrfToken, expectedCsrf: session.csrf })
    return new Response(null, { status: 303, headers: { location: '/', 'set-cookie': setCookie } })
  } catch (cause) {
    fail(cause)
  }
}
