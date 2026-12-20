---
title: "352,741 against 79,743 nanoseconds: a range scan in Why, one read per run, and the full measurement of both engines"
weight: 58
status: "published"
description: "A range scan made into one read per run, and the full measurement of both engines — Why and Rust — with the method that makes it reproducible."
---

# 352,741 against 79,743 nanoseconds: a range scan in Why, one read per run, and the full measurement of both engines

*English version; the French original is `blog/2026-12-balayage-un-pread-par-run.md` in the repository.*

*The scan of the Why port gave back 1,111 keys in 352,741 nanoseconds — 317 per key, while a single read costs 447. The cause was not the disk: it was one read per key. Made into one read per run, the same scan holds 79,743 nanoseconds. This article carries the full measurement of both engines, Why and Rust, and the method that makes it reproducible.*

This article continues [534 nanoseconds against 513](moteur-cle-valeur-why-rust), which told of the clock that lied. The numbers here are those of a more recent session, with one phase more and one fix more; those of the sibling article and these do not read against each other.

## The number that said the scan was going wrong

The first measurement of the scan, in the disk configuration, gave `ops_s=2834` and `moy=352741`: 352,741 nanoseconds for one scan, 19 runs on disk.

A scan carries 1,111 keys. A two-digit prefix on a space of 100,000 unpadded integers covers "12", "120..129", "1200..1299" and "12000..12999", that is 1 + 10 + 100 + 1,000 keys.

352,741 divided by 1,111 is **317 nanoseconds per key**.

A scan of 1,111 keys on disk, and the same in RAM: 8,744 nanoseconds. The ratio of the two is **40**. A single read of one key on disk, measured by phase C of the same session, costs 447 nanoseconds.

317 per key is **less** than the 447 of one complete read. A scan that costs less per key than a single read does not make 1,111 complete reads. It makes something cheaper per key — and 1,111 times that something.

## Three numbers that name the cause

`Moteur.Plage` merges k sources: the RAM table and the runs, from the newest to the oldest. At each step it takes the minimum of the heads, gives back the entry, then advances the heads that carry that key.

The bug was not in the merge. It was in what "advancing a head" cost. The head of a run is an index; the value that corresponds to it lives on disk. The code called `Run.Charge` — a `Pread` — **once per key given back**.

The three numbers that prove it, all from the session that precedes the fix:

| what one divides | by | result | what that says |
|---|---:|---:|---|
| 352,741 ns (scan, disk) | 1,111 keys | **317 ns/key** | less than a single read (447 ns) |
| 8,744 ns (scan, ram) | 1,111 keys | **7.9 ns/key** | in RAM the key is an index in a slice |
| scan disk ÷ scan ram | | **40** | while a single read costs 447 ns |

In RAM, `Charge` does not touch the disk: the value is already in the slice. The cost per key collapses to 7.9 ns. On disk, every key pays a `Pread`. The factor of 40 between the two configurations is the factor of the disk — and it can only be that, because no other part of the path changes nature between the two.

The number of `Pread` of a scan was therefore one per key given back. It must be one per run per sub-range: four sub-ranges per scan, each bisecting its bounds and carrying its range in one read.

## The invariant that opens the fix

A run is written in a single pass. `Batir.Pose` glues the values **in key order**: the i-th value starts where the (i-1)-th ends. Hence the invariant:

```
off[i+1] - off[i] == lon[i]
```

A contiguous range of indices is therefore a contiguous range of bytes on disk. A scan that crosses a run does not need a `Pread` per key: it needs a `Pread` per run, of the length of the range crossed.

Two methods in `sstable/sstable.wc`:

