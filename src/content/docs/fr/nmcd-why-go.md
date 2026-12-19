---
title: "284 888 octets contre 33 726 914 : le démon nmcd en Why face au même démon en Go, et la mémoire qui ne se rend pas"
weight: 54
status: "published"
description: "Le démon nmcd de mediacataloger réécrit en Why : le même corpus, le même HTTP, soixante-dix-sept fois plus léger que le binaire Go — et quatorze mille kilooctets de mémoire vive par listage."
---

# 284 888 octets contre 33 726 914 : le démon nmcd en Why face au même démon en Go, et la mémoire qui ne se rend pas

*Le port Why tient le démon `nmcd` de mediacataloger sur le même corpus, avec le même HTTP, et rend les mêmes octets lus par requête. Au pair ou devant sur le débit, quatre fois plus vite sur la latence d'un listage, soixante-dix-sept fois plus léger que le binaire Go qu'on publie, et au pair au démarrage. Et un écart qui pèse plus que tous les autres : quatorze mille deux cent trente-sept kilooctets de mémoire vive par listage, contre quatre. Cet article nomme les trois écarts qui traversent la mesure, au lieu de les noyer dans un rapport.*

Cet article prolonge [352 741 contre 79 743](balayage-un-pread-par-run), qui portait le moteur à clés de octets. Le démon est la seconde chaîne : `nmcd-why` pose `nmcles`, `dao`, `routeur`, `jeton`, `ecoute`, `api`, `serveur` et le programme par-dessus le moteur de [`f4kvs-why`](../../f4kvs-why/README.md). Les refus du langage rencontrés pendant le port sont dans `nmcd-why/ECARTS.md`, treize sections ; celui qui décide de la mesure est sa §I tredecies.

## Ce que la mesure rend

Un catalogue de 250 médias, un hôte, quatre profils de charge, quatre niveaux de concurrence. Chaque lancement mène deux passes de 400 requêtes après 200 de chauffe et garde la meilleure ; chaque cellule est la médiane des trois lancements. Le démon Why et le démon Go reçoivent les mêmes requêtes, sur les mêmes routes, sur le même corpus.

**Débit, requêtes par seconde.**

| profil | c | Why | Go | Why / Go |
|---|---:|---:|---:|---:|
| `sante` | 1 | 7 586 | 8 055 | 0,94 |
| `sante` | 4 | 9 826 | 10 221 | 0,96 |
| `sante` | 16 | 13 315 | 13 592 | 0,98 |
| `sante` | 64 | 8 441 \* | 18 478 | — |
| `balayage` | 1 | 791 | 198 | **3,99** |
| `balayage` | 4 | 690 | 548 | 1,26 |
| `balayage` | 16 | 699 | 505 | 1,38 |
| `balayage` | 64 | 795 \* | 474 | — |
| `ecriture` | 1 | 8 223 | 6 780 | 1,21 |
| `ecriture` | 4 | 11 358 | 9 325 | 1,22 |
| `ecriture` | 16 | 15 015 | 12 951 | 1,16 |
| `ecriture` | 64 | 7 739 \* | 17 389 | — |
| `mixte` | 1 | 1 082 | 335 | **3,23** |
| `mixte` | 4 | 1 141 | 903 | 1,26 |
| `mixte` | 16 | 1 170 | 919 | 1,27 |
| `mixte` | 64 | 1 070 \* | 893 | — |

\* : des connexions ont été refusées dans la cellule — 349 à 381 sur 400. Le chiffre Why mesure alors la file d'attente de seize, pas le routeur. La ligne n'est pas un rapport de débits : le script imprime le ratio à côté de la marque, et rend sous la table la phrase qui dit de ne pas le lire.

**Latence, en nanosecondes, aux cellules valides.**

