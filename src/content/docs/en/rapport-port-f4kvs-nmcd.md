---
title: "Report: two ports in Why against their originals — `f4kvs-lsm` in Rust, `nmcd` in Go"
weight: 54
status: "published"
description: "The two ports in Why against their originals, in one table: the source, the performance, the binaries, then what the measurement does not let one read."
---

# Report: two ports in Why against their originals — `f4kvs-lsm` in Rust, `nmcd` in Go

*English version; the French original is `blog/2026-12-rapport-port-f4kvs-nmcd.md` in the repository.*

*Two demonstrations rewritten in a language whose memory is an arena the author names. A byte-key engine with a write-ahead log, runs and compaction; a media-catalogue HTTP daemon standing on top of it. This report gives the three comparisons that were asked for — the source, the performance, the binaries — in a single document, one section per chain, then what the measurement does not let one read.*

The three articles that tell the port as it happened remain the narration: [the key-value engine and the clock that lied](moteur-cle-valeur-why-rust), [the scan and the full measurement of both engines](balayage-un-pread-par-run), [the nmcd daemon and the memory that is not returned](nmcd-why-go). This document is the single table: the same numbers, side by side, with the method and the limits.

## 1. What is at issue

| | chain 1 | chain 2 |
|---|---|---|
| port | [`f4kvs-why`](../../f4kvs-why/README.md) | [`nmcd-why`](../../nmcd-why/README.md) |
| original | [`rust/f4kvs-lsm`](../../rust/f4kvs-lsm) | [`mediacataloger`](../../mediacataloger) |
| nature | LSM engine: WAL, sorted runs, Bloom filter, flush, compaction, recovery | HTTP daemon: key schema, shop, six families, router, token, socket, API |
| gaps | [`f4kvs-why/ECARTS.md`](../../f4kvs-why/ECARTS.md), 688 lines | [`nmcd-why/ECARTS.md`](../../nmcd-why/ECARTS.md), 1,077 lines |
| tests | twelve returning 42 | eleven returning 42 |

The second chain stands on the first: `nmcd-why` puts its daemon on the byte-key engine of `f4kvs-why`, `moteurcles`. The two comparisons are therefore chained — the daemon is measured against the Go, the engine that carries it against the Rust.

## 2. The source

**Chain 1 — the engine.**

| | Why | Rust |
|---|---:|---:|
| production | **5,773** lines of `.wc` | **28,383** lines of `.rs` |
| — of which the engine crate | `moteurcles` 893, `clesst` 562, `cleswal` 302, `cles` 276 | `crates/f4kvs-lsm` 21,163 of `src`, 33 files |
| — of which the libraries built along the way | `json` 623, `http` 482, `fichier` 237, `magasin` 201, `textes` 91 | `f4kvs-storage-core` 4,532, `f4kvs-value` 1,468 |
| C shim | **701** lines (`fichier.c` 427, `serveur/os.c` 193, `cles.c` 56, `json.c` 25) | — |
| tests | **6,558** lines of `.wc`, twelve tests | — |
| measurement harness | `comparaison/charge.wc` | `comparaison/rust` 972 lines |

The ratio reads in roughly two ways, and both are given: **5,773 against 28,383**, that is 1:4.9 in `.wc` against `.rs`; **6,474 against 28,383** once the 701-line C shim is added, that is 1:4.4. The [`README.md` of `f4kvs-why`](../../f4kvs-why/README.md) gives 6,474 for the production and 29,077 for the Rust, the latter including `f4kvs-bench` (1,220 lines) — the measurement harness, not the engine, with no counterpart on the Why side.

Two reservations on that ratio. Byte sorting and JSON escaping come from the 701 lines of C, not from Why: that is not a port in the sense the rest is. And the Rust counts `src`, `examples` and `benches` in its 21,857 of `f4kvs-lsm`; the table above gives only `src`, 21,163.

**Chain 2 — the daemon.**