```
// Longueur : le nombre d'octets que les entrées [bas, haut) occupent sur le
// disque. Les valeurs d'un run sont collées dans l'ordre des clés : une plage
// contiguë de clés occupe une plage contiguë d'octets, et tout ce que le
// balayage doit lire tient dans une seule lecture.
func (me *Run) Longueur(bas int, haut int) int {
  if bas < 0 || haut > me.n || haut <= bas {
    return 0
  }
  return me.off[haut-1] + me.lon[haut-1] - me.off[bas]
}

// Porter : copie les valeurs des entrées [bas, haut) au début de buf, d'un seul
// Pread. C'est ce dont un balayage se sert : rendre m clés coûte une lecture par
// run, pas m lectures.
func (me *Run) Porter(buf []u8, bas int, haut int) error {
  lon := me.Longueur(bas, haut)
  if lon == 0 {
    return nil
  }
  if len(buf) < lon {
    return error("court")
  }
  k := me.f.Pread(buf[0:lon], me.off[bas]) or return
  if k != lon {
    return error("court")
  }
  return nil
}
```

And the left bound of a scan, `Run.Indice` — a bisection without the equality test that `Run.Place` makes. `Place` answers "is this key here", `Indice` answers "from which index does this key and the ones after it". A scan needs the second.

`Moteur.Plage` is rewritten in two passes. The first computes, for each run, its two bounds and the length of its range, and sums everything into `place`. The second allocates **a single buffer** of `place` bytes in the arena and fills it with one `Pread` per run:

```
  place := 0
  i := 1
  for i < ns {
    q := me.runs[me.ns - i]
    j := q.Indice(lo)
    cur[i] = j
    borne[i] = q.Indice(hi + 1)
    poid[i] = q.Longueur(j, borne[i])
    place = place + poid[i]
    i = i + 1
  }
  tout := a.make([]u8, place)
```

The giving back of an entry is a window of `tout`, not a read:

```
charge := tout[debut[src]+decal[src] : debut[src]+decal[src]+q.Longue(cur[src])]
```

`debut[src]` places the range of the run in `tout`; `decal[src]` places the current head in that range. The result is worth at most `hi - lo + 1` entries, because a key can live only once in the result: the merge drops the duplicates.

## The trade-off, named

One carries the whole range of the run, including the values that a newer run overwrites. That is an **over-read**.

A run of 1,111 entries half of which is overwritten by a newer run pays 1,111 values read, not 555. The price is proportional to the over-reads, not to the keys given back. It is accepted, it is written in `ECARTS.md` §I, and it is the exact counterpart of "one read per run": the way to know where to stop without reading would be to read.

The case where the over-read is heaviest — a recent run that overwrites a lot — is also the case where the scan gains the most, because that is where the number of `Pread` avoided is the greatest.

## The test bit on a regression of the day

During the rewrite, a bug came in and the test caught it the same day.

The advancement loop advanced `decal[k]` for the **winning** head only. Yet a key can live in two sources: the newest wins the result, but **all** the heads that carry that key advance together. If `decal[k]` moves only for the winner, the losing head keeps an offset that no longer corresponds to its current position, and the following keys of that run are read shifted.

The fix is in the advancement loop: `decal[k]` follows every head, winner or not.

```
          if c == mini {
            if k == 0 {
              cur[k] = cur[k] + 1
              fini[k] = cur[k] >= len(tt)
            } else {
              q := me.runs[me.ns - k]
              decal[k] = decal[k] + q.Longue(cur[k])
              cur[k] = cur[k] + 1
```

That is the best proof of the value of the test that this exercise gave. The performance fix and the bug were in the same file, written in the same session, and it was a test case added the same day that gave back the bug. Without that case the regression would have held: the scan gives back the right **number** of keys in the case that already existed, with shifted values.

## The full measurement

Two configurations, four phases, two engines. `TOURS=3 ./comparer.sh`, medians of three runs.

**Throughput, operations per second.** Phase F is counted in **scans**, not in entries: one operation is a whole scan.

| configuration | phase | Why | Rust | Why / Rust |
|---|---|---:|---:|---:|
| disk | loading | 592,210 | 36,050 | **16.43×** |
| disk | C — reads | 2,199,114 | 128,373 | **17.13×** |
| disk | A — 50/50 mix | 481,522 | 50,684 | **9.50×** |
| disk | F — scans | 12,536 | 577 | **21.73×** |
| ram | loading | 642,743 | 39,769 | **16.16×** |
| ram | C — reads | 15,720,541 | 3,262,310 | **4.82×** |
| ram | A — 50/50 mix | 1,159,970 | 83,904 | **13.82×** |
| ram | F — scans | 122,705 | 3,571 | **34.36×** |

