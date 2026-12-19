---
title: "534 nanoseconds against 513: a key-value engine in Why against the same engine in Rust, and the clock that lied"
weight: 54
status: "published"
description: "A byte-key engine in Why against the same engine in Rust: 2,222 lines against 26,883, and a harness clock that gave back only two numbers."
---

# 534 nanoseconds against 513: a key-value engine in Why against the same engine in Rust, and the clock that lied

*English version; the French original is `blog/2026-12-moteur-cle-valeur-why-rust.md` in the repository.*

*A first measurement said that the two engines read at the same pace. It said that because the clock of the Why harness gives back only two numbers, zero and one thousand. Fixed, the measurement says something else: the Why port holds the engine in 2,222 lines against 26,883, weighs 21 times less, and reads a key 17 times faster from disk.*

## The number that said the opposite

The first comparison gave this:

```
moteur=why  charge=C  ops_s=1796251  moy=534  p50=960  p95=960  p99=960   runs=9
moteur=rust charge=C  ops_s=1840205  moy=513  p50=448  p95=704  p99=896   runs=0
```

Five hundred and thirty-four nanoseconds against five hundred and thirteen. The two engines read at the same pace, and the conclusion followed: the gap would come from the disk, not from the language.

Three identical percentiles over 200,000 samples — that is the signal. A real read path — filter, bisection, `pread` — does not give the same number at the median, at the 95th and at the 99th rank. It gives a spread. Three equal numbers do not describe a distribution, they describe a graduation.

The Why harness clock called `clock_gettime(CLOCK_MONOTONIC)`. Two calls in a row on this machine give this:

```
MONOTONIC   : 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1000 0 0 0 ...
UPTIME_RAW  : 42 42 0 42 0 41 0 42 0 42 0 41 0 42 0 42 0 41 0 0 0 ...
timebase : numer=125 denom=3  ->  41.667 ns par tick
plus petit delta strictement positif vu sur 200000 paires (UPTIME_RAW) : 41 ns
```

`CLOCK_MONOTONIC` never gives back the 41 nanoseconds of the time base. It gives back only zero, or exactly one thousand. `CLOCK_UPTIME_RAW`, for its part, gives the base faithfully: the smallest strictly positive delta observed over 200,000 pairs is 41 ns, the step of `mach_absolute_time` (125/3, 24 MHz).

With a step of 1 µs, a read of 454 ns is measured like this: the operation crosses the boundary of the quantum with a probability of about one half, and then gives back 1,000; otherwise it gives back 0. The mean survives — it is unbiased, `(0.54 × 1000) + (0.46 × 0) = 540` — but the three percentiles fall into the same bin. Hence `p50 = p95 = p99 = 960`.

The Rust harness, for its part, called `std::time::Instant`, which on macOS reads that same 24 MHz time base. The two harnesses were not measuring at the same step. One side gave back a distribution, the other gave back a beep.

The fix is one line in `comparaison/temps.c`:

```c
intptr_t maintenant(void) {
  return (intptr_t)clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
}
```

The same load, the same machine, the same minute:

```
avant : moy=540  p50=960  p95=960  p99=960  ops_s=1796251
après : moy=454  p50=448  p95=576  p99=704  ops_s=2135614
```

The mean moved by 80 ns — inside the noise of the quantisation. The percentiles went from three equal numbers to a spread. And the throughput rose by 19%: the old clock cost 33 ns per call against 14, and with two calls per operation that was 38 ns of throughput that was missing.

## The two engines

`f4kvs-why` is a port of the LSM engine of `f4kvs-lsm`. The port takes a subset, with a naïve format: a Why `.sst` does not read by the Rust and the reverse. The comparison bears on the source, the performance and the binaries — not on interoperability. The refusals of the Why compiler met during the port are in `ECARTS.md` §I, the gaps accepted with the Rust in its §II.

The port holds in **4,662 lines**:

| role | lines | files |
|---|---:|---:|
| engine (fichier, textes, wal, sstable, magasin, moteur) | 2,222 | 7 |
| verification | 1,029 | 5 |
| server | 832 | 3 |
| comparison harness | 561 | 2 |
| limits (compiler tests) | 18 | 2 |
| **total** | **4,662** | **19** |

Outside the bench, the examples, `benches` and tests, the Rust repository holds **26,794** in 45 files. The ratio of source weights is 12.1 for the engine alone.

