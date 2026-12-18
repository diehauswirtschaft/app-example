<script>
  import AppHeader from '@diehauswirtschaft/app-kit/svelte/AppHeader.svelte'
  import HeaderSearch from '@diehauswirtschaft/app-kit/svelte/HeaderSearch.svelte'
  import { appTitle, avatarLinks, tabs } from '../../lib/demo-navigation.js'

  let { data, form } = $props()
  const preview = $derived(!data.ssoEnabled)
  const overview = $derived(data.pathname === '/')

  function closeAvatarMenuOnLink(wrapper) {
    // Run after the header's click guard but before SvelteKit intercepts navigation.
    function close(event) {
      if (event.defaultPrevented || !(event.target instanceof Element)) return
      const link = event.target.closest('.dhw-profile-panel a[href]')
      const menu = link?.closest('details[data-dhw-profile][open]')
      if (!menu) return

      const restoreFocus = menu.contains(document.activeElement)
      menu.open = false
      if (restoreFocus) menu.querySelector('summary')?.focus()
    }

    wrapper.addEventListener('click', close)
    return () => wrapper.removeEventListener('click', close)
  }
</script>

<svelte:head><title>{overview ? appTitle : `${data.pageTitle} · ${appTitle}`}</title></svelte:head>

<div class="header-wrapper" class:preview {@attach closeAvatarMenuOnLink}>
  <AppHeader title={appTitle} portalTarget="start" pathname={data.pathname}
    overviewActive={overview} profileActive={data.pathname === '/profil'}
    moduleNav={tabs} {avatarLinks} logoutFields={data.csrf === null ? undefined : { _csrf: data.csrf }}
    authenticated={preview || data.name !== null} userName={preview ? 'Demo Person' : data.name ?? ''}>
    {#snippet headerActions()}
      <HeaderSearch label="Beispielseiten suchen" placeholder="Seiten suchen" action="/suche" value={data.query ?? ''} />
    {/snippet}
  </AppHeader>
</div>
<main id="inhalt" class="dhw-main">
  <h1>{data.pageTitle}</h1>
  {#if data.query !== null}
    {#if !data.query}
      <p>Gib einen Suchbegriff in der Kopfzeile ein und drücke Enter.</p>
    {:else if data.results.length}
      <ul>
        {#each data.results as result (result.href)}
          <li><a href={result.href}>{result.label}</a></li>
        {/each}
      </ul>
    {:else}
      <p>Keine Beispielseite gefunden.</p>
    {/if}
  {:else if data.name !== null}
    <p>Angemeldet als {data.name}.</p>
    {#if data.isProtected}
      {#if data.groupSummary}<p>{data.groupSummary}</p>{/if}
      <form method="POST">
        <input type="hidden" name="_csrf" value={data.csrf} />
        <button type="submit">Geschützte Aktion ausführen</button>
      </form>
      {#if form?.confirmed}<p>Geschützte Aktion bestätigt.</p>{/if}
    {:else}
      <a href="/geschuetzt">Geschützten Bereich öffnen</a>
    {/if}
  {:else if data.ssoEnabled}
    <a href="/auth/login" data-sveltekit-reload>Mit dHW-Konto anmelden</a>
  {:else}
    <p>Lokale Vorschau ohne Anmeldung.</p>
  {/if}
</main>

<style>
  .dhw-main > h1 { margin-block-start: 0; }
  .header-wrapper { display: contents; }
  /* The preview has an example avatar, not a session to end. */
  .preview :global(.dhw-profile-panel form[action="/auth/logout"]) { display: none; }
</style>
