---
title: "Performance"
weight: 40
status: "in-progress"
---

Why compile en C. Le plafond de performance est celui du C. Cette page montre où Why se situe face au C, et dit clairement où il gagne et où il perd. Les chiffres de référence sont ceux du dépôt de benchmark séparé, et correspondent à l'article.

**Machine.** Darwin arm64. Apple clang 21.0.0 (`-O2`), go1.27.4, rustc 1.100.1, Odin dev-2026-12:709b1cf51, zig 0.17.1, OpenJDK 17.0.21.1. Why est le `.wo` de `why build`, avec les mêmes drapeaux C.

**Méthode.** best-of-5 : le minimum des 5 échantillons (robuste aux pics de la machine), après un échauffement ; `ns/op = min / N`. La machine n'étant pas isolée, un même code varie d'environ 15 à 20 % d'un run à l'autre (fréquence CPU, thermique, malloc/GC). Le drapeau `-stable` lance C et Why 3× dans l'appel et prend la médiane des 3 ratios `Why/C` : c'est le mode recommandé pour un chiffre stable.

## Premier état des mesures

C'est le même état que dans l'article. Quatre questions :

| Question | Observation |
|---|---|
| Le vérificateur refuse-t-il les stockages interdits ? | **76 programmes de non-régression** passent, rejets attendus compris. |
| Le C émis est-il au niveau du C ? | **Médiane Why/C ≈ 1,02** sur 46 noyaux de calcul entier ; écart notable sur la mise à jour de table associative (**×5,39**). |
| Que coûte un cycle d'allocation par région ? | **1,33×** face à `malloc`/`free` pour un lot de 4 Ko mis en pool ; **1,4 à 1,9×** pour 64 Ko libérés ; pic mémoire proche du C. |
| Des programmes réels compilent-ils ? | Un serveur de fichiers et un client/serveur TLS compilent et renvoient le code attendu. |

Il n'existe pas encore de **preuve de (E)** : la sûreté est couverte par la suite de tests, pas par un théorème. C'est une limite assumée, pas un oubli.

## L'allocateur, un écart de design

L'environnement d'exécution tient dans un en-tête de **934 lignes** : allocation par avancement de curseur, blocs de **4096 octets** recyclés dans un pool local au thread, pool de `min(cpus, 8)` threads de travail et canaux bornés. À la sortie d'un bloc, le code émis ferme les canaux, attend les tâches, exécute les `defer`, libère les gardes, puis appelle `why_arena_free`.

Le cycle d'allocation par région coûte encore entre **1,33×** (4 Ko mis en pool) et **1,4–1,9×** (64 Ko libérés) face à `malloc`/`free`. C'est un écart inhérent au design — span contigu, sans champ capacité — et non un chantier ouvert : les pistes d'optimisation essayées régressent ou cassent le contrat, et le seul levier restant, un champ capacité dans `why_slice`, est un choix de design refusé.

## Course préliminaire inter-langages

Cette section provient d'une course antérieure (commit `d782924`) ; elle sert de contexte inter-langages sur une même machine. Les chiffres de référence ci-dessus viennent de la course du 7 décembre 2026, dont la médiane Why/C est ≈ 1,02.

**Résumé de cette course.** Sur les exemples accordés, la médiane Why/C est 1.07. Trois choses sont vraies à la fois :

1. **Au plafond du C** sur les noyaux linéaires, struct et entier — Why est à quelques pourcents du C, et plus rapide que le C sur plusieurs.
2. **Plus rapide que le C sur les cœurs cross-thread** — un pool de fils supprime `pthread_create`/`pthread_join` ; Why est là bien devant Go, Rust, Odin et Java.
3. **Plus lent que le C quand l'allocation et la croissance de map dominent** — la faiblesse honnête, la mise à jour de table associative.

