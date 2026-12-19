---
title: "Complexité des langages"
weight: 15
status: "published"
description: "Où un langage place-t-il les obligations d'un programme — dans le texte, la vérification statique, l'exécution, ou les conventions ? C, Go, Rust, Zig… et Why."
---

# Entre concision et contrats : où les langages placent-ils la complexité ?

<div class="callout">
  <strong>Version PDF</strong>
  <p>Cet article est aussi disponible en PDF.</p>
  <a class="btn" href="/paper/complexity-fr.pdf" download>⬇ Télécharger le PDF</a>
</div>

## Résumé

Cet article compare C, Go, Rust et Zig, puis examine Why, sur une même question : où un langage place-t-il les obligations qu'un programme impose — dans le texte, dans la vérification statique, dans l'exécution, ou dans les conventions ? Il applique une grille de quatre dimensions (notation, vérification statique, exécution, conventions) à des situations concrètes, dont un cas mémoire où Why attache les allocations à un bloc lexical et renvoie un résultat alloué par une `garde`. C'est un essai de conception et une lecture qualitative, pas une étude mesurée : les bénéfices ergonomiques y figurent comme des hypothèses, et le statut des garanties — ciblées, implémentées, testées, non prouvées — est indiqué.

## Introduction : au-delà du nombre de lignes

La brièveté d'un programme ne suffit pas à caractériser sa simplicité. Une notation compacte peut laisser implicites des obligations importantes ; une notation plus développée peut les rendre visibles et vérifiables. Cet article examine comment C, Go, Rust et Zig répartissent ces obligations entre le texte du programme, le compilateur, l'exécution et les conventions d'usage, puis situe Why dans cette répartition.

Zig est retenu parce qu'il traite le même problème que Why, la libération collective sans ramasse-miettes, par un autre moyen : des allocateurs passés explicitement, sans contrôle statique des durées de vie.

L'intuition directrice distingue l'information utile qu'un programme exprime de l'effort de compréhension qu'il demande ; ces deux dimensions ne sont pas interchangeables, et l'article les garde séparées.

Un « contrat », au sens de cet article, désigne ce qu'un programme exige de son environnement ou de son lecteur pour rester correct : une obligation de mémoire, d'ordre, de durée de vie ou de précondition. La question est alors moins « combien de lignes ? » que « où ce contrat est-il écrit, vérifié, ou laissé à la convention ? »

La comparaison porte sur quatre dimensions :

- **Notation** : comment l'intention est-elle écrite ?
- **Vérification statique** : quelles obligations le compilateur contrôle-t-il ?
- **Exécution** : quels mécanismes prennent en charge ces obligations dynamiquement (collecte, bornes, concurrence) ?
- **Conventions** : que reste-t-il à garantir par l'auteur de l'API et son lecteur ?

## Le panorama actuel : C, Go, Rust et Zig

Pour comprendre les trajectoires actuelles, nous analysons quatre approches distinctes qui ont marqué l'évolution du logiciel.

### Le modèle C : la compacité et la délégation des contrats

Le langage C représente l'approche de la notation compacte. Bien que les déclarations soient parfois difficiles à interpréter (notamment pour les pointeurs de fonction comme `int (*f)(int);`), le langage offre une structure minimaliste. Sa caractéristique principale est que les contrats importants (gestion de la mémoire, durée de vie des pointeurs) ne figurent pas dans les types eux-mêmes : ils sont délégués aux conventions de documentation ou à la discipline du développeur. La complexité est donc « extra-syntaxique » : elle n'apparaît pas dans la syntaxe.

### Le modèle Go : l'uniformité, et une partie des obligations déléguée à l'exécution

Go est conçu pour une syntaxe délibérément régulière et des déclarations linéaires : en séparant plus nettement la syntaxe des types de celle des expressions, il facilite la lecture collective et l'analyse automatique.

Il ne faut pas réduire ce modèle à la syntaxe. Sur les quatre dimensions : la **notation** est simple et uniforme ; la **vérification statique** n'expose pas de système de propriété et d'emprunt comparable à celui de Rust ; l'**exécution** prend en charge une partie des obligations mémoire par un ramasse-miettes — le moment de récupération n'est pas fixé par une sortie de portée, mais le programmeur influence le collecteur par son profil d'allocation et ses paramètres (`GOGC`, `GOMEMLIMIT`) ; les **conventions** — notamment le contrôle d'erreur — restent à la charge du programmeur. La simplicité de Go est donc en partie le fait de déléguer les obligations de durée de vie à l'environnement, et pas seulement de les rendre plus lisibles dans le texte.

