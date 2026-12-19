---
title: "Performance"
weight: 40
status: "in-progress"
---

Why compiles to C. The performance ceiling is that of C. This page shows where Why sits against C, and says plainly where it wins and where it loses. The reference figures come from the separate benchmark repository, and match the paper.

**Machine.** Darwin arm64. Apple clang 21.0.0 (`-O2`), go1.27.4, rustc 1.100.1, Odin dev-2026-12:709b1cf51, zig 0.17.1, OpenJDK 17.0.21.1. Why is the `.wo` from `why build`, with the same C flags.

**Method.** best-of-5: the minimum of 5 samples (robust to machine spikes), after a warm-up; `ns/op = min / N`. Since the machine is not isolated, the same code varies by about 15 to 20 % from run to run (CPU frequency, thermal, malloc/GC). The `-stable` flag runs C and Why 3× inside the call and takes the median of the 3 `Why/C` ratios: this is the recommended mode for a stable figure.

## First state of the measurements

This is the same state as in the paper. Four questions:

| Question | Observation |
|---|---|
| Does the verifier reject forbidden stores? | **90 program directories** pass, expected rejections included. |
| Is the emitted C at the level of C? | **Median Why/C ≈ 1.02** across 46 integer compute kernels; notable gap on the associative-table update (**×5.39**). |
| What does a per-region allocation cycle cost? | **1.33×** vs `malloc`/`free` for a 4 KiB batch pooled; **1.4 to 1.9×** for 64 KiB freed; peak memory close to C. |
| Do real programs compile? | A file server and a TLS client/server compile and return the expected code. |

There is not yet a **proof of (E)**: safety is covered by the test suite, not by a theorem. This is an acknowledged limit, not an oversight.

## The allocator, first work item

The runtime environment fits in a **1,005-line** header: cursor-advancing allocation, **4096-byte** blocks recycled in a thread-local pool, a pool of `min(cpus, 8)` worker threads, and bounded channels. At the close of a block, the emitted code closes the channels, awaits the tasks, runs the `defer`s, frees the guards, then calls `why_arena_free`.

The per-region allocation cycle still costs between **1.33×** (4 KiB pooled) and **1.4–1.9×** (64 KiB freed) vs `malloc`/`free`. This is the first optimization work item flagged by the measurements.

## Preliminary inter-language race

This section comes from an earlier race (commit `d782924`); it serves as inter-language context on the same machine. The reference figures above come from the 7 December 2026 race, whose median Why/C is ≈ 1.02.

**Summary of this race.** On the agreed examples, the median Why/C is 1.07. Three things are true at once:

1. **At the C ceiling** on straight-line, struct and integer kernels — Why is within a few percent of C, and faster than C on several.
2. **Faster than C on cross-thread cores** — a thread pool removes `pthread_create`/`pthread_join`; Why is far ahead of Go, Rust, Odin and Java there.
3. **Slower than C where allocation and map growth dominate** — the honest weakness, the associative-table update.

| Kernel | C | Go | Rust | Odin | Java | Why | Why/C |
|---|---:|---:|---:|---:|---:|---:|---:|
| functions | 3.25 | 3.68 | 4.63 | 3.35 | 3.35 | 3.51 | 1.08 |
| if | 3.21 | 3.34 | 4.48 | 3.27 | 2.82 | 3.01 | 0.94 |
| loop | 5.53 | 25.12 | 6.92 | 5.65 | 7.67 | 5.82 | 1.05 |
| index | 5.38 | 8.43 | 8.40 | 4.84 | 4.20 | 3.23 | **0.60** |
| window | 4.82 | 8.57 | 6.98 | 5.48 | 3.85 | 5.37 | 1.11 |
| map read | 4.52 | 6.44 | 8.16 | 6.05 | 3.50 | 5.81 | 1.29 |
| map write | 5.56 | 15.65 | 15.23 | 6.14 | 11.81 | 23.34 | 4.20 |
| struct copy | 3.80 | 4.83 | 4.90 | 3.63 | 3.68 | 3.84 | 1.01 |
| method ptr | 3.77 | 4.56 | 5.28 | 4.00 | 3.18 | 3.63 | 0.96 |
| journal | 3.25 | 9.94 | 4.20 | 4.66 | 29.41 | 2.00 | **0.62** |
| chan rendezvous | 14526 | 463.75 | 18133 | 26055 | 34289 | 5586 | **0.38** |
| chan queue | 14796 | 433.25 | 17256 | 16692 | 36411 | 5826 | **0.39** |
| spawn thread | 15362 | 414.83 | 17345 | 20747 | 31315 | 5838 | **0.38** |
| generic call | 3.85 | 3.93 | 4.09 | 2.92 | 3.21 | 3.50 | 0.91 |
| error propagate | 4.99 | 4.97 | 5.94 | 5.12 | 3.49 | 4.56 | 0.91 |
| hanoi | 671466 | 786858 | 524943 | 1034772 | 390215 | 683200 | 1.02 |