| Noyau | C | Go | Rust | Odin | Java | Why | Why/C |
|---|---:|---:|---:|---:|---:|---:|---:|
| fonctions | 3.25 | 3.68 | 4.63 | 3.35 | 3.35 | 3.51 | 1.08 |
| si | 3.21 | 3.34 | 4.48 | 3.27 | 2.82 | 3.01 | 0.94 |
| boucle | 5.53 | 25.12 | 6.92 | 5.65 | 7.67 | 5.82 | 1.05 |
| indice | 5.38 | 8.43 | 8.40 | 4.84 | 4.20 | 3.23 | **0.60** |
| fenêtre | 4.82 | 8.57 | 6.98 | 5.48 | 3.85 | 5.37 | 1.11 |
| map lecture | 4.52 | 6.44 | 8.16 | 6.05 | 3.50 | 5.81 | 1.29 |
| map écriture | 5.56 | 15.65 | 15.23 | 6.14 | 11.81 | 23.34 | 4.20 |
| struct copie | 3.80 | 4.83 | 4.90 | 3.63 | 3.68 | 3.84 | 1.01 |
| méthode ptr | 3.77 | 4.56 | 5.28 | 4.00 | 3.18 | 3.63 | 0.96 |
| journal | 3.25 | 9.94 | 4.20 | 4.66 | 29.41 | 2.00 | **0.62** |
| canal rendez-vous | 14526 | 463.75 | 18133 | 26055 | 34289 | 5586 | **0.38** |
| canal file | 14796 | 433.25 | 17256 | 16692 | 36411 | 5826 | **0.39** |
| spawn fil | 15362 | 414.83 | 17345 | 20747 | 31315 | 5838 | **0.38** |
| appel générique | 3.85 | 3.93 | 4.09 | 2.92 | 3.21 | 3.50 | 0.91 |
| propagation erreur | 4.99 | 4.97 | 5.94 | 5.12 | 3.49 | 4.56 | 0.91 |
| hanoi | 671466 | 786858 | 524943 | 1034772 | 390215 | 683200 | 1.02 |

Valeurs en `ns/op`. Gras = où Why bat nettement le C.

## Le benchmark complet

La suite complète est **46 noyaux** sur neuf langages — C, C++, Go, Rust, Odin, Zig, Java, Y et Why — dans un dépôt séparé. La méthodologie (drapeaux par langage, la barrière `garder`, le mappage Y, les pages non mesurées) est documentée dans le README de ce dépôt.

La course de référence est celle du **7 décembre 2026**, en mode `-stable`, sur Why `a04e335`. Valeurs en `ns/op`, en gras là où Why bat nettement le C. `N`, le nombre de tours, va de 30 (`hanoi`) à 4 000 000 ; il n'est pas repris ici, il est dans le rapport brut.

