---
title: "From 95 to 135,940 req/s: the anatomy of a RESP server in Why, face to face with Redis"
weight: 54
status: "published"
description: "A clone of the Redis protocol in Why, face to face with Redis 7.0.15, and a TCP trap — Nagle — that had nothing to do with the language."
---

# From 95 to 135,940 req/s: the anatomy of a RESP server in Why, face to face with Redis

*English version; the French original is `blog/2025-12-anatomie-serveur-resp-why.md` in the repository.*

*A clone of the Redis protocol, written in an arena language without a garbage collector, holds its own against Redis 7.0.15 on the same machine. The road that led there crossed a trap that had nothing to do with the language: a TCP option to be turned on at both ends of a socket — and a benchmark that was measuring something other than what it claimed.*

## The number that changed everything

Before the fix, the Why server in pipelining delivered **95 req/s** on one connection. Its own request/response mode delivered 37,875. A factor of 1,431 between two modes of the same server, on the same machine, with the same load generator.

After the fix — a single TCP option enabled at both ends — pipelining delivers **135,940 req/s** on one connection, and **723,420 req/s** on sixteen. Redis 7.0.15, measured under the same conditions, delivers 117,198 and 535,431.

In between there was no server bug, no protocol flaw, no runtime bottleneck. There was Nagle, delayed acknowledgment, and a benchmark that believed it was measuring throughput when it was measuring a wait. This article tells of the server, the measure, the trap, and what the trap taught.

## What the server is

`testdata/redis` is a clone of the RESP protocol: `PING`, `SET`, `GET`, `DEL`. It is written in Why, the language of the project — a surface close to Go, C signatures, and a single added idea about memory: the `arena` block, where the author names the brace that is the death. No garbage collector, no scheduler, no destructor written by the author.

The anatomy fits in one function, `serveOne`, one thread per connection:

- A **store per connection**, a linear array of byte keys and values, bounded at 100 keys. This is not a shared store — it is a choice of the bench, and what it allows to be measured is said below.
- An **8 KB read buffer** that slides: consumed bytes are compacted, the window stays in the same storage from one iteration to the next.
- A **state reader** (`serveOne`) that consumes several commands per `read`: a client that pipelines works, the commands already buffered are all served before reading again.
- An **ephemeral arena per command** (`arena req`): each response is allocated there, copied into the output buffer, then freed at the brace. The store, on the other hand, is born in the thread arena (`arena tour`) and stays there for the whole connection.
- A **single write per burst**: responses are accumulated in an 8 KB buffer, then leave in one `WriteAll`. Four pipelined commands, one packet.

The concurrency model is that of the system thread: one thread per connection, each with its stack and its thread arena. Nothing more. No coroutines, no pool at startup — the thread is born when the connection arrives.

This server is a **test**: it proves that the protocol holds, and it returns 42 when the proof passes. The measure is next door, in `bench/kv`.

## The comparison

The bench points the same load generator at the Why server and at `redis-server`. For each connection, the suite with a fixed key:

```
SET foo bar   GET foo   DEL foo   PING
```

5,000 iterations per connection, that is 20,000 requests. Two modes: **request/response** (one round trip per command, the slowest mode) and **pipelining** (the four commands at once, then the four responses — the network latency amortized over the burst).

The measure is taken in a container: Linux aarch64, gcc Debian 12.2.0, Go 1.27.5, Redis 7.0.15, loopback `127.0.0.1`. The container freezes the toolchain; it is the reproducible path (`docker run --rm why-bench`).

**Request/response**, one round trip per command:

| Connections | Why server | Redis 7.0.15 | Why / Redis |
|------------:|-----------:|-------------:|------------:|
| 1  | **33,204** req/s | 31,426 req/s | **1.06×** |
| 8  | 105,059 req/s | **110,408** req/s | 0.95× |
| 16 | **173,375** req/s | 156,398 req/s | **1.11×** |

**Pipelining**, four commands per burst:

| Connections | Why server | Redis 7.0.15 | Why / Redis |
|------------:|-----------:|-------------:|------------:|
| 1  | **135,940** req/s | 117,198 req/s | **1.16×** |
| 8  | **410,434** req/s | 404,578 req/s | **1.01×** |
| 16 | **723,420** req/s | 535,431 req/s | **1.35×** |

The Why server is level or ahead in both modes. Three facts emerge from these tables, and each answers an objection that can be raised.

**Pipelining is a gain for Why**: 4.1× on one connection (33,204 → 135,940), against 3.7× for Redis (31,426 → 117,198). The state reader consumes several commands per `read`, as intended. A server that can read only one command per packet collapses in pipelining; this one moves forward.

**The thread model holds.** One thread per connection is not a handicap at this scale: Why distributes over the cores instead of stacking them on a single one, and keeps up with Redis everywhere. Density is not the object of this bench — it is said below.

**The ceiling of one connection in pipelining is not the server.** Why, Why with a single write per burst, and Redis touch each other in the same band. What is measured there is the loopback and the generator. The server is no longer in the critical loop.

## The trap: Nagle and delayed acknowledgment

Back to the 95 req/s. The same code, the same generator, the same container — and pipelining collapses, a factor of 1,431 below the request/response mode of the same server.

A benchmark that renders a number 1,431 times lower than its other mode does not measure a throughput. It measures a wait. The question was not "where is the server slow" but "what was the generator waiting for".

### The mechanism

The load generator is in Go. Go turns on `TCP_NODELAY` by default on its sockets: `TCP_NODELAY` switches off Nagle's algorithm, which holds small writes pending the acknowledgment of the peer. The generator therefore sends the four commands of a burst in **four separate `write`s**, and the four leave in four segments.

The server, for its part, did not have the option. Nagle was active on it: the server reads the commands in pieces, and each read → write turn puts a small segment in flight. The next segment is held by Nagle **pending the acknowledgment**, often delayed on the order of 40 ms on Linux. A burst that should leave at a stroke therefore stretches over acknowledgment waits: pipelining collapses, and what the bench was measuring was no longer the throughput of the server but the latency of an acknowledgment.

### The prediction, and its confirmation

The mechanism predicts one precise thing, and it is what turns a fix into understanding: **the request/response mode must not move**. One command, one wait, a single segment in flight — nothing there that Nagle can hold. Only the burst collapses.

Measured: 37,875 → 33,204 req/s on one connection, 163,095 → 173,375 on sixteen. Within the noise. The prediction held. The lever was not the architecture of the server, nor the protocol, nor the runtime: it was **the number of writes in flight**.

### Three measures in the container

To isolate the lever, three variants, `n=2000`, pipelining:

| pipelining | 1 connection | 16 connections |
|------------|-------------:|---------------:|
| Why as is | 687 | 17,839 |
| Why + `TCP_NODELAY` server side | 224,923 | 700,077 |
| Why + client in a single write | 128,121 | 762,114 |

Setting the option server side is enough to make the stall fall. Writing it in a single block client side is enough too — the four commands leave in one segment, there is no small write left to hold. The two routes touch the same mechanism from opposite ends. The "as is" figures in the isolation table (`n=2000`) stay in the order of magnitude of the stall seen in the full bench; the exact gap depends on the number of iterations and the timing of the ACKs.

### What Redis's source says

The comparison with Redis requires reading its source, because the temptation is strong to explain the gap by architecture. Redis 7.0.15, `src/networking.c`: `createClient()` calls `connEnableTcpNoDelay(conn)` **unconditionally**, at the creation of each client. There is no `tcp-nodelay` directive left in `config get "*"` — it has disappeared; only `repl-disable-tcp-nodelay` remains, which *disables* NODELAY on the replication link after SYNC.

Redis coalesces its responses as well, in a single `writev` on `struct iovec iov[IOV_MAX]` (`_writevToClient`). Its loop is moreover ours: `readQueryFromClient` does a `connRead`, `processInputBuffer` loops over all the commands already in the buffer, then one write.

