import { getAuth } from './auth.js'
import { required } from './sessions.js'

// Validate process configuration before adapter-node starts listening, not at build time.
if (getAuth() && required('ORIGIN') !== required('APP_ORIGIN')) {
  throw new Error('ORIGIN muss mit APP_ORIGIN übereinstimmen')
}