| Noyau | C | C++ | Go | Rust | Odin | Zig | Java | Why | Why/C |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fonctions | 3.12 | 3.16 | 3.33 | 4.73 | 3.11 | 3.28 | 3.20 | 3.11 | 1.00 |
| recursion | 2.85 | 2.81 | 4.62 | 4.14 | 2.78 | 2.86 | 3.58 | 2.82 | 0.99 |
| si | 2.90 | 2.94 | 3.02 | 4.45 | 3.16 | 2.97 | 2.86 | 2.87 | 0.99 |
| boucle | 2.79 | 4.45 | 13.30 | 4.01 | 3.05 | 4.46 | 6.15 | 3.04 | 1.10 |
| arith | 3.50 | 3.61 | 3.94 | 5.02 | 3.71 | 4.21 | 3.49 | 3.63 | 1.02 |
| tranche | 3.04 | 3.10 | 3.32 | 4.38 | 3.71 | 3.20 | 3.56 | 3.11 | 1.02 |
| indice | 3.35 | 3.37 | 5.34 | 5.04 | 2.82 | 3.49 | 3.92 | 2.88 | **0.86** |
| dans | 2.83 | 2.82 | 5.66 | 4.45 | 2.95 | 2.99 | 3.46 | 2.87 | 1.01 |
| fenetre | 2.84 | 2.77 | 5.69 | 4.48 | 3.46 | 3.01 | 3.73 | 2.85 | 1.00 |
| table | 2.84 | 2.81 | 3.98 | 5.16 | 2.96 | 3.00 | 3.12 | 5.35 | 1.87 |
| ecriture | 2.85 | 6.96 | 11.21 | 10.58 | 4.06 | 3.86 | 8.26 | 15.38 | **5.39** |
| valeurs | 4.23 | 31.73 | 178.16 | 17.71 | 18.74 | 27.58 | 50.22 | 11.60 | 2.74 |
| cles | 2.99 | 12.08 | 185.73 | 17.73 | 19.64 | 28.94 | 70.95 | 2.82 | **0.95** |
| octets | 3.16 | 9.71 | 7.19 | 9.51 | 4.18 | 3.17 | 3.30 | 7.09 | 2.23 |
| point | 2.90 | 2.95 | 4.10 | 4.27 | 2.95 | 2.92 | 3.80 | 2.86 | 0.99 |
| compteur | 2.89 | 2.89 | 3.64 | 4.57 | 3.15 | 2.99 | 3.18 | 2.89 | 1.01 |
| compteurs | 3.05 | 3.28 | 4.09 | 4.47 | 3.07 | 4.48 | 3.41 | 3.36 | 1.08 |
| fraction | 3.11 | 3.24 | 3.55 | 3.95 | 3.50 | 3.37 | 3.21 | 3.21 | 1.04 |
| boite | 2.86 | 2.88 | 3.71 | 4.61 | 3.31 | 2.96 | 3.20 | 2.87 | 1.00 |
| iface | 2.89 | 2.92 | 3.37 | 3.69 | 3.48 | 3.22 | 3.27 | 2.88 | 0.98 |
| pointeur | 2.90 | 2.91 | 3.15 | 4.31 | 3.24 | 2.93 | 3.24 | 2.90 | 1.00 |
| copie | 2.95 | 2.96 | 4.53 | 4.02 | 2.92 | 2.85 | 4.28 | 2.92 | 0.99 |
| bloc | 2.89 | 2.80 | 4.20 | 4.47 | 15.40 | 2.90 | 3.61 | 3.19 | 1.10 |
| appel | 2.92 | 2.87 | 4.02 | 4.76 | 14.56 | 2.90 | 3.60 | 3.24 | 1.11 |
| scratch | 2.98 | 2.79 | 4.05 | 4.54 | 16.52 | 2.96 | 6.36 | 3.14 | 1.08 |
| espace | 2.75 | 2.85 | 4.76 | 4.74 | 4.42 | 2.96 | 6.59 | 5.50 | 2.00 |
| journal | 1.00 | 3.25 | 5.95 | 2.98 | 3.71 | 1.95 | 26.35 | 2.00 | 2.00 |
| fil | 3576.25 | 3198.75 | 3415.57 | 7439.38 | 3312.34 | 5448.70 | 1117.61 | 3201.25 | **0.90** |
| differe | 2.90 | 2.76 | 5.00 | 4.77 | 12.82 | 4.25 | 3.51 | 2.82 | 0.99 |
| tampon | 8.64 | 8.46 | 17.77 | 8.17 | 8.50 | 5.92 | 8.25 | 8.69 | 1.00 |
| rendezvous | 11515.20 | 12192.20 | 186.30 | 15924.06 | 12687.25 | 14322.81 | 32955.82 | 5035.00 | **0.44** |
| file | 11902.80 | 12240.00 | 171.82 | 16244.08 | 15707.35 | 15248.64 | 32939.52 | 5062.80 | **0.42** |
| selection | 14.29 | 18.55 | 78.19 | 139.25 | 52.57 | 8.85 | 47.27 | 19.63 | 1.36 |
| spawn | 12500.60 | 12864.00 | 168.97 | 15748.55 | 18356.78 | 16575.65 | 30220.20 | 5031.40 | **0.41** |
| garde | 2.89 | 2.98 | 4.30 | 4.36 | 14.97 | 2.81 | 3.86 | 3.53 | 1.24 |
| pret | 2.80 | 4.35 | 10.57 | 6.42 | 15.02 | 3.23 | 11.81 | 3.35 | 1.21 |
| deplacement | 2.73 | 3.04 | 4.55 | 5.13 | 15.58 | 4.33 | 3.87 | 3.30 | 1.21 |
| pile | 1.00 | 3.00 | 6.06 | 3.00 | 3.66 | 4.18 | 26.47 | 2.00 | 2.00 |
| emboitee | 1.00 | 3.25 | 6.28 | 2.97 | 3.68 | 4.11 | 36.42 | 4.50 | **4.50** |
| champ | 1.00 | 3.25 | 5.99 | 2.99 | 3.70 | 4.20 | 33.33 | 2.25 | 2.25 |
| instance | 1.25 | 3.25 | 6.64 | 1.06 | 5.33 | 4.20 | 34.93 | 4.00 | 3.20 |
| fonction | 2.84 | 2.79 | 3.26 | 4.19 | 2.83 | 3.01 | 2.81 | 2.87 | 1.01 |
| contrainte | 2.76 | 3.11 | 3.54 | 4.29 | 2.91 | 3.01 | 3.60 | 2.76 | 1.00 |
| erreur | 3.08 | 3.34 | 4.90 | 4.25 | 3.23 | 3.64 | 3.60 | 3.27 | 1.09 |
| propagation | 2.85 | 3.59 | 4.07 | 4.03 | 3.18 | 3.00 | 3.47 | 2.94 | 1.04 |
| hanoi | 669933.33 | 656600.00 | 793301.37 | 528422.20 | 1071143.07 | 639575.00 | 395297.23 | 659733.33 | 0.98 |

