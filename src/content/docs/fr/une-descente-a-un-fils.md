---
title: "73,5 millisecondes contre 100,5 : le port de nmcd en Why, et le fan-out qu'on n'a pas pris"
weight: 64
status: "published"
description: "Le démon nmcd en Why face au Go dont il est tiré, sur une seule pièce : la descente d'un arbre de 40 201 entrées. Soixante-treize millisecondes contre cent-cinq, et le fan-out qu'on a mesuré avant de ne pas faire."
---

# 73,5 millisecondes contre 100,5 : le port de nmcd en Why, et le fan-out qu'on n'a pas pris

*Le démon `nmcd` de mediacataloger, porté en Why, descend un arbre de 40 201 entrées à 73,5 ms la passe, contre 100,5 ms pour le Go dont il est tiré et 71,5 ms pour un C écrit à la main. L'écart est tout entier dans le temps utilisateur, un facteur 5,2. Et la descente du Go d'origine est sérielle : huit ouvriers déclarés, un seul job. On a mesuré le fan-out avant de décider de ne pas le faire.*

## Ce qu'on a mesuré

Le grand rapport du port est [ailleur](nmcd-why-go) ; il pose le démon et ses requêtes. Cet article ne regarde qu'une pièce : la descente d'un arbre de dossiers, `marcheur.Marcher` dans `nmcd-why`, contre le `walk` de mediacataloger et contre un C de soixante lignes fait pour l'occasion.

L'arbre est plat et large : 201 dossiers, 40 000 fichiers de 512 octets, 156 Mo, tous les sous-dossiers à la profondeur 1 — 40 201 entrées par passe. La machine est un Apple M4 Max, seize cœurs, macOS 27.3. Chaque côté enchaîne vingt passes sur le même arbre. Why n'a pas de sortie, donc `/usr/bin/time` est posé sur le binaire entier et le mur vient de là.

| | mural | par passe | µs par entrée | `user` | `sys` | pic RSS |
|---|---:|---:|---:|---:|---:|---:|
| Why | 1,47 s | 73,5 ms | 1,83 | 0,12 | 1,34 | 8,2 Mo |
| Go | 2,01 s | 100,5 ms | 2,50 | 0,63 | 1,45 | 22,5 Mo |
| C | 1,43 s | 71,5 ms | 1,78 | 0,09 | 1,30 | 1,6 Mo |

Trois lancements chacun, les trois côtés alternés dans le même état de machine, médianes retenues. Le ratio Go sur Why est de 1,37 ; Why est à 3 % du C.

Le temps noyau est le même des deux côtés — 67 ms par passe contre 72,5. Tout l'écart est dans le temps utilisateur : 6 ms contre 31,5, un facteur 5,2. C'est là que se lit la différence de méthode. Why descend sur une arène : un bloc alloué une fois, une file d'attente de chemins, la libération d'un `why_arena_free`. Le Go alloue un `[]string` par listing lu par lots de 512 noms (`walk/job.go`), un `filepath.Join` par nom, et garde un `*fileStat` boxes par fichier dans une `map[string]os.FileInfo`. Le pic de mémoire suit : 8,2 Mo contre 22,5, un facteur 2,7, pour le même décompte d'entrées.

## Huit ouvriers déclarés, un seul job

Le Go d'origine n'est pas ce que son nom laisse croire. `scheduler/scheduler.go:15` tend `defaultWorkerCount = 8`, mais `walk/job.go:47` boucle sur la liste de chemins du job, et `walk/job.go:161` met les deux cents sous-dossiers dans **un seul** job. La descente est sérielle par construction.

On a vérifié plutôt que déduit. Une sonde pause d'une milliseconde dans `CreateDirectory`, dernier geste d'un dossier, sous `GOMAXPROCS` à 1, 4, 8 puis 16 : deux-cent-un rappels, **un maximum en vol de un ou deux**, mural constant entre 0,57 et 0,62 s. Les jobs de marche ne se chevauchent pas.

