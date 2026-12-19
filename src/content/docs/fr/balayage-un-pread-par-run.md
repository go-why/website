---
title: "352 741 contre 79 743 nanosecondes : un balayage de plage en Why, une lecture par run, et la mesure complète des deux moteurs"
weight: 54
status: "published"
description: "Un balayage de plage rendu en une lecture par run, et la mesure complète des deux moteurs — Why et Rust — avec la méthode qui la rend reproductible."
---

# 352 741 contre 79 743 nanosecondes : un balayage de plage en Why, une lecture par run, et la mesure complète des deux moteurs

*Le balayage du port Why rendait 1 111 clés en 352 741 nanosecondes — 317 par clé, alors qu'une lecture seule en coûte 447. La cause n'était pas le disque : c'était une lecture par clé. Rendu en une lecture par run, le même balayage tient 79 743 nanosecondes. Cet article porte la mesure complète des deux moteurs, Why et Rust, et la méthode qui la rend reproductible.*

Cet article prolonge [534 nanosecondes contre 513](moteur-cle-valeur-why-rust), qui racontait l'horloge qui mentait. Les chiffres d'ici sont ceux d'une session plus récente, avec une phase de plus et un correctif de plus ; ceux de l'article frère et ceux-ci ne se relisent pas les uns contre les autres.

## Le nombre qui disait que le balayage allait mal

La première mesure du balayage, dans la configuration dalle, rendait `ops_s=2834` et `moy=352741` : 352 741 nanosecondes pour un balayage, 19 runs sur la dalle.

Un balayage porte 1 111 clés. Un préfixe de deux chiffres sur un espace de 100 000 entiers non paddés couvre « 12 », « 120..129 », « 1200..1299 » et « 12000..12999 », soit 1 + 10 + 100 + 1 000 clés.

352 741 divisé par 1 111, c'est **317 nanosecondes par clé**.

Un balayage de 1 111 clés en dalle, et le même en mémoire vive : 8 744 nanosecondes. Le rapport des deux est **40**. Une lecture seule d'une clé en dalle, mesurée par la phase C de la même session, coûte 447 nanosecondes.

317 par clé, c'est **moins** que les 447 d'une lecture seule complète. Un balayage qui coûte moins cher par clé qu'une lecture seule ne fait pas 1 111 lectures complètes. Il fait quelque chose de moins cher par clé — et 1 111 fois ce quelque chose.

## Trois chiffres qui nomment la cause

`Moteur.Plage` fusionne k sources : la mémoire vive et les runs, du plus récent au plus vieux. À chaque pas, elle prend le minimum des têtes, rend l'entrée, puis avance les têtes qui portent cette clé.

Le bug n'était pas dans la fusion. Il était dans ce que « avancer une tête » coûtait. La tête d'un run est un indice ; la valeur qui lui correspond vit sur la dalle. Le code appelait `Run.Charge` — un `Pread` — **une fois par clé rendue**.

Les trois chiffres qui le prouvent, tous de la session qui précède le correctif :

| ce qu'on divise | par | résultat | ce que ça dit |
|---|---:|---:|---|
| 352 741 ns (balayage dalle) | 1 111 clés | **317 ns/clé** | moins qu'une lecture seule (447 ns) |
| 8 744 ns (balayage vive) | 1 111 clés | **7,9 ns/clé** | en mémoire vive, la clé est un indice dans une tranche |
| balayage dalle ÷ balayage vive | | **40** | alors qu'une lecture seule coûte 447 ns |

En mémoire vive, `Charge` ne touche pas le disque : la valeur est déjà dans la tranche. Le coût par clé s'effondre à 7,9 ns. Sur la dalle, chaque clé paie un `Pread`. Le facteur 40 entre les deux configurations est le facteur du disque — et il ne peut être que ça, parce qu'aucune autre partie du chemin ne change de nature entre les deux.

Le nombre de `Pread` d'un balayage était donc un par clé rendue. Il doit être un par run par sous-plage : quatre sous-plages par balayage, chacune bissectant ses bornes et portant sa plage d'une lecture.

## L'invariant qui ouvre la correction

Un run est écrit d'une seule passe. `Batir.Pose` colle les valeurs **dans l'ordre des clés** : la i-ème valeur commence là où finit la (i-1)-ième. D'où l'invariant :