### Le modèle Rust : la richesse des expressions et des garanties ciblées

Rust s'attache à la définition des contrats. Il encode des contraintes de propriété et d'emprunt que le compilateur vérifie afin de prévenir certaines classes d'erreurs mémoire ; ces garanties ne constituent pas une preuve générale de correction du programme — les fuites mémoire, par exemple, restent possibles dans un code Rust sûr. Le vérificateur d'emprunt contrôle la vivacité, l'aliasing (partagé ou exclusif) et la règle de déplacement ; RustBelt fournit une preuve machine pour un fragment réaliste du langage, et non pour l'ensemble [Jung et al. 2018].

En contrepartie, cette rigueur s'accompagne d'une syntaxe plus riche et d'une charge d'apprentissage plus importante : la difficulté est déplacée vers l'écriture et la compréhension des types.

### Le modèle Zig : l'allocation visible, la durée de vie en convention

Zig n'a pas d'allocateur global par défaut. Toute fonction qui alloue reçoit un `std.mem.Allocator` en paramètre [Zhiyanov]. L'allocation est donc visible dans la signature et au site d'appel. `std.heap.ArenaAllocator` regroupe des allocations et les libère toutes par un seul `deinit()` [Zig 0.16 Reference]. `defer` et `errdefer` placent cette libération sur toutes les sorties de portée, y compris les sorties anticipées par `try`. Le contrat de durée de vie reste une convention : la référence du langage précise qu'il revient au programmeur de ne pas accéder à une mémoire qui n'est plus disponible [Zig 0.16 Reference]. Zig 0.16 rejette désormais le retour trivial de l'adresse d'une variable locale, et annonce d'autres erreurs de ce type [Zig 0.16 Release Notes]. En mode Debug, `DebugAllocator` signale les fuites et les doubles libérations à l'exécution [Seguin 2023]. Tous les exemples Zig de cet article ciblent Zig 0.16.0.

## L'anatomie de la complexité

Pour évaluer la qualité d'un langage, il est utile d'observer comment différentes structures et comportements sont exprimés. Ce n'est pas seulement la syntaxe qui crée la complexité, mais la manière dont elle interagit avec le modèle mental du développeur.

### Déclarations et fonctions

La différence entre les langages est visible dès la déclaration d'une variable locale ou d'une valeur appelable (Table 1).

| Intention | C | Go | Rust | Zig |
|---|---|---|---|---|
| **Entier local (mutable)** | `int x = 3;` | `x := 3` | `let mut x: i32 = 3;` | `var x: i32 = 3;` |
| **Fonction (signature)** | `int f(int x)` | `func f(x int) int` | `fn f(x: i32) -> i32` | `fn f(x: i32) i32` |
| **Valeur appelable** | `int (*f)(int);` | `var f func(int) int` | `let f: fn(i32) -> i32;` | `var f: *const fn (i32) i32 = &g;` |

*Exemples de déclarations pour des intentions proches (la colonne Zig utilise les formes de Zig 0.16) ; les différences de mutabilité, de représentation et de valeurs de fonction sont précisées dans le texte.*

Les déclarations Go séparent plus nettement la syntaxe des types de celle des expressions, ce qui rend certaines déclarations plus linéaires. Mais une déclaration plus facile à lire ne démontre pas à elle seule qu'un langage entier est plus facile à apprendre : c'est un avantage local de notation, pas une conclusion globale d'ergonomie.

Zig est explicite dans ses déclarations : une variable locale nomme son type (`var x: i32 = 3;`), une fonction écrit son type de retour après la liste des paramètres (`fn f(x: i32) i32`), et une valeur appelable est un pointeur de fonction (`var f: *const fn (i32) i32 = &g;`).

Sur le plan de la représentation, la comparaison porte sur la forme syntaxique, non sur une équivalence complète : l'emploi de `int` en C et en Go et de `i32` en Rust ne suffit pas à établir une équivalence de représentation ; le tableau compare ici les formes de déclaration. Une valeur de fonction en Go peut référencer une fonction et capturer les variables de son environnement, ce qui n'est pas simplement une autre orthographe du pointeur de fonction de C.

### Ponctuation et formatage

