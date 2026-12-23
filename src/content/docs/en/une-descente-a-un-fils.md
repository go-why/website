---
title: "73.5 milliseconds against 100.5: the nmcd port in Why, and the fan-out we did not take"
weight: 64
status: "published"
description: "The nmcd daemon in Why against the Go it came from, on one piece only: the descent through a tree of 40,201 entries. Seventy-three milliseconds against a hundred and five, and the fan-out we measured before not taking it."
---

# 73.5 milliseconds against 100.5: the nmcd port in Why, and the fan-out we did not take

*The `nmcd` daemon from mediacataloger, ported to Why, walks a tree of 40,201 entries in 73.5 ms per pass, against 100.5 ms for the Go it came from and 71.5 ms for a hand-written C. The whole gap sits in user time, a factor of 5.2. And the original Go descent is serial: eight workers declared, a single job. We measured the fan-out before deciding to skip it.*

## What we measured

The long report on the port is [elsewhere](nmcd-why-go); it covers the daemon and its requests. This article looks at one piece only: the descent through a tree of directories, `marcheur.Marcher` in `nmcd-why`, against mediacataloger's `walk` and against a sixty-line C written for the occasion.

The tree is flat and wide: 201 directories, 40,000 files of 512 bytes, 156 MB, every subdirectory at depth 1 — 40,201 entries per pass. The machine is an Apple M4 Max, sixteen cores, macOS 27.3. Each side runs twenty passes over the same tree. Why has no output, so `/usr/bin/time` wraps the whole binary and the wall clock comes from there.

| | wall | per pass | µs per entry | `user` | `sys` | peak RSS |
|---|---:|---:|---:|---:|---:|---:|
| Why | 1.47 s | 73.5 ms | 1.83 | 0.12 | 1.34 | 8.2 MB |
| Go | 2.01 s | 100.5 ms | 2.50 | 0.63 | 1.45 | 22.5 MB |
| C | 1.43 s | 71.5 ms | 1.78 | 0.09 | 1.30 | 1.6 MB |

Three runs each, the three sides alternated within one machine state, medians kept. The Go-to-Why ratio is 1.37; Why sits at 3% of C.

Kernel time is the same on both sides — 67 ms per pass against 72.5. The entire gap is user time: 6 ms against 31.5, a factor of 5.2. That is where the difference in method reads. Why descends on an arena: one block allocated once, a queue of paths, freed by a single `why_arena_free`. Go allocates a `[]string` per listing read in batches of 512 names (`walk/job.go`), a `filepath.Join` per name, and keeps a boxed `*fileStat` per file in a `map[string]os.FileInfo`. Peak memory follows: 8.2 MB against 22.5, a factor of 2.7, for the same entry count.

## Eight workers declared, a single job

The original Go is not what its name suggests. `scheduler/scheduler.go:15` sets `defaultWorkerCount = 8`, but `walk/job.go:47` loops over the job's path list, and `walk/job.go:161` puts all two hundred subdirectories into **one** job. The descent is serial by construction.

We checked rather than inferred. A probe with a one-millisecond pause inside `CreateDirectory`, the last act on a directory, under `GOMAXPROCS` at 1, 4, 8 then 16: two hundred and one callbacks, **at most one or two in flight**, wall steady between 0.57 and 0.62 s. Walk jobs never overlap.

The comparison is therefore serial against serial, and the port is slower than the reputation suggested: it delivers the same seriality with a sixth of the user time and a third of the memory. The hand-written C does no better than Why — sixty years of syscall practice do not buy 3% over `opendir`/`readdir`/`lstat`.

## The fan-out we did not take

A viable fan-out exists: after copying names out of the zone, a wave of workers takes an already assembled path and returns the type and size over an integer channel. We measured the ceiling before building it. Two forms in C, up to sixteen workers, twenty passes:

| workers | shared heap under lock | disjoint slices | `sys` (slices) |
|---|---:|---:|---:|
| 1 | 1.40 s | 1.41 s | 1.31 s |
| 4 | 1.50 s | **0.56 s** | 1.97 s |
| 8 | 1.45 s | 0.72 s | 5.16 s |
| 16 | **0.67 s** | 0.93 s | 12.73 s |

The best case is 2.5× at four workers, disjoint slices: the pass drops from 70.5 ms to 28 ms. Forty-two milliseconds won out of seventy-three. The price: kernel time rises 50% at four workers, close to four times at eight, ten times at sixteen. The descent is a chain of `lstat`, so parallelising does not create capacity, it spreads it — and the kernel spends its time arbitrating. Both forms reach the same floor, 0.56 and 0.67 s; past four they degrade.

On the Why side the price would cost more than the gain. Three globals stay to synchronise: `zoneMarche`, a single buffer reused per directory up to sixteen megabytes; `g_chemins` and `g_chemin_i`, the path stack; and the arena itself, whose `why_alloc` and `append` are only safe on the thread that owns the block. Add that the body of a Why loop does not wait for its children: the wait happens in a brace-delimited function, not inside `Marcher`'s `for`. Forty-two milliseconds for three structures to lock and a queue of channels. We did not do it.

## What it changes in use

Seventy-three milliseconds is a scan of 40,000 files. The TUI already paints its own line: "scan : 33 dossiers, 150 fichiers en 3,69 ms - 8936 dossiers/s, 40616 fichiers/s" (`nmcd-why/ECARTS.md:1627`). At the scale the daemon actually runs, the descent is on the order of a millisecond, and the fan-out has nothing to take there: it would win a fraction of a time that is already invisible.

The two walls that remain are elsewhere. The first is retention: regressing the two points gives roughly 25 µs per directory and 3.5 µs per file, and CPU tracks wall time — the wall is retention of about 16 to 18 KB per directory, not the data (`ECARTS.md:1651`). The second is `Boucle`, which serves one connection at a time. Neither of those two efforts is priced here; neither is fixed by one more thread in the descent.

## What this measurement is not

The Go bench calls mediacataloger's real `walk` with `hash = false` and a callback that does nothing: it measures the descent alone, no hashing and no write to the catalogue. The Why bench measures `marcheur.Marcher` alone. Neither measures a full scan on a real media, and the split between descent and catalogue write is measured nowhere. The C bench's fan-out is not the daemon's: the Go repository has no parallel hashing until the hashing job exists, and it does not exist here.