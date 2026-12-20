---
title: "534 nanosecondes contre 513 : un moteur clé-valeur en Why face au même moteur en Rust, et l'horloge qui mentait"
weight: 56
status: "published"
description: "Un moteur à clés de octets en Why contre le même moteur en Rust : 2 222 lignes contre 26 883, et une horloge de harnais qui ne rendait que deux nombres."
---

# 534 nanosecondes contre 513 : un moteur clé-valeur en Why face au même moteur en Rust, et l'horloge qui mentait

*Une première mesure disait que les deux moteurs lisaient au même rythme. Elle disait cela parce que l'horloge du harnais Why ne rend que deux nombres, zéro et mille. Corrigée, la mesure dit autre chose : le port Why tient le moteur en 2 222 lignes contre 26 883, pèse 21 fois moins lourd, et lit une clé 17 fois plus vite depuis la dalle.*

## Le nombre qui disait le contraire

La première comparaison rendait ceci :

```
moteur=why  charge=C  ops_s=1796251  moy=534  p50=960  p95=960  p99=960   runs=9
moteur=rust charge=C  ops_s=1840205  moy=513  p50=448  p95=704  p99=896   runs=0
```

Cinq cent trente-quatre nanosecondes contre cinq cent treize. Les deux moteurs lisaient au même rythme, et la conclusion s'imposait : l'écart viendrait du disque, pas du langage.

Trois percentiles identiques sur 200 000 échantillons, c'est le signal. Un chemin de lecture réel — filtre, bisectrice, `pread` — ne rend pas le même nombre au médian, au 95e et au 99e rang. Il rend un étal. Trois nombres égaux ne décrivent pas une distribution, ils décrivent une graduation.

L'horloge du harnais Why appelait `clock_gettime(CLOCK_MONOTONIC)`. Deux appels suivis sur cette machine donnent ceci :

```
MONOTONIC   : 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1000 0 0 0 ...
UPTIME_RAW  : 42 42 0 42 0 41 0 42 0 42 0 41 0 42 0 42 0 41 0 0 0 ...
timebase : numer=125 denom=3  ->  41.667 ns par tick
plus petit delta strictement positif vu sur 200000 paires (UPTIME_RAW) : 41 ns
```

`CLOCK_MONOTONIC` ne rend jamais les 41 nanosecondes de la base de temps. Il ne rend que zéro, ou exactement mille. `CLOCK_UPTIME_RAW`, lui, rend la base fidèlement : le plus petit delta strictement positif observé sur 200 000 paires est de 41 ns, le pas de `mach_absolute_time` (125/3, 24 MHz).

Avec un pas de 1 µs, une lecture de 454 ns se mesure ainsi : l'opération franchit la frontière du quantum avec une probabilité d'environ la moitié, et rend alors 1 000 ; sinon elle rend 0. La moyenne survit — elle est sans biais, `(0,54 × 1000) + (0,46 × 0) = 540` — mais les trois percentiles tombent dans la même case. D'où `p50 = p95 = p99 = 960`.

Le harnais Rust, lui, appelait `std::time::Instant`, qui sur macOS lit cette même base de temps de 24 MHz. Les deux harnais ne mesuraient pas au même pas. Un côté rendait une distribution, l'autre rendait un bip.

Le correctif est une ligne dans `comparaison/temps.c` :

```c
intptr_t maintenant(void) {
  return (intptr_t)clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
}
```

La même charge, la même machine, la même minute :

```
avant : moy=540  p50=960  p95=960  p99=960  ops_s=1796251
après : moy=454  p50=448  p95=576  p99=704  ops_s=2135614
```

La moyenne bougeait de 80 ns — dans le bruit de la quantification. Les percentiles passaient de trois nombres égaux à un étal. Et le débit montait de 19 % : l'ancienne horloge coûtait 33 ns par appel contre 14, et avec deux appels par opération, c'étaient 38 ns de débit qui manquaient.

## Les deux moteurs

