---
title: "Simpler, not shorter"
weight: 55
status: "published"
description: "Rob Pike's five rules measured against a real compiler: Why keeps them, and the central file still grew."
---

# Simpler, not shorter

*Pike's five rules, measured on a real language.*

*Why "following the Unix rules of the art" does not reduce the code — it moves the complexity. And where it lands.*

## The wager

Rob Pike, *Notes on Programming in C* (1989): five rules.

1. You can't tell where a program spends its time.
2. Measure before optimizing.
3. Fancy algorithms are slow when n is small.
4. Fancy algorithms are buggier.
5. Data dominates.

They are paraphrased here and quoted verbatim where they carry a verdict. The common thread is the same throughout: restraint. Measure before optimizing. Prefer the simple. Put the effort into the data, not the algorithm.

One line often accompanies rules 3 and 4: "When in doubt, use brute force", attributed to Ken Thompson[^brute].

[^brute]: The printed reference exists: Jon Bentley, "Bumper-Sticker Computer Science", *Communications of the ACM* 28 (9), September 1985, p. 896, under the heading *Coding*. Bentley collects reader advice, and gives the attribution "to the best of my knowledge". What no source establishes is the link to Pike: Eric Raymond, in *The Art of Unix Programming*, attaches it to rule 4 alone.

One can recite those five rules. One can also **measure** them against a real codebase. That is what we did on **Why**: a small systems language — C's syntax, Go's declarations, **zero external dependencies**, 37,670 lines of Go at the revision we diagnose, `b570c46^`. Its spec states the bet up front:

> "Pas de ramasse-miettes, pas de borrow checker, pas d'héritage. La seule idée en plus est le bloc `arena`."
> (No garbage collector, no borrow checker, no inheritance. The one idea on top is the `arena` block.)

This is ideal terrain: a project that *claims* to follow these rules. Let's check.

## The score

| Rule | Verdict |
|---|---|
| 1. You can't tell where a program spends its time | nothing to prove |
| 2. Measure before optimizing | held — and the measurement earned it |
| 3. Fancy algorithms are slow when n is small | held |
| 4. Fancy algorithms are buggier | held |
| 5. Data dominates | held — and paying |

No percentage and no average: there is no scale here, and averaging judgements would manufacture one. One word per rule, pinned at the moment of diagnosis — revision `b570c46^`, when the god-struct was still in place. These verdicts say where the effort went, not how much of it there was. The line counts come from `find . -name '*.go' | xargs wc -l`, over the pair `b570c46^` / `b570c46`.

Rules 3 and 4 can be checked mechanically: does the compiler use exotic data structures? Two commands, at `b570c46^`:

```text
$ grep -oh 'map\[' internal/wc/*.go | wc -l
519
$ grep -rinE '\b(skiplist|b-tree|rbtree|trie|
               priority-queue|union-find|rope|bitset|graph|dag)\b' \
    --include='*.go' .
./internal/build/build.go:182:// collectImports resolves
   the import graph rooted at the package in files and
```

519 occurrences of `map[` in `internal/wc`, the checker's package, and a single hit on exotic-structure names across the whole Go of the repository — the word *graph*, in a comment. Those two commands leave something visible, after two reservations[^grep]: no structure other than the AST, the maps and the slices.

[^grep]: Two reservations, so as not to make them say more than they say. The first counts occurrences of the `map[` syntax, not distinct tables. The second searches for **names**: it establishes the absence of names, not the absence of structures — a union-find would be written without that word.

