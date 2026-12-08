---
title: "Lean 4"
weight: 35
status: "published"
description: "Une bibliothèque formalisée en Lean 4, appelée par un paquet Why. Les invariants sont prouvés côté Lean."
---

# Lean 4

Une bibliothèque formalisée en Lean 4, appelée par un paquet Why.

Les invariants de l'état — tout livre prêté est au catalogue, un livre est prêté au plus une fois — sont **prouvés côté Lean**. Why ne les redémontre pas : il dispatche les requêtes et appelle les fonctions exportées. Lean décide, Why orchestre.

## Pourquoi ça marche

La raison tient en une phrase : en Lean, une précondition est un **type**, pas un commentaire.

```lean
structure Lib where
  books : List Nat                  -- catalogue
  loans : List (Nat × Nat)          -- (livre, adhérent)
  loansInBooks : ∀ l ∈ loans, l.1 ∈ books      -- inv1 : tout livre prêté est au catalogue
  nodup : (loans.map Prod.fst).Nodup           -- inv2 : un livre est prêté au plus une fois

def Lib.addBook (s : Lib) (b : Nat) (_pre : b ∉ s.books) : Lib
def Lib.borrow (s : Lib) (b m : Nat)
    (h1 : b ∈ s.books) (h2 : b ∉ s.loans.map Prod.fst) : Lib
```

Les deux invariants sont des **champs** du struct, chacun portant sa preuve. `addBook` et `borrow` prennent leur précondition en paramètre : un appel qui la violerait ne se construit pas. L'état ne peut pas atteindre un invariant faux, parce que l'état n'existe qu'avec sa preuve.

Ce n'est pas une vérification à l'exécution. C'est la construction elle-même qui est refusée.

## Ce que la frontière laisse

L'API exportée traverse une FFI de trois types. Rien de la preuve ne la franchit mécaniquement.

```lean
@[export lean_lib_add_book]
def apiAddBook (b : UInt32) : BaseIO UInt32 := do
  let s ← libRef.get
  if h : b.toNat ∈ s.books then
    return 1
  else
    libRef.set (s.addBook b.toNat h)
    return 0
```

Côté Lean, `s.addBook b.toNat h` est bien typé : `h` est la preuve que `b` n'est pas déjà au catalogue. Côté Why, l'appel rend un `int` — `0` ok, `1` livre déjà présent. La précondition redevine une valeur de retour.

Ce qui remplace la preuve de l'autre côté, c'est un contrat exécutable : l'épreuve.

## Le paquet Why

```
extern func lib_init() int
extern func lib_add_book(b int) int
extern func lib_borrow(b int, m int) int
extern func lib_give_back(b int)
extern func lib_loans_json() string
```

Le shim `lib.c` traduit les appels Why vers l'API Lean. Les layouts `lean_object` et `lean_string_object` sont recopiés à la main dans `lib.c` — seuls `m_tag` et `m_data`/`m_length` servent ici ; ils viennent de `include/lean/lean.h` du toolchain.

La convention `extern` est celle du langage :

- `int` ↔ `intptr_t` ;
- une `string` passée est `const uint8_t *` puis `intptr_t` (pointeur, longueur) ;
- une `string` rendue est `struct why_raw { uint8_t *p; intptr_t n; }`.

## Arborescence

```
library/            le projet Lean (lake), toolchain v4.36.0 fixée par lean-toolchain
  Library/Model.lean    la machine : état, invariants, preuves
  Library.lean          l'API exportée (@[export lean_lib_*])
why-lib/            le paquet Why
  lib.wc / lib.c        shim : initialisation + fonctions exportées en convention Why
  http.c                têtes et séparateurs HTTP (le lexer Why n'a pas d'échappement)
  os.wc / os.c          sockets (Listen, Accept, Dial, Read, Write)
  serve.wc              le serveur : dispatch des requêtes, un fil par connexion
  main.wc               l'épreuve : six requêtes, poids 42
  link                  généré par build.sh, chemins absolus (gitignoré)
server.c            l'ancien serveur C — historique, ne lie plus l'API courante
test-lean/          petits théorèmes Lean, bac à sable
build.sh            une commande : lake build, écrit link, why run
```

`server.c` est là pour une raison : c'est le serveur C qui liait la bibliothèque Lean avant le paquet Why. Entre deux versions du toolchain ses symboles ont bougé — renommages, arités changes, fonctions disparues. Il ne lie plus l'API courante. C'est ce qui a motivé de ne pas faire de la FFI Lean un contrat, mais un détail d'implémentation derrière une épreuve.

## Construire et lancer

Prérequis : `elan` — qui fournira la toolchain fixée par `library/lean-toolchain` — et le binaire `why` dans le PATH.

```sh
./build.sh          # lake build Library:static, écrit why-lib/link, why run
./build.sh build    # idem sans lancer l'épreuve
```

L'épreuve rend **42** : le serveur sert six requêtes — ajouter un livre, doublon refusé, prêt d'un livre inconnu refusé, prêt, lecture des prêts en JSON, restitution. Chaque réponse juste pèse son poids : `1 + 2 + 4 + 8 + 16 + 11 = 42`.

Deux pièges de construction, tous deux dans `build.sh` :

- `lake clean` supprime l'archive statique. C'est pourquoi `build.sh` appelle `lake build Library:static` et pas `lake build` seul : un `lake build` simple ne reconstruit que les olean.
- `why-lib/link` contient les chemins absolus du toolchain elan de la machine. Il est régénéré à chaque `build.sh` et écarté par `.gitignore`.

## Ce qui n'est pas là

- Pas de preuve qui franchisse la FFI. Le type `int`, le type `string`, le type `[]u8` — trois types, rien d'autre.
- Pas de second vérificateur côté Why. Why ne redécide rien : il appelle.
- Pas de toolchain mobile. `lean-toolchain` fixe une version ; `elan` la résout.