---
title: "Language complexity"
weight: 15
status: "published"
description: "Where does a language place the obligations a program carries — in the text, in static verification, at execution, or in convention? C, Go, Rust, Zig… and Why."
---

# Between Concision and Contracts: Where Do Languages Place Complexity?

<div class="callout">
  <strong>PDF version</strong>
  <p>This article is also available as a PDF.</p>
  <a class="btn" href="/paper/complexity-en.pdf" download>⬇ Download the PDF</a>
</div>

## Abstract

This article compares C, Go, Rust, and Zig, then examines Why, through a single lens: where does a language place the obligations a program carries — in the source text, in static verification, at execution time, or in convention? It applies a four-dimension grid (notation, static verification, execution, conventions) to concrete situations, including a memory case where Why ties allocations to a lexical block and returns an allocated result via a `guard`. This is a design essay and a qualitative reading, not a measured study: ergonomic benefits are stated as hypotheses, and the status of each guarantee — targeted, implemented, tested, unproven — is made explicit.

## Introduction: Beyond Line Count

The brevity of a program does not by itself characterize its simplicity. A compact notation can leave important obligations implicit; a more developed notation can make them visible and checkable. This article examines how C, Go, Rust, and Zig distribute these obligations across the program text, the compiler, execution, and usage conventions, then situates Why within this distribution.

Zig is chosen because it addresses the same problem as Why, collective release without a garbage collector, by a different means: explicitly passed allocators, without static lifetime checks.

The guiding intuition distinguishes the useful information a program expresses from the comprehension effort it demands; these two dimensions are not interchangeable, and the article keeps them separate.

A "contract," in the sense used here, is what a program requires of its environment or its reader to remain correct: a memory obligation, an ordering constraint, a lifetime requirement, or a precondition. The question becomes less "how many lines?" and more "where is this contract written, checked, or left to convention?"

The comparison covers four dimensions:

- **Notation**: how is the intention written?
- **Static verification**: which obligations does the compiler enforce?
- **Execution**: which mechanisms support these obligations dynamically (collection, bounds, concurrency)?
- **Conventions**: what remains the responsibility of the API author and the reader?

## The Current Landscape: C, Go, Rust, and Zig

To understand the current trajectories, we analyse four distinct approaches that have shaped the evolution of software.

### The C model: compactness and delegation of contracts

C represents the compact-notation approach. Although its declarations can be hard to parse (function pointers like `int (*f)(int);` are a classic example), the language offers a minimalist structure. Its defining characteristic is that important contracts (memory management, pointer lifetimes) do not appear in the types themselves: they are delegated to documentation conventions or to the developer's discipline. The complexity is therefore "extra-syntactic": it does not appear in the syntax.

### The Go model: uniformity, with part of the obligations delegated to execution

Go is designed for a deliberately regular syntax and linear declarations: by separating the syntax of types more cleanly from that of expressions, it facilitates collective reading and automated analysis.

This model should not be reduced to syntax alone. On the four dimensions: the **notation** is simple and uniform; the **static verification** does not expose an ownership and borrowing system comparable to Rust's; **execution** handles part of the memory obligations through a garbage collector — the moment of reclamation is not fixed by a scope exit, but the programmer influences the collector through allocation profiles and parameters (`GOGC`, `GOMEMLIMIT`); the **conventions** — notably error handling — remain the programmer's responsibility. Go's simplicity is therefore partly a matter of delegating lifetime obligations to the environment, not merely making them more readable in the text.

### The Rust model: rich expressions and targeted guarantees

Rust focuses on defining contracts. It encodes ownership and borrowing constraints that the compiler checks to prevent certain classes of memory errors; these guarantees do not constitute a general proof of program correctness — memory leaks, for example, remain possible in safe Rust code. The borrow checker controls liveness, aliasing (shared or exclusive), and the move rule; RustBelt provides a machine-checked proof for a realistic fragment of the language, not the whole [Jung et al. 2018].

In return, this rigour comes with a richer syntax and a higher learning curve: the difficulty is shifted to writing and understanding types.

### The Zig model: visible allocation, lifetime by convention

Zig has no default global allocator. Every function that allocates receives a `std.mem.Allocator` as a parameter [Zhiyanov]. Allocation is therefore visible in the signature and at the call site. `std.heap.ArenaAllocator` groups allocations and releases them all with a single `deinit()` [Zig 0.16 Reference]. `defer` and `errdefer` place this release on every scope exit, including early exits via `try`. The lifetime contract remains a convention: the language reference states that it is the programmer's responsibility not to access memory that is no longer available [Zig 0.16 Reference]. Zig 0.16 now rejects the trivial return of the address of a local variable, and announces further errors of this kind [Zig 0.16 Release Notes]. In Debug mode, `DebugAllocator` reports leaks and double frees at execution time [Seguin 2023]. All the Zig examples in this article target Zig 0.16.0.

