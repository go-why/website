---
title: "Plus simple, pas plus court"
weight: 55
status: "published"
description: "Les cinq règles de Rob Pike mesurées sur un vrai compilateur : Why les tient, et le fichier central a quand même grossi."
---

# Plus simple, pas plus court

*Les cinq règles de Pike, mesurées sur un vrai langage.*

*Pourquoi « suivre les règles de l'art Unix » ne réduit pas le code — cela déplace la complexité. Et où elle se loge.*

## Le pari

Rob Pike, *Notes on Programming in C* (1989) : cinq règles.

1. On ne sait pas où le programme passe son temps.
2. Mesurer avant d'optimiser.
3. Les algorithmes fancy sont lents quand n est petit.
4. Les algorithmes fancy sont plus bugués.
5. Les données dominent.

Elles sont paraphrasées ici, citées textuellement là où elles guident un verdict. Le fil rouge est le même : la retenue. Mesurer avant d'optimiser. Préférer le simple. Mettre l'effort dans les données, pas dans l'algorithme.

Une maxime accompagne souvent les règles 3 et 4 : « When in doubt, use brute force », attribuée à Ken Thompson[^brute].

[^brute]: La référence imprimée existe : Jon Bentley, « Bumper-Sticker Computer Science », *Communications of the ACM* 28 (9), septembre 1985, p. 896, sous la rubrique *Coding*. Bentley y recueille des conseils de lecteurs, et donne l'attribution « to the best of my knowledge ». Ce qu'aucune source n'établit, c'est le lien avec Pike : Eric Raymond, dans *The Art of Unix Programming*, l'accroche à la règle 4 seule.

On peut réciter ces cinq règles. On peut aussi les **mesurer** sur un vrai codebase. C'est ce qu'on a fait sur **Why** : un petit langage système — la syntaxe de C, les déclarations de Go, **zéro dépendance externe**, 37 670 lignes de Go à la révision diagnostiquée, `b570c46^`. Sa spec l'assène d'emblée :

> « Pas de ramasse-miettes, pas de borrow checker, pas d'héritage. La seule idée en plus est le bloc `arena`. »

C'est le terrain idéal : un projet qui *prétend* suivre ces règles. Vérifions.

## Le score

| Règle | Verdict |
|---|---|
| 1. On ne sait pas où le programme passe son temps | rien à prouver |
| 2. Mesurer avant d'optimiser | tenu — et la mesure a servi |
| 3. Les algorithmes fancy sont lents quand n est petit | tenu |
| 4. Les algorithmes fancy sont plus bugués | tenu |
| 5. Les données dominent | tenu — et payant |

Ni pourcentage ni moyenne : il n'y a pas de barème, et une moyenne sur des jugements en fabriquerait un. Un mot par règle, porté au diagnostic — à la révision `b570c46^`, quand le god-struct était encore là. Ces verdicts disent où l'effort est allé, pas combien il y en a. Les comptes de lignes viennent de `find . -name '*.go' | xargs wc -l`, sur la paire `b570c46^` / `b570c46`.

Les règles 3 et 4 se contrôlent mécaniquement : le compilateur emploie-t-il des structures exotiques ? Deux commandes, à `b570c46^` :

```text
$ grep -oh 'map\[' internal/wc/*.go | wc -l
519
$ grep -rinE '\b(skiplist|b-tree|rbtree|trie|
               priority-queue|union-find|rope|bitset|graph|dag)\b' \
    --include='*.go' .
./internal/build/build.go:182:// collectImports resolves
   the import graph rooted at the package in files and
```

519 occurrences de `map[` dans `internal/wc`, le paquet du checker, et un seul hit sur les noms de structures exotiques dans tout le Go du dépôt — le mot *graph*, dans un commentaire. Ces deux commandes laissent voir quelque chose, après deux réserves[^grep] : aucune structure autre que l'AST, les maps et les tranches.

[^grep]: Deux réserves, pour ne pas leur en faire dire plus qu'elles n'en disent. La première commande compte des occurrences de la syntaxe `map[`, pas des tables distinctes. La seconde cherche des **noms** : elle établit l'absence de noms, pas l'absence de structures — une union-find s'écrirait sans ce mot.

C'est peu, et cela tient dans la liste que Pike donne — complète « pour presque tous les programmes pratiques », dit-il : *array*, *linked list*, *hash table*, *binary tree* ([la note](http://doc.cat-v.org/bell_labs/pikestyle)). Les tranches et les maps en sont deux, l'AST est un arbre au sens large, et rien d'autre n'apparaît.

Ce que cette fonction résout est une descente sur les dossiers déjà vus, tenue par des maps et des tranches. L'AST est en structs plats et le dispatch central est un *visitor* fin où chaque cas délègue en une ligne : c'est cette platitude qui porte les trois dernières règles.