| | Why | Go |
|---|---:|---:|
| production | **4,664** lines of `.wc` | **57,574** lines of `.go`, 288 files |
| — of which the API | `api` 1,249 | `api/` 5,813 (21 files) |
| — of which the shop | `dao` 1,589 | `dao/badger/` 5,682 (34 files) |
| — of which the DTOs | *(in `dao`)* | `dto/` 187, `media/` 943, `kvs/` 2,809 |
| — of which the program | `nmcd/main` 404, `routeur` 324, `jeton` 311, `nmcles` 485, `serveur` 167, `ecoute` 135 | `cmd/nmcd/` 265 |
| C shim | **936** lines (`ecoute/os.c` 253, `nmcd/os.c` 195, `jeton/os.c` 195, `serveur/os.c` 84, `nmcles.c` 134, `dao.c` 75) | — |
| tests | **6,163** lines of `.wc`, eleven tests | **17,207** lines of test |

The line ratio is **1 against 12.3**. The Why chain carries 936 lines of C, that is **17%** of the port: the socket and process operations, byte sorting in C order, the table of bytes that Why refuses to write in a literal.

## 3. Performance — chain 1, engine against engine

Same keys, same MINSTD generator (seed 12,345), same harness, medians of three runs. Source: `f4kvs-why/comparaison/out/`.

**Throughput, operations per second.** Phase F is counted in whole scans, not in entries.

| configuration | phase | Why | Rust | Why / Rust |
|---|---|---:|---:|---:|
| disk | loading | 592,210 | 36,050 | **16.43** |
| disk | C — reads | 2,199,114 | 128,373 | **17.13** |
| disk | A — 50/50 mix | 481,522 | 50,684 | **9.50** |
| disk | F — scans | 12,536 | 577 | **21.73** |
| ram | loading | 642,743 | 39,769 | **16.16** |
| ram | C — reads | 15,720,541 | 3,262,310 | **4.82** |
| ram | A — 50/50 mix | 1,159,970 | 83,904 | **13.82** |
| ram | F — scans | 122,705 | 3,571 | **34.36** |

**Latency, in nanoseconds, means.**

| configuration | phase | Why | Rust | Rust / Why |
|---|---|---:|---:|---:|
| disk | C | 442 | 7,754 | **17.54** |
| disk | A | 2,060 | 19,686 | **9.56** |
| disk | F | 79,743 | 1,732,699 | **21.73** |
| ram | C | 53 | 282 | **5.32** |
| ram | A | 849 | 11,878 | **13.99** |
| ram | F | 8,133 | 279,961 | **34.42** |

The `p50 = 0` of the ram configuration, phase C, is the floor of the histogram, not a null measurement: the operation fits inside the 64 ns bin.

**One fix moved the needle.** The scan returned one value per run without sharing the read; fixed to one `Pread` per run, the same load gives:

| | before | after | gain |
|---|---:|---:|---:|
| latency F, disk, mean | 352,741 ns | 79,743 ns | **4.42** |
| throughput F, disk | 2,834 ops/s | 12,536 ops/s | **4.42** |
| nanoseconds per key, disk | 317 | 71.8 | **4.42** |
| Why / Rust ratio on F, disk | 4.99 | 21.73 | — |

The gain is identical on latency and on throughput, which says that the work measured is the same work: reads were removed, nothing else was sped up.

**What the port writes to disk, and what it does not do.**

| configuration | phase | runs Why | runs Rust | bytes Why | bytes Rust |
|---|---|---:|---:|---:|---:|
| disk | C | 9 | 10 | 10,509,323 | 3,214,291 |
| disk | A, F | 19 | 20 | 22,188,734 | 6,587,855 |

The number of runs is the guard-rail of the alignment: both engines flush their RAM at the same place. The gap in bytes, 3.3, comes from block compression on the Rust side (`snap`, unconditional, `crates/f4kvs-lsm/src/storage/sstable.rs:58`). **The port has no compression.** At equal runs, the Rust writes three times fewer bytes and reads them more slowly.

**Process.** Real time 0.91 s against 12.95 s on disk (14.2), 0.38 s against 5.98 s in RAM (15.7). On both sides `user + sys` holds to the real time: both processes work on one thread.

## 4. Performance — chain 2, daemon against daemon