```
off[i+1] - off[i] == lon[i]
```

Une plage contiguë d'indices est donc une plage contiguë d'octets sur le disque. Un balayage qui traverse un run n'a pas besoin d'un `Pread` par clé : il a besoin d'un `Pread` par run, de la longueur de la plage traversée.

Deux méthodes dans `sstable/sstable.wc` :

```
// Longueur : le nombre d'octets que les entrées [bas, haut) occupent sur le
// disque. Les valeurs d'un run sont collées dans l'ordre des clés : une plage
// contiguë de clés occupe une plage contiguë d'octets, et tout ce que le
// balayage doit lire tient dans une seule lecture.
func (me *Run) Longueur(bas int, haut int) int {
  if bas < 0 || haut > me.n || haut <= bas {
    return 0
  }
  return me.off[haut-1] + me.lon[haut-1] - me.off[bas]
}

// Porter : copie les valeurs des entrées [bas, haut) au début de buf, d'un seul
// Pread. C'est ce dont un balayage se sert : rendre m clés coûte une lecture par
// run, pas m lectures.
func (me *Run) Porter(buf []u8, bas int, haut int) error {
  lon := me.Longueur(bas, haut)
  if lon == 0 {
    return nil
  }
  if len(buf) < lon {
    return error("court")
  }
  k := me.f.Pread(buf[0:lon], me.off[bas]) or return
  if k != lon {
    return error("court")
  }
  return nil
}
```

Et la borne gauche d'un balayage, `Run.Indice` — une bissection sans le test d'égalité que fait `Run.Place`. `Place` répond « cette clé est-elle ici », `Indice` répond « à partir de quel indice cette clé et les suivantes ». Un balayage a besoin du second.

`Moteur.Plage` se réécrit en deux passes. La première calcule, pour chaque run, ses deux bornes et la longueur de sa plage, et sombse tout dans `place`. La seconde alloue **un seul tampon** de `place` octets dans l'arène et le remplit d'un `Pread` par run :

```
  place := 0
  i := 1
  for i < ns {
    q := me.runs[me.ns - i]
    j := q.Indice(lo)
    cur[i] = j
    borne[i] = q.Indice(hi + 1)
    poid[i] = q.Longueur(j, borne[i])
    place = place + poid[i]
    i = i + 1
  }
  tout := a.make([]u8, place)
```

Le rendu d'une entrée est une fenêtre de `tout`, pas une lecture :

```
charge := tout[debut[src]+decal[src] : debut[src]+decal[src]+q.Longue(cur[src])]
```

`debut[src]` place la plage du run dans `tout` ; `decal[src]` place la tête courante dans cette plage. Le résultat vaut au plus `hi - lo + 1` entrées, parce qu'une clé ne peut vivre qu'une fois dans le rendu : la fusion écarte les doublons.

## Le trade-off, nommé

On porte toute la plage du run, y compris les valeurs qu'un run plus récent écrase. C'est une **surlecture**.

Un run de 1 111 entrées dont la moitié est écrasée par un run plus récent paie 1 111 valeurs lues, pas 555. Le prix est proportionnel aux surlectures, pas aux clés rendues. Il est assumé, il est écrit dans `ECARTS.md` §I, et il est la contrepartie exacte du « une lecture par run » : la façon de savoir où s'arrêter sans lire serait de lire.

Le cas où la surlecture est la plus lourde — un runrecent qui écrase beaucoup — est aussi le cas où le balayage gagne le plus, parce que c'est là que le nombre de `Pread` évités est le plus grand.

## L'épreuve a mordu sur une régression du jour

Pendant la réécriture, un bug est entré et l'épreuve l'a attrapé le jour même.

La boucle d'avancement avancait `decal[k]` pour la tête **gagnante** seulement. Or une clé peut vivre dans deux sources : la plus récente gagne le rendu, mais **toutes** les têtes qui portent cette clé avancent ensemble. Si `decal[k]` ne bouge que pour la gagnante, la tête perdante garde un décalage qui ne correspond plus à sa position courante, et les clés suivantes de ce run sont lues décalées.

Le correctif est dans la boucle d'avancement : `decal[k]` suit chaque tête, gagnante ou non.