Those 2,222 lines carry: a WAL journal, a RAM table, a run format with an index and a Bloom filter in the header, a bisection, a `pread` of the value into the arena, a k-way merge by linear scan of the minimum, a manifest. What they do not carry: a Bloom filter in the block cache, compression, `mmap`, background threads, group commit, column families, text keys in the integer-key engine.

*Since that measurement the port has gained a range scan (`moteur.Moteur.Plage`, one read per run) and a second byte-key engine (`cles`, `clesst`, `cleswal`, `moteurcles`). The lines above and in the table that follows are those of the session that wrote this article; the up-to-date measurements are in [352,741 against 79,743](balayage-un-pread-par-run).*

## The measurement

Two configurations, driven by the environment, each engine under its own name — `PLAFOND_CLES` on the Why side because its RAM is counted in keys, `MEM_TAILLE` on the Rust side because its own is counted in bytes. A number above the key space holds everything in memory: no run is born, `disque=0`. That is the axis that separates the disk path from the engine path.

Both harnesses carry the same numbers, the same MINSTD generator, the same keys and the same 100-byte values. 20,000 warm-up operations, then 200,000 measured. The configuration aligns the WAL without `fsync` and without compression, compaction disabled in the background, and the bulk import during the load. Medians of three runs.

**Throughput, operations per second.**

| configuration | phase | Why | Rust | Why / Rust |
|---|---|---:|---:|---:|
| disk | loading | 566,033 | 36,384 | **15.56×** |
| disk | C — reads | 2,135,614 | 127,369 | **16.77×** |
| disk | A — 50/50 mix | 466,381 | 47,902 | **9.74×** |
| ram | loading | 617,480 | 38,447 | **16.06×** |
| ram | C — reads | 14,019,510 | 2,966,053 | **4.73×** |
| ram | A — 50/50 mix | 1,102,136 | 81,029 | **13.60×** |

**Latency, in nanoseconds.**

| configuration | phase | rank | Why | Rust | Rust / Why |
|---|---|---|---:|---:|---:|
| disk | C | mean | 454 | 7,818 | **17.22×** |
| disk | C | p50 | 448 | 7,744 | 17.29× |
| disk | C | p95 | 576 | 8,512 | 14.78× |
| disk | C | p99 | 704 | 12,608 | 17.91× |
| disk | A | mean | 2,126 | 20,834 | **9.80×** |
| disk | A | p50 | 1,472 | 22,272 | 15.13× |
| disk | A | p95 | 6,080 | 31,744 | 5.22× |
| disk | A | p99 | 8,192 | 38,656 | 4.72× |
| ram | C | mean | 60 | 311 | 5.18× |
| ram | A | mean | 894 | 12,301 | 13.76× |

**Disk written.**

| configuration | phase | runs Why | runs Rust | bytes Why | bytes Rust |
|---|---|---:|---:|---:|---:|
| disk | C | 9 | 10 | 10,509,323 | 3,214,291 |
| disk | A | 19 | 20 | 22,188,734 | 6,587,855 |
| ram | C, A | 0 | 0 | 0 | 0 |

The number of runs is the guard-rail of the alignment: both engines flush their RAM at the same place, after about 10,000 entries. Nine against ten on C, nineteen against twenty on A — the gap of one unit comes from the last run started, not from a flush that would fall elsewhere.

**Process and binaries.**

| | Why | Rust | ratio |
|---|---:|---:|---:|
| process real time | 0.79 s | 9.19 s | 11.6× |
| binary | 94,816 bytes | 2,021,600 bytes | **21.32×** |
| stripped binary | 85,880 bytes | — | 23.5× |

The Why binary links only `/usr/lib/libSystem.B.dylib`. The Rust links libSystem and libiconv.

## What the corrected measurement says

**The Why engine reads a key 17 times faster than the Rust engine from disk** — 454 ns against 7,818 ns on average, and the gap widens at the high percentiles (17.9× at p99). This is not a runtime gap: both read the same disk, with the same kernel.

**The disk path costs the Rust engine far more than it costs the Why port.** Rust goes from 311 ns in RAM to 7,818 ns on disk, a factor of 25. Why goes from 60 ns to 454 ns, a factor of 7.6. Both engines pay for the disk; one pays it 3.3 times more than the other.