## The Anatomy of Complexity

To assess the quality of a language, it is useful to observe how different structures and behaviours are expressed. It is not only the syntax that creates complexity, but how it interacts with the developer's mental model.

### Declarations and functions

The differences between languages are visible from the declaration of a local variable or a callable value (Table 1).

| Intention | C | Go | Rust | Zig |
|---|---|---|---|---|
| **Local integer (mutable)** | `int x = 3;` | `x := 3` | `let mut x: i32 = 3;` | `var x: i32 = 3;` |
| **Function (signature)** | `int f(int x)` | `func f(x int) int` | `fn f(x: i32) -> i32` | `fn f(x: i32) i32` |
| **Callable value** | `int (*f)(int);` | `var f func(int) int` | `let f: fn(i32) -> i32;` | `var f: *const fn (i32) i32 = &g;` |

*Declaration examples for similar intentions (the Zig column uses Zig 0.16 forms); differences in mutability, representation, and function values are discussed in the text.*

Go declarations separate the syntax of types from that of expressions more cleanly, making some declarations more linear. But a declaration that is easier to read does not by itself demonstrate that an entire language is easier to learn: this is a local notational advantage, not a global ergonomic conclusion.

Zig is explicit in its declarations: a local variable names its type (`var x: i32 = 3;`), a function writes its return type after the parameter list (`fn f(x: i32) i32`), and a callable value is a function pointer (`var f: *const fn (i32) i32 = &g;`).

On representation, the comparison is about syntactic form, not full equivalence: using `int` in C and Go and `i32` in Rust does not establish representational equivalence; the table compares declaration forms here. A function value in Go can reference a function and capture variables from its environment, which is not simply a different orthography of C's function pointer.

### Punctuation and formatting

The automatic insertion of most semicolons and the use of `gofmt` reduce the punctuation and formatting decisions left to the author. Semicolons do exist in Go's grammar; they are generally inserted automatically by the lexer, and this rule constrains the placement of certain braces. `gofmt` provides standardised formatting; its presentation conventions should not be confused with the language's syntactic obligations.

Its effect on productivity and comprehension is not measured here. At the opposite end, Rust distinguishes statements from expressions: composing expressions allows returning a value without an explicit `return` statement. This is an expression-based composition that demands a cognitive investment to interpret the constraints.

### Error handling

Go typically develops error handling in a conditional block (`if err != nil`): each branch is visible in the text. Rust offers a compact propagation notation with `?`, while still allowing explicit handling through pattern matching (`match`). The `?` operator does not erase propagation: it marks it explicitly, in a compact form, while potentially causing an early return and converting the error to the expected type.

Zig signals errors with types: a call that can fail returns an error union `!T`; `try` propagates the error, and `catch` captures it for local handling. `defer` runs a cleanup on every scope exit, and `errdefer` runs it only when an error is about to propagate. Like Go and Rust, the handling is explicit in the text; the difference is that the set of errors is a type of the language, which the compiler can infer from the function body when the signature only writes `!T`.

The comparison therefore concerns the degree of flow development and the conventions the reader must know. Without a reader study, the relative benefit of one approach over the others — in readability or reading safety — is not established: these notations make the check visible, to different degrees.

## Why, Under the Same Grid

We now examine Why along these four dimensions, on a specific case.

### The situation

A program reads a document, derives a list from it, displays it, then must release everything it allocated for that document. The intention: `buf` and `ls` live for the duration of the document's processing, then disappear.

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

The same structure in Zig:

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

Both programs have the same shape. The arena is named, it is passed to the functions that allocate, and a single release covers the whole document, including the early exit via `try` or `or return`. The difference lies in who writes this release and what is checked afterwards. In Zig, the author writes `defer doc.deinit()`; an oversight produces a leak that `DebugAllocator` can report at execution time. In Why, the block's brace is the release, and the compiler inserts it.

Table 2 applies the four dimensions to this same situation in the five languages; it makes visible what each language places there and what it delegates.

| | **Notation** — lifetime of the document | **Static verification** — escape rejected | **Execution** — who reclaims, when | **Conventions** — function contract |
|---|---|---|---|---|
| **C** | `malloc`/`free` written by the author, nothing in the type. | no lifetime check. | no one; the author must free, leak possible on early return. | who frees, in what order. |
| **Go** | death delegated to the garbage collector. | escape analysis contributes to stack/heap choice; an escape leads to a heap allocation rather than a rejection. | the garbage collector, at an uncontrolled time. | error handling; memory is the environment's. |
| **Rust** | ownership and borrows in the types; `ls` can borrow `buf`. | a reference that outlives its storage is rejected. | `Drop` at scope exit, no collector. | borrow or ownership, declared in the signature. |
| **Zig** | the allocator is a parameter; `defer doc.deinit()` is written by the author. | accepts a slice that outlives its arena's `deinit`. | `deinit` at scope exit, via the author's `defer`. | do not keep a reference beyond the `deinit` of its arena; do not copy a value that owns an arena then free both copies. |
| **Why** | the `arena doc` block names the region; `*T` without a region. | an escape is rejected when the referenced storage does not survive the boundary; a `guard` enables transfer of the owning arena. | at block exit, all exits included: `why_arena_free`. | `read` receives `doc` as the arena; the `guard` returns an allocated result. |

