#!/usr/bin/env python3
"""Régénère les pages du site dérivées du dépôt.

Source : <dépôt>/why.md             -> src/content/docs/fr/spec.md
         <dépôt>/why-en.md          -> src/content/docs/en/spec.md
         <dépôt>/ref/README.md      -> src/content/docs/fr/ref.md
         <dépôt>/ref/NN-slug.md     -> src/content/docs/fr/ref-NN-slug.md
         <dépôt>/paper/essai-fr.md  -> src/content/docs/fr/essai.md
         <dépôt>/paper/essai.md     -> src/content/docs/en/essai.md
         <dépôt>/blog/billet-fr.md  -> src/content/docs/fr/billet.md
         <dépôt>/blog/billet-en.md  -> src/content/docs/en/billet.md
         <dépôt>/CHANGELOG.md       -> src/content/docs/fr/changelog.md
         <dépôt>/lib-spec.md        -> src/content/docs/fr/lib.md

Le corps est le fichier du dépôt, tel quel. Le frontmatter est ajouté ici :
titre, poids, statut et description. Le statut est celui de la page : les pages
publiées portent published, celles qui attendent leur suite portent in-progress,
les chapitres de référence n'en portent aucun. Les essais portent leur
description, lue ici et non dans le dépôt.

Un lien vers un .md devient le slug de la page du site :
    c-paquet.md        -> c-paquet
    ../c-paquet.md     -> c-paquet
    07-concurrence.md  -> ref-07-concurrence
Un crochet qui n'est pas un lien est laissé tel quel : chan[T](n) et
Pile[int](0) ne visent aucun .md.

Le dépôt Why est un frère de ce site, pas un enfant : ROOT est donc nommé.

La spec vit dans le dépôt Why dans ses deux langues, côte à côte : why.md et
why-en.md. Les deux franchissent ensemble, dans le même changement. Ce script
garantit que le site les reproduit ; il ne dit pas qu'why-en.md a suivi why.md,
cela se voit à la lecture des deux fichiers.

Les autres pages anglaises et le tutoriel c-paquet ne sont pas dérivées :
écrites à la main, ce script ne les touche pas.

Usage :
    python3 sync_pages.py            # réécrit les pages dérivées
    python3 sync_pages.py --check    # n'écrit rien, sort non vide s'il y a une dérive
"""

import re
import sys
from collections import namedtuple
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / "why"
DOCS = HERE / "src" / "content" / "docs"
FR = DOCS / "fr"

LINK = re.compile(r"\]\(([^)]+\.md)\)")
NUM = re.compile(r"^(\d\d)-")
H1 = re.compile(r"^# (.+)$", re.MULTILINE)

# Une page dérivée. Titre vide : lu dans le H1 du fichier du dépôt. Statut vide :
# aucune ligne status dans le frontmatter.
Source = namedtuple("Source", "locale name title weight src desc status")

# Les pages d'index : titre et poids fixes, leur H1 ne les donne pas.
# « The Spec » n'est pas le H1 de why-en.md, qui est « Why — spec 0 ».
INDEX = (
    Source("fr", "spec.md", "Spécification", 10, ROOT / "why.md", "", "published"),
    Source("en", "spec.md", "The Spec", 10, ROOT / "why-en.md", "", "published"),
    Source("fr", "ref.md", "Référence", 20, ROOT / "ref" / "README.md", "", "published"),
)

# Les essais : écrits dans paper/ du dépôt, en deux langues, même structure.
# Le titre vient de leur H1 ; la description n'y figure pas, elle est d'ici.
ESSAYS = (
    Source("fr", "pike.md", "", 55,
           ROOT / "paper" / "article-pike-thompson-why-fr.md",
           "Les cinq règles de Rob Pike mesurées sur un vrai compilateur : Why les tient, "
           "et le fichier central a quand même grossi.", "published"),
    Source("en", "pike.md", "", 55,
           ROOT / "paper" / "article-pike-thompson-why.md",
           "Rob Pike's five rules measured against a real compiler: Why keeps them, and "
           "the central file still grew.", "published"),
)

# Les billets : écrits dans blog/ du dépôt, en deux langues, même slug des
# deux côtés — la bascule de langue les trouve. Le nom de page ne porte pas
# la date du fichier : le préfixe « 20- » de « 2025-12-… » heurterait le
# regex des chapitres de référence.
BLOG = (
    Source("fr", "anatomie-serveur-resp.md", "", 54,
           ROOT / "blog" / "2025-12-anatomie-serveur-resp-why.md",
           "Un clone du protocole Redis en Why, face à Redis 7.0.15, et un piège TCP — "
           "Nagle — qui n'avait rien à voir avec le langage.", "published"),
    Source("en", "anatomie-serveur-resp.md", "", 54,
           ROOT / "blog" / "2025-12-anatomie-serveur-resp-why-en.md",
           "A clone of the Redis protocol in Why, face to face with Redis 7.0.15, and a "
           "TCP trap — Nagle — that had nothing to do with the language.", "published"),
)

