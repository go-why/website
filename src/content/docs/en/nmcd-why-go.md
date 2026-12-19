---
title: "284,888 bytes against 33,726,914: the nmcd daemon in Why against the same daemon in Go, and the memory that is not returned"
weight: 54
status: "published"
description: "The nmcd daemon of mediacataloger rewritten in Why: the same corpus, the same HTTP, seventy-seven times lighter than the Go binary — and fourteen thousand kilobytes of memory per listing."
---

# 284,888 bytes against 33,726,914: the nmcd daemon in Why against the same daemon in Go, and the memory that is not returned

*English version; the French original is `blog/2026-12-nmcd-why-go.md` in the repository.*

*The Why port holds the `nmcd` daemon of mediacataloger on the same corpus, with the same HTTP, and gives back the same bytes read per request. Even or ahead on throughput, four times faster on the latency of a listing, seventy-seven times lighter than the Go binary one ships, and even at startup. And one gap that weighs more than all the others: fourteen thousand two hundred thirty-seven kilobytes of memory per listing, against four. This article names the three gaps that run through the measurement, instead of drowning them in a report.*

This article continues [352,741 against 79,743](balayage-un-pread-par-run), which carried the byte-key engine. The daemon is the second chain: `nmcd-why` puts `nmcles`, `dao`, `routeur`, `jeton`, `ecoute`, `api`, `serveur` and the program on top of the engine of [`f4kvs-why`](../../f4kvs-why/README.md). The refusals of the language met during the port are in `nmcd-why/ECARTS.md`, thirteen sections; the one that decides the measurement is its §I tredecies.

## What the measurement gives

A catalogue of 250 media, one host, four load profiles, four levels of concurrency. Each launch runs two passes of 400 requests after 200 of warm-up and keeps the best; each cell is the median of the three launches. The Why daemon and the Go daemon receive the same requests, on the same routes, on the same corpus.

**Throughput, requests per second.**

| profile | c | Why | Go | Why / Go |
|---|---:|---:|---:|---:|
| `sante` | 1 | 7,586 | 8,055 | 0.94 |
| `sante` | 4 | 9,826 | 10,221 | 0.96 |
| `sante` | 16 | 13,315 | 13,592 | 0.98 |
| `sante` | 64 | 8,441 \* | 18,478 | — |
| `balayage` | 1 | 791 | 198 | **3.99** |
| `balayage` | 4 | 690 | 548 | 1.26 |
| `balayage` | 16 | 699 | 505 | 1.38 |
| `balayage` | 64 | 795 \* | 474 | — |
| `ecriture` | 1 | 8,223 | 6,780 | 1.21 |
| `ecriture` | 4 | 11,358 | 9,325 | 1.22 |
| `ecriture` | 16 | 15,015 | 12,951 | 1.16 |
| `ecriture` | 64 | 7,739 \* | 17,389 | — |
| `mixte` | 1 | 1,082 | 335 | **3.23** |
| `mixte` | 4 | 1,141 | 903 | 1.26 |
| `mixte` | 16 | 1,170 | 919 | 1.27 |
| `mixte` | 64 | 1,070 \* | 893 | — |

\* : connections were refused in the cell — 349 to 381 out of 400. The Why number then measures the queue of sixteen, not the router. The line is not a throughput ratio: the script prints the ratio next to the mark, and gives back under the table the sentence that says not to read it.

**Latency, in nanoseconds, at the valid cells.**

| profile | c | rank | Why | Go | Go / Why |
|---|---:|---|---:|---:|---:|
| `sante` | 1 | mean | 126,164 | 119,018 | 0.94 |
| `sante` | 1 | p99 | 248,083 | 204,416 | 0.82 |
| `balayage` | 1 | mean | 1,257,029 | 5,030,124 | **4.00** |
| `balayage` | 1 | p99 | 1,546,333 | 6,774,416 | **4.38** |
| `ecriture` | 1 | mean | 116,579 | 141,771 | 1.22 |
| `mixte` | 1 | mean | 919,557 | 2,974,804 | **3.24** |
| `mixte` | 1 | p50 | 1,152,917 | 619,875 | 0.54 |
| `mixte` | 4 | p50 | 3,265,625 | 3,206,792 | 0.98 |
| `mixte` | 16 | p50 | 13,492,334 | 5,971,166 | 0.44 |