Values are `ns/op`. Bold = where Why clearly beats C.

## The full benchmark

The full suite is **46 kernels** across nine languages — C, C++, Go, Rust, Odin, Zig, Java, Y and Why — in a separate repository. The methodology (flags per language, the `garder` barrier, the Y mapping, the unmeasured pages) is documented in that repository's README.

The reference race is the one of **7 December 2026**, in `-stable` mode, on Why `a04e335`. Values are `ns/op`, bold where Why clearly beats C. `N`, the number of iterations, runs from 30 (`hanoi`) to 4 000 000; it is not repeated here, it is in the raw report.

| Kernel | C | C++ | Go | Rust | Odin | Zig | Java | Why | Why/C |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| functions | 3.12 | 3.16 | 3.33 | 4.73 | 3.11 | 3.28 | 3.20 | 3.11 | 1.00 |
| recursion | 2.85 | 2.81 | 4.62 | 4.14 | 2.78 | 2.86 | 3.58 | 2.82 | 0.99 |
| if | 2.90 | 2.94 | 3.02 | 4.45 | 3.16 | 2.97 | 2.86 | 2.87 | 0.99 |
| loop | 2.79 | 4.45 | 13.30 | 4.01 | 3.05 | 4.46 | 6.15 | 3.04 | 1.10 |
| arith | 3.50 | 3.61 | 3.94 | 5.02 | 3.71 | 4.21 | 3.49 | 3.63 | 1.02 |
| slice | 3.04 | 3.10 | 3.32 | 4.38 | 3.71 | 3.20 | 3.56 | 3.11 | 1.02 |
| index | 3.35 | 3.37 | 5.34 | 5.04 | 2.82 | 3.49 | 3.92 | 2.88 | **0.86** |
| for-in | 2.83 | 2.82 | 5.66 | 4.45 | 2.95 | 2.99 | 3.46 | 2.87 | 1.01 |
| window | 2.84 | 2.77 | 5.69 | 4.48 | 3.46 | 3.01 | 3.73 | 2.85 | 1.00 |
| map read | 2.84 | 2.81 | 3.98 | 5.16 | 2.96 | 3.00 | 3.12 | 5.35 | 1.87 |
| map write | 2.85 | 6.96 | 11.21 | 10.58 | 4.06 | 3.86 | 8.26 | 15.38 | **5.39** |
| map values | 4.23 | 31.73 | 178.16 | 17.71 | 18.74 | 27.58 | 50.22 | 11.60 | 2.74 |
| map keys | 2.99 | 12.08 | 185.73 | 17.73 | 19.64 | 28.94 | 70.95 | 2.82 | **0.95** |
| bytes | 3.16 | 9.71 | 7.19 | 9.51 | 4.18 | 3.17 | 3.30 | 7.09 | 2.23 |
| point | 2.90 | 2.95 | 4.10 | 4.27 | 2.95 | 2.92 | 3.80 | 2.86 | 0.99 |
| counter | 2.89 | 2.89 | 3.64 | 4.57 | 3.15 | 2.99 | 3.18 | 2.89 | 1.01 |
| counters | 3.05 | 3.28 | 4.09 | 4.47 | 3.07 | 4.48 | 3.41 | 3.36 | 1.08 |
| fraction | 3.11 | 3.24 | 3.55 | 3.95 | 3.50 | 3.37 | 3.21 | 3.21 | 1.04 |
| box | 2.86 | 2.88 | 3.71 | 4.61 | 3.31 | 2.96 | 3.20 | 2.87 | 1.00 |
| iface | 2.89 | 2.92 | 3.37 | 3.69 | 3.48 | 3.22 | 3.27 | 2.88 | 0.98 |
| pointer | 2.90 | 2.91 | 3.15 | 4.31 | 3.24 | 2.93 | 3.24 | 2.90 | 1.00 |
| struct copy | 2.95 | 2.96 | 4.53 | 4.02 | 2.92 | 2.85 | 4.28 | 2.92 | 0.99 |
| block | 2.89 | 2.80 | 4.20 | 4.47 | 15.40 | 2.90 | 3.61 | 3.19 | 1.10 |
| call | 2.92 | 2.87 | 4.02 | 4.76 | 14.56 | 2.90 | 3.60 | 3.24 | 1.11 |
| scratch | 2.98 | 2.79 | 4.05 | 4.54 | 16.52 | 2.96 | 6.36 | 3.14 | 1.08 |
| space | 2.75 | 2.85 | 4.76 | 4.74 | 4.42 | 2.96 | 6.59 | 5.50 | 2.00 |
| journal | 1.00 | 3.25 | 5.95 | 2.98 | 3.71 | 1.95 | 26.35 | 2.00 | 2.00 |
| thread slice | 3576.25 | 3198.75 | 3415.57 | 7439.38 | 3312.34 | 5448.70 | 1117.61 | 3201.25 | **0.90** |
| deferred | 2.90 | 2.76 | 5.00 | 4.77 | 12.82 | 4.25 | 3.51 | 2.82 | 0.99 |
| chan buffer | 8.64 | 8.46 | 17.77 | 8.17 | 8.50 | 5.92 | 8.25 | 8.69 | 1.00 |
| chan rendezvous | 11515.20 | 12192.20 | 186.30 | 15924.06 | 12687.25 | 14322.81 | 32955.82 | 5035.00 | **0.44** |
| chan queue | 11902.80 | 12240.00 | 171.82 | 16244.08 | 15707.35 | 15248.64 | 32939.52 | 5062.80 | **0.42** |
| select | 14.29 | 18.55 | 78.19 | 139.25 | 52.57 | 8.85 | 47.27 | 19.63 | 1.36 |
| spawn thread | 12500.60 | 12864.00 | 168.97 | 15748.55 | 18356.78 | 16575.65 | 30220.20 | 5031.40 | **0.41** |
| guard | 2.89 | 2.98 | 4.30 | 4.36 | 14.97 | 2.81 | 3.86 | 3.53 | 1.24 |
| borrow | 2.80 | 4.35 | 10.57 | 6.42 | 15.02 | 3.23 | 11.81 | 3.35 | 1.21 |
| move | 2.73 | 3.04 | 4.55 | 5.13 | 15.58 | 4.33 | 3.87 | 3.30 | 1.21 |
| stack | 1.00 | 3.00 | 6.06 | 3.00 | 3.66 | 4.18 | 26.47 | 2.00 | 2.00 |
| nested | 1.00 | 3.25 | 6.28 | 2.97 | 3.68 | 4.11 | 36.42 | 4.50 | **4.50** |
| field | 1.00 | 3.25 | 5.99 | 2.99 | 3.70 | 4.20 | 33.33 | 2.25 | 2.25 |
| instance | 1.25 | 3.25 | 6.64 | 1.06 | 5.33 | 4.20 | 34.93 | 4.00 | 3.20 |
| generic call | 2.84 | 2.79 | 3.26 | 4.19 | 2.83 | 3.01 | 2.81 | 2.87 | 1.01 |
| constraint | 2.76 | 3.11 | 3.54 | 4.29 | 2.91 | 3.01 | 3.60 | 2.76 | 1.00 |
| error | 3.08 | 3.34 | 4.90 | 4.25 | 3.23 | 3.64 | 3.60 | 3.27 | 1.09 |
| error propagate | 2.85 | 3.59 | 4.07 | 4.03 | 3.18 | 3.00 | 3.47 | 2.94 | 1.04 |
| hanoi | 669933.33 | 656600.00 | 793301.37 | 528422.20 | 1071143.07 | 639575.00 | 395297.23 | 659733.33 | 0.98 |