L'insertion automatique de la plupart des points-virgules et l'usage de `gofmt` réduisent les décisions de ponctuation et de présentation laissées à l'auteur. Les points-virgules existent bien dans la grammaire de Go ; ils sont en général insérés automatiquement par l'analyse lexicale, et cette règle contraint notamment le placement de certaines accolades. `gofmt` fournit un formatage standardisé ; il ne faut pas confondre ses conventions de présentation avec les obligations syntaxiques du langage.

Son effet sur la productivité et la compréhension n'est pas mesuré ici. À l'opposé, Rust distingue instruction et expression : composer des expressions permet de renvoyer une valeur sans instruction explicite `return`. C'est une composition fondée sur les expressions, qui demande un investissement cognitif pour interpréter les contraintes.

### Gestion des erreurs

Go développe généralement le contrôle d'erreur dans un bloc conditionnel (`if err != nil`) : chaque branche est visible dans le texte. Rust propose une notation compacte de propagation avec `?`, tout en permettant un traitement explicite par filtrage (`match`). L'opérateur `?` n'efface pas la propagation : il la marque explicitement, sous une forme compacte, en pouvant provoquer un retour anticipé et convertir l'erreur vers le type attendu.

Zig signale les erreurs par des types : un appel qui peut échouer renvoie une union d'erreurs `!T` ; `try` propage l'erreur, et `catch` la capture pour un traitement local. `defer` exécute un nettoyage à toute sortie de portée, et `errdefer` ne le fait que si une erreur est sur le point d'être propagée. Comme en Go et en Rust, le traitement est explicite dans le texte ; la différence est que l'ensemble d'erreurs est un type du langage, que le compilateur peut déduire du corps de la fonction quand la signature n'écrit que `!T`.

La comparaison porte donc sur le degré de développement du flux et sur les conventions que le lecteur doit connaître. Sans étude de lecteurs, le bénéfice relatif d'une approche sur les autres, en lisibilité ou en sécurité de lecture, n'est pas établi : ces notations rendent le contrôle visible, à un degré différent.

## Why, soumis à la même grille

Nous examinons maintenant Why selon ces quatre dimensions, sur un cas précis.

### La situation

Un programme lit un document, en dérive une liste, l'affiche, puis doit libérer tout ce qu'il a alloué pour ce document. L'intention : `buf` et `ls` vivent le temps du traitement du document, puis disparaissent.

```why
func load() error {
  arena doc {
    buf := read(doc) or return
    ls := parse(doc, buf)
    show(ls)
  }
  return nil
}
```

La même structure en Zig :

```zig
fn load(gpa: std.mem.Allocator) !void {
  var doc: std.heap.ArenaAllocator =
      .init(gpa);
  defer doc.deinit();
  const buf = try read(doc.allocator());
  const ls = try parse(doc.allocator(), buf);
  show(ls);
}
```

Les deux programmes ont la même forme. L'arène est nommée, elle est passée aux fonctions qui allouent, et une seule libération couvre tout le document, y compris la sortie anticipée par `try` ou `or return`. La différence tient à qui écrit cette libération et à ce qui est vérifié ensuite. En Zig, l'auteur écrit `defer doc.deinit()` ; un oubli produit une fuite que `DebugAllocator` peut signaler à l'exécution. En Why, l'accolade du bloc est la libération, et le compilateur l'insère.

La Table 2 applique les quatre dimensions à cette même situation dans les cinq langages ; elle rend visible ce que chaque langage y place et ce qu'il y délègue.

| | **Notation** — durée de vie du document | **Vérification statique** — échappement | **Exécution** — qui récupère, quand | **Conventions** — contrat des fonctions |
|---|---|---|---|---|
| **C** | `malloc`/`free` écrits par l'auteur, rien dans le type. | aucun contrôle de durée de vie. | personne ; l'auteur doit libérer, fuite possible au retour anticipé. | qui libère, dans quel ordre. |
| **Go** | la mort est déléguée au ramasse-miettes. | l'analyse d'échappement contribue au choix pile/tas ; un échappement conduit à une allocation sur le tas plutôt qu'à un rejet. | le ramasse-miettes, à un moment non contrôlé. | le contrôle d'erreur ; la mémoire est à l'environnement. |
| **Rust** | propriété et emprunts dans les types ; `ls` peut emprunter `buf`. | une référence qui survit à son stockage est refusée. | `Drop` à la sortie de portée, sans collecteur. | emprunt ou propriété, déclaré dans la signature. |
| **Zig** | l'allocateur est un paramètre ; `defer doc.deinit()` est écrit par l'auteur. | accepte une tranche qui survit au `deinit` de son arène. | `deinit` à la sortie de portée, par le `defer` écrit par l'auteur. | ne pas garder de référence au-delà du `deinit` de son arène ; ne pas copier une valeur qui possède une arène puis libérer les deux copies. |
| **Why** | le bloc `arena doc` nomme la région ; `*T` sans région. | un échappement est refusé lorsque le stockage référencé ne survit pas à la frontière ; une `garde` permet le transfert de l'arène propriétaire. | à la sortie du bloc, toute sortie incluse : `why_arena_free`. | `read` reçoit `doc` comme arène ; la `garde` renvoie un résultat alloué. |