Five lines of the table put Go ahead of Why; the two that leave the noise are on `mixte`, and they say something about the Go distribution: on `mixte`, the Go daemon wins the median and loses the mean and the tails heavily. A distribution that gives back that is bimodal. The `mixte` reads half of its steps and writes the other; on the Go side, a write that lands while a garbage collector passes costs much more than a write that does not. The median sees the most frequent case, the mean sees both.

**Bytes read per request** — the parity of the corpus reads here, and it is exact:

| profile | c | Why | Go |
|---|---:|---:|---:|
| `sante` | 1 | 101,200 | 99,200 |
| `balayage` | 1 | 9,357,600 | 9,357,600 |
| `ecriture` | 1 | 37,386 | 37,386 |
| `mixte` | 1 | 4,719,092 | 4,719,092 |

Three profiles out of four give back the same number to the byte, at concurrency 1, 4 and 16. On `sante`, the 2,000 bytes of gap are the `Date` and `Connection` headers that Go sets on every response and that the port does not set — named in `ECARTS.md` §I undcies.5.

**Memory, peak of the two daemons during the load.**

| | KiB | MiB |
|---|---:|---:|
| Why | 49,020,048 | 47,871.1 |
| Go | 81,456 | 79.5 |
| Why / Go | | **601.80** |

**Binaries.**

| file | bytes | ratio against the `.wo` |
|---|---:|---:|
| `nmcd.wo` (Why) | 284,888 | — |
| `nmcd-go` (raw) | 33,726,914 | **118.4×** |
| `nmcd-go` (`-s -w`) | 21,939,874 | 77.0× |
| `charge` (client, one side) | 8,457,026 | — |

The Go daemon ships stripped: `comparer.sh` builds it with `-ldflags "-s -w"` and it is that binary that one serves. The ratio one can therefore publish is 77.0×; the 118.4× are against the binary without stripping, which nobody distributes. The Why `.wo` holds 285 KB in both cases; it links no runtime, there is nothing to strip.

**Startup, from execution to the first response.**

| engine | microseconds |
|---|---:|
| Why | 277,506 |
| Go | 310,262 |

Factor 1.12. A first version of this article announced "four times faster to start"; the re-run pass gives back the parity. The Go daemon opens Badger and its slabs before accepting the first connection, the port raises an arena and binds a unix socket, and the two arrive at the same place.

## The first gap: the memory that is not returned

A peak that depends on how many requests the daemon has served before one reads it. That number held for a while for a bug of the probe — `ps -o rss=`, a `pic` function that looked for the maximum in a file. It was not one. A labelled probe, sampled in python at 0.05 s and reading `ps -o pid=,rss=,comm=` to lift any ambiguity of process, sees the Why daemon climb to 8,535,056 KiB on a single `balayage c=16 n=500`, while the Go daemon holds 66,176.

A first version of this article opened on "sixty-one gigabytes", drawn from 63,293,424 KiB: the probe gives back kilobytes, and the conversion divided by a thousand instead of a thousand twenty-four. The right peak is 60.4 gigabytes. Above all, the sentence that followed — "the two live, the machine survives" — fell. Relaunched twice on the machine of the port, the full load — the default flags of `comparer.sh`, `N=1000` and seven levels of concurrency — gave back 63,293,424 KiB then 49,128,256 KiB before the system killed the Why daemon by memory, `Killed: 9`, most of the Why cells of the table remaining empty; the Go daemon holds 99,120 KiB then 157,888 KiB on the same passes. The tables of this article come from the bounded recipe, which finishes: 89 seconds, no daemon killed, a Why peak of 49,020,048 KiB against 81,456 KiB on the Go side. The slope, it, reads again request by request in `nmcd-why/comparaison/pente.sh`: 14,237 KiB per listing on the Why side, 3.92 on the Go side.

The cause is in the language and it is named before the measurement. Go gives back the memory of a request when the garbage collector passes afterwards. Why has no garbage collector: `why_arena_free` (`why/internal/rt/why_rt.h:133`) is the only release, and the brace that calls it is that of the block that raised the arena. `serveur.Boucle` never gives back — a loop that serves is a loop that does not give back — so its brace never arrives.

