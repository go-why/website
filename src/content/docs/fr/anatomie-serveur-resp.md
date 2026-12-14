---
title: "De 95 à 135 940 req/s : anatomie d'un serveur RESP en Why face à Redis"
weight: 54
status: "published"
description: "Un clone du protocole Redis en Why, face à Redis 7.0.15, et un piège TCP — Nagle — qui n'avait rien à voir avec le langage."
---

# De 95 à 135 940 req/s : anatomie d'un serveur RESP en Why face à Redis

*Un clone du protocole Redis, écrit dans un langage à arènes sans ramasse-miettes, tient tête à Redis 7.0.15 sur la même machine. Le chemin qui y a mené a traversé un piège qui n'avait rien à voir avec le langage : une option TCP à allumer des deux côtés d'une socket — et un benchmark qui mesurait autre chose que ce qu'il annonçait.*

## Le nombre qui a tout changé

Avant la correction, le serveur Why en pipelining rendait **95 req/s** à une connexion. Son propre mode demande/réponse en rendait 37 875. Un facteur 1 431 entre deux modes du même serveur, sur la même machine, avec le même générateur de charge.

Après la correction — une ligne d'option TCP posée des deux côtés — le pipelining rend **135 940 req/s** à une connexion, et **723 420 req/s** à seize. Redis 7.0.15, mesuré dans les mêmes conditions, rend 117 198 et 535 431.

Entre les deux, il n'y avait pas un bug de serveur, pas un défaut de protocole, pas un goulot d'étranglement du runtime. Il y avait Nagle, l'acquittement différé, et un benchmark qui croyait mesurer le débit alors qu'il mesurait une attente. Cet article raconte le serveur, la mesure, le piège, et ce que le piège a appris.

## Ce qu'est le serveur

`testdata/redis` est un clone du protocole RESP : `PING`, `SET`, `GET`, `DEL`. Il est écrit dans Why, le langage du projet — une surface proche de Go, des signatures de C, et une seule idée de mémoire ajoutée : le bloc `arena`, où l'auteur nomme l'accolade qui est la mort. Pas de ramasse-miettes, pas d'ordonnanceur, pas de destructeur écrit par l'auteur.

L'anatomie tient dans une fonction, `serveOne`, un fil par connexion :

- Un **store par connexion**, un tableau linéaire de clés et valeurs en octets, borné à 100 clés. Ce n'est pas un store partagé — c'est un choix du banc, et il sera dit plus bas ce qu'il permet de mesurer.
- Un **buffer de lecture de 8 Ko** qui glisse : les octets consommés sont compactés, la fenêtre reste dans le même stockage d'une itération à l'autre.
- Un **lecteur d'état** (`serveOne`) qui consomme plusieurs commandes par `read` : un client qui pipeline fonctionne, les commandes déjà en tampon sont toutes servies avant de relire.
- Une **arène éphémère par commande** (`arena req`) : chaque réponse y est allouée, copiée dans le buffer de sortie, puis libérée à l'accolade. Le store, lui, naît dans l'arène du fil (`arena tour`) et y reste pour toute la connexion.
- Une **seule écriture par salve** : les réponses sont accumulées dans un buffer de 8 Ko, puis partent d'un `WriteAll`. Quatre commandes pipelinées, un paquet.

Le modèle de concurrence est celui du fil système : un fil par connexion, chacun avec sa pile et son arène de fil. Rien de plus. Pas de coroutines, pas de pool au démarrage — le fil naît quand la connexion arrive.

Ce serveur est une **épreuve** : il prouve que le protocole tient, et il rend 42 quand la preuve passe. La mesure, elle, est à côté, dans `bench/kv`.

## Le comparatif

Le banc pointe le même générateur de charge sur le serveur Why et sur `redis-server`. Pour chaque connexion, la suite à clé fixe :

```
SET foo bar   GET foo   DEL foo   PING
```