# Les chapitres de référence portent 100 + le numéro de la section de why.md.
# Leur numéro seul (1…11) partageait l'échelle des pages d'index : « Produit »
# valait 10 comme la Spécification. Les deux échelles se croisaient sans que
# rien le montre — la nav trie les chapitres à part, le tie était inerte, mais
# un poids lu isolément ne dit pas dans quelle liste il compte. Cent écarte les
# deux échelles et garde le numéro lisible.
REF = 100

# Le journal des versions. Le dépôt n'en tient qu'un, en français : la page
# anglaise n'existe pas, la bascule de langue retombe sur /en/.
JOURNAL = (
    Source("fr", "changelog.md", "", 52, ROOT / "CHANGELOG.md",
           "Les versions de Why, ce qui a changé dans chacune.", "published"),
)

# Les librairies. Le dépôt tient lib-spec.md, une proposition qui ne change pas
# le langage ; la page du site la reproduit telle quelle. Le titre est nommé ici
# et non lu dans le H1, qui porte la mention « spec 0 » que la nav n'a pas.
# Le statut est in-progress : les paquets que la page nomme attendent leur code.
# La page anglaise n'a pas de source dans le dépôt ; elle est écrite à la main.
LIB = (
    Source("fr", "lib.md", "Librairies", 30, ROOT / "lib-spec.md", "", "in-progress"),
)


def slug(target: str) -> str:
    """Un lien .md du dépôt devient le slug de sa page du site."""
    name = target.rsplit("/", 1)[-1]
    if NUM.match(name):
        return "ref-" + name[:-3]
    return name[:-3]


def page(src: Source, body: str) -> str:
    head = ["---", f'title: "{src.title}"', f"weight: {src.weight}"]
    if src.status:
        head.append(f'status: "{src.status}"')
    if src.desc:
        head.append(f'description: "{src.desc}"')
    head.append("---")
    return "\n".join(head) + "\n\n" + body


def titled(src: Source) -> Source:
    """La source avec son titre : celui du H1 si la table ne le donne pas."""
    if src.title:
        return src
    h1 = H1.search(src.src.read_text(encoding="utf-8"))
    if not h1:
        raise SystemExit(f"✗ {src.src.name} : pas de titre H1, le frontmatter n'a rien à lire")
    return src._replace(title=h1.group(1))


def sources() -> list:
    if not (ROOT / "why.md").is_file():
        raise SystemExit(f"✗ dépôt Why introuvable : {ROOT}\n  attendu à côté de {HERE}")
    out = [titled(s) for s in INDEX + ESSAYS + BLOG + JOURNAL + LIB]
    for path in sorted((ROOT / "ref").glob("[0-9][0-9]-*.md")):
        h1 = H1.search(path.read_text(encoding="utf-8"))
        if not h1:
            raise SystemExit(f"✗ {path.name} : pas de titre H1, le frontmatter n'a rien à lire")
        out.append(Source("fr", "ref-" + path.name, h1.group(1),
                          REF + int(NUM.match(path.name).group(1)), path, "", ""))
    return out


def main() -> None:
    check = "--check" in sys.argv[1:]
    changed, stale = [], []
    allsrc = sources()

    for src in allsrc:
        body = LINK.sub(lambda m: "](" + slug(m.group(1)) + ")",
                        src.src.read_text(encoding="utf-8"))
        text = page(src, body)
        dst = DOCS / src.locale / src.name
        if dst.is_file() and dst.read_text(encoding="utf-8") == text:
            continue
        changed.append(f"{src.locale}/{src.name}")
        if not check:
            dst.write_text(text, encoding="utf-8")

    # Une page sur le disque que le dépôt ne produit plus est un résidu.
    wanted = {s.name for s in allsrc if s.locale == "fr"}
    stray = sorted(p.name for p in FR.glob("ref-*.md") if p.name not in wanted)

    for name in changed:
        print(f"→ {name:24} {'en dérive' if check else 'réécrite'}")
    if not changed:
        print(f"→ les {len(allsrc)} pages sont à jour")
    for name in stray:
        print(f"✗ {name} : sur le site, aucune source dans ref/")

    if check and changed:
        raise SystemExit(f"✗ {len(changed)} page(s) en dérive — lancez python3 sync_pages.py")
    if stray:
        raise SystemExit("✗ page orpheline")


if __name__ == "__main__":
    main()