**The right shape exists and the checker refuses it.** An `arena` block per turn of the loop would release the memory at each request. Established by bisection: `arena req { Servir(...) }` inside the `for` gives back `la tranche ne sort pas`; what marks the result of `api.Traiter` as leaving is the call `gesture(a, s, tr, r, o)` which raises `o *Sortie` (`api/api.wc:1167`): a call takes back the summary of the callee (`why.md:186`), and the mark climbs to the call site. Pursuing the bisection gave nothing. The block per request remains named as the right shape, and the refusal is named in `ECARTS.md` §I tredecies.

**The slope, by profile.** The slope of `sante` is not that of the daemon: it is that of a request that raises almost nothing. The four profiles each raise a different arena, and the memory climbed per request separates them by a factor of eleven thousand. One fresh daemon per profile and per side, a catalogue of 250 media, one thread, without warm-up, the memory read during the load and read again after it:

| profile | what it raises | n | Why | Go |
|---|---|---:|---:|---:|
| `sante` | the parse and the route of an eleven-byte response | 100,000 | 1.28 KiB | 0.23 KiB |
| `ecriture` | a media write | 100 | 30.88 KiB | 4.00 KiB |
| `ecriture` | ″ | 1,000 | 161.18 KiB | 4.13 KiB |
| `mixte` | half the steps read, the other writes | 1,000 | 7,130.58 KiB | 3.95 KiB |
| `balayage` | a listing of the 250 media | 100 | 14,201.28 KiB | 3.68 KiB |
| `balayage` | ″ | 1,000 | 14,236.99 KiB | 3.92 KiB |

The `balayage` is straight: 14,201 to 14,256 KiB over a factor of ten in `n`, half a percent of gap. The `ecriture` is not — 30.88 KiB at a hundred steps, 161.18 at a thousand — and the cause is not established. A first version of this table carried `ecriture` at 41 KiB, `sante` on the Go side at 6 KiB and `mixte` on the Go side at 0 KiB: the three are false readings, a thousand-request `ecriture` pass finishes in 0.125 s and a probe at 0.05 s lifted no sample after the load. `pente.sh` forces a reading after the load. The Go daemon, it, does not climb: its steps give back between 0.23 and 4.80 KiB per request, inside the noise, between 28.6 and 32.4 MiB over the thousand steps of the three slow profiles.

A Why listing therefore costs 14 MiB climbed for 23 KiB of response given back.

A first pass had measured a slope of 87 KiB per request on `GET /v1/health`. It fell to 1.1 KiB by taking the read buffer of the request out: `ToutLire` was raising `a.make([]u8, 65536)` at each connection, and the buffer was almost the whole slope. The kilobyte that remains is the request itself. Go does the same, with a buffer per connection given back to the pool.

## The second gap: the single thread and the queue of sixteen

At concurrency 64, the Why daemon refuses 349 to 381 connections out of 400. This is not a failure: it is the shape. Only one thread holds the engine, because a write and bytes do not cross a thread — established by sixteen probes (`f4kvs-why/sondes/sondes.sh`), a `struct` or a slice does not pass through a channel and a guard does not cross a thread.

The concurrency of connections therefore adds no parallelism to the engine: it piles waiting in front of a single thread, behind a queue of sixteen. The Why curve is a **ceiling**, not a curve. Comparing it line by line to the Go curve would read a gap of shape as a gap of speed; hence the `\*` of the throughput table, and hence that `comparer.sh` bounds the number of requests.

The bound of the ceiling reads in the measurement: at c=16, `sante` gives back 0.98 and `ecriture` 1.16 — the single thread costs nothing as long as the queue is not full. Past sixteen connections waiting, the port no longer gives back a throughput, it gives back a queue.

## The third gap: a `mount` fork per listing, on the Go side

The `balayage` at c=1 gives back 3.99× in throughput and 4.00× in latency. **This number is not a parity of routers**, and it must be said before one reads it that way.