*`load` situation: where each language places the document's lifetime (the `load` case is presented in the Why section).*

### The visible contract

The `arena doc { … }` block names a region. Allocations tied to this region — those produced by `doc.make`, or by a call like `read(doc)` that receives `doc` as its allocation arena — die at the region's close; values merely created during the block's execution are not automatically part of it. The author writes no `free`.

Storage allocated in `doc` is reclaimed when control leaves the region, including through the early return illustrated here (`or return`): the closing brace delimits the region's scope; it is not an instruction that execution necessarily reaches before reclamation. At block exit, the emitted code closes channels, joins tasks, executes `defer` statements, frees the guards, then frees the arena. This order describes the supported scope-exit cleanup in the prototype; task termination upon join is not established by the non-escape rule.

The pointer type `*T` carries no region variable: lifetime is not in the signature, it is in the block. In Tofte and Talpin [Tofte and Talpin 1997], the region is already a unit of lexical lifetime: a `letregion` is created, then released all at once at the end of its block. But it is the compiler that infers the regions and writes them into the types. The brace of Why's `arena` plays the role of this `letregion`. The difference lies in what is written: in Why, the programmer names the region, and the pointer type stays region-free. This is a difference of integration, not of mechanism. Cyclone sits between the two: the region appears in the pointer type, signatures are region-polymorphic, and the programmer writes part of the annotations [Grossman et al. 2002]. A library arena such as `bumpalo` [Fitzgerald] remains an option taken at the call site. In Why, the block is mandatory for values born inside, and the escape check is part of the language.

### What the compiler checks

For the non-escape property considered here, the targeted invariant is:

> A reference does not outlive the region that owns its storage.

The rule applies to the two boundaries a reference can cross: the closing brace of a block, and a call that returns or stores the reference. The diagnostic names the category of escaping value (the list, the map, the pointer, the interface) and the boundary (the block or the call).

### A rejection and a return via ownership transfer

Returning a collection whose storage belongs to the caller is rejected:

```why
func head() []int {
  // the slice does not escape the call
  return []int{1}
}
```

This rejection illustrates a restriction of the model: a list created in the call cannot be returned if its storage belongs to that call. This should not be conflated with the rejection of all collection returns in Rust: Rust allows transferring an owned collection to the caller. However, returning a reference to local storage that does not survive the call is rejected. The comparison here concerns the prevention of dangling references, not the identity of accepted programs or diagnostics.

The Zig `head` is accepted. The returned slice targets memory that `deinit` frees on return:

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

With Zig 0.16.0, this program compiles and prints 7 in all three modes, with no diagnostic. The read is nevertheless performed after the free, and its behaviour is undefined. Zig does, however, reject `return &x` on a local variable, with the message *returning address of expired local variable 'x'*. The check is on the address of a local, not on the region of an allocation.

The same shape in Why is rejected at compile time:

```why
func head() []int {
  arena doc {
    xs := doc.make([]int, 1)
    xs[0] = 7
    return xs   // the slice does not escape
  }
}
```

This rejection does not mean that Zig cannot return a collection. The caller passes its allocator, and the slice lives in the caller's arena. Why does the same with an `arena` parameter or a guard. The difference lies in the detection of the error: in Why, at compile time; in Zig, by the author's discipline and, in part, by the runtime tools.

Why offers a mechanism for returning an allocated result: a `guard`, an ordinary value that contains its own arena and moves via `=` and `return`. The arena follows the value; the source is reset to zero.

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

This program is accepted and terminates with 7. In this example, the list belongs to `t`'s arena (via `t.make`), not to `doc`; the return transfers that arena with the `guard`, so the close of `doc` does not destroy the result. The same shape with an ordinary struct, whose list is allocated by `doc`, is rejected at the `return`: `the slice does not escape`. The `guard` contains its arena and carries it with it; it can neither be read after a move (`moved guard`) nor be copied (`the guard does not copy`), since two copies would free the same arena twice.

In Zig, a struct can contain its own `ArenaAllocator`. Nothing then prevents copying it and freeing both copies:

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

