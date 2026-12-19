---
title: "Values"
weight: 102
---

A single number, the machine-word integer. `string` is bytes, not Unicode text. The header of a slice or a map carries its arena, so that the life of the bytes has a name.

> An integer literal is written in decimal: `010` is ten, not eight. An integer literal that does not fit in an `int` is `integer too large`.

> | Kind | Note |
> |---|---|
> | `nil` | Absence. Only inhabitant of `error` without error. |
> | `bool` | `true`, `false`. |
> | `int` | Signed machine-word integer. Only number. |
> | `u8` | Byte. For buffers. A `'a'` literal is a `u8`. |
> | `string` | Immutable bytes, known length. Not Unicode text. |
> | `error` | A value. Compared with `==`. Not an exception. |
> | struct | Value, copied on assignment. |
> | `*T` | Pointer to a `T` living in a visible arena. |
> | `[]T` | Slice: pointer, length, owning arena. |
> | `map[K]V` | Map. Same header as the slice. |
> | `chan[T]` | Bounded queue. Guard. A name. |
> | `entree[T]` | Write end. Copied. Born empty. |
> | `sortie[T]` | Read end. Copied. Born empty. |
> | interface | Pointer to the value, pointer to the vtable. |
> | `Id` | Index in a document table. Not a pointer. |

```
func somme(a, b int) int {
  return a + b
}

func main() int {
  q := 7 / 2
  r := 7 % 2
  u := 10 + (0 - 3)
  z := 10 + (0 - 7) / 2
  return somme(q, r) + u + z
}
```

`/` and `%` truncate toward zero. `-n` is the unary. `0 - n` is allowed. Operands evaluate left to right.

> Signed integers wrap. `+`, `-`, `*` and the unary return the word that carries the remainder of the division by two raised to the width of the word: `cc` is called with `-fwrapv`. An overflow is not a fault. The unary of the smallest word returns that same word, and so does the `/` of that word by `(0 - 1)`; its `%` returns zero. The unary carries its sign in the magnitude of the literal: the smallest word is written `0 - 9223372036854775807 - 1`, because `9223372036854775808` is `integer too large`.

> `==` requires two values of the same kind. `!=`, `<`, `>`, `<=`, `>=` are the signs of C. `<`, `>`, `<=`, `>=` compare two integers. `&&` and `||` short-circuit.

> `if` takes a boolean. The block runs when it is true. `else` is the other block, on the same line as `}`. `else if` chains.

```
func main() int {
  n := 3
  if n > 1 {
    n = n + 39
  }
  return n
}
```

> `for` repeats the block while the boolean is true. The step is a statement of the body. No `break`.

> `for x in xs` copies the slice before the first turn. `x` is the element, a name of the body. `for i, x in xs` also binds the index before the element.

> `x[i]` reads. `i` is an `int`. The element of a slice has the type `T`. The element of a string is a `u8`. `len(x)` returns an `int`.

**Diagnostic.** `index out of range` — an index outside `0 .. len-1`, including negative.

> A string literal is the bytes between the quotes. Five escapes name one byte: `\n` `\t` `\r` `\\` `\'`. A character literal is written between single quotes and has the type `u8`: `'a'`, `'9'`, `'\n'`.

**Diagnostic.** `bad escape` — a `\` followed by anything else. `malformed character` — more than one byte between the single quotes. `unterminated character` — a single quote with no closing one.

> `u8(x)` and `int(x)` move a scalar from one type to the other. Both take an `int` or a `u8`, and the same type passes as it is. `u8(x)` renders a `u8`; an `x` outside `0 .. 255` is the host fault `byte out of 0..255`. `int(x)` renders an `int`. `bool` does not enter.

**Diagnostic.** `u8 expects an int`, `int expects an u8` — a type that is neither `int` nor `u8`.

> `&`, `|`, `^`, `<<` and `>>` are the bitwise operators. Both operands are of the same kind, an `int` or a `u8`, and the operator returns that kind. `|` and `^` bind like `+` and `-`; `&`, `<<` and `>>` bind like `*`, `/` and `%`. The right shift of a negative is arithmetic: the sign stays. A `&` is not a form of `&&`.

**Diagnostic.** `expected int or u8` — an operand of another kind. `bitwise: %s and %s` — the two operands of different kinds. `shift out of width` — a negative count, or a count as large as the width of the kind: eight for a `u8`, the width of the machine word for an `int`.

> `map[K]V` is a map. `K` is an `int` or a `string`. `m[k]` reads. `m[k] = v` writes a key already present. An absent key is a host fault. The map does not grow.

> `x = y` copies the value. `x` is a variable or a field. `x += y` is `x = x + y`. The same family: `-=`, `*=`, `/=`, `%=`.

> `p := *T` is the null pointer. `*p` reads. `*p = v` writes. Reading or writing the null pointer is the fault `null pointer`.

**Diagnostic.** `null pointer` — reading or writing the null pointer.

**Not in this version.** `**T`, or a pointer to a slice, a map, a string, an error or an interface. No float. No bitwise compound family: `&=` `|=` `^=` `<<=` `>>=`.
