// Liste des papiers téléchargeables — source unique, FR + EN.
// `status` : « published » | « in-progress » | « draft » (brouillon).
// `file`   : chemin du PDF servi depuis /paper/ (dossier public/paper).
// `online` : lien vers la version lisible sur le site, s'il en existe une.
export type PaperStatus = 'published' | 'in-progress' | 'draft';

export interface Paper {
  id: string;
  status: PaperStatus;
  fr: { title: string; desc: string; file: string; online?: string };
  en: { title: string; desc: string; file: string; online?: string };
}

// Ordre dans le tableau : l'ordre de lecture. Le modèle, puis la complexité,
// puis l'étude en profondeur, puis la comparaison, puis les essais. La page
// affiche dans cet ordre ; le statut est un badge, il ne trie pas.
export const papers: Paper[] = [
  {
    id: 'overview',
    status: 'published',
    fr: {
      title: 'Why : des régions explicites sans annotation, entre C et Go',
      desc: "Le modèle de Why, l'analyse interprocédurale des effets de stockage, et un premier état des mesures : 79 programmes de non-régression, médiane des rapports Why/C ≈ 1,01.",
      file: '/paper/why-overview-fr.pdf',
    },
    en: {
      title: 'Why: Explicit Regions Without Annotations, Between C and Go',
      desc: "Why's model, interprocedural analysis of storage effects, and a first set of measurements: 79 regression programs, median Why/C ratio ≈ 1.01.",
      file: '/paper/why-overview-en.pdf',
    },
  },
  {
    id: 'complexity',
    status: 'published',
    fr: {
      title: 'Complexité des langages',
      desc: "Où un langage place-t-il les obligations d'un programme — dans le texte, la vérification statique, l'exécution, ou les conventions ? C, Go, Rust, Zig… et Why.",
      file: '/paper/complexity-fr.pdf',
      online: '/fr/complexity',
    },
    en: {
      title: 'Language complexity',
      desc: 'Where does a language place the obligations a program carries — in the text, in static verification, at execution, or in convention? C, Go, Rust, Zig… and Why.',
      file: '/paper/complexity-en.pdf',
      online: '/en/complexity',
    },
  },
  {
    id: 'storage-effects',
    status: 'draft',
    fr: {
      title: 'Why : régions explicites et effets de stockage inférés',
      desc: "Jusqu'où peut-on aller avec des régions explicites et sans annotation de durée de vie sur les pointeurs, en inférant les relations de stockage qui traversent un appel de fonction ?",
      file: '/paper/storage-effects-fr.pdf',
    },
    en: {
      title: 'Why: Explicit Regions with Inferred Storage Effects',
      desc: 'How far can an explicit-region language go with no lifetime annotation on pointer types, by inferring the storage relations that cross a function call?',
      file: '/paper/storage-effects-en.pdf',
    },
  },
  {
    id: 'rust-why',
    status: 'draft',
    fr: {
      title: 'Rust et Why : deux réponses à la référence pendante',
      desc: 'Comparaison directe de Rust et Why sur la prévention des références pendantes sans ramasse-miettes : ce que chacun vérifie, ce que chacun refuse, et où les deux s\'arrêtent au même endroit.',
      file: '/paper/rust-why-fr.pdf',
    },
    en: {
      title: 'Rust and Why: Two Answers to the Dangling Reference',
      desc: 'A direct comparison of Rust and Why on dangling-reference prevention without a garbage collector: what each verifies, what each refuses, and where the two stop at the same place.',
      file: '/paper/rust-why-en.pdf',
    },
  },
  {
    id: 'pike',
    status: 'published',
    fr: {
      title: 'Plus simple, pas plus court',
      desc: "Les cinq règles de Rob Pike mesurées sur un vrai compilateur : Why les tient, et le fichier central a quand même grossi.",
      file: '/paper/pike-fr.pdf',
      online: '/fr/pike',
    },
    en: {
      title: 'Simpler, not shorter',
      desc: "Rob Pike's five rules measured against a real compiler: Why keeps them, and the central file still grew.",
      file: '/paper/pike-en.pdf',
      online: '/en/pike',
    },
  },
];