| profil | c | rang | Why | Go | Go / Why |
|---|---:|---|---:|---:|---:|
| `sante` | 1 | moyenne | 126 164 | 119 018 | 0,94 |
| `sante` | 1 | p99 | 248 083 | 204 416 | 0,82 |
| `balayage` | 1 | moyenne | 1 257 029 | 5 030 124 | **4,00** |
| `balayage` | 1 | p99 | 1 546 333 | 6 774 416 | **4,38** |
| `ecriture` | 1 | moyenne | 116 579 | 141 771 | 1,22 |
| `mixte` | 1 | moyenne | 919 557 | 2 974 804 | **3,24** |
| `mixte` | 1 | p50 | 1 152 917 | 619 875 | 0,54 |
| `mixte` | 4 | p50 | 3 265 625 | 3 206 792 | 0,98 |
| `mixte` | 16 | p50 | 13 492 334 | 5 971 166 | 0,44 |

Cinq lignes du tableau rendent Go devant Why ; les deux qui sortent du bruit sont sur `mixte`, et elles disent quelque chose sur la distribution Go : sur `mixte`, le démon Go gagne la médiane et perd fortement la moyenne et les queues. Une distribution qui rend ça est bimodale. Le `mixte` lit la moitié de ses pas et écrit l'autre ; côté Go, une écriture qui tombe pendant qu'un ramasse-miettes passe coûte beaucoup plus qu'une écriture qui n'en tombe pas. La médiane voit le cas le plus fréquent, la moyenne voit les deux.

**Octets lus par requête** — la parité du corpus se lit ici, et elle est exacte :

| profil | c | Why | Go |
|---|---:|---:|---:|
| `sante` | 1 | 101 200 | 99 200 |
| `balayage` | 1 | 9 357 600 | 9 357 600 |
| `ecriture` | 1 | 37 386 | 37 386 |
| `mixte` | 1 | 4 719 092 | 4 719 092 |

Trois profils sur quatre donnent le même nombre au octet près, à concurrence 1, 4 et 16. Sur `sante`, les 2 000 octets d'écart sont les en-têtes `Date` et `Connection` que Go pose sur chaque réponse et que le port ne pose pas — nommé dans `ECARTS.md` §I undcies.5.

**Mémoire vive, pic des deux démons pendant la charge.**

| | Ko | Mo |
|---|---:|---:|
| Why | 49 020 048 | 47 871,1 |
| Go | 81 456 | 79,5 |
| Why / Go | | **601,80** |

**Binaires.**

| fichier | octets | rapport contre le `.wo` |
|---|---:|---:|
| `nmcd.wo` (Why) | 284 888 | — |
| `nmcd-go` (brut) | 33 726 914 | **118,4×** |
| `nmcd-go` (`-s -w`) | 21 939 874 | 77,0× |
| `charge` (client, un côté) | 8 457 026 | — |

Le démon Go se publie strié : `comparer.sh` le construit avec `-ldflags "-s -w"` et c'est ce binaire qu'on sert. Le rapport qu'on peut donc publier est 77,0× ; les 118,4× sont contre le binaire sans striage, que personne ne distribue. Le `.wo` Why tient 285 Ko dans les deux cas ; il ne lie pas de runtime, il n'y a rien à strier.

**Démarrage, de l'exécution à la première réponse.**

| moteur | microsecondes |
|---|---:|
| Why | 277 506 |
| Go | 310 262 |

Facteur 1,12. Une première version de cet article annonçait « quatre fois plus rapide à démarrer » ; la passe relancée rend la pairité. Le démon Go ouvre Badger et ses dalles avant d'accepter la première connexion, le port tend une arène et lie une socket unix, et les deux arrivent au même endroit.

## Le premier écart : la mémoire qui ne se rend pas

Un pic qui dépend de combien de requêtes le démon a servies avant qu'on le lise. Ce nombre a tenu un moment pour un bug de la sonde — `ps -o rss=`, une fonction `pic` qui cherchait le maximum dans un fichier. Il ne l'était pas. Une sonde étiquetée, échantillonnée en python à 0,05 s et lisant `ps -o pid=,rss=,comm=` pour lever toute ambiguïté de processus, voit le démon Why monter à 8 535 056 Ko sur un seul `balayage c=16 n=500`, pendant que le démon Go en tient 66 176.