**Latency, in nanoseconds.** The latency of F carries the whole scan: the four ranges of one and the same prefix are given back in a single measurement.

| configuration | phase | rank | Why | Rust | Rust / Why |
|---|---|---|---:|---:|---:|
| disk | C | mean | 442 | 7,754 | **17.54×** |
| disk | C | p50 | 448 | 7,744 | 17.29× |
| disk | C | p95 | 576 | 8,512 | 14.78× |
| disk | C | p99 | 704 | 12,288 | 17.45× |
| disk | A | mean | 2,060 | 19,686 | **9.56×** |
| disk | A | p50 | 1,344 | 20,928 | 15.57× |
| disk | A | p95 | 6,080 | 28,864 | 4.75× |
| disk | A | p99 | 8,128 | 36,544 | 4.50× |
| disk | F | mean | 79,743 | 1,732,699 | **21.73×** |
| disk | F | p50 | 79,296 | 1,723,520 | 21.74× |
| disk | F | p95 | 88,000 | 1,843,904 | 20.95× |
| disk | F | p99 | 92,544 | 1,875,520 | 20.27× |
| ram | C | mean | 53 | 282 | 5.32× |
| ram | C | p50 | 0 | 192 | — |
| ram | C | p95 | 64 | 384 | 6.00× |
| ram | C | p99 | 64 | 512 | 8.00× |
| ram | A | mean | 849 | 11,878 | 13.99× |
| ram | A | p50 | 1,280 | 19,712 | 15.40× |
| ram | A | p95 | 1,664 | 25,920 | 15.58× |
| ram | A | p99 | 3,456 | 30,208 | 8.74× |
| ram | F | mean | 8,133 | 279,961 | **34.42×** |
| ram | F | p50 | 7,744 | 278,656 | 35.98× |
| ram | F | p95 | 10,688 | 311,360 | 29.13× |
| ram | F | p99 | 13,632 | 321,536 | 23.59× |

The `p50 = 0` of the ram configuration, phase C, is not a fault: it is the floor of the histogram. The operation fits inside the 64 ns bin, the measurement gives the lower bound of the bin. The number that survives that bound is the mean — it is unbiased — and the throughput, which comes from a single clock reading around the whole loop.

**What the fix changed.** Same load, same machine, same harness; the "before" column comes from the session that precedes the fix, the "after" column from the one that follows it:

| | before | after | gain |
|---|---:|---:|---:|
| latency F, disk, mean | 352,741 ns | 79,743 ns | **4.42×** |
| throughput F, disk | 2,834 ops/s | 12,536 ops/s | **4.42×** |
| nanoseconds per key, disk | 317 | 71.8 | 4.42× |
| Why / Rust ratio on F, disk | 4.99× | 21.73× | — |

The gain is the same on the latency and on the throughput, which says that the work measured is indeed the same work: reads were removed, nothing else was sped up.

A factor of **9.8** remains between the scan on disk (71.8 ns per key) and the scan in RAM (7.3 ns per key). That factor has not been decomposed: the candidates are the remaining `Pread`s — one per run per sub-range — and the bound bisections that precede them. The disk is no longer the master builder of the scan, but it has not disappeared.

**Disk written.**

| configuration | phase | runs Why | runs Rust | bytes Why | bytes Rust |
|---|---|---:|---:|---:|---:|
| disk | C | 9 | 10 | 10,509,323 | 3,214,291 |
| disk | A | 19 | 20 | 22,188,734 | 6,587,855 |
| disk | F | 19 | 20 | 22,188,734 | 6,587,855 |
| ram | C, A, F | 0 | 0 | 0 | 0 |

The number of runs is the guard-rail of the alignment: both engines flush their RAM at the same place, after about 10,000 entries. Nine against ten on C, nineteen against twenty on A — the gap of one unit comes from the last run started, not from a flush that would fall elsewhere.

