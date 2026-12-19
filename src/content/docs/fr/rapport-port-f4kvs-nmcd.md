---
title: "Rapport : deux ports en Why face à leurs originals — `f4kvs-lsm` en Rust, `nmcd` en Go"
weight: 54
status: "published"
description: "Les deux ports en Why face à leurs originals, en une table : le source, la performance, les binaires, puis ce que la mesure ne permet pas de lire."
---

# Rapport : deux ports en Why face à leurs originals — `f4kvs-lsm` en Rust, `nmcd` en Go

*Deux démonstrations réécrites dans un langage dont la mémoire est une arène que l'auteur nomme. Un moteur à clés de octets avec journal, runs et compaction ; un démon HTTP de catalogue multimédia posé dessus. Ce rapport rend les trois comparaisons demandées — le source, la performance, les binaires — dans un seul document, une section par chaîne, puis ce que la mesure ne permet pas de lire.*

Les trois articles qui racontent le port au fil de l'eau restent la narration : [le moteur clé-valeur et l'horloge qui mentait](moteur-cle-valeur-why-rust), [le balayage et la mesure complète des deux moteurs](balayage-un-pread-par-run), [le démon nmcd et la mémoire qui ne se rend pas](nmcd-why-go). Ce document est la table unique : mêmes chiffres, côte à côte, avec la méthode et les limites.

## 1. De quoi il est question

| | chaîne 1 | chaîne 2 |
|---|---|---|
| port | [`f4kvs-why`](../../f4kvs-why/README.md) | [`nmcd-why`](../../nmcd-why/README.md) |
| original | [`rust/f4kvs-lsm`](../../rust/f4kvs-lsm) | [`mediacataloger`](../../mediacataloger) |
| nature | moteur LSM : WAL, runs triés, filtre de Bloom, vidage, compaction, reprise | démon HTTP : schéma de clés, boutique, six familles, routeur, jeton, socket, API |
| écarts | [`f4kvs-why/ECARTS.md`](../../f4kvs-why/ECARTS.md), 688 lignes | [`nmcd-why/ECARTS.md`](../../nmcd-why/ECARTS.md), 1 077 lignes |
| épreuves | douze à 42 | onze à 42 |

La seconde chaîne s'appuie sur la première : `nmcd-why` pose son démon sur le moteur à clés de octets de `f4kvs-why`, `moteurcles`. Les deux comparisons sont donc enchaînées — le démon est mesuré contre le Go, le moteur qui le porte contre le Rust.

## 2. Le source

**Chaîne 1 — le moteur.**

| | Why | Rust |
|---|---:|---:|
| production | **5 773** lignes `.wc` | **28 383** lignes `.rs` |
| — dont le crate moteur | `moteurcles` 893, `clesst` 562, `cleswal` 302, `cles` 276 | `crates/f4kvs-lsm` 21 163 de `src`, 33 fichiers |
| — dont les bibliothèques posées en chemin | `json` 623, `http` 482, `fichier` 237, `magasin` 201, `textes` 91 | `f4kvs-storage-core` 4 532, `f4kvs-value` 1 468 |
| shim C | **701** lignes (`fichier.c` 427, `serveur/os.c` 193, `cles.c` 56, `json.c` 25) | — |
| épreuves | **6 558** lignes `.wc`, douze épreuves | — |
| harnais de mesure | `comparaison/charge.wc` | `comparaison/rust` 972 lignes |

Le ratio se lit à peu près de deux façons, et les deux se donnent : **5 773 contre 28 383**, soit 1:4,9 en `.wc` contre `.rs` ; **6 474 contre 28 383** une fois le shim C de 701 lignes ajouté, soit 1:4,4. Le [`README.md` de `f4kvs-why`](../../f4kvs-why/README.md) rend 6 474 pour la production et 29 077 pour le Rust, ce dernier incluant `f4kvs-bench` (1 220 lignes) — le harnais de mesure, pas le moteur, sans vis-à-vis côté Why.

Deux réserves sur ce ratio. Le tri des octets et l'échappement JSON viennent des 701 lignes de C, pas de Why : ce n'est pas du porté au sens où le reste l'est. Et le Rust compte `src`, `examples` et `benches` dans ses 21 857 de `f4kvs-lsm` ; le tableau ci-dessus ne rend que `src`, 21 163.

**Chaîne 2 — le démon.**

