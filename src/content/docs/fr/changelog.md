---
title: "Changelog"
weight: 66
status: "published"
description: "Les versions de Why, ce qui a changé dans chacune."
---

# Changelog

## Non publié

- Canal : une `string` et une `[]u8` sont un élément de canal. L'envoi copie les
  octets dans un stockage que le canal possède, la réception les recopie dans
  l'arène du fil qui reçoit ; une tranche reçue ne pointe jamais dans le
  stockage d'un autre fil. Les deux sont l'élément lui-même : un struct qui en
  porte une en champ reste `pas dans cette version`, parce qu'un champ se copie
  à plat. Épreuve `canal_octets`, code de sortie 42.
- Tour : les pages `Texte` et `Plat`, après `Sélection` et `Verrou`. Le chapitre
  Canaux en compte dix. `Texte` mue la source du fil après l'envoi ; `Plat` rend
  le refus d'un struct qui porte une `string` en champ.
- Défi : le niveau `15-texte`, dans l'acte I. Un canal de `string` qu'un fil
  remplit et que le parent marche octet par octet : `==` compare l'en-tête, pas
  les octets. Le dossier `defi/pur/15-texte` porte l'énoncé ; les quinze défis
  rendent `42`.
- Paquet : la première lettre commande le champ comme elle commande la fonction.
  Un champ ou une méthode minuscule d'un type exporté reste dans le paquet qui le
  déclare : `secret : minuscule, pas visible hors du paquet`, le message d'une
  fonction minuscule. Les épreuves `import/champ` et `import/champ_refus` portent
  les deux côtés, et la page `Minuscule` du tour montre les trois diagnostics.
- Commande : `why test [--list] [--junit] [répertoire] [--] [filtres]`. Un
  sous-répertoire est une épreuve quand l'un de ses `.wc` porte un `main` qui rend
  42 sur le succès ; la règle porte sur la forme, pas sur le nom du répertoire.
  Chaque épreuve est construite avec `--externs`, puis lancée depuis son propre
  répertoire, au nombre des processeurs, échéance 30 secondes sur le processus et
  ses fils. La ligne du rapport porte le nom que la source donne au code par
  `if e == error("mot") { return n }` ; `42` se lit `ok`. `--junit` écrit le
  rapport JUnit. Le paquet est `internal/essai`.
- Syntaxe : les entiers signés tournent. `+`, `-`, `*` et l'unaire rendent le mot
  qui porte le reste de la division par deux élevé à la largeur du mot : `cc` est
  appelé avec `-fwrapv`. Un dépassement n'est pas une panne.
- Épreuve `tourner` : le mot le plus petit, code de sortie 42.
- Tour : les pages `Décimal` et `Tournent`, entre Arithmétique et Octet. Le
  chapitre Base en compte douze.
- Défi : l'indice du niveau 13-type dit que `lib.Solde` nomme le même type que
  `Solde`.
- Référence : les pages Valeurs, Mémoire et Concurrence reprennent les phrases de
  la spec écrites dans v0.1.2.
- Livre : le chapitre 41 apprend `why test` — la forme de l'épreuve, le nom que la
  source donne à un code, `--list`, les filtres, `--junit`, la panne hôte. Les
  chapitres 02 et 04 et l'annexe D nomment les huit commandes. Les deux langues.
- Livre : le chapitre 06 dit la règle du champ et de la méthode, dans les deux
  langues. Un `Makefile` et un `header.tex` rendent les deux PDF de façon
  reproductible.

## v0.1.2

- Syntaxe : un littéral entier s'écrit en décimal — `010` vaut dix, pas huit — et
  un littéral entier qui ne tient pas dans un `int` est `entier trop grand`.
- Mémoire : le type `arena` ne va qu'en paramètre. Un champ `arena` est
  `arène : pas un champ`, un résultat `arena` est `arène : pas un résultat`, et
  `nom := arena` est `arena : pas dans cette version`.
- Concurrence : l'élément d'un canal est un `int`, un `bool`, un `u8`, un `chan`,
  une `entree`, une `sortie`, ou un struct dont chaque champ est dans cette
  liste. Un autre élément — une `string`, une `error`, une tranche, une map, un
  pointeur ou une interface — est `pas dans cette version`. La spec promettait
  l'envoi des octets d'une `string` ou d'une `error` et le passage d'une tranche
  `freeze` par `arena shared` ; la porte d'élément rend les deux inatteignables,
  et §8 les lâche.
