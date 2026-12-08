---
title: "Lean 4"
weight: 35
status: "published"
description: "A library formalized in Lean 4, called from a Why package. The invariants are proven on the Lean side."
---

# Lean 4

A library formalized in Lean 4, called from a Why package.

The invariants of the state — every borrowed book is in the catalogue, a book is borrowed at most once — are **proven on the Lean side**. Why does not re-prove them: it dispatches requests and calls the exported functions. Lean decides, Why orchestrates.

## Why this works

One sentence carries the reason: in Lean, a precondition is a **type**, not a comment.

```lean
structure Lib where
  books : List Nat                  -- catalogue
  loans : List (Nat × Nat)          -- (book, member)
  loansInBooks : ∀ l ∈ loans, l.1 ∈ books      -- inv1 : every borrowed book is in the catalogue
  nodup : (loans.map Prod.fst).Nodup           -- inv2 : a book is borrowed at most once

def Lib.addBook (s : Lib) (b : Nat) (_pre : b ∉ s.books) : Lib
def Lib.borrow (s : Lib) (b m : Nat)
    (h1 : b ∈ s.books) (h2 : b ∉ s.loans.map Prod.fst) : Lib
```

Both invariants are **fields** of the struct, each carrying its proof. `addBook` and `borrow` take their precondition as a parameter: a call that would violate it does not build. The state cannot reach a false invariant, because the state only exists together with its proof.

This is not verification at run time. The construction itself is what gets refused.

## What the boundary leaves

The exported API crosses an FFI of three types. Nothing of the proof crosses it mechanically.

```lean
@[export lean_lib_add_book]
def apiAddBook (b : UInt32) : BaseIO UInt32 := do
  let s ← libRef.get
  if h : b.toNat ∈ s.books then
    return 1
  else
    libRef.set (s.addBook b.toNat h)
    return 0
```

On the Lean side, `s.addBook b.toNat h` is well typed: `h` is the proof that `b` is not in the catalogue yet. On the Why side, the call returns an `int` — `0` ok, `1` book already present. The precondition becomes a return value again.

What replaces the proof on the other side is an executable contract: the test.

## The Why package

```
extern func lib_init() int
extern func lib_add_book(b int) int
extern func lib_borrow(b int, m int) int
extern func lib_give_back(b int)
extern func lib_loans_json() string
```

The `lib.c` shim translates Why calls into the Lean API. The `lean_object` and `lean_string_object` layouts are copied by hand into `lib.c` — only `m_tag` and `m_data`/`m_length` matter here; they come from `include/lean/lean.h` of the toolchain.

The `extern` convention is the language's:

- `int` ↔ `intptr_t`;
- a `string` passed in is `const uint8_t *` then `intptr_t` (pointer, length);
- a `string` returned is `struct why_raw { uint8_t *p; intptr_t n; }`.

## Layout

```
library/            the Lean project (lake), toolchain v4.36.0 pinned by lean-toolchain
  Library/Model.lean    the machine: state, invariants, proofs
  Library.lean          the exported API (@[export lean_lib_*])
why-lib/            the Why package
  lib.wc / lib.c        shim: initialisation + exported functions in the Why convention
  http.c                HTTP headers and separators (the Why lexer has no escaping)
  os.wc / os.c          sockets (Listen, Accept, Dial, Read, Write)
  serve.wc              the server: request dispatch, one thread per connection
  main.wc               the test: six requests, weight 42
  link                  written by build.sh, absolute paths (gitignored)
server.c            the old C server — history, it no longer binds the current API
test-lean/          small Lean theorems, sandbox
build.sh            one command: lake build, writes link, why run
```

`server.c` is here for a reason: it is the C server that bound the Lean library before the Why package. Between two toolchain versions its symbols moved — renamed, changed arity, removed. It no longer binds the current API. That is what motivated treating the Lean FFI as an implementation detail behind a test, not as a contract.

## Build and run

Prerequisites: `elan` — which will provide the toolchain pinned by `library/lean-toolchain` — and the `why` binary on the PATH.

```sh
./build.sh          # lake build Library:static, writes why-lib/link, why run
./build.sh build    # same without running the test
```

The test returns **42**: the server serves six requests — add a book, duplicate refused, borrowing an unknown book refused, borrowing, reading the loans as JSON, giving back. Each correct answer carries its weight: `1 + 2 + 4 + 8 + 16 + 11 = 42`.

Two build traps, both handled by `build.sh`:

- `lake clean` deletes the static archive. That is why `build.sh` calls `lake build Library:static` and not `lake build` alone: a plain `lake build` only rebuilds the olean.
- `why-lib/link` holds the absolute paths of the machine's elan toolchain. It is rewritten on every `build.sh` and kept out by `.gitignore`.

## What is not here

- No proof crossing the FFI. The type `int`, the type `string`, the type `[]u8` — three types, nothing else.
- No second checker on the Why side. Why does not re-decide anything: it calls.
- No movable toolchain. `lean-toolchain` pins a version; `elan` resolves it.