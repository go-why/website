---
title: "Concurrency"
weight: 108
---

The thread is that of the system. Why has no scheduler: the ceiling stays that of C. The brace that launches waits: the author writes no handle. The channel copies or moves, so that a pointer does not enter another thread's arena.

> A thread is launched with `thread call`. The thread has its stack and its `arena thread`, which dies when its call returns. No goroutine. No growable stack. No scheduling runtime.

> The brace that contains the `thread` waits for it. An `if`, an `else`, an `arena`, a `select` arm and the body of a function are such braces. The body of a `for` is not.

> `chan[T](n)` opens `n` slots. The queue does not grow. `n` zero is a rendezvous: the value is copied, then both continue.

> Copying is `the guard does not copy`. `=` and `return` move it. The source becomes empty. The compiler closes it at the end of the name that holds it. The author does not write `close`.

> `c.send(v)` returns `error`. A full queue blocks. `nil` means `v` entered. `c.receive()` returns `(T, error)`. An empty queue blocks.

> The element of a channel is an `int`, a `bool`, a `u8`, a `chan`, an `entree`, a `sortie`, or a struct whose every field is in this list. Another element — a `string`, an `error`, a slice, a map, a pointer or an interface — is `not in this version`. The send copies an `int`, a `bool` or a `u8`. It moves a guard. A struct is handled field by field.

> `p := freeze(x)` moves `x`. `freeze` marks the storage. A write that reaches this storage is `freeze`.

> `arena shared name { }` dies at the brace, after waiting for the threads launched inside. `name.make` and `name.append` stay on the thread that opened the block.

> `select` returns an `error`. The first ready arm, in text order, runs. No `default`.

**Diagnostic.** `thread expects a call` — `thread` without a call. `the guard does not copy` — copying a channel. `moved guard` — sending or receiving on an empty name. `the channel stays a name` — a channel in a field, a slice or a map. `the pointer does not escape` — an argument that does not survive the call. `shared arena` — passing a shared arena to a `thread`. `select expects an arm` — `select` without an arm. `case outside select` — `case` outside `select`. `alias` — a write to a `freeze` storage that still has a mutable alias.

**Not in this version.** `entree[T](n)` and `sortie[T](n)`. The goroutine. The growable stack. The scheduler.