Reste la question que ces commandes ne voient pas : y a-t-il un algorithme ? Il y en a un, et il se nomme plutôt que de se cacher sous « aucun algorithme exotique ». L'analyse interprocédurale est un **point fixe** : un appel reprend le résumé de l'appelé, ce résumé remonte au caller, et l'on repasse tant que quelque chose grandit.

La spec fait de la stabilisation le critère, pas d'un nombre de passes : la boucle s'arrête quand une passe n'ajoute aucun couple. Elle borne le travail d'une coupure — soixante-quatre passes sans stabilisation refusent la compilation, `le résumé des appels ne converge pas en 64 itérations`, et une épreuve tient le diagnostic (`internal/wc/check_test.go:1183`).

La coupure n'est pas une preuve de terminaison, et la spec le dit : un nombre fini de couples borne les ajouts, pas le nombre de passes, et l'ordre du parcours le fait varier. Un programme qui aurait convergé plus tard est refusé. C'est la règle 4 — une coupure simple plutôt qu'une preuve sophistiquée.

C'est une boucle de point fixe sur les appels : rien qui mérite le mot *fancy*. Ce qui rend la chose difficile, ce n'est pas la boucle. Ce sont les données sur lesquelles elle converge.

**La règle 2 mérite son verdict à part** : sa phrase a deux moitiés, et c'est la seconde qui porte. Sa phrase exacte : *« Measure. Don't tune for speed until you've measured, and even then don't unless one part of the code overwhelms the rest. »*

Why sait mesurer — le banc `bench/despatch` compile le même appel de fonction dans cinq langages : huit millions d'appels par échantillon, une somme de contrôle qui doit tomber identique d'un langage à l'autre, `noinline` sur toute fonction mesurée pour ne pas se faire dévirtualiser, et un critère d'arrêt qui ne rend que la médiane d'une fenêtre stabilisée[^banc]. La première fois qu'on l'a tourné à fond, il a rendu trois choses.

La première est un défaut du banc. La rangée `direct` — un appel direct, quatre multiplications — donnait Why à 1 % du C, et le chiffre était exact : les deux colonnes exécutaient le même C écrit à la main, le wrapper Why recopiant l'arithmétique au lieu d'appeler le code émis. Sur cette rangée, rien de Why n'était mesuré.

La deuxième est la résolution. Rendues aux mêmes instructions au désassemblage, les deux colonnes ont été mesurées quatre fois : 0,96, 1,00, 1,02, 1,01. **L'écart maximal est de 4 %.** C'est le plancher au-dessous duquel un chiffre n'est pas une mesure. Il défait la phrase la plus confortable du projet — « Why est à deux pour cent du C » — et il oblige à ne citer que des rapports pris dans une même course.

La troisième est le verdict de la règle. Sur les six rangées, le code émis par Why tombe dans le bruit du C écrit à la main, de `direct` à 1,01 ns contre 1,02 jusqu'à `tout` à 6,92 contre 6,96. Ce qui a été testé est la condition que Pike attache à l'optimisation : *« unless one part of the code overwhelms the rest »*. Aucune partie du code n'accable le reste. Le report du second backend, qui attend « le jour où le C masque le plafond », n'est pas une abstention — c'est la conclusion d'une mesure, et cette mesure a d'abord corrigé l'instrument qui la prenait.[^instrument]

[^banc]: Le banc était là à `b570c46^`, avec un compte fixe de cinq échantillons après un échauffement jeté. Le critère d'arrêt adaptatif, la rangée `direct` corrigée et les chiffres cités viennent de la révision courante.

[^instrument] : La correction est `be682a1`, et elle est le sujet d'un essai à elle seule : trois des cinq colonnes avaient perdu l'indirection de vtable que leur rangée nomme, et la somme de contrôle passait tout le temps. Une révision précédente de ce paragraphe rendait `iface` à 0,21 ns hors du C, cause non établie. Cet écart comparait une colonne C dé-virtualisée à une colonne Why qui dispatchait. La comparaison qu'il décrivait n'existe plus ; la note n'est pas expliquée, elle est retirée.

C'est la même retenue qui tient la règle 1 : *« don't try to second guess and put in a speed hack until you've proven that's where the bottleneck is »*. Aucun *speed hack* n'a été posé, donc rien n'a eu à être prouvé. Le banc sait localiser un coût — il nomme le `Box` de Rust, la copie des 512 octets, le pointeur caché de Zig pour les structs au-delà de 16 octets — mais il n'a pas été pointé sur le profil du compilateur lui-même. Sur le dispatch la question est tranchée ; sur le reste elle est ouverte, et l'outil qui la trancherait existe déjà.

## Le résultat contre-intuitif

Le projet tient les règles *en lettres*. Le contrôle des structures de données, plus haut, ne révèle aucun nom de structure exotique. Et pourtant le fichier central fait **8 687 lignes**.