Redis gets ahead of us by NODELAY, not by `writev`. And the measure says so: coalescing our responses in one buffer per burst — a single `WriteAll` instead of four — changes nothing measurable: −2.2% on one connection, −0.5% on eight, −0.2% on sixteen in the same container. The number of read → write turns is fixed by the way the commands arrive, not by the grouping of the responses.

### The keepalive test: both sides

Another test of the repository, `testdata/keepalive`, one connection serving two requests, told the same story at smaller scale. It writes its request in seven segments and its response in six. Before the fix: **82 ms** per run in the container. After, `TCP_NODELAY` set on both sides: **0.85 ms**.

The detail worth the article: the option set on the accept side alone leaves **43 ms** there. Not 0.85, not 82 — 43. Because it is the *client* that holds its next request until the previous one is acknowledged. Nagle on both sides of the table, not on one: the option set halfway leaves half of the stall.

### The Mac/Linux asymmetry, and its honesty

The same code, on Darwin arm64, loopback, Redis 8.12.1: the stall does not appear there. Pipelining was already delivering 124,540 req/s on one connection before the fix — not 95. Why Mac escapes Nagle where Linux is hit by it **is not established**. The repository says so instead of plugging it: an asymmetry measured on one side and not on the other, without a claimed cause, remains a measured asymmetry.

## What this is not

The bench is honest about its bounds, and they must be repeated here because they are the most interesting ones:

- **Not a capacity measure.** The Why store is bounded at 100 keys per connection, not shared. Redis stores without that bound. What `bench/kv` measures is a **protocol throughput**, not a storage capacity. The fixed key (`foo`) exercised the same way on both sides keeps the store out of the comparison; it does not make the store a subject.
- **Not a network measure.** Everything is on loopback. What is measured is the cost of the protocol → kernel → generator path, not the network nor storage capacity: the generator is part of the number.
- **Not portable to the number.** It is one machine, one container, one version. The number does not travel; the reproducible path does.

These three bounds do not weaken the result, they qualify it. A protocol-throughput benchmark that says it measures protocol throughput is worth what its protocol is worth. A capacity benchmark that claims to measure capacity with a 100-key store is worth nothing.

## What the exercise taught

**A number 1,431× lower than the neighboring mode is not a throughput.** The first reading of a benchmark is to believe the axis measured. The second is to ask the mechanism to predict something — here, that the request/response mode would not move — and to verify. The prediction held, and that is what turned the fix into understanding.

**The lever was in the path, not in the server.** Neither the RESP protocol, nor the structure of the server, nor the runtime, nor the arenas: the number of writes in flight. One TCP option. The temptation, facing a throughput gap, is to look for the cause in the architecture. The cause was one floor above.

**Reading the peer's source avoids attributing an architecture to it.** Redis does not get ahead by `writev`, not by its loop — its loop is ours. It gets ahead by NODELAY, turned on unconditionally at the creation of each client. Without reading `networking.c`, one would have written "Redis coalesces better"; with it, one writes "Redis turns on the option we did not have", and the measure confirms it.

**A gap measured on one side and not on the other is a fact, not an anomaly to plug.** The Mac does not have the stall, and the why is not established. The repository renders it as it is. It is more durable than a provisional explanation disguised as a cause.

**Both sides of the table count.** The option set on the accept side alone leaves 43 ms out of 82. Nagle holds both directions; it must be switched off in both.

## Reproduce

```
cd why
./bench/kv/bench.sh          # Mac, what is at hand
sh bench/linux.sh            # Linux, in the container
```

`bench.sh` compiles the server (`kv.wo`) and the generator (`loadgen/`), launches the Why server on a port chosen by the kernel, then `redis-server` on port 7777, and measures both at 1, 8 and 16 connections, in both modes. The container does the same with its own toolchain: gcc Debian 12.2.0, Go 1.27.5, Redis 7.0.15.

---

*The server is a test of the Why repository: `testdata/redis`, exit code 42. The bench is in `bench/kv`, its README renders the tables and the bounds. The fixes — `TCP_NODELAY` on both sides in the eight network packages, `listen(SOMAXCONN)`, the thread pool without ceiling — are in CHANGELOG v0.1.2.*