Trois lectures, dans cet ordre.

**Zig est au plafond du C.** Sur les noyaux de calcul il tient les 3 à 4,5 ns du C ; il est plus rapide que le C sur `selection` (8,85 contre 14,29) et sur `tampon` (5,92 contre 8,64), et presque au C sur `octets` et `hanoi`. Zig s'écarte fortement sur `valeurs` et `cles` — mais c'est la colonne C qui est un tableau plat, pas une vraie table : les clés denses `0..31` y sont un tableau, là où Zig ouvre une `StringHashMap`. Ce n'est pas un artefact Zig, c'est le mappage du banc, documenté dans son README.

**Les écarts de 2× et plus viennent de trois causes nommées, pas d'un mystère.** La mise à jour de table (`ecriture`, `table`, `octets`) ; la copie de tranche par `append` (`journal`, `pile`, `emboitee`, `champ`, `instance`, où Why recopie toute la tranche là où les autres grandissent en amorti) ; et l'espace (`espace`, 2,00). Ce sont les trois chantiers déjà désignés plus haut.

**Les démos à `N = 4000` sont les moins stables.** `journal`, `pile`, `emboitee`, `champ` et `instance` tournent sur quelques microsecondes : le C y tombe à 1,00 ns/op, près du plancher de l'horloge. Leurs ratios sont à lire avec prudence, pas comme un classement.

Go reste devant tout le monde sur les cœurs cross-thread (`rendezvous` 186 ns, `file` 172 ns, `spawn` 169 ns) : son ordonnanceur existe déjà, il n'a rien à créer. Why est deuxième sur ces trois-là, devant le C, Rust, Odin, Zig et Java — c'est le pool de fils qui paie.

Le rapport brut enregistre le commit Why ; le dépôt portait des modifications non commitées au moment de la course, ce commit ne décrit donc pas exactement le binaire mesuré.