The gap in bytes is 3.3. It comes from the block compression of the Rust engine, not from a leaner format: `SSTable::write_entries` writes `SST_COMPRESSED_MAGIC` and compresses each block with `snap` unconditionally (`crates/f4kvs-lsm/src/storage/sstable.rs:58`, `:81`, `:614`). The port has no compression. At equal runs, the Rust writes three times fewer bytes and reads them more slowly.

**Process and binaries.**

| | Why | Rust | ratio |
|---|---:|---:|---:|
| real time, disk | 0.91 s | 12.95 s | 14.2× |
| — of which user | 0.44 s | 8.12 s | |
| — of which system | 0.45 s | 4.29 s | |
| real time, ram | 0.38 s | 5.98 s | 15.7× |
| binary | 113,792 bytes | 2,055,088 bytes | **18.06×** |
| stripped binary | 102,440 bytes | — | 20.06× |

On both sides, `user + sys` holds to roughly the real time — 0.44 + 0.45 = 0.89 for 0.91 real on the Why side, 8.12 + 4.29 = 12.41 for 12.95 on the Rust side. Both processes work on one thread and hide nothing from each other. Half the time of the port is system time: that is the `Pread` and the writing of the runs.

## The method, in detail

What follows is what it takes for the number to be replayed.

**The load.** 100,000 keys, 100-byte values, RAM table of 10,000 keys. 20,000 warm-up operations, then 200,000 measured. For F: 200 scans thrown away, then 2,000 measured. MINSTD generator (`s = 16,807 s mod 2^31 − 1`), seed **12,345**, the same on both sides. Both harnesses carry the same numbers in the same order.

**The two configurations** are driven by the environment, each engine under its own name: `PLAFOND_CLES` on the Why side because its RAM is counted in keys, `MEM_TAILLE` on the Rust side because its own is counted in bytes. A number above the key space holds everything in memory: no run is born, `disque=0`, and the read no longer touches the disk.

**Phase F.** A two-digit prefix drawn from the same MINSTD. The keys are unpadded integers on both sides, so a prefix is not a contiguous range: it covers, for each digit count `d` from 2 to 5, the range of the `d`-digit numbers that begin with that prefix. The prefix "12" is worth "12", "120..129", "1200..1299" and "12000..12999". On the Why side, four calls to `Moteur.Plage`; on the Rust side, one `try_prefix_scan_foreach_sync` (`crates/f4kvs-lsm/src/core/engine.rs:725`). **Both count entries, not bytes**: it is the number of keys given back that says whether the two scans carry the same range. Without that count, a throughput gap does not read — one would not know whether the two engines do the same work.

**The clock.** `clock_gettime_nsec_np(CLOCK_UPTIME_RAW)` on both sides, step of 41.667 ns. The choice comes from the previous article: `CLOCK_MONOTONIC` gives back only 0 or 1,000 between two calls in a row on this machine, and the percentiles of an instrument that gives back only two numbers do not describe a distribution.

**The histogram.** `PAS = 64` ns, `NB_CASES = 65,536`, plus one bin too many. The frame therefore covers 0 to 4,194,240 ns. The ceiling counted 4,096 bins before, that is 262,144 ns: it was punishing the percentiles of F, which exceed that ceiling on both sides. That is why `NB_CASES` went up — a histogram that saturates gives back a number that is plausible and false at once.

**The medians.** Three runs per engine and per configuration, `comparer.sh` keeps the lines in `out/` and gives back the median of each key. The median of an even number of runs is the mean of the two in the middle.

**What the absolutes do between sessions.** The C and A latencies drift by 30 to 40% from one session to the next: the state of the machine. The **ratios**, they, are stable — disk C 15.87 → 17.13, disk A 8.35 → 9.50, ram C 4.70 → 4.82, ram A 13.70 → 13.82. A ratio between two engines measured the same minute carries over from one session to the next; an absolute does not. That is the column to read.

## The negative controls

