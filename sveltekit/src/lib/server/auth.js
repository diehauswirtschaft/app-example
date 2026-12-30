import { DirectoryClient } from '@diehauswirtschaft/app-kit/directory'
import { OIDC } from '@diehauswirtschaft/app-kit/oidc'
import { openStore, required } from './sessions.js'

function localAuth() {
  const mode = required('APP_MODE')
  const directoryMode = process.env.APP_DIRECTORY_MODE ?? 'off'
  if (!['off', 'groups'].includes(directoryMode)) throw new Error('APP_DIRECTORY_MODE muss off oder groups sein')
  if (directoryMode === 'groups' && mode !== 'sso') throw new Error('APP_DIRECTORY_MODE=groups erfordert APP_MODE=sso')
  if (mode === 'preview') return { auth: null, directory: null }
  if (mode !== 'sso') throw new Error('APP_MODE muss preview oder sso sein')
  const directoryOrigin = directoryMode === 'groups' ? required('MEMBER_API_ORIGIN') : null
  const origin = required('APP_ORIGIN')
  required('APP_PROTECTED_ROLE')
  const clientId = required('OIDC_CLIENT_ID')
  const settings = {
    origin, issuer: required('OIDC_ISSUER'), clientId, audience: clientId,
    clientSecretFile: required('OIDC_CLIENT_SECRET_FILE'),
    sessionKeyFile: required('OIDC_SESSION_KEY_FILE'),
    admissionRoles: [required('OIDC_ADMISSION_ROLE')],
  }
  // AP-09: only the server selects the grant, never the request.
  if (directoryOrigin) {
    settings.exchangeTargets = {
      directory: {
        audience: 'dhw-member-api', scopes: ['directory:read'],
        extraAudiences: ['account'], maxLifetimeSeconds: 900,
      },
    }
  }
  const auth = new OIDC(settings, { store: openStore() })
  if (!directoryOrigin) return { auth, directory: null }
  try {
    return { auth, directory: new DirectoryClient(auth, { origin: directoryOrigin }) }
  } catch {
    throw new Error('MEMBER_API_ORIGIN muss eine feste HTTPS-Origin sein')
  }
}

// Avoid reading secret files at build time. Share the authenticating OIDC instance.
let initialized
export function getServices() {
  if (initialized === undefined) initialized = localAuth()
  return initialized
}

export function getAuth() {
  return getServices().auth
}
