import { OIDC } from '@diehauswirtschaft/app-kit/oidc'
import { openStore, required } from './sessions.js'

function localAuth() {
  const mode = required('APP_MODE')
  if (mode === 'preview') return null
  if (mode !== 'sso') throw new Error('APP_MODE muss preview oder sso sein')
  const origin = required('APP_ORIGIN')
  required('APP_PROTECTED_ROLE')
  const clientId = required('OIDC_CLIENT_ID')
  return new OIDC({
    origin, issuer: required('OIDC_ISSUER'), clientId, audience: clientId,
    clientSecretFile: required('OIDC_CLIENT_SECRET_FILE'),
    sessionKeyFile: required('OIDC_SESSION_KEY_FILE'),
    admissionRoles: [required('OIDC_ADMISSION_ROLE')],
  }, { store: openStore() })
}

// Avoid reading secret files at build time.
let initialized
export function getAuth() {
  if (initialized === undefined) initialized = localAuth()
  return initialized
}
