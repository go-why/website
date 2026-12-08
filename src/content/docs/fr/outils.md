---
title: "Outils"
weight: 45
status: "published"
description: "Le parseur, le serveur de langage, la grammaire tree-sitter et l'extension VS Code."
---

# Outils

Le parseur est écrit à la main, en descente récursive. Il n'y a pas de générateur, et tree-sitter n'est pas la définition : il en dérive. L'éditeur, le serveur de langage et la grammaire tree-sitter lisent tous la même source — celle qui décide, `internal/wc`.

L'ordre suit cette règle : le parseur est stable d'abord, l'outillage vient après, dérivé. Un changement de grammaire ne change pas le langage ; un changement du parseur se propage dans les trois.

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

- **88 fichiers** `testdata/**/*.wc` se parsent sans nœud `ERROR` ;
- **60 tests** de corpus dans `test/corpus/`, tous passés.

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