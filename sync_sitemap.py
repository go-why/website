#!/usr/bin/env python3
"""Écrit sitemap.xml et robots.txt dans le build.

Se déduit des pages construites : un sitemap tenu à la main dérive dès la page
suivante. Le dépôt frère tenait le sien à la main et omettait déjà l'essai qui
l'avait le plus vieilli.

Chaque URL porte ses alternate hreflang. Les deux langues se correspondent par
clé normalisée — FR ref-01-lexique ↔ EN ref-01 — plus une table pour les écarts
(FR outils ↔ EN tools, FR papiers ↔ EN papers). La même règle est dans
src/layouts/Doc.astro : en changer une, changer l'autre.

Une page d'accueil de langue a pour chemin la chaîne vide. La racine / est
exclue : elle redirige selon la langue du navigateur, ce n'est pas une page.
Les URL sont dans la forme servie, avec le slash final.

Usage :
    npm run build            # enchaîne ce script via postbuild
    python3 sync_sitemap.py  # seul, sur un dist/ déjà construit
"""

from pathlib import Path

HERE = Path(__file__).resolve().parent
DIST = HERE / "dist"
SITE = "https://why.noematic.eu"
LOCALES = ("fr", "en")

# Écarts d'identifiants entre les deux langues. Une seule direction suffit : la
# clé ramène les deux côtés au même nom.
ALIAS = {"outils": "tools"}
# Pages hors collection : le corpus ne les voit pas, la table nomme donc leur
# vis-à-vis. L'identité vaut pour un nom qui ne se traduit pas.
ROUTES = {"articles": "articles",
          "papiers": "papers", "papers": "papiers",
          "telechargement": "download", "download": "telechargement"}


def other(locale: str) -> str:
    return "en" if locale == "fr" else "fr"


def key(name: str) -> str:
    """La clé qui apparie deux pages : le numéro pour la référence, le nom ailleurs."""
    if name in ALIAS:
        return ALIAS[name]
    head, sep, tail = name.partition("-")
    num, dash, rest = tail.partition("-")
    if sep and num.isdigit() and rest:
        return head + "-" + num
    return name


def url_of(locale: str, name: str) -> str:
    """L'URL servie d'une page : la racine de langue, ou son chemin avec le slash."""
    return f"{SITE}/{locale}/" if not name else f"{SITE}/{locale}/{name}/"


def built() -> dict:
    """Les pages construites, par langue : {"fr": ["", "spec", …], …}.

    Le chemin vide est la page d'accueil de la langue. La racine dist/index.html
    est écartée : elle n'a pas de langue dans son chemin.
    """
    out = {l: [] for l in LOCALES}
    for path in sorted(DIST.rglob("*.html")):
        parts = path.relative_to(DIST).parts[:-1]
        if len(parts) == 1 and parts[0] in out:
            out[parts[0]].append("")
        elif len(parts) == 2 and parts[0] in out:
            out[parts[0]].append(parts[1])
    return out


def mate_of(name: str, locale: str, known: dict):
    """Le chemin de la page équivalente dans l'autre langue, ou None si absente."""
    if name in ROUTES:
        return ROUTES[name]
    return next((n for n in known[other(locale)] if key(n) == key(name)), None)


def entry(locale: str, name: str, known: dict) -> str:
    """Une <url> du sitemap, avec ses alternate hreflang."""
    twin = other(locale)
    url = url_of(locale, name)
    # None vaut « pas de page » ; la chaîne vide est la racine de langue, qui est
    # une page. Le journal n'a pas de vis-à-vis : l'alternate retombe sur la racine
    # de l'autre langue, comme la bascule du header.
    mate = mate_of(name, locale, known)
    twin_url = url_of(twin, mate) if mate is not None else f"{SITE}/{twin}/"
    # x-default nomme la version sans langue : l'anglaise, ou sa racine.
    default = url if locale == "en" else (twin_url if mate is not None else f"{SITE}/en/")
    return ("  <url>"
            f"<loc>{url}</loc>"
            f'<xhtml:link rel="alternate" hreflang="{locale}" href="{url}"/>'
            f'<xhtml:link rel="alternate" hreflang="{twin}" href="{twin_url}"/>'
            f'<xhtml:link rel="alternate" hreflang="x-default" href="{default}"/>'
            "</url>")


def main() -> None:
    if not (DIST / "fr").is_dir():
        raise SystemExit(f"✗ build introuvable : {DIST}\n  lancez npm run build d'abord")
    known = built()

    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"',
             '        xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    total = 0
    for locale in LOCALES:
        lines.append(f"  <!-- {locale.upper()} -->")
        lines += [entry(locale, name, known) for name in known[locale]]
        total += len(known[locale])
    lines.append("</urlset>")
    (DIST / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")

    (DIST / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: " + SITE + "/sitemap.xml\n", encoding="utf-8")

    print(f"→ sitemap.xml : {total} URLs, robots.txt")


if __name__ == "__main__":
    main()