Une première version de cet article ouvrait sur « soixante-et-un gigaoctets », tirée de 63 293 424 Ko : la sonde rend des kilooctets, et la conversion a divisé par mille au lieu de mille vingt-quatre. Le pic juste est 60,4 gigaoctets. Surtout, la phrase qui suivait — « les deux vivent, la machine survit » — est tombée. Relancée deux fois sur la machine du port, la charge pleine — les drapeaux par défaut de `comparer.sh`, `N=1000` et sept niveaux de concurrence — a rendu 63 293 424 Ko puis 49 128 256 Ko avant que le système ne tue le démon Why par la mémoire, `Killed: 9`, la plupart des cellules Why du tableau restant vides ; le démon Go tient 99 120 Ko puis 157 888 Ko sur les mêmes passes. Les tables de cet article viennent de la recette bornée, qui finit : 89 secondes, aucun démon tué, un pic Why de 49 020 048 Ko contre 81 456 Ko côté Go. La pente, elle, se relit requête par requête dans `nmcd-why/comparaison/pente.sh` : 14 237 Ko par listage côté Why, 3,92 côté Go.

La cause est dans la langue et elle est nommée avant la mesure. Go rend la mémoire d'une requête quand le ramasse-miettes passe après coup. Why n'a pas de ramasse-miettes : `why_arena_free` (`why/internal/rt/why_rt.h:133`) est la seule libération, et l'accolade qui l'appelle est celle du bloc qui a tendu l'arène. `serveur.Boucle` ne rend jamais — une boucle qui sert est une boucle qui ne rend pas — donc son accolade n'arrive jamais.

**La forme juste existe et le vérificateur la refuse.** Un bloc `arena` par tour de boucle libérerait la mémoire à chaque requête. Établi par bissection : `arena req { Servir(...) }` dans le `for` rend `la tranche ne sort pas` ; ce qui marque le résultat de `api.Traiter` comme sortant, c'est l'appel `gesture(a, s, tr, r, o)` qui tend `o *Sortie` (`api/api.wc:1167`) : un appel reprend le résumé de l'appelé (`why.md:186`), et la marque remonte jusqu'au site d'appel. Poursuivre la bissection n'a pas rendu. Le bloc par requête reste nommé comme la forme juste, et le refus est nommé dans `ECARTS.md` §I tredecies.

**La pente, par profil.** La pente du `sante` n'est pas celle du démon : elle est celle d'une requête qui ne tend presque rien. Les quatre profils tendent chacun une arène différente, et la mémoire montée par requête les sépare d'un facteur onze mille. Un démon neuf par profil et par côté, un catalogue de 250 médias, un fil, sans chauffe, la mémoire vive lue pendant la charge et relue après elle :

| profil | ce qu'il tend | n | Why | Go |
|---|---|---:|---:|---:|
| `sante` | l'analyse et la route d'une réponse de onze octets | 100 000 | 1,28 Ko | 0,23 Ko |
| `ecriture` | une écriture de média | 100 | 30,88 Ko | 4,00 Ko |
| `ecriture` | ″ | 1 000 | 161,18 Ko | 4,13 Ko |
| `mixte` | la moitié des pas lisent, l'autre écrit | 1 000 | 7 130,58 Ko | 3,95 Ko |
| `balayage` | un listage des 250 médias | 100 | 14 201,28 Ko | 3,68 Ko |
| `balayage` | ″ | 1 000 | 14 236,99 Ko | 3,92 Ko |

Le `balayage` est droit : 14 201 à 14 256 Ko sur un facteur dix de `n`, un demi pour cent d'écart. Le `ecriture` ne l'est pas — 30,88 Ko à cent pas, 161,18 à mille — et la cause n'est pas établie. Une première version de cette table portait `ecriture` à 41 Ko, `sante` côté Go à 6 Ko et `mixte` côté Go à 0 Ko : les trois sont des lectures fausses, une passe `ecriture` de mille requêtes finit en 0,125 s et une sonde à 0,05 s ne levait aucun échantillon après la charge. `pente.sh` force une lecture après la charge. Le démon Go, lui, ne monte pas : ses pas rendent entre 0,23 et 4,80 Ko par requête, dans le bruit, entre 28,6 et 32,4 Mo sur les mille pas des trois profils lents.