La comparaison est donc sériel contre sériel, et le port Why est plus lent que l'idée qu'on s'en faisait : il rend la même sérialité avec un sixième du temps utilisateur et un tiers de la mémoire. Le C écrit à la main, lui, ne fait pas mieux que Why — soixante-deux ans de pratique d'un syscall n'achète pas 3 % sur `opendir`/`readdir`/`lstat`.

## Le fan-out qu'on n'a pas pris

Un fan-out tenable existe : après avoir copié les noms hors de la zone, une vague d'ouvriers reçoit un chemin déjà assemblé et rend le type et la taille sur un canal d'entiers. On a mesuré le plafond avant de le construire. Deux formes en C, seize ouvriers au maximum, vingt passes :

| ouvriers | tas partagé sous verrou | tranches disjointes | `sys` (tranches) |
|---|---:|---:|---:|
| 1 | 1,40 s | 1,41 s | 1,31 s |
| 4 | 1,50 s | **0,56 s** | 1,97 s |
| 8 | 1,45 s | 0,72 s | 5,16 s |
| 16 | **0,67 s** | 0,93 s | 12,73 s |

Le meilleur cas est 2,5× à quatre ouvriers, tranches disjointes : la passe tombe de 70,5 ms à 28 ms. Quarante-deux millisecondes gagnées sur soixante-treize. Le prix : le temps noyau monte de 50 % à quatre ouvriers, près de quatre fois à huit, dix à seize. La descente est un enchaînement de `lstat`, donc paralléliser ne crée pas de capacité, il la répartit — et le noyau passe son temps à arbitrer. Les deux formes atteignent le même plancher, 0,56 et 0,67 s ; au-delà de quatre, elles se dégradent.

Côté Why le prix serait plus cher que le gain. Trois globals restent à synchoniser : `zoneMarche`, un seul tampon réemployé à chaque dossier jusqu'à seize mégaoctets ; `g_chemins` et `g_chemin_i`, la pile de chemins ; et l'arène elle-même, dont `why_alloc` et `append` ne sont sûrs que sur le fil qui possède le bloc. S'y ajoute que le corps d'une boucle Why n'attend pas ses fils : l'attente se fait dans une fonction à accolade, pas dans le `for` de `Marcher`. Quarante-deux millisecondes pour trois structures à verrouiller et une file de canaux. On ne l'a pas fait.

## Ce que ça change en usage

Soixante-treize millisecondes, c'est un scan de 40 000 fichiers. Le TUI peint déjà sa propre ligne : « scan : 33 dossiers, 150 fichiers en 3,69 ms - 8936 dossiers/s, 40616 fichiers/s » (`nmcd-why/ECARTS.md:1627`). À l'échelle où le démon tourne, la descente est de l'ordre de la milliseconde, et le fan-out n'a rien à y prendre : il gagnerait une fraction du temps déjà invisible.

Les deux murs qui restent sont ailleurs. Le premier est la rétention : la régression des deux points donne environ 25 µs par dossier et 3,5 µs par fichier, et le CPU colle au temps mural — le mur est la rétention d'environ 16 à 18 Ko par dossier, pas la donnée (`ECARTS.md:1651`). Le second est `Boucle`, qui sert une connexion à la fois. Ces deux chantiers ne sont pas chiffrés ici ; aucun des deux ne se règle par un fil de plus dans la descente.

## Ce que la mesure n'est pas

Le banc Go appelle le vrai `walk` de mediacataloger avec `hash = false` et un rappel qui ne fait rien : il mesure la descente seule, sans hachage ni écriture au catalogue. Le banc Why mesure `marcheur.Marcher` seul. Aucun des deux ne mesure un scan complet sur un média réel, et la répartition entre la descente et l'écriture au catalogue n'est mesurée nulle part. Le fan-out du banc C n'est pas celui du démon : le dépôt Go n'a pas de hachage parallèle tant que le job de hachage n'existe pas, et il n'existe pas ici.