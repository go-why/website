---
title: "Generics"
weight: 106
---

`Pile[T]` is one text and several concrete functions. The C sees only those functions. The constraint is an interface, so that there is no second constraint language.

> A struct or a function may take types. They are instantiated at compile time. The only constraint is an interface. No specialization, no type variadics, no compile-time code. `comptime` does not exist.

> The parameter is written `T`, or `T Interface`. Several parameters are separated by a comma. The instantiation is written at the site: `Pile[int]`, `identique[int](v)`. It is not inferred.

> A method takes the struct's parameters, in order: `func (me *Pile[T]) pousser`. It does not add one.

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

> In the body, a parameter without a constraint is copied, passed, stored and returned. An operation, a comparison or a field on it is `not a method`.

> With a constraint, the interface's methods are called on the value. The concrete type must have these methods. An argument that is still a parameter carries this constraint, or an interface that has its methods.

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

`Boite[Bonjour]` instantiates: `Bonjour` has `dire`. A concrete name already taken carries the instantiated name: `id[int] is already declared`.

**Diagnostic.** `int is a type` — a parameter carries the name of a type. `int is not an interface` — the constraint does not name an interface. `no specialization` — a method fixes the parameter, `func (me *Pile[int]) pousser`. `Pile expects 1 type` — the instantiation forgets an argument; the number is the number of parameters. `f expects 0 types` — a function written `f[int]` with no type parameter. `Compte expects 0 types` — a struct written `Compte[int]` with no parameter. `id[int] is already declared` — a concrete name already taken, the name carries the instantiation. `pointer: not in this version` — a pointer to the parameter, `*T`; `*Pile[T]` stays a pointer to the struct. `not a method` — an operation, a comparison or a field on a parameter without a constraint. `dire is not a method of Parleur` — a method absent from the constraint. `Bonjour has no dire` — the concrete type does not have the method. `U has no dire` — an argument that is still a parameter does not carry the constraint.

**Not in this version.** `*T`. Specialization. Type variadics. Compile-time code.