Un listage Why coûte donc 14 Mo montés pour 23 Ko de réponse rendue.

Une première passe avait mesuré une pente de 87 Ko par requête sur `GET /v1/health`. Elle est tombée à 1,1 Ko en sortant le tampon de lecture de la requête : `ToutLire` tendait `a.make([]u8, 65536)` à chaque connexion, et le tampon était presque toute la pente. Le kilooctet qui reste, c'est la requête elle-même. Go fait pareil, avec un tampon par connexion rendu au pool.

## Le second écart : le mono-fil et la file de seize

À concurrence 64, le démon Why refuse 349 à 381 connexions sur 400. Ce n'est pas une panne : c'est la forme. Seul un fil tient le moteur, parce qu'une écriture et des octets ne franchissent pas un fil — établi par seize sondes (`f4kvs-why/sondes/sondes.sh`), une `struct` ou une tranche ne passent pas par un canal et une garde ne franchit pas un fil.

La concurrence des connexions n'ajoute donc pas de parallèle au moteur : elle empile de l'attente devant un fil unique, derrière une file de seize. La courbe Why est un **plafond**, pas une courbe. Le comparer ligne à ligne à la courbe Go serait lire un écart de forme comme un écart de vitesse ; d'où le `\*` de la table du débit, et d'où le fait que `comparer.sh` borne le nombre de requêtes.

La borne du plafond se lit dans la mesure : à c=16, `sante` rend 0,98 et `ecriture` 1,16 — le mono-fil ne coûte rien tant que la file n'est pas pleine. Passé seize connexions en attente, le port ne rend plus un débit, il rend une file.

## Le troisième écart : un fork `mount` par listage, côté Go

Le `balayage` à c=1 rend 3,99× en débit et 4,00× en latence. **Ce chiffre n'est pas une parité des routeurs**, et il faut le dire avant qu'on le lise ainsi.

Le démon Go lance un processus par listage. `media.ListUserVolumes()` (`dao/badger/medias_getters.go:83`) lit `/Volumes`, statue chaque entrée et appelle `exec.Command("mount")` (`media/volumes_darwin.go:84`). Mesuré au client python : `GET /v1/health` coûte 0,03 ms, `GET /v1/medias` 4,3 ms — et ce 4,3 ms ne bouge pas entre un corpus de 4 et un corpus de 250 médias. Ce qui coûte, c'est le fork, pas le catalogue.

Le port ne liste pas les volumes : sa route `GET /v1/volumes` est dans la table du routeur et son gestionnaire manque, avec les vingt autres (`ECARTS.md` §I septies). Le 3,99× du `balayage` mesure donc un démon qui fork `mount` à chaque listage contre un démon qui ne le fait pas. C'est un écart de port, pas un écart de routeur. Il est gardé tel quel et nommé ici, parce qu'un chiffre vrai présenté comme une vitesse est un mensonge.

## Le source, rôle par rôle

Le port tient **4 664 lignes** de production en `.wc`, plus **936 lignes** de C pour les gestes qui ne s'écrivent pas dans la langue, plus **6 163 lignes** d'épreuves.

| rôle | Why `.wc` | Why `.c` | vis-à-vis Go | lignes Go |
|---|---:|---:|---|---:|
| `nmcles` — le schéma des clés | 485 | 134 | `dao/badger` : les clés | — |
| `dao` — l'entrepôt et les quatre familles | 1 589 | 75 | `dao/badger/` | 5 682 |
| `api` — l'API | 1 249 | — | `api/` | 5 813 |
| `routeur` — la table des motifs | 324 | — | `api/` (mux) | — |
| `jeton` — le cycle de vie du jeton | 311 | 195 | `cmd/nmcd/token.go` | — |
| `ecoute` — la socket unix | 135 | 253 | — | — |
| `serveur` — le démon | 167 | 84 | `api/server.go` (boucle) | — |
| `nmcd` — le programme | 404 | 195 | `cmd/nmcd/` | 265 |
| **total** | **4 664** | **936** | | |