`f4kvs-why` est un port du moteur LSM de `f4kvs-lsm`. Le port prend un sous-ensemble, avec un format naïf : un `.sst` Why ne se lit pas par le Rust et inversement. La comparaison porte sur le source, la performance et les binaires — pas sur l'interopérabilité. Les refus du compilateur Why rencontrés pendant le port sont dans `ECARTS.md` §I, les écarts assumés avec le Rust dans son §II.

Le port tient en **4 662 lignes** :

| rôle | lignes | fichiers |
|---|---:|---:|
| moteur (fichier, textes, wal, sstable, magasin, moteur) | 2 222 | 7 |
| vérification | 1 029 | 5 |
| serveur | 832 | 3 |
| harnais de comparaison | 561 | 2 |
| limite (épreuves du compilateur) | 18 | 2 |
| **total** | **4 662** | **19** |

Hors banc, exemples, `benches` et tests, le dépôt Rust en tient **26 794** dans 45 fichiers. Le rapport des poids du source est de 12,1 pour le moteur seul.

Ces 2 222 lignes portent : un journal WAL, une mémoire vive, un format de run avec index et filtre de Bloom en tête, une bisectrice, un `pread` de la valeur dans l'arène, un fusedage k-voies par balayage linéaire du minimum, un manifeste. Ce qu'elles ne portent pas : filtre de Bloom dans le cache de blocs, compression, `mmap`, fils d'arrière-plan, group commit, familles de colonnes, clés texte dans le moteur à clés entières.

*Depuis cette mesure, le port a gagné un balayage de plage (`moteur.Moteur.Plage`, une lecture par run) et un second moteur à clés de octets (`cles`, `clesst`, `cleswal`, `moteurcles`). Les lignes ci-dessus et dans le tableau qui suit sont celles de la session qui a écrit cet article ; les mesures à jour sont dans [352 741 contre 79 743](balayage-un-pread-par-run).*

## La mesure

Deux configurations, commandées par l'environnement, chaque moteur sous son nom — `PLAFOND_CLES` côté Why parce que sa mémoire vive se compte en clés, `MEM_TAILLE` côté Rust parce que la sienne se compte en octets. Un nombre au-dessus de l'espace des clés tient tout en mémoire : aucun run ne naît, `disque=0`. C'est l'axe qui sépare le chemin de la dalle du chemin du moteur.

Les deux harnais portent les mêmes nombres, le même générateur MINSTD, les mêmes clés et les mêmes valeurs de 100 octets. 20 000 opérations d'échauffement, puis 200 000 mesurées. La configuration aligne le WAL sans `fsync` et sans compression, la compaction désactivée en arrière-plan, et l'import en masse pendant la charge. Médianes de trois lancements.

**Débit, opérations par seconde.**

| configuration | phase | Why | Rust | Why / Rust |
|---|---|---:|---:|---:|
| dalle | mise en service | 566 033 | 36 384 | **15,56×** |
| dalle | C — lectures | 2 135 614 | 127 369 | **16,77×** |
| dalle | A — mix 50/50 | 466 381 | 47 902 | **9,74×** |
| vive | mise en service | 617 480 | 38 447 | **16,06×** |
| vive | C — lectures | 14 019 510 | 2 966 053 | **4,73×** |
| vive | A — mix 50/50 | 1 102 136 | 81 029 | **13,60×** |

**Latence, en nanosecondes.**

| configuration | phase | rang | Why | Rust | Rust / Why |
|---|---|---|---:|---:|---:|
| dalle | C | moyenne | 454 | 7 818 | **17,22×** |
| dalle | C | p50 | 448 | 7 744 | 17,29× |
| dalle | C | p95 | 576 | 8 512 | 14,78× |
| dalle | C | p99 | 704 | 12 608 | 17,91× |
| dalle | A | moyenne | 2 126 | 20 834 | **9,80×** |
| dalle | A | p50 | 1 472 | 22 272 | 15,13× |
| dalle | A | p95 | 6 080 | 31 744 | 5,22× |
| dalle | A | p99 | 8 192 | 38 656 | 4,72× |
| vive | C | moyenne | 60 | 311 | 5,18× |
| vive | A | moyenne | 894 | 12 301 | 13,76× |

**Disque écrit.**

