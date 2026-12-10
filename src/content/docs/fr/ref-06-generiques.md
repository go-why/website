---
title: "Génériques"
weight: 106
---

# Génériques

`Pile[T]` est un texte et plusieurs fonctions concrètes. Le C ne voit que ces fonctions. La contrainte est une interface, pour qu'il n'y ait pas un second langage de contraintes.

> Un struct ou une fonction peut prendre des types. Ils sont instanciés à la compilation. La seule contrainte est une interface. Pas de spécialisation, pas de variadique de types, pas de code à la compilation. `comptime` n'existe pas.

> Le paramètre s'écrit `T`, ou `T Interface`. Plusieurs paramètres se séparent par une virgule. L'instanciation s'écrit au site : `Pile[int]`, `identique[int](v)`. Elle n'est pas devinée.

> Une méthode reprend les paramètres du struct, dans l'ordre : `func (me *Pile[T]) pousser`. Elle n'en ajoute pas.

```
struct Pile[T] { data []T, n int }

func (me *Pile[T]) pousser(a arena, v T) {
  me.data = a.append(me.data, v)
  me.n = len(me.data)
}

func main() int {
  arena a {
    p := Pile[int]
    p.pousser(a, 42)
    return p.data[0]
  }
}
```

> Dans le corps, un paramètre sans contrainte se copie, se passe, se range et se retourne. Une opération, une comparaison ou un champ sur lui est `pas une méthode`.

> Avec une contrainte, les méthodes de l'interface s'appellent sur la valeur. Le type concret doit avoir ces méthodes. Un argument qui est encore un paramètre porte cette contrainte, ou une interface qui en a les méthodes.

```
interface Parleur {
  dire() int
}

struct Bonjour { n int }

func (me Bonjour) dire() int {
  return me.n
}

struct Boite[T Parleur] { v T }

func (me *Boite[T]) mot() int {
  return me.v.dire()
}
```

`Boite[Bonjour]` s'instancie : `Bonjour` a `dire`. Un nom concret déjà pris porte le nom instancié : `id[int] est déjà déclaré`.

**Diagnostic.** `int est un type` — un paramètre porte le nom d'un type. `int n'est pas une interface` — la contrainte ne nomme pas une interface. `pas de spécialisation` — une méthode fixe le paramètre, `func (me *Pile[int]) pousser`. `Pile attend 1 type` — l'instanciation oublie un argument ; le nombre est celui des paramètres. `f attend 0 type` — une fonction écrite `f[int]` sans paramètre de type. `Compte attend 0 type` — un struct écrit `Compte[int]` sans paramètre. `id[int] est déjà déclaré` — un nom concret déjà pris, le nom porte l'instanciation. `pointeur : pas dans cette version` — un pointeur vers le paramètre, `*T` ; `*Pile[T]` reste un pointeur vers le struct. `pas une méthode` — une opération, une comparaison ou un champ sur un paramètre sans contrainte. `dire n'est pas une méthode de Parleur` — une méthode absente de la contrainte. `Bonjour n'a pas dire` — le type concret n'a pas la méthode. `U n'a pas dire` — un argument qui est encore un paramètre ne porte pas la contrainte.

**Pas dans cette version.** `*T`. La spécialisation. Le variadique de types. Le code à la compilation.