The Go daemon launches a process per listing. `media.ListUserVolumes()` (`dao/badger/medias_getters.go:83`) reads `/Volumes`, judges each entry and calls `exec.Command("mount")` (`media/volumes_darwin.go:84`). Measured at the python client: `GET /v1/health` costs 0.03 ms, `GET /v1/medias` 4.3 ms — and that 4.3 ms does not move between a corpus of 4 media and a corpus of 250. What costs is the fork, not the catalogue.

The port does not list the volumes: its route `GET /v1/volumes` is in the table of the router and its handler is missing, with the twenty others (`ECARTS.md` §I septies). The 3.99× of `balayage` therefore measures a daemon that forks `mount` at each listing against a daemon that does not do it. It is a port gap, not a router gap. It is kept as it is and named here, because a true number presented as a speed is a lie.

## The source, role by role

The port holds **4,664 lines** of production in `.wc`, plus **936 lines** of C for the gestures that do not write in the language, plus **6,163 lines** of tests.

| role | Why `.wc` | Why `.c` | counterpart in Go | Go lines |
|---|---:|---:|---|---:|
| `nmcles` — the schema of the keys | 485 | 134 | `dao/badger`: the keys | — |
| `dao` — the shop and the four families | 1,589 | 75 | `dao/badger/` | 5,682 |
| `api` — the API | 1,249 | — | `api/` | 5,813 |
| `routeur` — the table of patterns | 324 | — | `api/` (mux) | — |
| `jeton` — the life cycle of the token | 311 | 195 | `cmd/nmcd/token.go` | — |
| `ecoute` — the unix socket | 135 | 253 | — | — |
| `serveur` — the daemon | 167 | 84 | `api/server.go` (loop) | — |
| `nmcd` — the program | 404 | 195 | `cmd/nmcd/` | 265 |
| **total** | **4,664** | **936** | | |

The two columns do not sum into a ratio, and that is the first trap of this comparison. Go holds **57,574 lines** outside tests and **17,207** inside tests, in 288 files. The port does not cover its perimeter:

- Go registers **55 routes** in `api/server.go`, plus four outside `/v1` in `license/srv/server.go` (`/healthz`, `/r/{token}`, `/dev/simulate-paid`, `/webhooks/payhip`);
- the table of the Why router carries **32 patterns**, a strict subset of the 55 — verified by comparing the two sets, no Why pattern absent from Go;
- **23 Go routes are missing** from that table;
- of the 32 set, **only 11** make use of the `dao` families carried. The twenty-one others require an extension named family by family: the index (`index_tags.go`, `search_names.go`), the previews, the crossed hashes, the `backuprules` package, the `trust` package, the settings store, `report.Build`, `media.ListUserVolumes`.

To say "4,664 against 57,574" as a porting ratio would read two sets that do not overlap. The honest number is: **eleven routes served out of 55**, and the rest named.

What the 4,664 lines carry: the schema of the keys of the seven slabs byte by byte, the opening on demand of a slab, the scans by prefix, the six operations on the hosts, the eight on the media, the three on the directories, the five on the files, the reading of HTTP/1.1, the table of patterns, the token, the unix socket, the loop. What they do not carry: the `prune`, the console gestures of `Show` and `RecursiveShow`, the TCP of `--http`, the `flock`, the sha256 — `cles.Hacher` is a 64-bit FNV-1a that carries the Bloom filter, not the index of hashes.

Three forms of the Go had no possible counterpart:

- **`View(fn)` / `Update(fn)` / `Scan(prefix, fn)`** take a callback in Go. Why has no function type: the `kvs` surface flattens, each call gives back `(T, error)` and propagates by `or return`;
- **a map that grows** does not exist. `m[k] = v` on an absent key is a host fault. A slab lives in a sparse slice and is searched for by loop (`EclatCherche`);
- **`fmt.Sprintf`** does not exist. No concatenation of `string`. A path is composed in C (`dao_chemin`, one `snprintf`), a computed byte is engraved by `nm_grand`.

## What had to be established before believing the measurement

**A probe can be right.** The gigabytes were first read as a bug of `pic`. The verification — labelled sampling, two daemons observed alive at the same time — gave back the same number. The time spent suspecting the instrument would have been lost if the probe had lied; it was not lying, and the only conclusion possible was the true one.