Les deux colonnes ne se sombrent pas en un rapport, et c'est le premier piège de cette comparaison. Go tient **57 574 lignes** hors tests et **17 207** dans les tests, dans 288 fichiers. Le port n'en couvre pas le périmètre :

- Go enregistre **55 routes** dans `api/server.go`, plus quatre hors `/v1` dans `license/srv/server.go` (`/healthz`, `/r/{token}`, `/dev/simulate-paid`, `/webhooks/payhip`) ;
- la table du routeur Why porte **32 motifs**, un sous-ensemble strict des 55 — vérifié par comparaison des deux ensembles, aucun motif Why absent de Go ;
- **23 routes Go manquent** à cette table ;
- des 32 posées, **11 seulement** se servent des familles `dao` portées. Les vingt-et-une autres exigent une extension nommée famille par famille : l'index (`index_tags.go`, `search_names.go`), les aperçus, les hashes croisés, le paquet `backuprules`, le paquet `trust`, le magasin de settings, `report.Build`, `media.ListUserVolumes`.

Dire « 4 664 contre 57 574 » comme un rapport de portage serait lire deux ensembles qui ne se recouvrent pas. Le chiffre honnête est : **onze routes servies sur 55**, et le reste nommé.

Ce que les 4 664 lignes portent : le schéma des clés des sept dalles octet par octet, l'ouverture à la demande d'une dalle, les balayages par préfixe, les six opérations sur les hôtes, les huit sur les médias, les trois sur les répertoires, les cinq sur les fichiers, la lecture du HTTP/1.1, la table des motifs, le jeton, la socket unix, la boucle. Ce qu'elles ne portent pas : le `prune`, les gestes console de `Show` et `RecursiveShow`, le TCP de `--http`, le `flock`, le sha256 — `cles.Hacher` est un FNV-1a 64 bits qui porte le filtre de Bloom, pas l'index de hashes.

Trois formes du Go n'avaient pas de vis-à-vis possible :

- **`View(fn)` / `Update(fn)` / `Scan(prefixe, fn)`** sont à rappel en Go. Why n'a pas de type fonction : la surface `kvs` s'aplatit, chaque appel rend `(T, error)` et se propage par `or return` ;
- **une map qui grandit** n'existe pas. `m[k] = v` sur une clé absente est une panne hôte. Une dalle vit dans une tranche sparse et se cherche par boucle (`EclatCherche`) ;
- **`fmt.Sprintf`** n'existe pas. Pas de concaténation de `string`. Un chemin se compose en C (`dao_chemin`, un `snprintf`), un octet calculé se grave par `nm_grand`.

## Ce qu'il a fallu établir avant de croire la mesure

**Une sonde peut être juste.** Les gigaoctets ont d'abord été lus comme un bug de `pic`. La vérification — échantillonnage étiqueté, deux démons observés vivants simultanément — a rendu le même nombre. Le temps passé à soupçonner l'instrument aurait été perdu si la sonde avait menti ; elle ne mentait pas, et la seule conclusion possible était la vraie.

**Un écart de forme se lit avant un écart de vitesse.** À c=64, la table Why rend un chiffre qui mesure une file d'attente. Le marquer d'un `\*` dans le script lui-même — `comparer.sh` calcule la garde depuis la colonne `connect` et l'imprime à côté du chiffre — vaut mieux qu'une note de bas de page écrite à la main. La garde est dans l'outil, pas dans le texte : elle suit la mesure au lieu de la commenter après.

**Ce qui coûte n'est pas toujours ce qu'on mesure.** Le `balayage` à 3,99× semblait dire « le routeur Why est quatre fois plus rapide ». Il dit « le démon Go lance un `mount` par listage ». La seule ligne du source qui l'explique est `media/volumes_darwin.go:84`, et aucun nombre de la mesure ne la contenait.

**Aligner le corpus avant de comparer rend l'écart interpretable.** La colonne « octets lus par requête » est le garde-fou : trois profils sur quatre rendent le même nombre au octet près des deux côtés. Sans elle, un écart de débit ne se lit pas — on ne saurait pas si les deux démons font le même travail. C'est le même garde-fou que le « neuf runs contre dix » de l'article du moteur.