*Situation `load` : où chaque langage place la durée de vie du document (le cas `load` est présenté dans la section consacrée à Why).*

### Le contrat visible

Le bloc `arena doc { … }` nomme une région. Les allocations rattachées à cette région — celles produites par `doc.make`, ou par un appel comme `read(doc)` qui reçoit `doc` comme arène d'allocation — meurent à la fermeture de la région ; les valeurs simplement créées pendant l'exécution du bloc n'en font pas automatiquement partie. L'auteur n'écrit aucun `free`.

Le stockage alloué dans `doc` est récupéré lorsque le contrôle quitte la région, y compris par le retour anticipé illustré ici (`or return`) : l'accolade délimite la portée de la région, elle n'est pas une instruction que l'exécution atteint nécessairement avant la libération. À la sortie du bloc, le code émis ferme les canaux, joint les tâches, exécute les `defer`, libère les gardes, puis libère l'arène. Cet ordre décrit le nettoyage des sorties de portée prises en charge par le prototype ; la terminaison des tâches rejointes n'est pas établie par la règle de non-échappement.

Le type pointeur `*T` ne porte pas de variable de région : la durée de vie n'est pas dans la signature, elle est dans le bloc. Chez Tofte et Talpin [Tofte et Talpin 1997], la région est déjà une unité de durée de vie lexicale : un `letregion` est créé, puis libéré d'un seul coup à la fin de son bloc. Mais c'est le compilateur qui infère les régions et les inscrit dans les types. L'accolade de l'`arena` de Why joue le rôle de ce `letregion`. La différence tient à ce qui est écrit : dans Why, le programmeur nomme la région, et le type pointeur reste sans région. C'est une différence d'intégration, pas de mécanisme. Cyclone se place entre les deux : la région figure dans le type pointeur, les signatures sont polymorphes en régions, et le programmeur écrit une partie des annotations [Grossman et al. 2002]. Une arène de bibliothèque telle que `bumpalo` [Fitzgerald] reste une option prise au point d'appel. En Why, le bloc est obligatoire pour les valeurs nées à l'intérieur, et le contrôle d'échappement fait partie du langage.

### Ce que le compilateur vérifie

Pour la propriété de non-échappement considérée ici, l'invariant visé est le suivant :

> Une référence ne survit pas à la région qui possède son stockage.

La règle s'applique aux deux frontières qu'une référence peut franchir : l'accolade fermante d'un bloc, et un appel qui renvoie ou stocke la référence. Le diagnostic nomme la catégorie de valeur qui échappe (la liste, la carte, le pointeur, l'interface) et la frontière (le bloc ou l'appel).

### Un rejet et un retour par transfert de propriété

Le retour d'une collection dont le stockage appartient à l'appel est refusé :

```why
func head() []int {
  // la tranche ne sort pas de l'appel
  return []int{1}
}
```

Ce rejet illustre une restriction du modèle : la liste créée dans l'appel ne peut pas être renvoyée si son stockage appartient à cet appel. Il ne faut pas l'assimiler au rejet de tout retour de collection en Rust : Rust permet de transférer une collection possédée à l'appelant. En revanche, le retour d'une référence vers un stockage local qui ne survit pas à l'appel est rejeté. La comparaison porte ici sur la prévention des références pendantes, et non sur l'identité des programmes acceptés ou des diagnostics.

La version Zig de `head` est acceptée. La tranche renvoyée vise une mémoire que `deinit` libère au retour :

```zig
fn head(gpa: std.mem.Allocator) ![]i64 {
  var doc: std.heap.ArenaAllocator =
      .init(gpa);
  defer doc.deinit();
  const xs = try doc.allocator()
      .alloc(i64, 1);
  xs[0] = 7;
  return xs;
}
```

