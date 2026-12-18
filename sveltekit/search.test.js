import assert from 'node:assert/strict'
import test from 'node:test'
import { load } from './src/routes/[[section]]/+page.server.js'

process.env.APP_MODE = 'preview'
process.env.APP_DIRECTORY_MODE = 'off'

test('preview never exposes the protected page', async () => {
  await assert.rejects(load({ params: { section: 'geschuetzt' }, setHeaders() {} }), { status: 404 })
})

function search(query) {
  const url = new URL('http://localhost/suche')
  url.searchParams.set('q', query)
  return load({ params: { section: 'suche' }, request: new Request(url), url, setHeaders() {} })
}

test('header search only returns public tabs', async () => {
  const found = await search('  PROjekte ')
  assert.equal(found.query, 'PROjekte')
  assert.deepEqual(found.results, [{ href: '/projekte', label: 'Projekte' }])
  assert.deepEqual((await search('Geschützter Bereich')).results, [])
  assert.deepEqual((await search(' ')).results, [])
})