| | Why | Go |
|---|---:|---:|
| production | **4 664** lignes `.wc` | **57 574** lignes `.go`, 288 fichiers |
| — dont l'API | `api` 1 249 | `api/` 5 813 (21 fichiers) |
| — dont la boutique | `dao` 1 589 | `dao/badger/` 5 682 (34 fichiers) |
| — dont les DTO | *(dans `dao`)* | `dto/` 187, `media/` 943, `kvs/` 2 809 |
| — dont le programme | `nmcd/main` 404, `routeur` 324, `jeton` 311, `nmcles` 485, `serveur` 167, `ecoute` 135 | `cmd/nmcd/` 265 |
| shim C | **936** lignes (`ecoute/os.c` 253, `nmcd/os.c` 195, `jeton/os.c` 195, `serveur/os.c` 84, `nmcles.c` 134, `dao.c` 75) | — |
| épreuves | **6 163** lignes `.wc`, onze épreuves | **17 207** lignes de test |

Le rapport de lignes est de **1 contre 12,3**. La chaîne Why porte 936 lignes de C, soit **17 %** du port : les opérations de socket et de processus, le tri des octets en ordre de C, la table des octets que Why refuse d'écrire dans un littéral.

## 3. La performance — chaîne 1, moteur contre moteur

Mêmes clés, même générateur MINSTD (graine 12 345), même harnais, médianes de trois lancements. Source : `f4kvs-why/comparaison/out/`.

**Débit, opérations par seconde.** La phase F se compte en balayages entiers, pas en entrées.

| configuration | phase | Why | Rust | Why / Rust |
|---|---|---:|---:|---:|
| dalle | mise en service | 592 210 | 36 050 | **16,43** |
| dalle | C — lectures | 2 199 114 | 128 373 | **17,13** |
| dalle | A — mix 50/50 | 481 522 | 50 684 | **9,50** |
| dalle | F — balayages | 12 536 | 577 | **21,73** |
| vive | mise en service | 642 743 | 39 769 | **16,16** |
| vive | C — lectures | 15 720 541 | 3 262 310 | **4,82** |
| vive | A — mix 50/50 | 1 159 970 | 83 904 | **13,82** |
| vive | F — balayages | 122 705 | 3 571 | **34,36** |

**Latence, en nanosecondes, moyennes.**

| configuration | phase | Why | Rust | Rust / Why |
|---|---|---:|---:|---:|
| dalle | C | 442 | 7 754 | **17,54** |
| dalle | A | 2 060 | 19 686 | **9,56** |
| dalle | F | 79 743 | 1 732 699 | **21,73** |
| vive | C | 53 | 282 | **5,32** |
| vive | A | 849 | 11 878 | **13,99** |
| vive | F | 8 133 | 279 961 | **34,42** |

Le `p50 = 0` de la configuration vive, phase C, est le plancher de l'histogramme, pas une mesure nulle : l'opération tient dans la case de 64 ns.

**Un correctif a bougé l'aiguille.** Le balayage rendait une valeur par run sans partager la lecture ; corrigé en un `Pread` par run, la même charge rend :

| | avant | après | gain |
|---|---:|---:|---:|
| latence F, dalle, moyenne | 352 741 ns | 79 743 ns | **4,42** |
| débit F, dalle | 2 834 ops/s | 12 536 ops/s | **4,42** |
| nanosecondes par clé, dalle | 317 | 71,8 | **4,42** |
| rapport Why / Rust sur F, dalle | 4,99 | 21,73 | — |

Le gain est identique sur la latence et sur le débit, ce qui dit que le travail mesuré est le même travail : on a retiré des lectures, pas accéléré autre chose.

**Ce que le port écrit sur le disque, et ce qu'il ne fait pas.**

| configuration | phase | runs Why | runs Rust | octets Why | octets Rust |
|---|---|---:|---:|---:|---:|
| dalle | C | 9 | 10 | 10 509 323 | 3 214 291 |
| dalle | A, F | 19 | 20 | 22 188 734 | 6 587 855 |

Le nombre de runs est le garde-fou de l'alignement : les deux moteurs vident leur mémoire vive au même endroit. L'écart d'octets, de 3,3, vient de la compression des blocs côté Rust (`snap`, sans condition, `crates/f4kvs-lsm/src/storage/sstable.rs:58`). **Le port n'a pas de compression.** À runs égaux, le Rust écrit trois fois moins d'octets et les lit plus lentement.

**Processus.** Temps réel 0,91 s contre 12,95 s en dalle (14,2), 0,38 s contre 5,98 s en vive (15,7). Des deux côtés `user + sys` tient au temps réel : les deux processus travaillent sur un fil.

## 4. La performance — chaîne 2, démon contre démon

250 médias, un hôte, quatre profils, quatre niveaux de concurrence. Source unique : `nmcd-why/comparaison/out/mesure.txt`, 258 lignes. La référence côté Go est `nmcd` sous Badger, le moteur que son propre défaut embarque (`kvs/kvs.go:70-71`).

