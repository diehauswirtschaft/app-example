export const appTitle = 'SvelteKit-Beispiel'

export const tabs = [
  { href: '/', label: 'Übersicht' },
  { href: '/projekte', label: 'Projekte' },
  { href: '/berichte', label: 'Berichte' }
]

// AppHeader adds its own "Mein Profil" link to /profil.
export const avatarLinks = [{ href: '/hilfe', label: 'Hilfe' }]

export const pageTitles = new Map([
  ...tabs.map(({ href, label }) => [href, label]),
  ...avatarLinks.map(({ href, label }) => [href, label]),
  ['/profil', 'Mein Profil'],
  ['/suche', 'Suche'],
  ['/geschuetzt', 'Geschützter Bereich'],
  ['/', appTitle]
])
