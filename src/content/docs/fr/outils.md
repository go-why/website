---
title: "Outils"
weight: 45
status: "published"
description: "Les commandes why, le parseur, le serveur de langage, la grammaire tree-sitter et l'extension VS Code."
---

# Outils

Le parseur est écrit à la main, en descente récursive. Il n'y a pas de générateur, et tree-sitter n'est pas la définition : il en dérive. L'éditeur, le serveur de langage et la grammaire tree-sitter lisent tous la même source — celle qui décide, `internal/wc`.

L'ordre suit cette règle : le parseur est stable d'abord, l'outillage vient après, dérivé. Un changement de grammaire ne change pas le langage ; un changement du parseur se propage dans les trois.

## Les commandes

`why` porte huit commandes. L'usage, tel qu'il se rend :

```
usage: why build [--externs] [répertoire]
       why check [répertoire]
       why run [--externs] [répertoire] [--] [arguments]
       why run monde.oo
       why test [--list] [--junit] [répertoire] [--] [filtres]
       why play [ip:port]
       why defi [ip:port]
       why version
```

| Commande | Effet |
|---|---|
| `why build [répertoire]` | Émet le C, appelle `cc`, écrit le `.wo` dans le répertoire |
| `why check [répertoire]` | Vérifie les `.wc` ; n'émet pas de C, n'appelle pas `cc`, n'écrit pas de `.wo` |
| `why run [répertoire] [--] [arguments]` | Ce `why build`, puis lance le `.wo`. Le code de sortie est le sien |
| `why run monde.oo` | Lance le `.wo` déjà écrit et lui passe le document. Ne compile pas |
| `why test [--list] [--junit] [répertoire] [--] [filtres]` | Lance les épreuves du répertoire et rend le rapport |
| `why play [ip:port]` | Le tour, sur `127.0.0.1:8742` |
| `why defi [ip:port]` | Les défis, sur `127.0.0.1:8743` |
| `why version` | La version injectée au build, ou `dev` |

Le répertoire absent est `.`. Une commande inconnue, ou un argument de trop, rend l'usage et le code `2`. La surface est écrite dans `cmd.md` du dépôt ; `why.md` §10 nomme le produit, et `why.md` gagne.

### `--externs`

`why build --externs` et `why run --externs` écrivent les prototypes des `extern` du paquet dans un en-tête pré-inclué devant chaque compilation de sidecar. Un sidecar dont la définition contredit la signature Why échoue alors sur `conflicting types` ; sans le mot, il se compile seul et la divergence passe.

Le mot est opt-in et ne porte que sur les sidecars : le `unit.c` émis appelle depuis la même source. `why check` n'appelle pas `cc`, il ne peut pas porter le mot — l'en-tête se comparisonne par le C. `--` met fin au mot : ce qui suit appartient au programme.

### `why test`

Les épreuves d'un répertoire. Un sous-répertoire est une épreuve quand l'un de ses `.wc` porte un `main` qui rend `42` sur le succès ; un serveur, un démon ou un outil dont le `main` rend autre chose est laissé de côté. La règle porte sur la forme, pas sur le nom du répertoire.

Chaque épreuve est construite avec `--externs`, puis lancée depuis son propre répertoire, au nombre des processeurs. L'échéance est de 30 secondes : elle borne le processus lancé et ses fils, pas la compilation C. La ligne du rapport porte le nom, le code, puis le nom que la source donne à ce code par `if e == error("mot") { return n }` ; `42` se lit `ok`. Le rapport finit par le compte des échecs, puis la durée. `--list` ne nomme que les épreuves, sans rien compiler. `--junit` écrit le rapport JUnit, où le cas d'une construction qui échoue porte le diagnostic entier.

```
$ why test f4kvs-why
sondepromesse      42  ok
verif              42  ok
verifcles          42  ok
verifclesst        42  ok
verifcleswal       42  ok
veriffic           42  ok
verifhttp          42  ok
verifjson          42  ok
verifmoteur        42  ok
verifmoteurcles    42  ok
verifsst           42  ok
verifwal           42  ok
12 épreuves : aucune échoue (0.81 s)
```

Le code de sortie de la commande est `0` quand toutes les épreuves passent, `1` sinon. L'exemple porte la sortie rendue sur le dépôt `f4kvs-why`, dans une locale `fr` ; sans elle, le compte est `12 proofs: none fail`.

### `why play`

Le tour. Chaque page est un fragment avec un `main` : un titre, une leçon, le fragment. La leçon et la page ont une version française et une version anglaise, et `why play` suit la langue de la page. Les pages sont classées : Base, Tranches, Maps, Objets, Arène, Canaux, Garde, Pile, Génériques, Erreurs, Import, Étranger, Réseau. Elles sont compilées.

Le fragment est seul : il n'y a pas de répertoire à importer. Le seul paquet visible est le paquet fixe `lib`, qui lit le fichier `data` du dossier de l'épreuve sans autre chemin. Deux compilations courent en même temps, au plus ; la troisième qui arrive pendant qu'elles tournent reçoit `trop de compilations` et le code HTTP `429`. Un fragment au-delà de 32 Kio est `fragment trop long`, code `413`.

### `why defi`

Le jeu. Un niveau à la fois : l'objectif, les indices, l'épreuve fixée côté serveur, et le corps à écrire — et pour les défis du mur, un second éditeur pour le shim C. **Jouer** compile, lance et affiche le code de sortie. **Révéler** donne la référence. **Repartir** remet le squelette. Bilingue FR/EN.