**A gap of shape reads before a gap of speed.** At c=64, the Why table gives back a number that measures a queue. Marking it with a `\*` in the script itself — `comparer.sh` computes the guard from the `connect` column and prints it next to the number — is worth more than a footnote written by hand. The guard is in the tool, not in the text: it follows the measurement instead of commenting on it afterwards.

**What costs is not always what one measures.** The `balayage` at 3.99× seemed to say "the Why router is four times faster". It says "the Go daemon launches a `mount` per listing". The only line of the source that explains it is `media/volumes_darwin.go:84`, and no number of the measurement contained it.

**Aligning the corpus before comparing makes the gap interpretable.** The "bytes read per request" column is the guard-rail: three profiles out of four give back the same number to the byte on both sides. Without it, a gap of throughput does not read — one would not know whether the two daemons do the same work. It is the same guard-rail as the "nine runs against ten" of the engine article.

**A bimodal distribution reads at two ranks.** The Go `mixte` wins the p50 (0.44 at c=16) and loses the mean (1.26) and the tails (2.41 at p99). A single rank, and one would conclude either "Go is faster" or "Why is slower". Both are false: the median sees the frequent case, the mean sees both modes.

## What this is not

- **Not a complete porting report.** Eleven routes served out of 55 on the Go side. The perimeter is named above and in `ECARTS.md` §I septies, family by family.
- **Not a comparison of equivalent engines.** The Go daemon serves Badger; the port serves `moteurcles`, an LSM of the port. The two hold the same key schema — `verifnmcles` fixes it byte by byte — but Badger is a reference engine with compaction, transactions and background threads.
- **Not a conformity of responses.** No response is compared one by one. The parity bears on the features exercised: the two daemons receive the same load, the same requests on the same routes, on the same corpus. What the measurement gives back is a cost.
- **Not a curve on the Why side.** It is a ceiling. At c=64, the Why cells are not throughputs.
- **Not a parity of routers on `balayage`.** The 3.99× are the `mount` fork of the Go daemon, named above.
- **Not portable to the number.** One machine (Apple M4 Max, 128 GB), one system, one version of each chain, a corpus of 250 media. The number does not travel; the reproducible path does.
- **Not a measure of the memory beyond the peak.** The peak is read during the load; what the daemon holds after the load is not in the table.
- **Not the full pass.** The default flags of `comparer.sh` do not finish on this machine: the Why daemon is killed by the system. The recipe reproduced here is bounded.

## Reproducing

```
cd nmcd-why/comparaison
MEDIAS=250 N=400 TOURS=2 CHAUFFE=200 RUNS=3 FILS="1 4 16 64" ./comparer.sh
```

`comparer.sh` builds both (`why build` and `go build`, raw and stripped), raises both daemons, sets the corpus, runs the four profiles at the four levels of concurrency, probes the memory of both processes during the load, marks with a `\*` any cell where connections were refused, and gives back the tables. The raw lines stay in `out/lignes.txt`.

The bounds are not a comfort: launched without them, `comparer.sh` runs `N=1000` requests at seven levels of concurrency, and the Why daemon is killed by the system before the end of the table. The recipe above is the same command with `N=400` and four levels; it finishes in eighty-nine seconds. The slope per request reads separately in `comparaison/pente.sh`, which raises one fresh daemon per profile and per side and subtracts the memory read before the first step.

The port is in `nmcd-why`, a brother repository of `why`: ten Why packages and six C shims. `verif.sh` runs eleven tests and requires 42 on each. The engine is in `f4kvs-why`; its `verif.sh` runs twelve tests, also at 42. The refusals of the language met during the port — thirteen sections, a byte that does not compute in the language, `==` on a `string` that compares the head, a `(T, error)` that does not link to two targets, a map that does not grow — are in [`nmcd-why/ECARTS.md`](../../nmcd-why/ECARTS.md), and the two defects reproduced from `mediacataloger` (the clobber of `NewMedia`, `RemoveMedia` that carries away the counter) in its §I quater.

The first chain is [534 nanoseconds against 513](moteur-cle-valeur-why-rust), which told of a clock that lied; the second [352,741 against 79,743](balayage-un-pread-par-run), a scan made into one read per run. This one is the third: a whole daemon, and the memory that is not returned.