```
          if c == mini {
            if k == 0 {
              cur[k] = cur[k] + 1
              fini[k] = cur[k] >= len(tt)
            } else {
              q := me.runs[me.ns - k]
              decal[k] = decal[k] + q.Longue(cur[k])
              cur[k] = cur[k] + 1
```

C'est la meilleure preuve de la valeur de l'épreuve que cet exercice ait donnée. Le correctif de performance et le bug étaient dans le même fichier, écrits dans la même session, et c'est un cas de test ajouté le même jour qui a rendu le bug. Sans ce cas, la régression aurait tenu : le balayage rend le bon **nombre** de clés dans le cas qui existait déjà, avec des valeurs décalées.

## La mesure complète

Deux configurations, quatre phases, deux moteurs. `TOURS=3 ./comparer.sh`, médianes de trois lancements.

**Débit, opérations par seconde.** La phase F se compte en **balayages**, pas en entrées : une opération est un balayage entier.

| configuration | phase | Why | Rust | Why / Rust |
|---|---|---:|---:|---:|
| dalle | mise en service | 592 210 | 36 050 | **16,43×** |
| dalle | C — lectures | 2 199 114 | 128 373 | **17,13×** |
| dalle | A — mix 50/50 | 481 522 | 50 684 | **9,50×** |
| dalle | F — balayages | 12 536 | 577 | **21,73×** |
| vive | mise en service | 642 743 | 39 769 | **16,16×** |
| vive | C — lectures | 15 720 541 | 3 262 310 | **4,82×** |
| vive | A — mix 50/50 | 1 159 970 | 83 904 | **13,82×** |
| vive | F — balayages | 122 705 | 3 571 | **34,36×** |

**Latence, en nanosecondes.** La latence de F porte le balayage entier : les quatre plages d'un même préfixe se rendent dans une seule mesure.

| configuration | phase | rang | Why | Rust | Rust / Why |
|---|---|---|---:|---:|---:|
| dalle | C | moyenne | 442 | 7 754 | **17,54×** |
| dalle | C | p50 | 448 | 7 744 | 17,29× |
| dalle | C | p95 | 576 | 8 512 | 14,78× |
| dalle | C | p99 | 704 | 12 288 | 17,45× |
| dalle | A | moyenne | 2 060 | 19 686 | **9,56×** |
| dalle | A | p50 | 1 344 | 20 928 | 15,57× |
| dalle | A | p95 | 6 080 | 28 864 | 4,75× |
| dalle | A | p99 | 8 128 | 36 544 | 4,50× |
| dalle | F | moyenne | 79 743 | 1 732 699 | **21,73×** |
| dalle | F | p50 | 79 296 | 1 723 520 | 21,74× |
| dalle | F | p95 | 88 000 | 1 843 904 | 20,95× |
| dalle | F | p99 | 92 544 | 1 875 520 | 20,27× |
| vive | C | moyenne | 53 | 282 | 5,32× |
| vive | C | p50 | 0 | 192 | — |
| vive | C | p95 | 64 | 384 | 6,00× |
| vive | C | p99 | 64 | 512 | 8,00× |
| vive | A | moyenne | 849 | 11 878 | 13,99× |
| vive | A | p50 | 1 280 | 19 712 | 15,40× |
| vive | A | p95 | 1 664 | 25 920 | 15,58× |
| vive | A | p99 | 3 456 | 30 208 | 8,74× |
| vive | F | moyenne | 8 133 | 279 961 | **34,42×** |
| vive | F | p50 | 7 744 | 278 656 | 35,98× |
| vive | F | p95 | 10 688 | 311 360 | 29,13× |
| vive | F | p99 | 13 632 | 321 536 | 23,59× |

Le `p50 = 0` de la configuration vive, phase C, n'est pas une panne : c'est le plancher de l'histogramme. L'opération tient dans la case de 64 ns, la mesure rend la borne basse de la case. Le chiffre qui survit à cette borne est la moyenne — elle est sans biais — et le débit, qui vient d'une seule lecture d'horloge autour de la boucle entière.

**Ce que le correctif a changé.** Même charge, même machine, même harnais ; la colonne « avant » vient de la session qui précède le correctif, la colonne « après » de celle qui le suit :

