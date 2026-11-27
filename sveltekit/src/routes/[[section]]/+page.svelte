<script>
  import AppHeader from '@diehauswirtschaft/app-kit/svelte/AppHeader.svelte'
  import { appTitle, avatarLinks, tabs } from '../../lib/demo-navigation.js'

  let { data } = $props()
  const preview = $derived(!data.ssoEnabled)
  const overview = $derived(data.pathname === '/')

  function addLogoutCsrf(event) {
    // App-kit's Svelte header owns the logout form; the app supplies its form token.
    if (data.csrf && event.target instanceof HTMLFormElement &&
        event.target.getAttribute('action') === '/auth/logout') {
      event.formData.set('_csrf', data.csrf)
    }
  }
</script>

<svelte:head><title>{overview ? appTitle : `${data.pageTitle} · ${appTitle}`}</title></svelte:head>

<div class="header-wrapper" class:preview onformdata={addLogoutCsrf}>
  <AppHeader title={appTitle} portalTarget="start" pathname={data.pathname}
    overviewActive={overview} profileActive={data.pathname === '/profil'}
    moduleNav={tabs} {avatarLinks}
    authenticated={preview || data.name !== null} userName={preview ? 'Demo Person' : data.name ?? ''} />
</div>
<main id="inhalt" class="dhw-main">
  <h1>{data.pageTitle}</h1>
  {#if data.name !== null}
    <p>Angemeldet als {data.name}.</p>
    <noscript>
      <form method="POST" action="/auth/logout">
        <input type="hidden" name="_csrf" value={data.csrf} />
        <button type="submit">Hier abmelden</button>
      </form>
    </noscript>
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