**Débit, requêtes par seconde.**

| profil | c | Why | Go | Why / Go |
|---|---:|---:|---:|---:|
| `sante` | 1 | 7 586 | 8 055 | 0,94 |
| `sante` | 4 | 9 826 | 10 221 | 0,96 |
| `sante` | 16 | 13 315 | 13 592 | 0,98 |
| `balayage` | 1 | 791 | 198 | **3,99** |
| `balayage` | 4 | 690 | 548 | 1,26 |
| `balayage` | 16 | 699 | 505 | 1,38 |
| `ecriture` | 1 | 8 223 | 6 780 | 1,21 |
| `ecriture` | 16 | 15 015 | 12 951 | 1,16 |
| `mixte` | 1 | 1 082 | 335 | **3,23** |
| `mixte` | 4 | 1 141 | 903 | 1,26 |
| `mixte` | 16 | 1 170 | 919 | 1,27 |

À c=64, toute cellule Why porte une marque : 349 à 381 connexions sur 400 refusées. Le chiffre mesure alors la file d'attente de seize, pas le routeur. Ces lignes ne sont pas des rapports de débits.

**Latence, en nanosecondes, c=1.**

| profil | rang | Why | Go | Go / Why |
|---|---|---:|---:|---:|
| `sante` | moyenne | 126 164 | 119 018 | 0,94 |
| `balayage` | moyenne | 1 257 029 | 5 030 124 | **4,00** |
| `ecriture` | moyenne | 116 579 | 141 771 | 1,22 |
| `mixte` | moyenne | 919 557 | 2 974 804 | **3,24** |
| `mixte` | p50 | 1 152 917 | 619 875 | 0,54 |

Le Go gagne la médiane du profil `mixte` et perd la moyenne — 0,54 à c=1, 0,98 à c=4, 0,44 à c=16. La distribution est bimodale : la moitié des requêtes passent vite, l'autre attend derrière le fil. C'est la raison de rendre la moyenne à côté de la médiane, et de ne lire l'une sans l'autre.

**La parité du corpus, qui est ce qui rend le ratio lisible.**

| profil | octets lus Why | octets lus Go |
|---|---:|---:|
| `balayage` | 9 357 600 | 9 357 600 |
| `ecriture` | 37 386 | 37 386 |
| `mixte` | 4 719 092 | 4 719 092 |
| `sante` | 101 200 | 99 200 |

Parité à l'octet près sur trois profils sur quatre. Les 2 000 octets du profil `sante` sont les en-têtes `Date` et `Connection` que le démon Go pose et le port Why non.

**Mémoire vive, pic pendant la charge.**

| | Ko | Mo |
|---|---:|---:|
| Why | 49 020 048 | 47 871,1 |
| Go | 81 456 | 79,5 |
| Why / Go | **601,80** | |

Pentes par profil, en Ko par requête, Why contre Go :

| profil | n | Why | Go |
|---|---:|---:|---:|
| `sante` | 100 000 | 1,28 | 0,23 |
| `ecriture` | 100 | 30,88 | 4,00 |
| `ecriture` | 1 000 | 161,18 | 4,13 |
| `mixte` | 1 000 | 7 130,58 | 3,95 |
| `balayage` | 100 | 14 201,28 | 3,68 |
| `balayage` | 1 000 | **14 236,99** | 3,92 |

Le `balayage` est linéaire en `n` côté Why — 14 201 à 14 256 Ko d'un bout à l'autre d'un facteur dix ; le `ecriture` ne l'est pas et la cause n'est pas établie. Côté Go, les pas rendent entre 0,23 et 4,80 Ko par requête, dans le bruit. La forme juste — un bloc `arena` par requête — est refusée par le vérificateur ; le refus est bissecté dans `nmcd-why/ECARTS.md` §I tredecies.

## 5. Les binaires

| | Why | original | rapport |
|---|---:|---:|---:|
| moteur, chaîne 1 | 113 792 o | 2 055 088 o (Rust) | **18,06** |
| — strippé | 102 440 o | — | 20,06 |
| serveur TCP, chaîne 1 | 72 776 o | — | — |
| démon, chaîne 2 | 284 888 o | 33 726 914 o (Go) | **118,4** |
| — même binaire strié `-s -w` | — | 21 939 874 o | 77,0 |
| client de charge | 8 457 026 o (Go, un côté) | | |

Le rapport qu'on publie est 77,0 : c'est le binaire strié que `comparer.sh` sert. Les 118,4 sont contre le binaire sans striage.