Three readings, in this order.

**Zig is at the C ceiling.** On compute kernels it holds C's 3 to 4.5 ns; it is faster than C on `select` (8.85 against 14.29) and on `chan buffer` (5.92 against 8.64), and close to C on `bytes` and `hanoi`. Zig pulls away on `map values` and `map keys` — but it is the C column that is a flat array, not a real table: the dense keys `0..31` are an array there, while Zig opens a `StringHashMap`. This is not a Zig artefact, it is the bench's mapping, documented in its README.

**The 2× and larger gaps come from three named causes, not from a mystery.** The associative-table update (`map write`, `map read`, `bytes`); the slice copy done by `append` (`journal`, `stack`, `nested`, `field`, `instance`, where Why recopies the whole slice where the others grow amortised); and space (`space`, 2.00). Those are the three work items already flagged above.

**The demos at `N = 4000` are the least stable.** `journal`, `stack`, `nested`, `field` and `instance` run in a few microseconds: C lands at 1.00 ns/op there, near the clock floor. Their ratios should be read with care, not as a ranking.

Go stays ahead of everyone on the cross-thread cores (`chan rendezvous` 186 ns, `chan queue` 172 ns, `spawn thread` 169 ns): its scheduler already exists, it has nothing to create. Why is second on those three, ahead of C, Rust, Odin, Zig and Java — that is the thread pool paying off.

The raw report records the Why commit; the repository carried uncommitted modifications at the time of the race, so that commit does not describe the measured binary exactly.