A test that returns 42 proves nothing about what it would catch. Three mutations were therefore injected into the new path, each verified as bitten.

| mutation injected | expected | given |
|---|---|---|
| `decal[k]` advanced for the winning head alone | verification failure | **37** — bitten |
| `borne[i] = q.Indice(hi)` instead of `q.Indice(hi + 1)` | `cinq-ordre` sentinel (52) | **rc 134, Abort trap** — bitten, coarse diagnostic |
| `Indice(hi)` on the existing `quatre` case | verification failure | **42 — not detected** |

The first two bite. The third does not, and that is a result that counts: in the `quatre` case, the only key of the range that the upper bound would carry one too many is **overwritten by the RAM table**. The mutation is invisible because another path hides its trace.

The `cinq` case, added since, closes that hole: two keys live in the run alone, the upper bound of the slice carries one of them. Sentinels `cinq-ns` (49), `cinq-long` (50), `cinq-trouve` (51), `cinq-ordre` (52). With the mutation, the program dies on `bound out of range` at `moteur.wc:382` instead of giving the sentinel expected. The regression is detected; the diagnostic is a runtime abort rather than a number. That is coarse, and it is written here rather than passed over in silence.

## The byte-key scan

The `nmcd` daemon asks for a store with **byte** keys whose access pattern is `Scan(prefixe)`. The scan measured above lived in `moteur`, whose keys are `int`s, and the byte-key engine, `moteurcles`, had no scan at all. Port it, then measure it on both sides.

### The prefix has no successor

A range with bounds `[bas, haut]` is bounded by two bisections. A prefix has no computable successor: the greatest key that begins with "d0123/" is not "d0123/" incremented — it depends on the keys that actually live in the run. Four methods therefore in `clesst/sstable.wc`, after `Porte`:

```
func (me *Run) Indice(cle []u8) int          // la borne gauche : bisecte
func (me *Run) HautPrefixe(prefixe []u8) int // bisecte, puis linéaire à droite
func (me *Run) Longueur(bas int, haut int) int
func (me *Run) Porter(buf []u8, bas int, haut int) error
```

`HautPrefixe` bisects then goes **linear** to the right on `cles.Prefixe`: without a successor, the only exact bound is the first key of the run that no longer carries the prefix, and finding it requires walking. The step is short: the keys of a run are sorted, the portion of the prefix is contiguous, and the walk stops at the first failure.

One fact read in the code before writing: in the index engraved, the field `off` is **already absolute**. `Fermer` writes `entete() + me.off[i]` and `ouvrirF` reads it back as it is. `Porter` therefore takes `me.off[bas]` without adding `entete()`. The first version of `Porter` added it: the read fell to 48 bytes before the right place, and the test gave it back.

### The type that was missing

`moteurcles.Vue` carries `val` and `trouve`, not the key. A scan that does not give back its keys is of no use for `nmcd`, which walks a folder. An additive type, `Vue` left as it is:

```
struct Rendu {
  cle []u8
  val []u8
}
```

`Moteur.PlagePrefixe(a arena, prefixe []u8) ([]Rendu, error)` takes the shape of `moteur.Moteur.Plage`: the sources are the RAM table then the runs from the newest to the oldest, each run bisects its left bound, measures its portion and its weight, allocates the output once, and **a single `Porter` per run**. The keys given back are windows in the arena of the run, not copies.

A real defect fell into my own pass, before the test existed: marking a run exhausted on `poid[i] == 0` orphaned the slabs of a run whose whole prefix portion is deleted. The slab no longer removed the key from the older runs, and the values resurfaced. A portion of slabs alone has a null `poid` and must stay consulted; the test bears on `portion[i] == 0`.

### Three negative controls

The same mutations as above, injected one by one into the new path. Each verified as bitten, the exit code given noted:

| mutation injected | test | expected | given |
|---|---|---|---|
| `HautPrefixe` keeps the whole bisection, without the walk | `verifclesst`, `balayage` case | 42 | **92** — bitten |
| the merge takes the oldest source (`<= 0` instead of `< 0`) | `verifmoteurcles` | 42 | **86** — bitten |
| `portion[i] == 0` replaced by `poid[i] == 0` | `verifmoteurcles`, `balayageDalles` | 42 | **93** — bitten |

