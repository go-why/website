---
title: "Changelog"
weight: 52
status: "published"
description: "Les versions de Why, ce qui a changé dans chacune."
---

# Changelog

## v0.1.2

- Aucune syntaxe neuve : la surface rendue est celle de v0.1.1. Le runtime,
  la spec et les bancs ont bougé.
- Runtime : le pool de fils n'a pas de plafond. Un worker de plus naît dès
  que les tâches en file dépassent les workers garés ; attendre qu'`idle`
  tombe à zéro laissait une rafale de lancements sans worker.
- Spec : le pool borné, et `Listen(0)` avec `Port(f)` pour lire le port atteint.
- `os.c` : `listen(SOMAXCONN)` au lieu de 16 dans les quatre paquets réseau.
- Épreuve `keepalive` : une connexion qui sert deux requêtes, code de sortie 42.
- `demos/microservice` : serveur HTTP en Why — pool de fils, boucle
  d'événements (`kqueue` sur macOS, `epoll` sur Linux), une écriture par réponse.
- Banc `despatch` : critère d'arrêt adaptatif, rangée `direct` rendue au code
  émis, résolution ±4 % en place du ±10 % affiché.
- Banc `despatch` : une cellule dont l'étendue rendue déborde 10 % de sa
  médiane, ou qui sort par le plafond sans accord, porte un `?` et est
  listée après le tableau avec son nombre. Le critère d'arrêt, lui, ne
  borne que la médiane.
- `os.c` : `_DEFAULT_SOURCE` dans les huit paquets qui nomment `struct
  addrinfo`. `-std=c11` les cachait sous glibc.
- Bancs : `bench/README.md`, l'image Linux `bench/Dockerfile` et son
  lanceur `bench/linux.sh`.
- `os.c` : `TCP_NODELAY` des deux côtés — la socket acceptée et la socket
  sortante — dans les huit paquets qui ouvrent une connexion. Nagle retenait
  chaque petite écriture en attente de l'acquittement différé du pair. Dans
  `bench/kv` le pipelining rendait 95 req/s à une connexion, un facteur 1 431
  sous son propre mode demande/réponse ; Redis allume l'option à la création
  de chaque client. Le serveur est au pair de Redis dans les deux modes sur
  Linux. L'épreuve `keepalive`, qui écrit sa requête en sept segments et sa
  réponse en six, passe de 82 ms à 0,85 ms par exécution dans le conteneur ;
  l'option posée côté accept seul y laisse 43 ms, car c'est le client qui
  retient sa requête suivante tant que la précédente n'est pas acquittée.
  `serve` et `redis` ne bougent pas : une requête, une attente, un seul
  segment en vol, rien que Nagle puisse retenir.
- Oracle `.oo` : les fautes suivent la langue du processus.
- Papiers : « Plus simple, pas plus court » ; `storage-effects` et `rust-why`
  en brouillon ; les recensements re-calés sur la révision évaluée.

## v0.1.1

- Aucun changement du compilateur : la surface rendue est celle de v0.1.0.
- `cmd.md` réunit les sept commandes de `why` dans un seul fichier.
- `ecarts.md` inventorie ce que le compilateur fait sans que `why.md` l'écrive.
- Référence : la page Génériques, et les pages numérotées par la section de `why.md`.
- Papiers : les décomptes ancrés sur la révision évaluée, 79 programmes.

## v0.1.0

- Première version publique des binaires.
- Compilateur Why → C, avec vérification d'arènes.
- Threads du système, canaux bornés, `select`, `freeze`, `arena shared`.
- Garde (`struct Nom garde`), déplacement par `return` et `=`.
- `extern func` pour l'appel du C.
- `why run`, `why build`, `why check`, `why version`.
- Tour interactif (`why play`) et défis (`why defi`).

## Antérieur

- Prototypes et itérations internes.