| configuration | phase | runs Why | runs Rust | octets Why | octets Rust |
|---|---|---:|---:|---:|---:|
| dalle | C | 9 | 10 | 10 509 323 | 3 214 291 |
| dalle | A | 19 | 20 | 22 188 734 | 6 587 855 |
| vive | C, A | 0 | 0 | 0 | 0 |

Le nombre de runs est le garde-fou de l'alignement : les deux moteurs vident leur mémoire vive au même endroit, après environ 10 000 entrées. Neuf contre dix sur C, dix-neuf contre vingt sur A — l'écart d'une unité vient du dernier run entamé, pas d'un vidage qui tomberait ailleurs.

**Processus et binaires.**

| | Why | Rust | rapport |
|---|---:|---:|---:|
| temps réel du processus | 0,79 s | 9,19 s | 11,6× |
| binaire | 94 816 o | 2 021 600 o | **21,32×** |
| binaire strippé | 85 880 o | — | 23,5× |

Le binaire Why ne lie que `/usr/lib/libSystem.B.dylib`. Le Rust lie libSystem et libiconv.

## Ce que la mesure corrigée dit

**Le moteur Why lit une clé 17 fois plus vite que le moteur Rust depuis la dalle** — 454 ns contre 7 818 ns en moyenne, et l'écart se creuse aux percentiles hauts (17,9× au p99). Ce n'est pas un écart de runtime : les deux lisent le même disque, avec le même noyau.

**Le chemin de la dalle coûte beaucoup plus cher au moteur Rust qu'au port Why.** Rust passe de 311 ns en mémoire vive à 7 818 ns sur la dalle, un facteur 25. Why passe de 60 ns à 454 ns, un facteur 7,6. Les deux moteurs paient la dalle ; l'un la paie 3,3 fois plus cher que l'autre.

**Ce que la première mesure avait tort de croire.** Elle disait « les deux moteurs lisent au même rythme » en posant 534 ns (Why, la dalle, horloge grossière) contre 513 ns (Rust, mémoire vive). C'était comparer deux configurations différentes à travers deux horloges de pas différents. Les percentiles de Why étaient trois fois le même nombre ; c'était le seul indice, et il était assez visible.

**La cause du chemin lent côté Rust se lit dans son source.** Par lecture, `get_from_sstables` (`crates/f4kvs-lsm/src/core/engine.rs:2231`) ouvre une liste de candidats — `let candidate_indices: Vec<usize>` — puis, pour chacun des fichiers L0 :

- `pin_sstable_clone` (`engine.rs:2106`) prend un verrou tokio en lecture sur la carte, clone le `SSTable`, et prend un `pin` atomique ;
- `key_may_exist` (`storage/sstable.rs:1090`) compare les bornes et hashe le Bloom ;
- la clé du cache de blocs est `block_cache_key` (`sstable.rs:1107`), qui rend `format!("{}:{}", self.path.display(), offset)` — **une allocation de `String` par recherche de bloc** ;
- le décodage rend un `Value` alloué.

Côté Why, `Run.Lit` (`sstable/sstable.wc:371`) teste un bit en mémoire — `me.bits[(x*31+17)%me.m]` — bissecte une tranche `[]int`, puis fait **un seul `pread`** de la valeur dans l'arène. Rien n'est alloué entre le bit et le `pread`.

Le cache de blocs du moteur Rust était à ~100 % d'usage pendant la mesure (`hits=217485 misses=430 evictions=0`) : les 7,8 µs ne venaient pas d'un accès disque manqué, ils venaient du chemin qui entoure la lecture.

**En mémoire vive, Why est devant de 4,7× en débit.** 14 millions de lectures par seconde sur un espace de 100 000 clés. Ce nombre doit se prendre avec sa borne : le médian rendu est **zéro**, ce qui dit que l'opération tient dans la case de 64 ns de l'histogramme — le moteur lit plus vite que la mesure ne résout. Le chiffre qui survive à cette borne est le débit, parce qu'il vient d'une seule lecture d'horloge autour de la boucle entière, et non d'un histogramme.

## Le source, rôle par rôle