Avec Zig 0.16.0, ce programme compile et affiche 7 dans les trois modes, sans diagnostic. La lecture se fait pourtant après libération, et son comportement est indéfini. Zig rejette en revanche `return &x` sur une variable locale, avec le message *returning address of expired local variable 'x'*. Le contrôle porte sur l'adresse d'un local, pas sur la région d'une allocation.

La même forme en Why est refusée à la compilation :

```why
func head() []int {
  arena doc {
    xs := doc.make([]int, 1)
    xs[0] = 7
    return xs   // la tranche ne sort pas
  }
}
```

Ce rejet ne signifie pas que Zig ne peut pas renvoyer une collection. L'appelant passe son allocateur, et la tranche vit dans l'arène de l'appelant. Why fait de même avec un paramètre `arena` ou une garde. La différence porte sur la détection de l'erreur : en Why, à la compilation ; en Zig, par la discipline de l'auteur et, en partie, par les outils d'exécution.

Why propose un mécanisme pour renvoyer un résultat alloué : une `garde`, une valeur ordinaire qui contient sa propre arène et se déplace par `=` et `return`. L'arène suit la valeur ; la source est remise à zéro.

```why
struct Buf garde {
  xs []int
}

func build() Buf {
  arena doc {
    t := Buf
    t.xs = t.make([]int, 1)
    t.xs[0] = 7
    return t
  }
}

func main() int {
  b := build()
  return b.xs[0]
}
```

Ce programme est accepté et se termine par 7. Dans cet exemple, la liste appartient à l'arène de `t` (via `t.make`), pas à `doc` ; le retour transfère cette arène avec la `garde`, si bien que la fermeture de `doc` ne détruit pas le résultat. La même forme avec une structure ordinaire, dont la liste est allouée par `doc`, est refusée au `return` : `la tranche ne sort pas`. La `garde` contient son arène et l'emporte avec elle ; elle ne peut ni être lue après un déplacement (`garde déplacée`) ni être copiée (`la garde ne se copie pas`), car deux copies libéreraient la même arène deux fois.

En Zig, une structure peut contenir son `ArenaAllocator`. Rien n'empêche alors de la copier, puis de libérer les deux copies :

```zig
const Buf = struct {
  arena: std.heap.ArenaAllocator,
  xs: []i64,
  fn deinit(self: *Buf) void {
    self.arena.deinit();
  }
};

fn build(gpa: std.mem.Allocator) !Buf {
  var arena = std.heap.ArenaAllocator
      .init(gpa);
  const xs = try arena.allocator()
      .alloc(i64, 1);
  xs[0] = 7;
  return Buf{ .arena = arena, .xs = xs };
}

pub fn main(init: std.process.Init) !void {
  var b = try build(init.gpa);
  var c = b;
  defer b.deinit();
  defer c.deinit();
  std.debug.print("{d}\n", .{c.xs[0]});
}
```

Le compilateur accepte ce programme. En Debug et en ReleaseSafe, la double libération est signalée à l'exécution ; en ReleaseFast, elle ne l'est pas. Copier une `ArenaAllocator` n'est pas seulement un risque théorique : un bug de `pg.zig` était le résultat d'un pointeur pendant vers une `ArenaAllocator` copiée [Seguin 2024].

En Why, la même structure est une garde. `c := b` déplace la valeur et vide `b`. Relire `b` produit *garde déplacée*, et le compilateur insère une seule libération, à la fin du nom qui détient encore la garde. La double libération n'est pas détectée : elle ne peut pas s'écrire.

```why
func main() int {
  b := build()
  c := b
  return b.xs[0]   // garde déplacée
}
```

### Ce qui est vérifié, et ce qui ne l'est pas

Il faut distinguer trois statuts :

- **Why vise** une notation où certains contrats mémoire sont explicites dans une syntaxe régulière.
- **Le prototype implémente** le bloc `arena`, une règle d'échappement et une règle d'alias locale, sans annotation de région sur `*T`.
- **L'évaluation montre** que la suite de 90 répertoires de programmes de référence — qui inclut des programmes censés être rejetés avec le diagnostic attendu — passe, et que, sur 46 noyaux entiers, le rapport médian des temps d'exécution Why/C est d'environ 1,01. La révision du compilateur, la version du rapport et l'identifiant de la suite de tests sont fixés dans le rapport associé [Boussemart 2026] ; les binaires sont disponibles sur why.noematic.eu.