| | avant | après | gain |
|---|---:|---:|---:|
| latence F, dalle, moyenne | 352 741 ns | 79 743 ns | **4,42×** |
| débit F, dalle | 2 834 ops/s | 12 536 ops/s | **4,42×** |
| nanosecondes par clé, dalle | 317 | 71,8 | 4,42× |
| rapport Why / Rust sur F, dalle | 4,99× | 21,73× | — |

Le gain est le même sur la latence et sur le débit, ce qui dit que le travail mesuré est bien le même travail : on a retiré des lectures, pas accéléré autre chose.

Il reste un facteur **9,8** entre le balayage en dalle (71,8 ns par clé) et le balayage en mémoire vive (7,3 ns par clé). Ce facteur n'a pas été décomposé : les candidates sont les `Pread` restants — un par run par sous-plage — et les bissections de borne qui les précèdent. Le disque n'est plus le maître d'œuvre du balayage, mais il n'a pas disparu.

**Disque écrit.**

| configuration | phase | runs Why | runs Rust | octets Why | octets Rust |
|---|---|---:|---:|---:|---:|
| dalle | C | 9 | 10 | 10 509 323 | 3 214 291 |
| dalle | A | 19 | 20 | 22 188 734 | 6 587 855 |
| dalle | F | 19 | 20 | 22 188 734 | 6 587 855 |
| vive | C, A, F | 0 | 0 | 0 | 0 |

Le nombre de runs est le garde-fou de l'alignement : les deux moteurs vident leur mémoire vive au même endroit, après environ 10 000 entrées. Neuf contre dix sur C, dix-neuf contre vingt sur A — l'écart d'une unité vient du dernier run entamé, pas d'un vidage qui tomberait ailleurs.

L'écart d'octets est de 3,3. Il vient de la compression des blocs du moteur Rust, pas d'un format plus sobre : `SSTable::write_entries` écrit `SST_COMPRESSED_MAGIC` et compresse chaque bloc avec `snap` sans condition (`crates/f4kvs-lsm/src/storage/sstable.rs:58`, `:81`, `:614`). Le port n'a pas de compression. À runs égaux, le Rust écrit trois fois moins d'octets et les lit plus lentement.

**Processus et binaires.**

| | Why | Rust | rapport |
|---|---:|---:|---:|
| temps réel, dalle | 0,91 s | 12,95 s | 14,2× |
| — dont utilisateur | 0,44 s | 8,12 s | |
| — dont système | 0,45 s | 4,29 s | |
| temps réel, vive | 0,38 s | 5,98 s | 15,7× |
| binaire | 113 792 o | 2 055 088 o | **18,06×** |
| binaire strippé | 102 440 o | — | 20,06× |

Des deux côtés, `user + sys` tient à peu près le temps réel — 0,44 + 0,45 = 0,89 pour 0,91 de réel côté Why, 8,12 + 4,29 = 12,41 pour 12,95 côté Rust. Les deux processus travaillent sur un fil et ne se cachent rien. La moitié du temps du port est du système : c'est le `Pread` et l'écriture des runs.

## La méthode, en détail

Ce qui suit est ce qu'il faut pour que le chiffre se repasse.

**La charge.** 100 000 clés, valeurs de 100 octets, mémoire vive de 10 000 clés. 20 000 opérations d'échauffement, puis 200 000 mesurées. Pour F : 200 balayages jetés, puis 2 000 mesurés. Générateur MINSTD (`s = 16 807 s mod 2^31 − 1`), graine **12 345**, la même des deux côtés. Les deux harnais portent les mêmes nombres dans le même ordre.

**Les deux configurations** se commandent par l'environnement, chaque moteur sous son nom : `PLAFOND_CLES` côté Why parce que sa mémoire vive se compte en clés, `MEM_TAILLE` côté Rust parce que la sienne se compte en octets. Un nombre au-dessus de l'espace des clés tient tout en mémoire : aucun run ne naît, `disque=0`, et la lecture ne touche plus la dalle.