Où est passée la complexité ? Pas dans l'algorithme. Dans **l'état d'une analyse de lifetime écrite à la main**.

C'est le point qui compte : « pas de GC, pas de borrow checker » ne veut pas dire « moins de code ». Ça veut dire que *quelqu'un a dû écrire cette analyse à la main*. La simplicité du langage ne supprime pas la complexité — elle la **déplace** de la bibliothèque vers le cœur du compilateur.

## Le god-struct `Fn`

L'analyse interprocedurale de Why — d'où vient le stockage du résultat, ce que le callee conserve, le cycle de vie des canaux, le *frozen* — est modélisée comme **données**. C'est la bonne approche, et c'est dans le même esprit que la section *Programming with data* de la note : un détail d'algorithme encodé en données, lu par une pièce de code fixe — les tables d'analyse syntaxique en sont l'exemple canonique. L'analogie porte sur la forme, pas sur la matière : nos champs ne codent pas un algorithme, ils portent ce qu'une analyse a conclu.

Et un détail : l'émetteur ne lit pas ces champs. L'affirmation est vérifiable mécaniquement — les vingt noms passés à `grep` dans l'émetteur, à `b570c46^`, avant le refactor :

```text
$ cd internal/emitc &&
    grep -roE '\b(RetEscapes|RetRecv|RetSelf|RetCopy|RetPath|RetParam|
                  RetGuards|RetEmpty|ReturnsFrozen|RetFrozenFrom|Sinks|
                  SinkUses|ChanCloses|ChanUses|ChanRetargets|ChanAlts|
                  ChanOps|WroteRecv|WroteParams|PortKeep)\b' . | wc -l
0
```

Ces 20 champs n'alimentent pas l'émetteur. C'est le seul fait que le contrôle établit : il montre où ces champs ne sont pas lus, il ne montre pas où leur contenu va, et il ne faut pas en tirer de plus.

Le dépôt donne la raison : l'AST n'est pas figé entre les deux. Le checker y écrit (`s.Body = nil` pour un corps mort, `inst.Mangle` pour une instance monomorphisée) et l'émetteur lit ce que le checker a laissé.

Les appeler **preuve de sûreté** — ce que le checker calcule pour *rejeter* les programmes non sûrs — est notre lecture, et le commentaire du fichier qui les recueille après le refactor la porte : *« the C emitter never reads it »*. Mais cette preuve était empilée à plat sur le nœud de fonction :

```text
20 champs : RetEscapes · RetRecv · RetSelf · RetCopy · RetPath · RetParam ·
            RetGuards · RetEmpty · ReturnsFrozen · RetFrozenFrom ·
            Sinks · SinkUses ·
            ChanCloses · ChanUses · ChanRetargets · ChanAlts · ChanOps ·
            WroteRecv · WroteParams · PortKeep

+ 8 types de résumé : Sink · SinkUse · GuardRet · ChanClose · ChanUse ·
                      ChanRetarget · ChanAlt · ChanOp
```

20 champs qui interagissent, 8 types, tous sur une seule structure. C'est là que les bugs se logent — et c'est le seul endroit du repo qui dépasse la question « est-ce que je le tiens dans la tête ? ».

D'où viennent ces vingt ? De la spec, qui annonce une seule idée en plus — le bloc `arena` — et qui réserve au passage `garde`, `freeze`, `shared`, `thread`, `entree` et `sortie`. Lus dans leurs commentaires, les vingt se répartissent en dix sur l'arène et les pointeurs, six sur les canaux, un sur les gardes, un sur les prises, deux sur le gel. C'est ma lecture, à vérifier champ par champ : l'idée annoncée est unique, la preuve qui la rend sûre en porte plusieurs.

## Le bon réflexe

*Le plan, tracé avant le commit. « L'après » dit ce qu'il est advenu de lui.*

La règle 5, dans sa phrase : *« Data dominates. If you've chosen the right data structures and organized things well, the algorithms will almost always be self-evident. »* Alors on réorganise les **données**, pas la logique. Zéro changement de comportement :

```text
Life   { Escapes, Recv, Self, Copy, Path, From, Guards, Empty, Frozen, FrozenFrom }
        // d'où vient / peut aller le stockage
Stores { Sinks, SinkUses }
        // ce que le callee garde
Chan   { Closes, Uses, Retargets, Alts, Ops }
        // cycle de vie des canaux
Writes { Recv, Params }
        // le corps écrit recv / param
Port   { Keep }
        // une prise survit à l'appel
```

20 champs + 8 types → **5 concepts nommés**. Même code, mais lisible. Et surtout : on se met en position de *supprimer* du code, pas d'en ajouter.

## L'après