- Syntaxe : `main` n'a pas de paramètres, n'est pas `extern`, et son résultat est
  `int` ou rien. `func main()` rend 0 au processus ; `func main() int` rend cet
  entier, tronqué au `int` C.
- Épreuve `decimaux` : `010` vaut dix, code de sortie 42.
- Épreuves : `trop_grand`, `arene_champ`, `canal_element` et `main_sign` rendent
  les diagnostics écrits dans la spec.
- Build : `why build --externs` et `why run --externs`. Le compilateur écrit les
  prototypes des `extern` dans un en-tête pré-inclué devant chaque compilation de
  sidecar. Un sidecar dont la définition contredit la signature Why rend alors
  `conflicting types` ; sans le mot, il se compile seul et la divergence passe.
  Opt-in, sidecars seuls : le `unit.c` émis appelle depuis la même source.
  `why check` n'appelle pas `cc` et ne porte pas le mot.
- Sidecars : douze définitions rendaient un `[]u8` en `const uint8_t *`.
  `c-paquet.md` dit que C y écrit ; le `const` est ôté.
- Sidecars : six définitions omettaient la longueur d'une tranche. Le C reçoit le
  pointeur puis sa longueur, `intptr_t buf_n`, que `(void)buf_n;` marque inutilisée.
  Le balayage qui a trouvé le `const` n'en rendait qu'une par répertoire : `why
  build` s'arrête à la première erreur C, et `terminal` en portait deux.
- Build : `runExit` allume le mot. Chaque épreuve à sidecar porte la vérification
  des prototypes Why contre la définition C.

- Syntaxe : le littéral de caractère `'a'` est un `u8`. Cinq échappements
  s'écrivent dans une `string` et dans un littéral de caractère : `\n` `\t`
  `\r` `\\` `\'`. Tout autre `\` est `échappement`.
- `u8(x)` et `int(x)` convertissent un entier et un octet, et l'identité
  passe. Un `u8` hors de 0 et 255 est une panne hôte, `octet hors de 0 et
  255`, sur le modèle de `why_div`. `u8` ne franchit pas `extern`.
- Épreuve `octet` : littéraux de caractère, échappements et conversions,
  code de sortie 42.
- Syntaxe : `&` `|` `^` `<<` `>>` sont les opérateurs bit à bit, sur `int` et sur
  `u8`. Les deux opérandes sont du même genre et l'opérateur rend ce genre. `|` et
  `^` lient comme `+` et `-` ; `&`, `<<` et `>>` lient comme `*`, `/` et `%`. Un
  opérande d'un autre genre est `attendu int ou u8`, deux genres différents sont
  `bit à bit : %s et %s`.
- Runtime : `why_shl` et `why_shr`. Un compte négatif, ou un compte grand comme la
  largeur du genre — huit pour un `u8`, le mot machine pour un `int` — est la panne
  hôte `décalage hors de la largeur`. Le décalage à droite d'un négatif est
  arithmétique : le signe reste.
- Lexique : `&` et `|` sont des opérateurs. Les suggestions `on écrit &&` et
  `on écrit ||` disparaissent avec eux.
- Épreuve `bits` : un `int` packed en quatre octets et les cinq opérateurs,
  code de sortie 42.
- Tour : la page `Octet`, entre Arithmétique et Composée.
- Tour : la page `Bits`, entre Octet et Composée. Le chapitre Base en compte dix.
- Livre : « Appeler C » renvoie au chapitre du système de build, en français et en
  anglais.
- Défi : `ranger(a, v)` range un entier en quatre octets. Le niveau porte le
  numéro qui suit la suite globale ; l'acte I l'accueille parce que les opérateurs
  bit à bit tiennent dans le langage, sans C.
- Défi : `07-octets` change de mur. `int(b)` est arrivé, et le pur somme un
  tampon — le mur « l'octet n'arithmétise pas » ne tenait plus. Le niveau pousse
  un tampon sur la sortie, ce que le langage n'a pas : `oc_ecrire` en C, `fwrite`
  rendu par la longueur. `so.c` devient `oc.c`.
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
