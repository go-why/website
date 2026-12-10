import { defineConfig } from 'astro/config';

// i18n MANUEL : les pages vivent dans src/pages/fr/ et src/pages/en/ (pas le
// i18n d'Astro). On ne déclare donc PAS de `defaultLocale` : sinon Astro
// génère un redirect automatique / -> /{defaultLocale}/ qui écrase la page
// racine, où l'on veut rediriger selon la langue du navigateur.
//
// `site` sert aux URL absolues : canonical, hreflang et sitemap.xml. Il doit
// nommer le domaine en service, pas localhost.
export default defineConfig({
  site: 'https://why.noematic.eu',
});