**La phase F.** Un préfixe de deux chiffres tiré du même MINSTD. Les clés sont des entiers non paddés des deux côtés, donc un préfixe n'est pas une plage contiguë : il couvre, pour chaque nombre de chiffres `d` de 2 à 5, la plage des `d` chiffres qui commencent par ce préfixe. Le préfixe « 12 » vaut « 12 », « 120..129 », « 1200..1299 » et « 12000..12999 ». Côté Why, quatre appels à `Moteur.Plage` ; côté Rust, un `try_prefix_scan_foreach_sync` (`crates/f4kvs-lsm/src/core/engine.rs:725`). **Les deux comptent des entrées, pas des octets** : c'est le nombre de clés rendues qui dit si les deux balayages portent la même plage. Sans ce décompte, un écart de débit ne se lit pas — on ne saurait pas si les deux moteurs font le même travail.

**L'horloge.** `clock_gettime_nsec_np(CLOCK_UPTIME_RAW)` des deux côtés, pas de 41,667 ns. Le choix vient de l'article précédent : `CLOCK_MONOTONIC` ne rend que 0 ou 1 000 entre deux appels suivis sur cette machine, et les percentiles d'un instrument qui ne rend que deux nombres ne décrivent pas une distribution.

**L'histogramme.** `PAS = 64` ns, `NB_CASES = 65 536`, plus une case de trop. La trame couvre donc 0 à 4 194 240 ns. Le plafond comptait 4 096 cases avant, soit 262 144 ns : il punaisait les percentiles de F, qui dépassent ce plafond des deux côtés. C'est pour ça que `NB_CASES` a monté — un histogramme qui sature rend un nombre plausible et faux à la fois.

**Les médianes.** Trois lancements par moteur et par configuration, `comparer.sh` garde les lignes dans `out/` et rend la médiane de chaque clé. La médiane d'un nombre pair de lancements est la moyenne des deux du milieu.

**Ce que les absolus font entre les sessions.** Les latences C et A dérivent de 30 à 40 % d'une session à l'autre : l'état de la machine. Les **raisons**, elles, sont stables — dalle C 15,87 → 17,13, dalle A 8,35 → 9,50, vive C 4,70 → 4,82, vive A 13,70 → 13,82. Un rapport entre deux moteurs mesurés la même minute se reporte d'une session à l'autre ; un absolu non. C'est la colonne à lire.

## Les contrôles négatifs

Un test qui rend 42 ne prouve rien sur ce qu'il saurait attraper. Trois mutations ont donc été injectées dans le chemin neuf, chacune vérifiée comme mordue.

| mutation injectée | attendu | rendu |
|---|---|---|
| `decal[k]` avancé pour la tête gagnante seule | échec de vérification | **37** — mordu |
| `borne[i] = q.Indice(hi)` au lieu de `q.Indice(hi + 1)` | sentinelle `cinq-ordre` (52) | **rc 134, Abort trap** — mordu, diagnostic grossier |
| `Indice(hi)` sur le cas `quatre` existant | échec de vérification | **42 — non détecté** |

Les deux premières mordent. La troisième ne mord pas, et c'est un résultat qui compte : dans le cas `quatre`, la seule clé de la plage que la borne haute porterait de trop est **écrasée par la mémoire vive**. La mutation est invisible parce qu'un autre chemin cache sa trace.

Le cas `cinq`, ajouté depuis, comble ce trou : deux clés vivent dans le run seul, la borne haute de la tranche en portant une. Sentinelles `cinq-ns` (49), `cinq-long` (50), `cinq-trouve` (51), `cinq-ordre` (52). Avec la mutation, le programme meurt sur `bound out of range` à `moteur.wc:382` au lieu de rendre la sentinelle prévue. La régression est détectée ; le diagnostic est un abort du runtime plutôt qu'un numéro. C'est grossier, et c'est écrit ici plutôt que passé sous silence.

## Le balayage à clés de octets

Le démon `nmcd` demande un magasin à clés de **octets** dont le patron d'accès est `Scan(prefixe)`. Le balayage mesuré plus haut vivait dans `moteur`, dont les clés sont des `int`, et le moteur à clés de octets, `moteurcles`, n'avait aucun balayage. Le porter, puis le mesurer des deux côtés.

### Le préfixe n'a pas de successeur

