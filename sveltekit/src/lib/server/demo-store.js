// AP-01: single-process demo store. No operation suspends during an atomic change.
export class DemoStore {
  #logins = new Map()
  #sessions = new Map()

  #put(rows, scope, key, row, { now, limit }) {
    let active = 0
    for (const [id, value] of rows) {
      if (Math.min(value.expires, value.absolute ?? value.expires) <= now) rows.delete(id)
      else if (id.startsWith(`${scope}:`)) active++
    }
    const id = `${scope}:${key}`
    if (active >= limit || rows.has(id)) return false
    rows.set(id, row)
    return true
  }

  async putLogin(scope, key, state, options) {
    return this.#put(this.#logins, scope, key, state, options)
  }

  async consumeLogin(scope, key) {
    const id = `${scope}:${key}`
    const row = this.#logins.get(id) ?? null
    this.#logins.delete(id)
    return row
  }

  async putSession(scope, key, session, options) {
    return this.#put(this.#sessions, scope, key, session, options)
  }

  async getSession(scope, key) {
    return this.#sessions.get(`${scope}:${key}`) ?? null
  }

  async replaceSession(scope, key, expectedRevision, session) {
    const id = `${scope}:${key}`
    if (this.#sessions.get(id)?.revision !== expectedRevision) return false
    this.#sessions.set(id, session)
    return true
  }

  async deleteSession(scope, key, { expectedRevision } = {}) {
    const id = `${scope}:${key}`
    if (expectedRevision === undefined || this.#sessions.get(id)?.revision === expectedRevision) {
      this.#sessions.delete(id)
    }
  }
}