Les quatorze défis sont dans `defi/`, en trois gestes : `pur/`, `mur/` et `paquet/`. Comme `why play` : deux compilations en même temps, au plus, puis `trop de compilations` et le code `429`. Un fragment au-delà de 64 Kio est `fragment trop long`, code `413`.

### `why version`

Rend `why <version> (<os>/<arch>)` sur la sortie standard, et rien d'autre. La version vient de `git describe --tags --always --dirty` au moment du build, injectée par `-ldflags "-X main.version=…"`. Un build ordinaire, sans injection, rend `dev`.

## Le parseur

`internal/wc.Parse` lit un `.wc` et rend la définition. C'est lui que `why check`, `why build`, le serveur `why-lsp` et l'extension s'accordent à lire. `testdata/` est le contrat exécutable de ce parseur : un `.wc` qui se brise est un test qui tombe.

Il n'y a pas d'arbre de syntaxe abstrait partagé avec l'éditeur. Il n'y a pas de seconde grammaire à maintenir à la main.

## Le serveur de langage

`why-lsp` sert la navigation sur `stdio`, en Language Server Protocol. Le client lui indique le paquet à vérifier ; les diagnostics sont ceux de `why check` sur ce paquet. Le parseur qu'il appelle est celui du compilateur — pas une seconde implémentation des règles.

```sh
go run ./cmd/why-lsp        # depuis la racine du dépôt
WHY_DIR=testdata/canal why-lsp
```

Le serveur lit `WHY_DIR` pour le répertoire du paquet ; sans lui, c'est le répertoire courant.

## Tree-sitter

Le paquet `tree-sitter-why` décrit la même grammaire pour les éditeurs qui l'entendent. Le contrat est double :

- **106 fichiers** `testdata/**/*.wc` se parsent sans nœud `ERROR` ;
- **59 tests** de corpus dans `test/corpus/`, tous passés.

```sh
npx --no-install tree-sitter test
npx --no-install tree-sitter parse ../testdata/canal/main.wc
```

Si un `.wc` de `testdata/` se brise, c'est la grammaire qu'on corrige, pas le corpus. Le corpus est la mesure.

`queries/highlights.scm` est aligné sur la grammaire TextMate de l'extension. Deux choix y sont explicites :

- le **type** `error` et l'**appel** `error("…")` sont distingués. `@type.builtin` se borne à un nœud `type`, jamais à l'appel ;
- `@function.method` capte le membre dans `obj.méthode(…)` et dans `obj.champ`.

Les requêtes sont agnostiques de l'éditeur : Neovim et Emacs les lisent telles quelles. La compilation WebAssembly (`tree-sitter build-wasm`, qui exige Emscripten) n'est pas produite ici.

## L'extension VS Code

L'extension est locale : le paquet est le répertoire du fichier. La coloration reprend les portées de Go — `keyword.function`, `keyword.control`, `storage.type`, `entity.name.function`, `variable.parameter` — de sorte que le thème peint Why comme Go. Une tabulation est marquée.

La navigation et les diagnostics en direct viennent de `why-lsp`. Sans ce serveur, l'extension retombe sur `why check` en sortie de ligne de commande : l'analyse reste celle du compilateur dans les deux cas.

| Commande | Effet |
|---|---|
| Why: Vérifier le paquet | `why check` sur le répertoire, soulignements dans l'éditeur |
| Why: Construire | `why build` dans un terminal |
| Why: Lancer | `why run` dans un terminal |
| Why: Tester | `go test` de ce répertoire, dans `testdata/` ou `demos/` |

Au-dessus de `func main`, le texte propose **lancer**. Dans `testdata/` et `demos/`, il propose aussi **tester** : l'épreuve Go de ce répertoire, pas toute la liste.

`code non exécuté` est un avertissement, pas une erreur. La vérification court à l'ouverture et à l'enregistrement, et `why.checkOnType` la lance aussi pendant la frappe.

Deux réglages, tous deux vides par défaut :

- `why.lsp` — vide, cherche le dépôt `github.com/noematic-eu/why` ouvert et lance `go run ./cmd/why-lsp` ; sinon le binaire `why-lsp` du PATH ;
- `why.compiler` — vide, même recherche pour `go run ./cmd/why` ; sinon le binaire `why` du PATH.

## Installer l'extension

Depuis la racine du dépôt, lier le dossier dans les extensions, puis recharger la fenêtre :

```sh
ln -sfn "$PWD/editors/vscode" "$HOME/.vscode/extensions/noematic.why-0.1.0"
```

Cursor utilise `$HOME/.cursor/extensions` à la place de `$HOME/.vscode/extensions`.

## Ce que le serveur annonce

Quatre capacités, ni plus :

```json
"capabilities": {
  "textDocumentSync": 1,
  "definitionProvider": true,
  "hoverProvider": true,
  "documentSymbolProvider": true
}
```

`textDocumentSync` vaut 1 : le client renvoie le texte entier à chaque frappe, il n'y a pas de delta. Pas de formatage, pas de renommage, pas de complétion — le serveur ne les annonce pas. Le survol rend la signature du nom sous le curseur, résolue par portée comme l'aller à la définition : une déclaration sous le curseur, un local de la fonction, un champ, ou un nom du paquet.