Une plage à bornes `[bas, haut]` se borne par deux bissections. Un préfixe n'a pas de successeur calculable : la plus grande clé qui commence par « d0123/ » n'est pas « d0123/ » incrémenté : elle dépend des clés qui vivent réellement dans le run. Quatre méthodes donc dans `clesst/sstable.wc`, après `Porte` :

```
func (me *Run) Indice(cle []u8) int          // la borne gauche : bisecte
func (me *Run) HautPrefixe(prefixe []u8) int // bisecte, puis linéaire à droite
func (me *Run) Longueur(bas int, haut int) int
func (me *Run) Porter(buf []u8, bas int, haut int) error
```

`HautPrefixe` bissecte puis passe **linéaire** à droite sur `cles.Prefixe` : sans successeur, la seule borne exacte est la première clé du run qui ne porte plus le préfixe, et la trouver exige de marcher. Le pas est court : les clés d'un run sont triées, la portion du préfixe est contiguë, et la marche s'arrête au premier échec.

Un fait lu dans le code avant d'écrire : dans l'index gravé, le champ `off` est **déjà absolu**. `Fermer` écrit `entete() + me.off[i]` et `ouvrirF` le relit tel quel. `Porter` donc prend `me.off[bas]` sans ajouter `entete()`. La première version de `Porter` l'ajoutait : la lecture tombait à 48 octets avant la bonne place, et l'épreuve l'a rendue.

### Le type qui manquait

`moteurcles.Vue` porte `val` et `trouve`, pas la clé. Un balayage qui ne rend pas ses clés ne sert à rien pour `nmcd`, qui marche un dossier. Un type additif, `Vue` laissé tel quel :

```
struct Rendu {
  cle []u8
  val []u8
}
```

`Moteur.PlagePrefixe(a arena, prefixe []u8) ([]Rendu, error)` reprend la forme de `moteur.Moteur.Plage` : les sources sont la mémoire vive puis les runs du plus récent au plus vieux, chaque run bissecte sa borne gauche, mesure sa portion et son poids, alloue une fois la sortie, et **un seul `Porter` par run**. Les clés rendues sont des fenêtres dans l'arène du run, pas des copies.

Un défaut réel est tombé dans ma propre passe, avant que l'épreuve existe : marquer un run épuisé sur `poid[i] == 0` orphelinait les dalles d'un run dont toute la portion du préfixe est supprimée. La dalle ne retirait plus la clé des runs plus vieux, et les valeurs resurgissaient. Une portion de dalles seules a `poid` nul et doit rester consultée ; le test porte sur `portion[i] == 0`.

### Trois contrôles négatifs

Les mêmes mutations que plus haut, injectées une par une dans le chemin neuf. Chacune vérifiée comme mordue, le code de sortie rendu noté :

| mutation injectée | épreuve | attendu | rendu |
|---|---|---|---|
| `HautPrefixe` garde toute la bissection, sans la marche | `verifclesst`, cas `balayage` | 42 | **92** — mordu |
| le fusedage prend la source la plus vieille (`<= 0` au lieu de `< 0`) | `verifmoteurcles` | 42 | **86** — mordu |
| `portion[i] == 0` remplacé par `poid[i] == 0` | `verifmoteurcles`, `balayageDalles` | 42 | **93** — mordu |

La troisième est celle qui compte : elle ne se voit que si un run porte une portion de dalles et aucun octet du préfixe. C'est le cas que l'on n'écrit pas sans l'avoir rencontré.

### La mesure

Un harnais dédié, `comparaison/balayage/`, séparé de `comparaison/charge.wc` dont les chiffres publiés ne bougent pas. Les clés portent la forme structurelle de `nmcd` :

```
d0123/f0042        // un dossier, la barre oblique, un identifiant de quatre chiffres
d0123/             // le préfixe d'un scan : six octets, un seul dossier
```

100 000 clés, 200 dossiers, 100 octets par valeur. Un scan d'un dossier rend 500 entrées. L'insertion est **entrelacée** — le dossier d'une clé `i` est `i % 200` — pour qu'un run de 10 000 clés en porte 50 par dossier : un scan croise les dix runs et la mémoire vive, **onze sources à fondre**. Une insertion groupée par dossier n'aurait exercé ni le fusedage ni le « un `Porter` par run ». 2 000 scans mesurés, 200 jetés. Le champ `rendu` des deux lignes dit si les deux balayages portent la même plage : **1 000 000 des deux côtés**, dans les deux configurations.