250 media, one host, four profiles, four levels of concurrency. Single source: `nmcd-why/comparaison/out/mesure.txt`, 258 lines. The reference on the Go side is `nmcd` under Badger, the engine its own defect embeds (`kvs/kvs.go:70-71`).

**Throughput, requests per second.**

| profile | c | Why | Go | Why / Go |
|---|---:|---:|---:|---:|
| `sante` | 1 | 7,586 | 8,055 | 0.94 |
| `sante` | 4 | 9,826 | 10,221 | 0.96 |
| `sante` | 16 | 13,315 | 13,592 | 0.98 |
| `balayage` | 1 | 791 | 198 | **3.99** |
| `balayage` | 4 | 690 | 548 | 1.26 |
| `balayage` | 16 | 699 | 505 | 1.38 |
| `ecriture` | 1 | 8,223 | 6,780 | 1.21 |
| `ecriture` | 16 | 15,015 | 12,951 | 1.16 |
| `mixte` | 1 | 1,082 | 335 | **3.23** |
| `mixte` | 4 | 1,141 | 903 | 1.26 |
| `mixte` | 16 | 1,170 | 919 | 1.27 |

At c=64, every Why cell carries a mark: 349 to 381 connections out of 400 refused. The number then measures the queue of sixteen, not the router. Those lines are not throughput ratios.

**Latency, in nanoseconds, c=1.**

| profile | rank | Why | Go | Go / Why |
|---|---|---:|---:|---:|
| `sante` | mean | 126,164 | 119,018 | 0.94 |
| `balayage` | mean | 1,257,029 | 5,030,124 | **4.00** |
| `ecriture` | mean | 116,579 | 141,771 | 1.22 |
| `mixte` | mean | 919,557 | 2,974,804 | **3.24** |
| `mixte` | p50 | 1,152,917 | 619,875 | 0.54 |

The Go wins the median of the `mixte` profile and loses the mean — 0.54 at c=1, 0.98 at c=4, 0.44 at c=16. The distribution is bimodal: half the requests go through fast, the other waits behind the thread. That is the reason for giving the mean next to the median, and for never reading one without the other.

**The parity of the corpus, which is what makes the ratio readable.**

| profile | bytes read Why | bytes read Go |
|---|---:|---:|
| `balayage` | 9,357,600 | 9,357,600 |
| `ecriture` | 37,386 | 37,386 |
| `mixte` | 4,719,092 | 4,719,092 |
| `sante` | 101,200 | 99,200 |

Parity to the byte on three profiles out of four. The 2,000 bytes of the `sante` profile are the `Date` and `Connection` headers that the Go daemon sets and the Why port does not.

**RAM, peak during the load.**

| | KiB | MiB |
|---|---:|---:|
| Why | 49,020,048 | 47,871.1 |
| Go | 81,456 | 79.5 |
| Why / Go | **601.80** | |

Slopes per profile, in KiB per request, Why against Go:

| profile | n | Why | Go |
|---|---:|---:|---:|
| `sante` | 100,000 | 1.28 | 0.23 |
| `ecriture` | 100 | 30.88 | 4.00 |
| `ecriture` | 1,000 | 161.18 | 4.13 |
| `mixte` | 1,000 | 7,130.58 | 3.95 |
| `balayage` | 100 | 14,201.28 | 3.68 |
| `balayage` | 1,000 | **14,236.99** | 3.92 |

`balayage` is linear in `n` on the Why side — 14,201 to 14,256 KiB from one end of a factor of ten to the other; `ecriture` is not, and the cause is not established. On the Go side the steps give between 0.23 and 4.80 KiB per request, inside the noise. The right shape — one `arena` block per request — is refused by the checker; the refusal is bisected in `nmcd-why/ECARTS.md` §I tredecies.

## 5. The binaries

| | Why | original | ratio |
|---|---:|---:|---:|
| engine, chain 1 | 113,792 bytes | 2,055,088 bytes (Rust) | **18.06** |
| — stripped | 102,440 bytes | — | 20.06 |
| TCP server, chain 1 | 72,776 bytes | — | — |
| daemon, chain 2 | 284,888 bytes | 33,726,914 bytes (Go) | **118.4** |
| — same binary stripped `-s -w` | — | 21,939,874 bytes | 77.0 |
| load client | 8,457,026 bytes (Go, one side) | | |