| rôle | Rust | lignes | Why | lignes |
|---|---|---:|---|---:|
| moteur LSM | `core/engine.rs`, `core/mod.rs`, `lib.rs` | 7 294 | `moteur/moteur.wc` | 517 |
| compaction | `compaction/manager.rs`, `adaptive.rs`, `mod.rs` | 2 467 | `Compacter` dans `moteur.wc` | — |
| SSTable, index, Bloom, cache, mmap | `storage/sstable.rs` et 8 voisins | 4 131 | `sstable/sstable.wc` | 478 |
| journal WAL | `storage/wal.rs` et 6 voisins | 4 067 | `wal/wal.wc` | 275 |
| mémoire vive | `storage/memtable.rs` | 510 | `magasin/magasin.wc` | 197 |
| entrée/sortie | `common/io.rs`, `adapter.rs`, `storage_traits.rs` | 654 | `fichier/` (`.wc` + `.c`) | 664 |
| valeurs et erreurs | `f4kvs-value`, gestion d'erreurs | 2 749 | `textes/textes.wc` | 91 |
| statistiques, monitoring | `stats.rs`, `monitoring.rs`, `metrics.rs` | 2 522 | — | 0 |
| configuration, traits, module | `core/config.rs`, `config.rs`, `traits.rs` et 4 `mod.rs` | 2 400 | — | 0 |
| serveur | — | 0 | `serveur/` (`.wc` + `.c`) | 832 |
| banc | `f4kvs-bench`, `benches/` | 1 309 | `comparaison/` | 561 |
| exemples | `examples/` | 605 | — | 0 |
| tests | `src/tests/` | 369 | `verif*` | 1 029 |
| épreuves du compilateur | — | 0 | `limite/` | 18 |
| **total** | | **29 077** | | **4 662** |

Les deux colonnes se sombrent. La colonne Why de la compaction est vide parce que le port n'a pas de fichier séparé : `Compacter` vit dans `moteur.wc`. Les lignes Rust des statistiques et de la configuration n'ont pas de vis-à-vis parce que le port n'en a pas — 4 922 lignes du dépôt Rust portent un instrumentage et un tricotage de configuration que le port n'a pas écrits.

Ce que le Rust dit avec `RwLock`, `Vec`, `float` et `async`, le Why le dit avec un canal, une arène et un entier. La colonne « valeurs et erreurs » est le cas le plus net : 2 749 lignes Rust contre 91. Ce ne sont pas les mêmes ambitions — le Rust porte une hiérarchie d'erreurs sérialisable, le port rend `error("…")` et compare contre des candidats — mais le rapport de 30× est le rapport réel de ce que chacun a écrit pour tenir un octet.

## Ce que ce n'est pas

- **Pas une comparaison de moteurs équivalents.** Le moteur Rust est un surensemble : filtre de Bloom dans le cache de blocs, compression `snap`, `mmap`, fusedage adaptatif, fils d'arrière-plan, group commit, familles de colonnes, clés texte triées lexicographiquement. Le port n'a rien de ça. Une partie de l'écart de débit est cet écart de périmètre, et il ne se distribue pas entre les causes. *Depuis, le port a gagné un balayage de plage ; le reste de la liste tient.*
- **Pas une comparaison de clés.** Les clés du moteur mesuré ici sont des `int` ; celles du Rust sont des `&str`. Le Rust paie la clé — hash, comparaison de bornes, `String` de cache — et le port ne la paie pas. La clé est préparée hors de la boucle mesurée des deux côtés, mais son coût dans la lecture reste dans le nombre Rust. *Un moteur à clés de octets existe depuis, `moteurcles` ; il n'a pas été mesuré contre le Rust.*
- **Pas une comparaison de ce qui est écrit.** Les SSTables du Rust sont compressées : 3,2 Mo contre 10,5 Mo pour les runs bruts du port, à runs égaux. Le port écrit trois fois plus d'octets et les lit plus vite.
- **Pas une mesure réseau.** La charge est en appel direct. `serveur/main.wc` sert un magasin en mémoire, pas le moteur LSM ; comparer le serveur TCP Why au moteur LSM Rust n'aurait pas de sens. La couche réseau est hors périmètre.
- **Pas portable au chiffre.** Une machine (Apple M4 Max), un système, une version de chaque chaîne. Le chiffre ne voyage pas ; le chemin reproductible, si.
- **Pas une mesure de la lecture en mémoire vive côté Why au-delà du débit.** Le médian de 0 ns dit que l'histogramme a atteint son plancher. Le 60 ns de moyenne est sans biais, les percentiles ne disent rien.