5 000 itérations par connexion, soit 20 000 requêtes. Deux modes : **demande/réponse** (un aller-retour par commande, le mode le plus lent) et **pipelining** (les quatre commandes d'un coup, puis les quatre réponses — la latence réseau amortie sur la salve).

La mesure se fait dans un conteneur : Linux aarch64, gcc Debian 12.2.0, Go 1.27.5, Redis 7.0.15, loopback `127.0.0.1`. Le conteneur fige la chaîne d'outils ; c'est le chemin reproductible (`docker run --rm why-bench`).

**Demande/réponse**, un aller-retour par commande :

| Connexions | Serveur Why | Redis 7.0.15 | Why / Redis |
|-----------:|------------:|-------------:|------------:|
| 1  | **33 204** req/s | 31 426 req/s | **1,06×** |
| 8  | 105 059 req/s | **110 408** req/s | 0,95× |
| 16 | **173 375** req/s | 156 398 req/s | **1,11×** |

**Pipelining**, quatre commandes par salve :

| Connexions | Serveur Why | Redis 7.0.15 | Why / Redis |
|-----------:|------------:|-------------:|------------:|
| 1  | **135 940** req/s | 117 198 req/s | **1,16×** |
| 8  | **410 434** req/s | 404 578 req/s | **1,01×** |
| 16 | **723 420** req/s | 535 431 req/s | **1,35×** |

Le serveur Why est au pair ou devant dans les deux modes. Trois faits se dégagent de ces tableaux, et chacun répond à une objection qu'on peut porter.

**Le pipelining est un gain pour Why** : 4,1× à une connexion (33 204 → 135 940), contre 3,7× pour Redis (31 426 → 117 198). Le lecteur d'état consomme plusieurs commandes par `read`, comme prévu. Un serveur qui ne sait lire qu'une commande par paquet s'effondre en pipelining ; celui-ci avance.

**Le modèle à fils se tient.** Un fil par connexion n'est pas un handicap à cette échelle : Why distribue sur les cœurs au lieu de les empiler sur un seul, et suit Redis partout. La densité n'est pas l'objet de ce banc — c'est dit plus bas.

**Le plafond d'une connexion en pipelining n'est pas le serveur.** Why, Why avec une seule écriture par salve, et Redis se touchent dans la même bande. Ce qu'on mesure là, c'est le loopback et le générateur. Le serveur n'est plus dans la boucle critique.

## Le piège : Nagle et l'acquittement différé

Revenons au 95 req/s. Le même code, le même générateur, le même conteneur — et le pipelining s'effondre, un facteur 1 431 sous le mode demande/réponse du même serveur.

Un benchmark qui rend un nombre 1 431 fois plus bas que son autre mode ne mesure pas un débit. Il mesure une attente. La question n'était pas « où le serveur est-il lent » mais « qu'est-ce que le générateur attendait ».

### Le mécanisme

Le générateur de charge est en Go. Go allume `TCP_NODELAY` par défaut sur ses sockets : `TCP_NODELAY` éteint l'algorithme de Nagle, qui retenir les petites écritures en attente de l'acquittement du pair. Le générateur envoie donc les quatre commandes d'une salve par **quatre `write` séparés**, et les quatre partent en quatre segments.

Le serveur, lui, n'avait pas l'option. Nagle y était actif : le serveur lit les commandes en morceaux, et chaque tour lecture → écriture met un petit segment en vol. Le segment suivant est retenu par Nagle **en attendant l'acquittement**, souvent retardé de l'ordre de 40 ms sur Linux. Une salve qui devrait partir d'un trait s'étale donc sur des attentes d'acquittement : le pipelining s'effondre, et ce que le banc mesurait n'était plus le débit du serveur mais la latence d'un acquittement.

### La prédiction, et sa confirmation

Le mécanisme prédit une chose précise, et c'est elle qui transforme un correctif en compréhension : **le mode demande/réponse ne doit pas bouger**. Une commande, une attente, un seul segment en vol — rien, là, que Nagle puisse retenir. Seule la salve s'effondre.

Mesuré : 37 875 → 33 204 req/s à une connexion, 163 095 → 173 375 à seize. Dans le bruit. La prédiction tenait. Le levier n'était pas l'architecture du serveur, ni le protocole, ni le runtime : c'était **le nombre d'écritures en vol**.

### Trois mesures dans le conteneur

Pour isoler le levier, trois variantes, `n=2000`, pipelining :

| pipelining | 1 connexion | 16 connexions |
|------------|------------:|--------------:|
| Why tel quel | 687 | 17 839 |
| Why + `TCP_NODELAY` côté serveur | 224 923 | 700 077 |
| Why + client en une seule écriture | 128 121 | 762 114 |

Poser l'option côté serveur suffit à faire tomber le stall. L'écrire en un seul bloc côté client suffit aussi — les quatre commandes partent dans un segment, il n'y a plus de petite écriture à retenir. Les deux routes touchent le même mécanisme par des bouts opposés. Les chiffres « tel quel » du tableau d'isolation (`n=2000`) restent dans l'ordre de grandeur du stall observé en banc complet ; l'écart exact dépend du nombre d'itérations et du timing des ACK.

### Ce que dit le source de Redis

La comparaison avec Redis impose de lire son source, parce que la tentation est forte d'expliquer l'écart par l'architecture. Redis 7.0.15, `src/networking.c` : `createClient()` appelle `connEnableTcpNoDelay(conn)` **inconditionnellement**, à la création de chaque client. Il n'y a plus de directive `tcp-nodelay` dans `config get "*"` — elle a disparu ; seule subsiste `repl-disable-tcp-nodelay`, qui *désactive* NODELAY sur le lien de réplication après SYNC.

Redis coalesce en plus ses réponses, en un seul `writev` sur `struct iovec iov[IOV_MAX]` (`_writevToClient`). Sa boucle est par ailleurs la nôtre : `readQueryFromClient` fait une `connRead`, `processInputBuffer` boucle sur toutes les commandes déjà en tampon, puis une écriture.

Redis nous échappe donc par NODELAY, pas par `writev`. Et la mesure le dit : coalescer nos réponses dans un tampon par salve — un seul `WriteAll` au lieu de quatre — ne change rien de mesurable : −2,2 % à une connexion, −0,5 % à huit, −0,2 % à seize dans le même conteneur. Le nombre de tours lecture → écriture est fixé par la façon dont les commandes arrivent, pas par le groupement des réponses.

### L'épreuve keepalive : les deux côtés

Une autre épreuve du dépôt, `testdata/keepalive`, une connexion qui sert deux requêtes, a raconté la même histoire à plus petite échelle. Elle écrit sa requête en sept segments et sa réponse en six. Avant la correction : **82 ms** par exécution dans le conteneur. Après, `TCP_NODELAY` posé des deux côtés : **0,85 ms**.

Le détail qui vaut l'article : l'option posée côté accept seul y laisse **43 ms**. Pas 0,85, pas 82 — 43. Car c'est le *client* qui retient sa requête suivante tant que la précédente n'est pas acquittée. Nagle des deux côtés de la table, pas d'un seul : l'option posée à moitié laisse la moitié du stall.

### L'asymétrie Mac/Linux, et son honnêteté

Le même code, sur Darwin arm64, loopback, Redis 8.12.1 : le stall n'y apparaît pas. Le pipelining y rendait déjà 124 540 req/s à une connexion avant la correction — pas 95. Pourquoi Mac échappe à Nagle là où Linux s'y prend au pied **n'est pas établi**. Le dépôt le dit au lieu de le boucher : une asymétrie mesurée d'un côté et non de l'autre, sans cause revendiquée, reste une asymétrie mesurée.

## Ce que ce n'est pas

Le banc est honnête sur ses bornes, et il faut les reprendre ici parce qu'elles sont les plus intéressantes :

- **Pas une mesure de capacité.** Le store Why est borné à 100 clés par connexion, pas partagé. Redis stocke sans cette borne. Ce que `bench/kv` mesure est un **débit de protocole**, pas une capacité de stockage. La clé fixe (`foo`) exercé de la même façon des deux côtés écarte le store de la comparaison ; elle ne fait pas du store un sujet.
- **Pas une mesure réseau.** Tout est en loopback. Ce qui est mesuré est le coût du chemin protocole → noyau → générateur, pas le réseau ni la capacité de stockage : le générateur fait partie du nombre.
- **Pas portable au chiffre.** C'est une machine, un conteneur, une version. Le chiffre ne voyage pas ; le chemin reproductible, si.

Ces trois bornes ne fragilisent pas le résultat, elles le qualifient. Un benchmark de débit de protocole qui dit qu'il mesure le débit de protocole vaut ce que vaut son protocole. Un benchmark de capacité qui prétend mesurer la capacité avec un store à 100 clés ne vaut rien.

## Ce que l'exercice a appris

**Un nombre 1 431× plus bas que le mode voisin n'est pas un débit.** La première lecture d'un benchmark est de croire l'axe mesuré. La deuxième est de demander au mécanisme de prédire quelque chose — ici, que le mode demande/réponse ne bougerait pas — et de vérifier. La prédiction a tenu, et c'est ce qui a fait du correctif une compréhension.

**Le levier était dans le chemin, pas dans le serveur.** Ni le protocole RESP, ni la structure du serveur, ni le runtime, ni les arènes : le nombre d'écritures en vol. Une option TCP. La tentation, face à un écart de débit, est de chercher la cause dans l'architecture. La cause était à un étage au-dessus.

**Lire le source du pair évite de lui prêter une architecture.** Redis n'échappe pas par `writev`, pas par sa boucle — sa boucle est la nôtre. Il échappe par NODELAY, allumé inconditionnellement à la création de chaque client. Sans lire `networking.c`, on aurait écrit « Redis coalesce mieux » ; avec, on écrit « Redis allume l'option que nous n'avions pas », et la mesure le confirme.

**Une écart mesuré d'un côté et pas de l'autre est un fait, pas une anomalie à boucher.** Le Mac n'a pas le stall, et le pourquoi n'est pas établi. Le dépôt le rend tel quel. C'est plus durable qu'une explication provisoire déguisée en cause.

**Les deux côtés de la table comptent.** L'option posée côté accept seul laisse 43 ms sur 82. Nagle retenir les deux directions ; il faut l'éteindre dans les deux.

## Reprendre

```
cd why
./bench/kv/bench.sh          # Mac, ce qu'il y a sous la main
sh bench/linux.sh            # Linux, dans le conteneur
```

`bench.sh` compile le serveur (`kv.wo`) et le générateur (`loadgen/`), lance le serveur Why sur un port choisi par le noyau, puis `redis-server` sur le port 7777, et mesure les deux en 1, 8 et 16 connexions, dans les deux modes. Le conteneur fait la même chose avec sa propre chaîne d'outils : gcc Debian 12.2.0, Go 1.27.5, Redis 7.0.15.

---

*Le serveur est une épreuve du dépôt Why : `testdata/redis`, code de sortie 42. Le banc est dans `bench/kv`, son README rend les tableaux et les bornes. Les corrections — `TCP_NODELAY` des deux côtés dans les huit paquets réseau, `listen(SOMAXCONN)`, le pool de fils sans plafond — sont dans le CHANGELOG v0.1.2.*