The third is the one that counts: it is seen only if a run carries a portion of slabs and no byte of the prefix. That is the case one does not write without having met it.

### The measurement

A dedicated harness, `comparaison/balayage/`, separate from `comparaison/charge.wc` whose published numbers do not move. The keys carry the structural shape of `nmcd`:

```
d0123/f0042        // un dossier, la barre oblique, un identifiant de quatre chiffres
d0123/             // le préfixe d'un scan : six octets, un seul dossier
```

100,000 keys, 200 folders, 100 bytes per value. A scan of one folder gives back 500 entries. The insertion is **interleaved** — the folder of a key `i` is `i % 200` — so that a run of 10,000 keys carries 50 per folder: a scan crosses the ten runs and the RAM table, **eleven sources to merge**. An insertion grouped by folder would have exercised neither the merge nor "one `Porter` per run". 2,000 scans measured, 200 thrown away. The `rendu` field of the two lines says whether the two scans carry the same range: **1,000,000 on both sides**, in both configurations.

Medians of three runs, `TOURS=3 ./balayage.sh`:

| configuration | rank | Why | Rust | Rust/Why |
|---|---|---:|---:|---:|
| disk | mean | 45,786 | 422,689 | **9.23** |
| disk | p50 | 45,248 | 418,368 | 9.25 |
| disk | p95 | 49,856 | 447,488 | 8.98 |
| disk | p99 | 54,528 | 461,504 | 8.46 |
| ram | mean | 7,901 | 144,533 | **18.29** |
| ram | p50 | 7,616 | 143,616 | 18.86 |
| ram | p95 | 9,024 | 161,536 | 17.90 |
| ram | p99 | 13,952 | 174,336 | 12.50 |

In nanoseconds per scan of 500 entries. Per entry: 92 ns on the Why side on disk, 845 on the Rust side; 16 ns on the Why side in RAM, 289 on the Rust side. The throughput: 21,765 scans/s against 2,365 on disk, 124,997 against 6,915 in RAM.

### Where the gap comes from

It comes from the shape of the two loops, and it reads in both sources.

The Rust scan (`crates/f4kvs-lsm/src/core/engine.rs:725`) gives back its entries **by asking each source for its next key again for every key given back**. `prefix_scan_min_key_sync` walks the eleven heads and allocates a `Vec<u8>` per candidate; `prefix_scan_advance_sync` makes another pass on the heads with `index_key_eq`; `prefix_scan_resolve_sync` makes a third and calls `lookup_sync` on those that carry the key. Three passes on the heads per entry given back, plus one block lookup per carrying source.

The Why scan does the reverse: one bisection per run for its left bound, one linear walk for its right bound, one allocation of the output, then **one `Pread` per run** for the whole portion. The merge is done in memory on indices.

What the measurement cannot align, and which counts in favour of Rust: the Rust scan gives back its entries to a callback function without allocating an output, the Why scan allocates a slice of 500 `Rendu` plus the 500 values in the arena of the scan. The allocation is therefore in the Why latency and not in the Rust latency: the gap measured is **despite** that handicap.

What the measurement cannot align in the other direction: the Rust engine compresses its slabs. 3.2 MiB against 11.3 MiB at roughly equal runs. The port writes three times more bytes and reads them faster, because it reads them once.

The time of the process says the same thing from another angle: 0.58 s of `real` on the Why side against 3.82 s on the Rust side for the same work, of which 2.10 s in `sys` — the allocation and the copying of the Rust `Value`s.

## What this is not