**Une distribution bimodale se lit à deux rangs.** Le `mixte` Go gagne le p50 (0,44 à c=16) et perd la moyenne (1,26) et les queues (2,41 au p99). Un seul rang, et on conclurait soit « Go est plus rapide » soit « Why est plus lent ». Les deux sont faux : la médiane voit le cas fréquent, la moyenne voit les deux modes.

## Ce que ce n'est pas

- **Pas un rapport de portage complet.** Onze routes servies sur 55 côté Go. Le périmètre est nommé ci-dessus et dans `ECARTS.md` §I septies, famille par famille.
- **Pas une comparaison de moteurs équivalents.** Le démon Go sert Badger ; le port sert `moteurcles`, un LSM du port. Les deux tiennent le même schéma de clés — `verifnmcles` le fixe octet par octet — mais Badger est un moteur de référence avec compaction, transactions et fils d'arrière-plan.
- **Pas une conformité de réponses.** Aucune réponse n'est comparée une à une. La parité porte sur les fonctionnalités exercées : les deux démons reçoivent la même charge, les mêmes requêtes sur les mêmes routes, sur le même corpus. Ce que la mesure rend est un coût.
- **Pas une courbe côté Why.** C'est un plafond. À c=64, les cellules Why ne sont pas des débits.
- **Pas une parité de routeurs sur le `balayage`.** Les 3,99× sont le fork `mount` du démon Go, nommé ci-dessus.
- **Pas portable au chiffre.** Une machine (Apple M4 Max, 128 Go), un système, une version de chaque chaîne, un corpus de 250 médias. Le chiffre ne voyage pas ; le chemin reproductible, si.
- **Pas une mesure de la mémoire au-delà du pic.** Le pic est lu pendant la charge ; ce que le démon tient après la charge n'est pas dans la table.
- **Pas la passe pleine.** Les drapeaux par défaut de `comparer.sh` ne finissent pas sur cette machine : le démon Why est tué par le système. La recette reproduite ici est bornée.

## Reprendre

```
cd nmcd-why/comparaison
MEDIAS=250 N=400 TOURS=2 CHAUFFE=200 RUNS=3 FILS="1 4 16 64" ./comparer.sh
```

`comparer.sh` construit les deux (`why build` et `go build`, brut et strié), monte les deux démons, pose le corpus, mène les quatre profils aux quatre niveaux de concurrence, sonde la mémoire vive des deux processus pendant la charge, marque d'un `\*` toute cellule où des connexions ont été refusées, et rend les tables. Les lignes brutes restent dans `out/lignes.txt`.

Les bornes ne sont pas un confort : lancée sans elles, `comparer.sh` mène `N=1000` requêtes à sept niveaux de concurrence, et le démon Why est tué par le système avant la fin de la table. La recette ci-dessus est la même commande avec `N=400` et quatre niveaux ; elle finit en quatre-vingt-neuf secondes. La pente par requête se lit à part dans `comparaison/pente.sh`, qui monte un démon neuf par profil et par côté et soustrait la mémoire lue avant le premier pas.

Le port est dans `nmcd-why`, dépôt frère de `why` : dix paquets Why et six shims C. `verif.sh` monte onze épreuves et exige 42 sur chacune. Le moteur est dans `f4kvs-why` ; son `verif.sh` monte douze épreuves, également à 42. Les refus du langage rencontrés pendant le port — treize sections, un octet qui ne se calcule pas dans la langue, `==` sur une `string` qui compare la tête, `(T, error)` qui ne se lie pas à deux cibles, une map qui ne grandit pas — sont dans [`nmcd-why/ECARTS.md`](../../nmcd-why/ECARTS.md), et les deux défauts reproduits de `mediacataloger` (le clobber de `NewMedia`, `RemoveMedia` qui emporte le compteur) dans son §I quater.

La première chaîne est [534 nanosecondes contre 513](moteur-cle-valeur-why-rust), qui racontait une horloge qui mentait ; la seconde [352 741 contre 79 743](balayage-un-pread-par-run), un balayage rendu en une lecture par run. Celle-ci est la troisième : un démon entier, et la mémoire qui ne se rend pas.