The ratio we publish is 77.0: it is the stripped binary that `comparer.sh` serves. The 118.4 are against the unstripped binary.

**Startup, from execution to the first response:** 277,506 µs against 310,262 µs, **1.12**.

## 6. What the language refused

The two `ECARTS.md` hold 1,765 lines of refusals, established by execution and not by reading the spec. The six that cost the most:

1. **`==` on a `string` compares the head, not the bytes** (`f4kvs-why` §I.2). A false key comparator with no diagnostic at all. Reproduced in `limite/`.
2. **An `int` does not compare to a `u8`** (§I.3). Every byte key therefore goes through a shim.
3. **The address of a slice field cannot be taken.** Any pointer-method call on `me.slots[j].r` goes through a local variable.
4. **The aliasing of a returned slice:** `magasin.Pose` keeps the slice, it does not copy it. Rewriting a single buffer made the N entries point at the last bytes written.
5. **No `string` concatenation.** Paths are composed, HTTP headers are assembled in bytes.
6. **Two packages exporting the same struct name** (§I.6). It broke method resolution, not only the bare name. Fixed during phase 4: the `lib.Name` qualifier is resolved before the gates, and a method starts from the package that carries the value. Five build tests pin it.

Five defects came out of execution. Three are the port's, found by the tests and fixed: the slab that did not cache the runs, the address of a slice field, the aliasing of a returned slice. Two belong to the original, reproduced in Why before being returned: the `NewMedia` clobber and the removal of the identity key without testing the path in `RetirerMedia`.

## 7. What the comparison is not

- **It is not a conformance.** No response is compared one by one. The two daemons receive the same load on the same routes, on the same corpus; the parity of the bytes read is the proof that the work is the same, not that the responses are.
- **The Why curve of chain 2 is a ceiling, not a curve.** One thread holds the engine: a write and bytes do not cross a thread (`f4kvs-why/sondes/`). The concurrency of connections adds no parallelism, it piles up waiting. The Go number rises because its threads share a lock. Comparing the two line by line would read a difference of shape as a difference of speed.
- **The 4.22 of the listing is not the router.** It is the `mount` fork that the Go daemon launches per listing. The number is kept and named, not celebrated.
- **The absolutes drift by 30 to 40% from one session to the next.** The reasons are stable (disk C 15.87 → 17.13, disk A 8.35 → 9.50, ram C 4.70 → 4.82). The column to read is the ratio, not the nanosecond.
- **The port has no compression** on the engine side, unlike the Rust.

## 8. What stays outside

On the daemon side: **32 route patterns out of the 55** the Go registers under `/v1/` — a strict subset, verified with `comm`. And **only 11 of the 32** make use of the ported `dao` families; `ECARTS.md` §I septies names the twenty-one others, family by family. Added to those are the console gestures of `Show` and `RecursiveShow`, the `prune`, the TCP of `--http`, the `flock`.

On the engine side: no block compression, no TTL, no prefix with a computable successor (hence the linear walk per run of the `PlagePrefixe` bounds).

On the language side: the memory that is not returned, and the single thread. Those are the two things between this port and a replacement of the daemon.

## 9. Reproducing

```sh
bash "$HOME/work/dev/f4kvs-why/verif.sh"   # twelve tests returning 42, then the throughput
bash "$HOME/work/dev/nmcd-why/verif.sh"    # eleven tests returning 42

cd "$HOME/work/dev/nmcd-why/comparaison" && \
  MEDIAS=250 N=400 TOURS=2 CHAUFFE=200 RUNS=3 \
  FILS="1 4 16 64" gtimeout 2400 bash comparer.sh > out/mesure.txt 2>&1
```

The compiler is in [`why`](README); each `verif.sh` names it through `WHYREPO`. The numbers of this report come from `f4kvs-why/comparaison/out/` and from `nmcd-why/comparaison/out/mesure.txt` at the current revision of the three repositories.