- **Not a comparison of equivalent engines.** The Rust engine is a superset: block cache, `snap` block compression, `mmap`, adaptive merging, background threads, group commit, column families. The port has none of that. Part of the throughput gap is that gap of scope, and it does not distribute itself among the causes.
- **Not a comparison at equal compression.** The Rust compresses its runs (`snap`, unconditional), the port writes raw. 3.3 MiB against 10.5 MiB at equal runs. The port writes three times more bytes and reads them faster. The `wal.enable_compression` field of the Rust engine, for its part, is **dead**: declared at `crates/f4kvs-lsm/src/core/config.rs:311`, set to `true` at `:403`, never read — two occurrences in the whole repository, no read. The harness writes it to `false` at `comparaison/rust/src/main.rs:307` and nothing looks at it. The compression of the runs does not come from there.
- **Not an interoperable format.** A Why `.sst` does not read by the Rust and the reverse. The comparison bears on the source, the performance and the binaries.
- **Not a measurement portable to the number.** One machine (Apple M4 Max), one system, one version of each chain. The absolutes drift by 30 to 40% between sessions. The reproducible path, yes.
- **Not a measurement of the in-RAM latency beyond the throughput.** The `p50 = 0` of the ram configuration, phase C, says the histogram has reached its floor. The mean is unbiased, the percentiles say nothing.
- **Not a scan without over-read.** The port reads the whole range of the run, including the values that a newer run overwrites. The price follows the over-reads, not the keys given back.
- **Not the same measurement as the byte-key scan.** The numbers of this article are `moteur.Moteur.Plage`, on `int` keys, and the prefix there was not a contiguous range. The section "The byte-key scan" measures something else, on something else; the two sets of numbers do not read against each other.

## What remains

The `nmcd` daemon (mediacataloger) asks for a store with byte keys whose access pattern is `Scan(prefixe)`: `it.Seek(start)` + `it.ValidForPrefix(start)` + `it.Next()` (`dao/badger/keys.go`, keys of `dao/badger/files.go`, `directories.go`, `index_shots.go`). Written in black and white in `ECARTS.md` §II bis.

What exists and is verified for that pattern: the byte-key RAM table (`cles`, 276 lines, with `PlagePrefixe`), its journal (`cleswal`, 302), its run (`clesst`, 473), the complete engine (`moteurcles`, 557), the JSON emitter and reader (`json`, 623), the TCP server (`serveur`, 832). Ten tests, `./verif.sh` gives back **42**.

What was missing, in order; point 1 is done, the section above carries it:

1. ~~**The scan at the engine level of `moteurcles`.**~~ Done: `clesst.Run` gained `Indice`, `HautPrefixe`, `Longueur`, `Porter`, and `moteurcles.Moteur` gained `PlagePrefixe` with the type `Rendu`. Two tests prove it, `verifclesst` and `verifmoteurcles`, three negative controls bite.
2. The unix sockets.
3. `flock`.
4. The sha256 of the hash index.
5. The daemon itself.

Point 1 was bounded as planned: the bricks of the byte-key run were written, the k-way merge had been written twice in the port, and the test had its skeleton in `verifmoteur`. What was not planned is that the prefix has no computable successor — a range is bounded by two bisections, a prefix by one bisection and a walk.

## Reproducing

```
cd f4kvs-why/comparaison
TOURS=3 ./comparer.sh        # ~62 s, both engines, both configurations, four phases
TOURS=3 ./balayage.sh        # ~32 s, the byte-key scan on both sides
cd .. && ./verif.sh          # twelve tests, each gives back 42
```

`comparer.sh` builds both (`why build` and `cargo build --release`), runs each three times in both configurations, keeps the lines in `out/{dalle,vive}-{why,rust}-{1,2,3}.{txt,temps}`, and gives back the medians. `TOURS` changes the number of runs, `WHYREPO` names the repository of the Why compiler.

`balayage.sh` does the same work on the byte-key scan: it builds `comparaison/balayage` and the `rust/target/release/balayage` binary, and keeps its lines in `out/bal-*`. Both scripts write in the same `out/` without stepping on each other: the file names do not overlap. One trap that the first draft of the script set and that the numbers denounced: `ops_s` exists on both lines of an output, and a median computed without filtering the phase mixes the loading and the scan — it gave 113,229 where the scan alone is worth 21,765.

The numbers of this article come from `out/`: they are read back in the files, they are not copied by hand.