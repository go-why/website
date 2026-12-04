import { defineCollection, z } from 'astro:content';

// Statut d'un article, affiché sur la page « Articles ».
//  - « published »  : publié, en l'état.
//  - « in-progress »: en cours d'écriture / à compléter.
//  - « draft »      : brouillon, pas encore prêt à être lu.
export type Status = 'draft' | 'in-progress' | 'published';

const status = z.enum(['draft', 'in-progress', 'published']).default('published');

// Collection « docs » : les pages FR/EN vivent dans src/content/docs/{fr,en}/**.
// Frontmatter typé :
//  - title  : titre (nav + balise <title>)
//  - weight : ordre de la nav (comme Hugo)
//  - status : état de l'article (brouillon / en cours / publié)
//  - description : optionnel, reprise en tête de fiche sur la page « Articles ».
const docs = defineCollection({
  schema: z.object({
    title: z.string(),
    weight: z.coerce.number().default(100),
    status: status,
    description: z.string().optional(),
  }),
});

export const collections = { docs };