Les cinq règles n'ont pas dit comment refactoriser. Elles ont dit **où** : la complexité était dans les données d'un nœud, donc elle se nomme, elle ne se recode pas. Le refactor est tombé le 10 décembre — `b570c46`, dans v0.1.0 et v0.1.1. Aucun changement de comportement, et une épreuve de plus : `TestImportRejectFrozenForeignParam` (`internal/build/build_test.go:559`).

Le vocabulaire d'abord, pour un lecteur d'ailleurs. Une `garde` est un struct qui possède son stockage : `t.make` et `t.append` y allouent, et le compilateur le libère à la fin du nom qui le tient encore. `freeze` marque ce stockage : toute écriture qui l'atteint est refusée, avec le diagnostic `freeze`. L'épreuve déclare dans le paquet `lib` un `struct Barge garde { n int }` — un struct à un seul champ entier — et une méthode `Mut` qui écrit `x.n`. Le test fige un `Barge` et l'appelle : `lib.Mut(p)`. Le programme doit être refusé. L'importateur ne marche pas le corps de `Mut` ; il lit ce que `lib` a conclu du sien.

Chaque ligne du tableau est mesurée sur la même paire de révisions, `b570c46^` puis `b570c46`, les deux arbres extraits par `git archive` et comptés par `find . -name '*.go' | xargs wc -l`.

| | `b570c46^` | `b570c46` |
|---|---|---|
| champs sur `Fn` | 34 | 14 |
| dont de preuve | 20 | 0 |
| structs nommés pour la preuve | aucun | 5 |
| `check.go` | 8 687 | 8 735 |
| le dépôt, en Go | 37 670 | 37 832 |

Le commit fait **+422 / -260**, soit **+162** en net — exactement ce que le dépôt a gagné entre ces deux révisions. Le compte est bouclé.[^ecart]

[^ecart]: Le dépôt compte aujourd'hui 37 945 lignes de Go, pas 37 832. Les 113 de différence viennent de quatre commits qui suivent et touchent `internal/defi`, `internal/play` et les épreuves de `internal/build` : +41, +16, +56, 0. Le refactor n'y est pour rien, et ce tableau ne les contient pas.

Les 14 champs restants se décomposent en 10 de déclaration — ce que le programmeur écrit — et 4 de plomberie (`Done`, `Template`, `Mangle`, `Pkg`), pour la monomorphisation et le préfixe de paquet.

Voilà le chiffre qui contredit la phrase d'avant : on ne s'est pas mis en position de *supprimer* du code. On n'a rien supprimé. `check.go` a grossi de 48 lignes. La refactorisation n'a pas raccourci le fichier central ; elle lui a ôté 20 champs.

Ce qu'on a acheté, alors :

- cinq concepts nommés — `Life`, `Stores`, `Channels`, `Writes`, `Port` — au lieu de 20 champs qui interagissent. Le plan disait `Chan`, c'est arrivé `Channels` ;
- une sixième pièce, que le plan n'avait pas : `ProofTable map[*Fn]*proof`, le résumé indexé par la déclaration et posé sur le checker. Le nœud ne pouvait pas le porter — une instance monomorphisée est fabriquée par le checker, et n'a pas d'entrée tant qu'elle n'est pas analysée. La table franchit au passage la frontière de paquet : un paquet lit ce que les autres ont conclu des leurs, sans marcher leurs corps ;
- les 8 types sont restés où ils étaient : c'est le vocabulaire dont les cinq structs se servent, plus de la preuve empilée ;
- et le commentaire du nouveau fichier atteste ce qu'on ne faisait que dire à l'inspection : *« the C emitter never reads it »*.

La leçon est la règle 5, une seconde fois. On a réorganisé les données. Les données ont porté un nom. Le fichier a grossi, et il se tient.

## Morale

Les règles de Pike ne sont pas une checklist à cocher — et Pike le dit de lui-même. De *The Elements of Programming Style* de Kernighan et Plauger, « an important and rightly influential book », il ne retient que ceci : ses règles concises ont pu être prises « as a cookbook approach to good style instead of the succinct expression of a philosophy they were meant to be ». Il présente les siennes comme des essais qui, dit-il, « encourage a philosophy of clarity in programming rather than giving hard rules » ([la note](http://doc.cat-v.org/bell_labs/pikestyle)). C'est une **loupe** : elles montrent *où l'effort est allé*.

La question n'est pas « est-ce que j'ai suivi les règles ? » mais « est-ce que la complexité est dans les **données** (bien) ou dans l'**algorithme** (mal) ? »

Dans Why, elle est dans les données. C'est la bonne place. Le nom est venu : `Life`, `Stores`, `Channels`, `Writes`, `Port`. **Plus simple à lire, pas plus court** : le fichier a grossi de 48 lignes et porte 14 champs au lieu de 34. La loupe a fait son travail — elle a dit où regarder, pas combien de lignes il resterait.