The compiler accepts this program. In Debug and ReleaseSafe, the double free is reported at execution time; in ReleaseFast, it is not. Copying an `ArenaAllocator` is not only a theoretical hazard: a bug in `pg.zig` was the result of a dangling pointer to a copied `ArenaAllocator` [Seguin 2024].

In Why, the same struct is a guard. `c := b` moves the value and empties `b`. Re-reading `b` yields *moved guard*, and the compiler inserts a single free, at the end of the name that still holds the guard. The double free is not detected: it cannot be written.

```why
func main() int {
  b := build()
  c := b
  return b.xs[0]   // moved guard
}
```

### What is verified, and what is not

Three statuses must be distinguished:

- **Why targets** a notation in which certain memory contracts are explicit in a regular syntax.
- **The prototype implements** the `arena` block, an escape rule, and a local aliasing rule, without region annotation on `*T`.
- **The evaluation shows** that the suite of 90 program directories — including programs expected to be rejected with the expected diagnostic — passes, and that, on 46 integer kernels, the median Why/C execution-time ratio is approximately 1.01. The exact compiler revision, report version, and test-suite identifier will be specified in the associated report [Boussemart 2026]; binaries are available at why.noematic.eu.

This result concerns these integer kernels and measures neither the cost of arenas nor ergonomics. The guarantee is a rule targeted by the verifier, implemented and tested by this reference suite, but **not proven** yet. Why does not provide a general verification of shared and exclusive borrows comparable to Rust's borrow checker, and does not cover, within this scope, mutable data shared between tasks.

### Why and Zig

Zig and Why share a thesis: collective memory must be visible in the text, without a garbage collector or reference counting. Both pass the arena as a parameter, and both release a whole document at once. Zig stops there and leaves it to the programmer, aided by debug allocators, to respect the lifetimes. Why adds two static checks: a reference does not leave the region that owns its memory, and a guard moves without being copied. In exchange, Zig offers a freedom that Why does not have. Any allocator can be substituted for another (fixed buffer, pages, malloc), and, for memory, whether a call is accepted does not depend on the body of the callee.

## Target audience and ergonomic hypotheses

Why targets in particular developers seeking a regular notation and explicit memory management. Two ergonomic hypotheses follow: that a named region facilitates identifying the moment of release, and that the absence of region annotations on pointers reduces certain writing costs. These benefits must be evaluated taking into account the escape restrictions, the diagnostics, and the programs the model makes harder to express.

The question to resolve is therefore: which obligations does Why make visible, which does it verify, and what constraints does it impose in return?

## Conclusion

The progression of languages is not a race toward syntax reduction nor a marathon toward absolute constraint: it is a question of where each language places a program's obligations. C largely leaves them to the programmer's discipline; Go delegates part of them to the garbage collector; Rust encodes them in the types and verifies them statically; Zig makes them visible in the signature and delegates lifetime to convention; Why ties them to a lexical block, and leaves to the `guard` the task of making an allocation survive by transfer.

Why should not be read as the synthesis of others' qualities, but as a case subjected to the same grid. Its value is judged by what it makes visible, what its compiler detects, and the restrictions it imposes — and by what it has not yet proven. The reduction of learning cost, with the announced studies, remains a hypothesis to be verified.

## References

Boussemart, B. *Why: explicit regions without annotations, between C and Go*. Technical report, 2026 (forthcoming); evaluation protocol and binaries at <https://why.noematic.eu>.

Fitzgerald, N. *bumpalo, a bump allocator for Rust*. <https://github.com/fitzgen/bumpalo>

Grossman, D., Morrisett, G., Jim, T., Hicks, M., Wang, Y., and Cheney, J. *Region-based memory management in Cyclone*. In **PLDI 2002**, pp. 282–293. DOI 10.1145/512529.512563.

Jung, R., Jourdan, J.-H., Krebbers, R., and Dreyer, D. *RustBelt: securing the foundations of the Rust programming language*. **PACMPL** 2, POPL (2018), article 66. DOI 10.1145/3158154.

Seguin, K. *Learning Zig — Heap Memory & Allocators*, 2023. <https://www.openmymind.net/learning_zig/heap_memory/>

Seguin, K. *Be Careful When Assigning ArenaAllocators*, 2024. <https://www.openmymind.net/Be-Careful-When-Assigning-ArenaAllocators/>

Tofte, M., and Talpin, J.-P. *Region-based memory management*. **Information and Computation** 132, 2 (1997), 109–176. DOI 10.1006/inco.1996.2613.

Zhiyanov, A. *Allocators from C to Zig*. <https://antonz.org/allocators/>

Zig 0.16 Reference. *Zig Language Reference 0.16.0*. <https://ziglang.org/documentation/0.16.0/>

Zig 0.16 Release Notes. *0.16.0 Release Notes*. <https://ziglang.org/download/0.16.0/release-notes.html>
