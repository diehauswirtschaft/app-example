import { env } from 'node:process'
import { readSecret } from '@diehauswirtschaft/app-kit/secrets'
import { SQLiteSessionStore, migrateSQLite } from '@diehauswirtschaft/app-kit/session-sqlite'
import { PostgresSessionStore, migratePostgres } from '@diehauswirtschaft/app-kit/session-postgres'
import pg from 'pg'

export function required(name) {
  const value = env[name]
  if (!value || value !== value.trim()) throw new Error(`${name} fehlt oder ist ungültig`)
  return value
}

function postgresPool() {
  try {
    const connectionString = readSecret(required('SESSION_DATABASE_URL_FILE'))
    if (new URL(connectionString).protocol !== 'postgresql:') throw new Error()
    const pool = new pg.Pool({ connectionString, connectionTimeoutMillis: 5000 })
    // AP-01: an idle connection failure must not log driver/connection data.
    pool.on('error', () => console.error('Sitzungsspeicher derzeit nicht erreichbar.'))
    return pool
  } catch {
    throw new Error('PostgreSQL-Konfiguration ungültig')
  }
}

function backend() {
  const store = required('SESSION_STORE')
  if (!['sqlite', 'postgres'].includes(store)) throw new Error('SESSION_STORE muss sqlite oder postgres sein')
  return store
}

export function openStore() {
  return backend() === 'sqlite'
    ? new SQLiteSessionStore(required('SESSION_SQLITE_PATH'))
    : new PostgresSessionStore(postgresPool())
}

export async function migrateSessions() {
  if (backend() === 'sqlite') {
    migrateSQLite(required('SESSION_SQLITE_PATH'))
  } else {
    const pool = postgresPool()
    try {
      await migratePostgres(pool)
    } finally {
      await pool.end()
    }
  }
}