Médianes de trois lancements, `TOURS=3 ./balayage.sh` :

| configuration | rang | Why | Rust | Rust/Why |
|---|---|---:|---:|---:|
| dalle | moy | 45 786 | 422 689 | **9,23** |
| dalle | p50 | 45 248 | 418 368 | 9,25 |
| dalle | p95 | 49 856 | 447 488 | 8,98 |
| dalle | p99 | 54 528 | 461 504 | 8,46 |
| vive | moy | 7 901 | 144 533 | **18,29** |
| vive | p50 | 7 616 | 143 616 | 18,86 |
| vive | p95 | 9 024 | 161 536 | 17,90 |
| vive | p99 | 13 952 | 174 336 | 12,50 |

En nanosecondes par scan de 500 entrées. Par entrée : 92 ns côté Why en dalle, 845 côté Rust ; 16 ns côté Why en mémoire vive, 289 côté Rust. Le débit : 21 765 scans/s contre 2 365 en dalle, 124 997 contre 6 915 en mémoire vive.

### D'où vient l'écart

Il vient de la forme des deux boucles, et il se lit dans les deux sources.

Le balayage Rust (`crates/f4kvs-lsm/src/core/engine.rs:725`) rend ses entrées **en redemandant à chaque source sa prochaine clé pour chaque clé rendue**. `prefix_scan_min_key_sync` marche les onze têtes et alloue un `Vec<u8>` par candidate ; `prefix_scan_advance_sync` refait une passe sur les têtes avec `index_key_eq` ; `prefix_scan_resolve_sync` en fait une troisième et appelle `lookup_sync` sur celles qui portent la clé. Trois passes sur les têtes par entrée rendue, plus une recherche de bloc par source porteuse.

Le balayage Why fait l'inverse : une bissection par run pour sa borne gauche, une marche linéaire pour sa borne droite, une allocation de la sortie, puis **un `Pread` par run** pour toute la portion. La fusion se fait en mémoire sur des indices.

Ce que la mesure ne peut pas aligner, et qui compte en faveur de Rust : le balayage Rust rend ses entrées à une fonction rappelée sans allouer de sortie, le balayage Why alloue une tranche de 500 `Rendu` plus les 500 valeurs dans l'arène du scan. L'allocation est donc dans la latence Why et pas dans la latence Rust : l'écart mesuré est **malgré** ce handicap.

Ce que la mesure ne peut pas aligner dans l'autre sens : le moteur Rust compresse ses dalles. 3,2 Mo contre 11,3 Mo à runs à peu près égaux. Le port écrit trois fois plus d'octets et les lit plus vite, parce qu'il les lit une fois.

Le temps du processus dit la même chose d'un autre angle : 0,58 s de `real` côté Why contre 3,82 s côté Rust pour le même travail, dont 2,10 s en `sys` — l'allocation et la copie des `Value` du Rust.

## Ce que ce n'est pas

- **Pas une comparaison de moteurs équivalents.** Le moteur Rust est un surensemble : cache de blocs, compression `snap` des blocs, `mmap`, fusedage adaptatif, fils d'arrière-plan, group commit, familles de colonnes. Le port n'a rien de ça. Une partie de l'écart de débit est cet écart de périmètre, et il ne se distribue pas entre les causes.
- **Pas une comparaison à compression égale.** Le Rust compresse ses runs (`snap`, inconditionnel), le port écrit brut. 3,3 Mo contre 10,5 Mo à runs égaux. Le port écrit trois fois plus d'octets et les lit plus vite. Le champ `wal.enable_compression` du moteur Rust, lui, est **mort** : déclaré `crates/f4kvs-lsm/src/core/config.rs:311`, mis à `true` à `:403`, jamais lu — deux occurrences dans tout le dépôt, aucune lecture. Le harnais l'écrit à `false` à `comparaison/rust/src/main.rs:307` et rien ne le regarde. La compression des runs ne vient pas de là.
- **Pas un format interopérable.** Un `.sst` Why ne se lit pas par le Rust et inversement. La comparaison porte sur le source, la performance et les binaires.
- **Pas une mesure portable au chiffre.** Une machine (Apple M4 Max), un système, une version de chaque chaîne. Les absolus dérivent de 30 à 40 % entre sessions. Le chemin reproductible, si.
- **Pas une mesure de la latence en mémoire vive au-delà du débit.** Le `p50 = 0` de la configuration vive, phase C, dit que l'histogramme a atteint son plancher. La moyenne est sans biais, les percentiles ne disent rien.
- **Pas un balayage sans surlecture.** Le port lit toute la plage du run, y compris les valeurs qu'un run plus récent écrase. Le prix suit les surlectures, pas les clés rendues.
- **Pas la même mesure que celle du balayage à clés de octets.** Les chiffres de cet article sont `moteur.Moteur.Plage`, sur des clés `int`, et le préfixe n'y était pas une plage contiguë. La section « Le balayage à clés de octets » mesure autre chose, sur autre chose ; les deux jeux de nombres ne se relisent pas l'un contre l'autre.