**Démarrage, de l'exécution à la première réponse :** 277 506 µs contre 310 262 µs, **1,12**.

## 6. Ce que le langage a refusé

Les deux `ECARTS.md` tiennent 1 765 lignes de refus, établis par exécution et non par lecture de spec. Les six qui ont coûté le plus :

1. **`==` sur une `string` compare la tête, pas les octets** (`f4kvs-why` §I.2). Un comparateur de clé faux sans aucun diagnostic. Reproduit dans `limite/`.
2. **Un `int` ne se compare pas à un `u8`** (§I.3). Chaque clé de octets passe donc par un shim.
3. **L'adresse d'un champ de tranche n'est pas prenable.** Tout appel de méthode à pointeur sur `me.slots[j].r` passe par une variable locale.
4. **L'aliasing d'une tranche rendue :** `magasin.Pose` garde la tranche, il ne la copie pas. Réécrire un tampon unique faisait pointer les N entrées sur les derniers octets écrits.
5. **Pas de concaténation de `string`.** Les chemins se composent, les en-têtes HTTP se montent en octets.
6. **Deux paquets exportant le même nom de struct** (§I.6). Cassait la résolution de méthode, pas seulement le nom nu. Corrigé en cours de phase 4 : le qualificateur `lib.Nom` est résolu avant les portes, et une méthode part du paquet que porte la valeur. Cinq épreuves de construction le fixent.

Cinq défauts sont sortis de l'exécution. Trois sont du port, trouvés par les épreuves et corrigés : la dalle qui ne cachait pas les runs, l'adresse d'un champ de tranche, l'aliasing d'une tranche rendue. Deux sont de l'original, reproduits en Why avant d'être rendus : le clobber de `NewMedia` et le retrait de la clé d'identité sans tester le chemin dans `RetirerMedia`.

## 7. Ce que la comparaison n'est pas

- **Ce n'est pas une conformité.** Aucune réponse n'est comparée une à une. Les deux démons reçoivent la même charge sur les mêmes routes, sur le même corpus ; la parité des octets lus est la preuve que le travail est le même, pas que les réponses le sont.
- **La courbe Why de la chaîne 2 est un plafond, pas une courbe.** Un seul fil tient le moteur : une écriture et des octets ne franchissent pas un fil (`f4kvs-why/sondes/`). La concurrence des connexions n'ajoute pas de parallèle, elle empile de l'attente. Le chiffre Go monte parce que ses fils partagent un verrou. Comparer les deux ligne à ligne serait lire un écart de forme comme un écart de vitesse.
- **Les 4,22 du listage ne sont pas le routeur.** C'est le fork `mount` que le démon Go lance par listage. Le chiffre est gardé et nommé, pas célébré.
- **Les absolus dérivent de 30 à 40 % d'une session à l'autre.** Les raisons sont stables (dalle C 15,87 → 17,13, dalle A 8,35 → 9,50, vive C 4,70 → 4,82). La colonne à lire est le rapport, pas la nanoseconde.
- **Le port n'a pas de compression** côté moteur, contrairement au Rust.

## 8. Ce qui reste dehors

Côté démon : **32 motifs de route posés sur les 55** que le Go enregistre sous `/v1/` — sous-ensemble strict, vérifié par `comm`. Et **11 seulement des 32** se servent des familles `dao` portées ; `ECARTS.md` §I septies nomme les vingt-et-une autres, famille par famille. S'y ajoutent les gestes console de `Show` et `RecursiveShow`, le `prune`, le TCP de `--http`, le `flock`.

Côté moteur : pas de compression de blocs, pas de TTL, pas de préfixe calculable à la successeur (d'où la marche linéaire par run des bornes de `PlagePrefixe`).

Côté langage : la mémoire qui ne se rend pas, et le mono-fil. Ce sont les deux choses entre ce port et un remplacement du démon.

## 9. Reprendre

```sh
bash "$HOME/work/dev/f4kvs-why/verif.sh"   # douze épreuves à 42, puis le débit
bash "$HOME/work/dev/nmcd-why/verif.sh"    # onze épreuves à 42

cd "$HOME/work/dev/nmcd-why/comparaison" && \
  MEDIAS=250 N=400 TOURS=2 CHAUFFE=200 RUNS=3 \
  FILS="1 4 16 64" gtimeout 2400 bash comparer.sh > out/mesure.txt 2>&1
```

Le compilateur est dans [`why`](README) ; chaque `verif.sh` le désigne par `WHYREPO`. Les chiffres de ce rapport viennent de `f4kvs-why/comparaison/out/` et de `nmcd-why/comparaison/out/mesure.txt` à la révision courante des trois dépôts.