That is little, and it fits the list Pike gives — complete "for almost all practical programs", he writes: *array*, *linked list*, *hash table*, *binary tree* ([the note](http://doc.cat-v.org/bell_labs/pikestyle)). Slices and maps are two of them, the AST is a tree in the broad sense, and nothing else appears.

What that function solves is a descent over directories already seen, held by maps and slices. The AST is flat structs and the central dispatch is a thin *visitor* where each case delegates in one line: it is that flatness that carries the last three rules.

What remains is the question those commands cannot see: is there an algorithm at all? There is one, and it names itself rather than hiding behind "no exotic algorithm". Why's interprocedural analysis is a **fixed point**: a call picks up the callee's summary, that summary rises to the caller, and the pass repeats as long as something grows.

The spec makes stabilization the criterion, not a number of passes: the loop stops when a pass adds no pair. It bounds the work with a cutoff — sixty-four passes without stabilization refuse compilation, `le résumé des appels ne converge pas en 64 itérations` ("the call summary does not converge in 64 iterations"), and one test holds that diagnostic (`internal/wc/check_test.go:1183`).

The cutoff is not a termination proof, and the spec says so: a finite number of pairs bounds the additions, not the number of passes, and the traversal order changes that number. A program that would have converged later is refused. That is rule 4 — a simple cutoff instead of a sophisticated proof.

It is a fixed-point loop over calls: nothing here earns the word *fancy*. What makes the thing hard is not the loop. It is the data the loop converges on.

**Rule 2 deserves its verdict apart**: its sentence has two halves, and the second is the one that carries. Its exact words: *"Measure. Don't tune for speed until you've measured, and even then don't unless one part of the code overwhelms the rest."*

Why knows how to measure — the `bench/despatch` bench compiles the same function call in five languages: eight million calls per sample, a checksum that must come out identical from one language to another, `noinline` on every measured function so it cannot be devirtualized, and a stopping rule that reports only the median of a settled window[^banc]. The first time it was run all the way through, it returned three things.

The first is a defect in the bench. The `direct` row — a direct call, four multiplications — put Why at 1 % of C, and the number was exact: both columns were running the same hand-written C, the Why wrapper recopying the arithmetic instead of calling the emitted code. On that row, nothing of Why was measured.

The second is the resolution. Given the same instructions at the disassembly, the two columns were measured four times: 0.96, 1.00, 1.02, 1.01. **The largest gap is 4 %.** That is the floor below which a number is not a measurement. It undoes the project's most comfortable sentence — "Why is within two percent of C" — and it forces every figure to be a ratio taken inside a single run.

The third is the verdict on the rule. On all six rows the code Why emits falls inside the noise of hand-written C, from `direct` at 1.01 ns against 1.02 to `tout` at 6.92 against 6.96. What was tested is the condition Pike attaches to optimizing: *"unless one part of the code overwhelms the rest"*. No part of the code overwhelms the rest. The deferral of the second backend, which waits for "the day the C masks the ceiling", is therefore not an abstention — it is the conclusion of a measurement, and that measurement first corrected the instrument that took it.[^instrument]

[^banc]: The bench was there at `b570c46^`, with a fixed count of five samples after a discarded warm-up. The adaptive stopping rule, the corrected `direct` row and the figures cited here come from the current revision.

[^instrument]: The correction is `be682a1`, and it is the subject of an essay of its own: three of the five columns had lost the vtable indirection their rows are named after, and the checksum passed all along. An earlier revision of this paragraph reported `iface` sitting 0.21 ns outside C with no established cause. That gap compared a devirtualized C column against a dispatching Why column. The comparison it described no longer exists; the note is not explained, it is retired.

The same restraint holds rule 1: *"don't try to second guess and put in a speed hack until you've proven that's where the bottleneck is"*. No *speed hack* was ever written, so nothing had to be proven. The bench does know how to localize a cost — it names Rust's `Box`, the copy of the 512 bytes, Zig's hidden pointer for structs over 16 bytes — but it has not been pointed at the compiler's own profile. On dispatch the question is settled; on the rest it is open, and the tool that would settle it already exists.

## The counter-intuitive result

The project keeps the rules to the letter. The data-structure check above reveals no exotic structure name. And yet the central file runs to **8,687 lines**.

Where did the complexity go? Not into the algorithm. Into **the state of a hand-written lifetime analysis**.

That is the point that matters: "no GC, no borrow checker" does not mean "less code". It means that *somebody had to write that analysis by hand*. The simplicity of the language does not remove the complexity — it **moves** it, from the library into the heart of the compiler.

## The god-struct `Fn`

Why's interprocedural analysis — where the result's storage comes from, what the callee keeps, the life cycle of channels, the *frozen* — is modelled as **data**. That is the right approach, and it is in the same spirit as the *Programming with data* section of the note: an algorithmic detail encoded as data, read by one fixed piece of code — parsing tables are its canonical example. The analogy is about shape, not substance: our fields do not encode an algorithm, they carry what an analysis concluded.

And one detail: the emitter does not read those fields. The claim is mechanically checkable — the twenty names run through `grep` in the emitter, at `b570c46^`, before the refactor:

```text
$ cd internal/emitc &&
    grep -roE '\b(RetEscapes|RetRecv|RetSelf|RetCopy|RetPath|RetParam|
                  RetGuards|RetEmpty|ReturnsFrozen|RetFrozenFrom|Sinks|
                  SinkUses|ChanCloses|ChanUses|ChanRetargets|ChanAlts|
                  ChanOps|WroteRecv|WroteParams|PortKeep)\b' . | wc -l
0
```

Those 20 fields do not feed the emitter. That is the only fact the check establishes: it shows where those fields are not read, it does not show where their content goes, and one must not squeeze more out of it.

The repository gives the reason: the AST is not frozen between the two passes. The checker writes into it (`s.Body = nil` for a dead body, `inst.Mangle` for a monomorphized instance) and the emitter reads whatever the checker left behind.

Calling them a **safety proof** — what the checker computes in order to *reject* unsafe programs — is our reading, and the comment on the file that gathers them after the refactor carries it: *"the C emitter never reads it"*. But that proof was stacked flat on the function node:

```text
20 fields: RetEscapes · RetRecv · RetSelf · RetCopy · RetPath · RetParam ·
           RetGuards · RetEmpty · ReturnsFrozen · RetFrozenFrom ·
           Sinks · SinkUses ·
           ChanCloses · ChanUses · ChanRetargets · ChanAlts · ChanOps ·
           WroteRecv · WroteParams · PortKeep

+ 8 summary types: Sink · SinkUse · GuardRet · ChanClose · ChanUse ·
                   ChanRetarget · ChanAlt · ChanOp
```

20 fields that interact, 8 types, all on a single structure. That is where bugs live — and it is the only place in the repo that goes past the question "can I hold this in my head?".

Where do those twenty come from? From the spec, which announces one idea on top — the `arena` block — and which reserves `garde`, `freeze`, `shared`, `thread`, `entree` and `sortie` along the way. Read off their comments, the twenty break down into ten on the arena and pointers, six on channels, one on guards, one on channel endpoints, two on freezing. That is my reading, to be checked field by field: the announced idea is single, the proof that makes it safe carries several.

## The right instinct

*The plan, drawn before the commit. "The after" tells what became of it.*

Rule 5, in its own words: *"Data dominates. If you've chosen the right data structures and organized things well, the algorithms will almost always be self-evident."* So we reorganize the **data**, not the logic. Zero change in behavior:

```text
Life   { Escapes, Recv, Self, Copy, Path, From, Guards, Empty, Frozen, FrozenFrom }
        // where the storage comes from / may go
Stores { Sinks, SinkUses }
        // what the callee keeps
Chan   { Closes, Uses, Retargets, Alts, Ops }
        // channel lifecycle
Writes { Recv, Params }
        // the body writes recv / param
Port   { Keep }
        // a channel endpoint may outlive the call
```

20 fields + 8 types → **5 named concepts**. Same code, but readable. And above all: we put ourselves in a position to *delete* code, not to add it.

## The after

The five rules did not say how to refactor. They said **where**: the complexity was in the data of a node, so it gets a name, it does not get rewritten. The refactor landed on December 10 — `b570c46`, in v0.1.0 and v0.1.1. No change in behavior, and one more test: `TestImportRejectFrozenForeignParam` (`internal/build/build_test.go:559`).

The vocabulary first, for a reader from elsewhere. A `garde` — a guard — is a struct that owns its storage: `t.make` and `t.append` allocate into it, and the compiler frees it when the name that still holds it goes away. `freeze` marks that storage: every write that reaches it is refused, with the diagnostic `freeze`. The test declares, in the package `lib`, a `struct Barge garde { n int }` — a struct with a single integer field — and a method `Mut` that writes `x.n`. The test freezes a `Barge` and calls it: `lib.Mut(p)`. The program must be refused. The importer does not walk the body of `Mut`; it reads what `lib` concluded about its own.

Every row of the table is measured over the same pair of revisions, `b570c46^` then `b570c46`, both trees extracted with `git archive` and counted with `find . -name '*.go' | xargs wc -l`.

| | `b570c46^` | `b570c46` |
|---|---|---|
| fields on `Fn` | 34 | 14 |
| of which proof fields | 20 | 0 |
| structs named for the proof | none | 5 |
| `check.go` | 8,687 | 8,735 |
| the repo, in Go | 37,670 | 37,832 |

The commit is **+422 / -260**, or **+162** net — exactly what the repository gained between those two revisions. The account closes.[^gap]

[^gap]: The repository counts 37,945 lines of Go today, not 37,832. The 113-line difference comes from four later commits touching `internal/defi`, `internal/play` and the tests of `internal/build`: +41, +16, +56, 0. The refactor has nothing to do with it, and this table does not include them.

The 14 remaining fields break down into 10 declaration fields — what the programmer writes — and 4 plumbing fields (`Done`, `Template`, `Mangle`, `Pkg`), for monomorphization and the package prefix.

Here is the number that contradicts the sentence before it: we did not put ourselves in a position to *delete* code. We deleted nothing. `check.go` grew by 48 lines. The refactor did not shorten the central file; it took 20 fields off it.

What we bought, then:

- five named concepts — `Life`, `Stores`, `Channels`, `Writes`, `Port` — instead of 20 fields that interact. The plan said `Chan`, what arrived was `Channels`;
- a sixth piece the plan did not have: `ProofTable map[*Fn]*proof`, the summary indexed by declaration and held by the checker. The node could not carry it — a monomorphized instance is manufactured by the checker and has no entry until it has been analysed. The table crosses the package boundary on the way: one package reads what the others concluded about theirs, without walking their bodies;
- the 8 types stayed where they were: they are the vocabulary the five structs use, no longer a stacked proof;
- and the comment on the new file attests what we had only been saying by inspection: *"the C emitter never reads it"*.

The lesson is rule 5, a second time. We reorganized the data. The data took a name. The file grew, and it holds.

## The moral

Pike's rules are not a checklist to tick — and Pike says so himself. Of Kernighan and Plauger's *The Elements of Programming Style*, "an important and rightly influential book", he keeps only this: its concise rules may be taken "as a cookbook approach to good style instead of the succinct expression of a philosophy they were meant to be". He presents his own as short essays that, he writes, "encourage a philosophy of clarity in programming rather than giving hard rules" ([the note](http://doc.cat-v.org/bell_labs/pikestyle)). They are a **magnifying glass**: they show *where the effort went*.

The question is not "did I follow the rules?" but "is the complexity in the **data** (good) or in the **algorithm** (bad)?"

In Why, it is in the data. That is the right place. The name came: `Life`, `Stores`, `Channels`, `Writes`, `Port`. **Simpler to read, not shorter**: the file grew by 48 lines and carries 14 fields instead of 34. The magnifying glass did its job — it said where to look, not how many lines would be left.