## Ce qui reste

Le démon `nmcd` (mediacataloger) demande un magasin à clés de octets dont le patron d'accès est `Scan(prefixe)` : `it.Seek(start)` + `it.ValidForPrefix(start)` + `it.Next()` (`dao/badger/keys.go`, clés de `dao/badger/files.go`, `directories.go`, `index_shots.go`). Écrit noir sur blanc dans `ECARTS.md` §II bis.

Ce qui existe et est vérifié pour ce patron : la mémoire vive à clés de octets (`cles`, 276 lignes, avec `PlagePrefixe`), son journal (`cleswal`, 302), son run (`clesst`, 473), le moteur complet (`moteurcles`, 557), l'émetteur et le lecteur JSON (`json`, 623), le serveur TCP (`serveur`, 832). Dix épreuves, `./verif.sh` rend **42**.

Ce qui manquait, dans l'ordre ; le point 1 est fait, la section ci-dessus le porte :

1. ~~**Le balayage au niveau moteur de `moteurcles`.**~~ Fait : `clesst.Run` a gagné `Indice`, `HautPrefixe`, `Longueur`, `Porter`, et `moteurcles.Moteur` a gagné `PlagePrefixe` avec le type `Rendu`. Deux épreuves le prouvent, `verifclesst` et `verifmoteurcles`, trois contrôles négatifs mordent.
2. Les sockets unix.
3. `flock`.
4. Le sha256 de l'index de hashes.
5. Le démon lui-même.

Le point 1 était borné comme prévu : les briques du run à clés de octets étaient écrites, la fusion k-voies était écrite deux fois dans le port, et l'épreuve avait son squelette dans `verifmoteur`. Ce qui n'était pas prévu, c'est que le préfixe n'ait pas de successeur calculable — une plage se borne par deux bissections, un préfixe par une bissection et une marche.

## Reprendre

```
cd f4kvs-why/comparaison
TOURS=3 ./comparer.sh        # ~62 s, les deux moteurs, les deux configurations, quatre phases
TOURS=3 ./balayage.sh        # ~32 s, le balayage à clés de octets des deux côtés
cd .. && ./verif.sh          # douze épreuves, chacune rend 42
```

`comparer.sh` construit les deux (`why build` et `cargo build --release`), lance chacun trois fois dans les deux configurations, garde les lignes dans `out/{dalle,vive}-{why,rust}-{1,2,3}.{txt,temps}`, et rend les médianes. `TOURS` change le nombre de lancements, `WHYREPO` désigne le dépôt du compilateur Why.

`balayage.sh` fait le même travail sur le balayage à clés de octets : il construit `comparaison/balayage` et le binaire `rust/target/release/balayage`, et garde ses lignes dans `out/bal-*`. Les deux scripts écrivent dans le même `out/` sans se marcher : les noms de fichiers ne se recouvrent pas. Un piège que le premier jet du script a posé et que les chiffres ont dénoncé : `ops_s` existe sur les deux lignes d'une sortie, et une médiane calculée sans filtrer la phase mélange la mise en service et le balayage — elle rendait 113 229 là où le balayage seul en vaut 21 765.

Les chiffres de cet article viennent de `out/` : on les relit dans les fichiers, ils ne sont pas recopiés à la main.