## Ce que l'exercice a appris

**Trois percentiles égaux ne sont pas une distribution.** C'est le seul indice que la mesure portait, et il était dans la sortie depuis le début : `p50=960 p95=960 p99=960`. Un chemin de lecture réel rend un étal. Quand trois rangs différents rendent le même nombre, la question n'est pas « le moteur est-il uniforme » mais « l'instrument rend-il autre chose que deux nombres ».

**Un instrument qui ne peut rendre que deux nombres est un instrument cassé.** `CLOCK_MONOTONIC` sur cette machine ne rend que 0 ou 1 000 entre deux appels suivis. La base de temps du mach tick à 41,667 ns et `CLOCK_UPTIME_RAW` la rend fidèlement ; `CLOCK_MONOTONIC` ne la rend pas. Rien dans la sortie ne le disait — le débit était plausible, la moyenne était plausible, seul l'étal des percentiles manquait.

**Deux harnais qui se comparent doivent mesurer au même pas.** Le Rust appelait `Instant`, qui lit la base de 24 MHz. Le Why appelait `CLOCK_MONOTONIC`, qui ne la lit pas. Comparer leurs percentiles revenait à comparer une distribution à un bip. Le symétrique — lire la même base de temps des deux côtés — est une ligne.

**La moyenne d'une horloge quantifiée survit ; ses percentiles non.** Avec un pas de 1 µs et une opération de 454 ns, la probabilité de franchir la frontière est la durée sur le pas, et la valeur rendue est le pas : l'espérance rend la durée vraie. C'est pour ça que la moyenne de 534 ns n'était pas fausse. C'est pour ça que les percentiles à 960 l'étaient. Savoir lequel des deux survive est ce qui décide si un correctif vaut son pesant.

**Aligner la configuration avant de comparer rend l'écart interpretable.** Neuf runs contre dix, dit que les deux moteurs vident leur mémoire vive au même endroit. Sans ce garde-fou, un écart de débit ne se lit pas : on ne saurait pas si les deux moteurs font le même travail.

**Lire le source du pair évite de lui prêter une architecture.** Face à 7,8 µs par lecture, la tentation est de dire « Rust est lent ». Le source dit autre chose : `pin_sstable_clone` clone et pinne un fichier par candidat L0, et `block_cache_key` alloue une `String` par recherche de bloc — avec le cache de blocs à 100 % de hits, la lecture elle-même n'est pas ce qui coûte. Sans lire ces lignes, on aurait écrit « le moteur Rust a de la latence d'E/S » ; avec, on écrit « il alloue quatre fois par lecture ».

## Reprendre

```
cd f4kvs-why/comparaison
./comparer.sh              # Mac, les deux moteurs, les deux configurations
```

`comparer.sh` construit les deux (`why build` et `cargo build --release`), lance chacun trois fois dans les deux configurations, garde les lignes dans `out/`, et rend les médianes. `TOURS` change le nombre de lancements, `WHYREPO` désigne le dépôt du compilateur Why.

Le port est dans `f4kvs-why` : six paquets pour le moteur, cinq pour la vérification, un serveur, deux épreuves du compilateur dans `limite/`. Ce que le compilateur a refusé pendant le port, avec la repro minimale de chacun, est dans `ECARTS.md` §I ; les écarts assumés avec le Rust, §II. Deux des cinq refus ont depuis été corrigés dans le compilateur ; les trois autres tiennent et le port vit avec.

La mesure a depuis gagné une phase — les balayages de plage — et un correctif qui l'a rendue quatre fois plus rapide. [352 741 contre 79 743](balayage-un-pread-par-run) porte cette mesure et sa méthode ; les chiffres de cet article restent ceux de sa propre session.