Ce résultat concerne ces noyaux entiers et ne mesure ni le coût des arènes ni l'ergonomie. La garantie est une règle ciblée par le vérificateur, implémentée et testée par cette suite de référence, mais **non prouvée** pour l'instant. Why ne fournit pas une vérification générale des emprunts partagés et exclusifs comparable au vérificateur d'emprunt de Rust, et ne couvre pas, dans ce périmètre, les données mutables partagées entre tâches.

### Why et Zig

Zig et Why partagent une thèse : la mémoire collective doit être visible dans le texte, sans ramasse-miettes ni comptage de références. Tous deux passent l'arène en paramètre, et tous deux libèrent un document entier en une fois. Zig s'arrête là et laisse au programmeur, aidé par les allocateurs de débogage, le soin de respecter les durées de vie. Why ajoute deux contrôles statiques : une référence ne sort pas de la région qui possède sa mémoire, et une garde se déplace sans se copier. Zig offre en échange une liberté que Why n'a pas. N'importe quel allocateur peut se substituer à un autre (tampon fixe, pages, malloc), et, pour la mémoire, l'acceptation d'un appel ne dépend pas du corps de l'appelé.

## Public visé et hypothèses ergonomiques

Why vise notamment les développeurs recherchant une notation régulière et une gestion mémoire explicite. Deux hypothèses ergonomiques en découlent : que la région nommée facilite l'identification du moment de libération, et que l'absence d'annotations de région sur les pointeurs réduise certains coûts d'écriture. Ces bénéfices doivent être évalués en tenant compte des restrictions d'échappement, des diagnostics et des programmes que le modèle rend plus difficiles à exprimer.

La question à trancher est donc : quelles obligations Why rend-il visibles, lesquelles vérifie-t-il, et quelles contraintes impose-t-il en échange ?

## Conclusion

La progression des langages n'est pas une course vers la réduction de syntaxe ni un marathon pour la contrainte absolue : c'est une question de savoir où chacun place les obligations d'un programme. C les laisse en grande partie à la discipline du programmeur ; Go en confie une partie au ramasse-miettes ; Rust les encode dans les types et les vérifie statiquement ; Zig les rend visibles dans la signature et délègue la durée de vie à la convention ; Why les attache à un bloc lexical, et laisse à la `garde` le soin de faire survivre une allocation par transfert.

Why ne doit pas être lu comme la synthèse des qualités des autres, mais comme un cas soumis à la même grille. Sa valeur se juge sur ce qu'il rend visible, ce que son compilateur détecte, et les restrictions qu'il impose — et sur ce qu'il ne prouve pas encore. La réduction du coût d'apprentissage, avec les études annoncées, reste une hypothèse à vérifier.

## Références

Boussemart, B. *Why: explicit regions without annotations, between C and Go*. Rapport, 2026 (à paraître) ; protocole d'évaluation et binaires sur <https://why.noematic.eu>.

Fitzgerald, N. *bumpalo, a bump allocator for Rust*. <https://github.com/fitzgen/bumpalo>

Grossman, D., Morrisett, G., Jim, T., Hicks, M., Wang, Y., and Cheney, J. *Region-based memory management in Cyclone*. In **PLDI 2002**, pp. 282–293. DOI 10.1145/512529.512563.

Jung, R., Jourdan, J.-H., Krebbers, R., and Dreyer, D. *RustBelt: securing the foundations of the Rust programming language*. **PACMPL** 2, POPL (2018), article 66. DOI 10.1145/3158154.

Seguin, K. *Learning Zig — Heap Memory & Allocators*, 2023. <https://www.openmymind.net/learning_zig/heap_memory/>

Seguin, K. *Be Careful When Assigning ArenaAllocators*, 2024. <https://www.openmymind.net/Be-Careful-When-Assigning-ArenaAllocators/>

Tofte, M., and Talpin, J.-P. *Region-based memory management*. **Information and Computation** 132, 2 (1997), 109–176. DOI 10.1006/inco.1996.2613.

Zhiyanov, A. *Allocators from C to Zig*. <https://antonz.org/allocators/>

Zig 0.16 Reference. *Zig Language Reference 0.16.0*. <https://ziglang.org/documentation/0.16.0/>

Zig 0.16 Release Notes. *0.16.0 Release Notes*. <https://ziglang.org/download/0.16.0/release-notes.html>