**What the first measurement was wrong to believe.** It said "the two engines read at the same pace" by setting 534 ns (Why, disk, coarse clock) against 513 ns (Rust, RAM). That was comparing two different configurations through two clocks of different steps. Why's percentiles were three times the same number; that was the only clue, and it was visible enough.

**The cause of the slow path on the Rust side reads in its source.** Per read, `get_from_sstables` (`crates/f4kvs-lsm/src/core/engine.rs:2231`) opens a list of candidates — `let candidate_indices: Vec<usize>` — then, for each of the L0 files:

- `pin_sstable_clone` (`engine.rs:2106`) takes a tokio read lock on the map, clones the `SSTable`, and takes an atomic `pin`;
- `key_may_exist` (`storage/sstable.rs:1090`) compares the bounds and hashes the Bloom;
- the block-cache key is `block_cache_key` (`sstable.rs:1107`), which gives back `format!("{}:{}", self.path.display(), offset)` — **one `String` allocation per block lookup**;
- the decoding gives back an allocated `Value`.

On the Why side, `Run.Lit` (`sstable/sstable.wc:371`) tests a bit in memory — `me.bits[(x*31+17)%me.m]` — bisects a `[]int` slice, then makes **a single `pread`** of the value into the arena. Nothing is allocated between the bit and the `pread`.

The Rust engine's block cache was at ~100% usage during the measurement (`hits=217485 misses=430 evictions=0`): the 7.8 µs did not come from a missed disk access, they came from the path that surrounds the read.

**In RAM, Why is ahead by 4.7× in throughput.** 14 million reads per second on a space of 100,000 keys. That number must be taken with its bound: the median given back is **zero**, which says the operation fits inside the 64 ns bin of the histogram — the engine reads faster than the measurement resolves. The number that survives that bound is the throughput, because it comes from a single clock reading around the whole loop, and not from a histogram.

## The source, role by role

| role | Rust | lines | Why | lines |
|---|---|---:|---|---:|
| LSM engine | `core/engine.rs`, `core/mod.rs`, `lib.rs` | 7,294 | `moteur/moteur.wc` | 517 |
| compaction | `compaction/manager.rs`, `adaptive.rs`, `mod.rs` | 2,467 | `Compacter` in `moteur.wc` | — |
| SSTable, index, Bloom, cache, mmap | `storage/sstable.rs` and 8 neighbours | 4,131 | `sstable/sstable.wc` | 478 |
| WAL journal | `storage/wal.rs` and 6 neighbours | 4,067 | `wal/wal.wc` | 275 |
| RAM table | `storage/memtable.rs` | 510 | `magasin/magasin.wc` | 197 |
| input/output | `common/io.rs`, `adapter.rs`, `storage_traits.rs` | 654 | `fichier/` (`.wc` + `.c`) | 664 |
| values and errors | `f4kvs-value`, error handling | 2,749 | `textes/textes.wc` | 91 |
| statistics, monitoring | `stats.rs`, `monitoring.rs`, `metrics.rs` | 2,522 | — | 0 |
| configuration, traits, module | `core/config.rs`, `config.rs`, `traits.rs` and 4 `mod.rs` | 2,400 | — | 0 |
| server | — | 0 | `serveur/` (`.wc` + `.c`) | 832 |
| bench | `f4kvs-bench`, `benches/` | 1,309 | `comparaison/` | 561 |
| examples | `examples/` | 605 | — | 0 |
| tests | `src/tests/` | 369 | `verif*` | 1,029 |
| compiler tests | — | 0 | `limite/` | 18 |
| **total** | | **29,077** | | **4,662** |

The two columns sum. The Why column of the compaction is empty because the port has no separate file: `Compacter` lives in `moteur.wc`. The Rust lines of the statistics and of the configuration have no counterpart because the port has none — 4,922 lines of the Rust repository carry instrumentation and configuration wiring that the port did not write.

What the Rust says with `RwLock`, `Vec`, `float` and `async`, the Why says with a channel, an arena and an integer. The "values and errors" column is the clearest case: 2,749 Rust lines against 91. These are not the same ambitions — the Rust carries a serialisable error hierarchy, the port gives back `error("…")` and compares against candidates — but the 30× ratio is the real ratio of what each wrote to hold one byte.

## What this is not

