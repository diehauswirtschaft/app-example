import { OIDC } from '@diehauswirtschaft/app-kit/oidc'
import { env } from 'node:process'
import { DemoStore } from './demo-store.js'

function localAuth() {
  const mode = env.APP_MODE ?? 'preview'
  if (mode === 'preview') return null
  if (mode !== 'sso') throw new Error('APP_MODE muss preview oder sso sein')
  function required(name) {
    if (!env[name]?.trim()) throw new Error(`${name} fehlt`)
    return env[name]
  }
  const origin = required('APP_ORIGIN')
  // AP-01: the in-memory store is for local SSO only.
  if (!['localhost', '127.0.0.1'].includes(new URL(origin).hostname)) {
    throw new Error('Der Demo-Speicher erfordert eine lokale Origin')
  }
  const clientId = required('OIDC_CLIENT_ID')
  return new OIDC({
    origin, issuer: required('OIDC_ISSUER'), clientId, audience: clientId,
    clientSecretFile: required('OIDC_CLIENT_SECRET_FILE'),
    sessionKeyFile: required('OIDC_SESSION_KEY_FILE'),
    admissionRoles: [required('OIDC_ADMISSION_ROLE').trim()],
  }, { store: new DemoStore() })
}

// Avoid reading secret files at build time.
let initialized
export function getAuth() {
  if (initialized === undefined) initialized = localAuth()
  return initialized
}
