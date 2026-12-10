#!/usr/bin/env python3
"""Régénère les pages du site dérivées du dépôt.

Source : <dépôt>/why.md           -> src/content/docs/fr/spec.md
         <dépôt>/ref/README.md    -> src/content/docs/fr/ref.md
         <dépôt>/ref/NN-slug.md   -> src/content/docs/fr/ref-NN-slug.md

Le corps est le fichier du dépôt, tel quel. Le frontmatter est ajouté ici :
titre et poids. Les deux pages d'index portent en plus status: published.

Un lien vers un .md devient le slug de la page du site :
    c-paquet.md        -> c-paquet
    ../c-paquet.md     -> c-paquet
    07-concurrence.md  -> ref-07-concurrence
Un crochet qui n'est pas un lien est laissé tel quel : chan[T](n) et
Pile[int](0) ne visent aucun .md.

Le dépôt Why est un frère de ce site, pas un enfant : ROOT est donc nommé.

Les pages anglaises et le tutoriel c-paquet ne sont pas dérivées : écrites à
la main, ce script ne les touche pas.

Usage :
    python3 sync_pages.py            # réécrit les douze pages
    python3 sync_pages.py --check    # n'écrit rien, sort non vide s'il y a une dérive
"""

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / "why"
FR = HERE / "src" / "content" / "docs" / "fr"

LINK = re.compile(r"\]\(([^)]+\.md)\)")
NUM = re.compile(r"^(\d\d)-")
H1 = re.compile(r"^# (.+)$", re.MULTILINE)

# Les deux pages d'index : titre et poids fixes, leur H1 ne les donne pas.
INDEX = (
    ("spec.md", "Spécification", 10, ROOT / "why.md"),
    ("ref.md", "Référence", 20, ROOT / "ref" / "README.md"),
)


def slug(target: str) -> str:
    """Un lien .md du dépôt devient le slug de sa page du site."""
    name = target.rsplit("/", 1)[-1]
    if NUM.match(name):
        return "ref-" + name[:-3]
    return name[:-3]


def page(title: str, weight: int, published: bool, body: str) -> str:
    head = ["---", f'title: "{title}"', f"weight: {weight}"]
    if published:
        head.append('status: "published"')
    head.append("---")
    return "\n".join(head) + "\n\n" + body


def sources() -> list:
    if not (ROOT / "why.md").is_file():
        raise SystemExit(f"✗ dépôt Why introuvable : {ROOT}\n  attendu à côté de {HERE}")
    out = list(INDEX)
    for path in sorted((ROOT / "ref").glob("[0-9][0-9]-*.md")):
        h1 = H1.search(path.read_text(encoding="utf-8"))
        if not h1:
            raise SystemExit(f"✗ {path.name} : pas de titre H1, le frontmatter n'a rien à lire")
        out.append(("ref-" + path.name, h1.group(1), int(NUM.match(path.name).group(1)), path))
    return out


def main() -> None:
    check = "--check" in sys.argv[1:]
    changed, stale = [], []

    for name, title, weight, src in sources():
        text = page(title, weight, name in ("spec.md", "ref.md"),
                    LINK.sub(lambda m: "](" + slug(m.group(1)) + ")", src.read_text(encoding="utf-8")))
        dst = FR / name
        if dst.is_file() and dst.read_text(encoding="utf-8") == text:
            continue
        changed.append(name)
        if not check:
            dst.write_text(text, encoding="utf-8")

    # Une page sur le disque que le dépôt ne produit plus est un résidu.
    wanted = {name for name, _, _, _ in sources()}
    stray = sorted(p.name for p in FR.glob("ref-*.md") if p.name not in wanted)

    for name in changed:
        print(f"→ {name:24} {'en dérive' if check else 'réécrite'}")
    if not changed:
        print(f"→ les {len(wanted)} pages sont à jour")
    for name in stray:
        print(f"✗ {name} : sur le site, aucune source dans ref/")

    if check and changed:
        raise SystemExit(f"✗ {len(changed)} page(s) en dérive — lancez python3 sync_pages.py")
    if stray:
        raise SystemExit("✗ page orpheline")


if __name__ == "__main__":
    main()