- **Not a comparison of equivalent engines.** The Rust engine is a superset: a Bloom filter in the block cache, `snap` compression, `mmap`, adaptive merging, background threads, group commit, column families, text keys sorted lexicographically. The port has none of that. Part of the throughput gap is that gap of scope, and it does not distribute itself among the causes. *Since, the port has gained a range scan; the rest of the list holds.*
- **Not a comparison of keys.** The keys of the engine measured here are `int`s; those of the Rust are `&str`. The Rust pays for the key — hash, bounds comparison, cache `String` — and the port does not pay it. The key is prepared outside the measured loop on both sides, but its cost in the read stays in the Rust number. *A byte-key engine exists since, `moteurcles`; it has not been measured against the Rust.*
- **Not a comparison of what is written.** The Rust SSTables are compressed: 3.2 MiB against 10.5 MiB for the port's raw runs, at equal runs. The port writes three times more bytes and reads them faster.
- **Not a network measurement.** The load is a direct call. `serveur/main.wc` serves an in-memory shop, not the LSM engine; comparing the Why TCP server to the Rust LSM engine would make no sense. The network layer is out of scope.
- **Not portable to the number.** One machine (Apple M4 Max), one system, one version of each chain. The number does not travel; the reproducible path does.
- **Not a measurement of the in-RAM read on the Why side beyond the throughput.** The median of 0 ns says the histogram has reached its floor. The 60 ns mean is unbiased, the percentiles say nothing.

## What the exercise taught

**Three equal percentiles are not a distribution.** It is the only clue the measurement carried, and it was in the output from the start: `p50=960 p95=960 p99=960`. A real read path gives a spread. When three different ranks give the same number, the question is not "is the engine uniform" but "does the instrument give anything other than two numbers".

**An instrument that can give back only two numbers is a broken instrument.** `CLOCK_MONOTONIC` on this machine gives back only 0 or 1,000 between two calls in a row. The time base ticks at 41.667 ns and `CLOCK_UPTIME_RAW` gives it faithfully; `CLOCK_MONOTONIC` does not. Nothing in the output said so — the throughput was plausible, the mean was plausible, only the spread of the percentiles was missing.

**Two harnesses that are compared must measure at the same step.** The Rust called `Instant`, which reads the 24 MHz base. The Why called `CLOCK_MONOTONIC`, which does not. Comparing their percentiles came to comparing a distribution to a beep. The symmetric — reading the same time base from both sides — is one line.

**The mean of a quantised clock survives; its percentiles do not.** With a step of 1 µs and an operation of 454 ns, the probability of crossing the boundary is the duration over the step, and the value given back is the step: the expectation gives the true duration. That is why the 534 ns mean was not false. That is why the percentiles at 960 were. Knowing which of the two survives is what decides whether a fix is worth its weight.

**Aligning the configuration before comparing makes the gap interpretable.** Nine runs against ten says that both engines flush their RAM at the same place. Without that guard-rail, a throughput gap does not read: one would not know whether the two engines do the same work.

**Reading the source of the peer avoids lending it an architecture.** Facing 7.8 µs per read, the temptation is to say "Rust is slow". The source says something else: `pin_sstable_clone` clones and pins a file per L0 candidate, and `block_cache_key` allocates a `String` per block lookup — with the block cache at 100% hits, the read itself is not what costs. Without reading those lines one would have written "the Rust engine has I/O latency"; with them, one writes "it allocates four times per read".

## Reproducing

```
cd f4kvs-why/comparaison
./comparer.sh              # Mac, both engines, both configurations
```

`comparer.sh` builds both (`why build` and `cargo build --release`), runs each three times in both configurations, keeps the lines in `out/`, and gives back the medians. `TOURS` changes the number of runs, `WHYREPO` names the repository of the Why compiler.

The port is in `f4kvs-why`: six packages for the engine, five for the verification, a server, two compiler tests in `limite/`. What the compiler refused during the port, with the minimal reproduction of each, is in `ECARTS.md` §I; the gaps accepted with the Rust, §II. Two of the five refusals have since been fixed in the compiler; the other three hold and the port lives with them.

The measurement has since gained a phase — the range scans — and a fix that made it four times faster. [352,741 against 79,743](balayage-un-pread-par-run) carries that measurement and its method; the numbers of this article remain those of its own session.