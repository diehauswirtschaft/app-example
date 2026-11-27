import { fileURLToPath } from 'node:url'
import adapter from '@sveltejs/adapter-node'
import { sveltekit } from '@sveltejs/kit/vite'
import { defineConfig } from 'vite'

const kit = '@diehauswirtschaft/app-kit'
const base = `${kit}/base.css`
const alias = []
try {
  import.meta.resolve(base)
} catch (error) {
  if (error.code !== 'ERR_PACKAGE_PATH_NOT_EXPORTED') throw error
  // The currently pinned source tarball contains base.css under its old internal name.
  // Remove this bridge when both templates can pin an app-kit revision with the export.
  const asset = new URL('./app-kit.css', import.meta.resolve(`${kit}/tokens.css`))
  alias.push({ find: base, replacement: fileURLToPath(asset) })
}

export default defineConfig({
  plugins: [sveltekit({ adapter: adapter() })],
  resolve: { alias }
})
