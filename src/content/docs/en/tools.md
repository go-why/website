---
title: "Tools"
weight: 45
status: "published"
description: "The why commands, the parser, the language server, the tree-sitter grammar and the VS Code extension."
---

# Tools

The parser is written by hand, recursive descent. There is no generator, and tree-sitter is not the definition: it derives from it. The editor, the language server and the tree-sitter grammar all read the same source — the one that decides, `internal/wc`.

The order follows that rule: the parser is stable first, the tooling comes after, derived. A grammar change does not change the language; a parser change spreads through all three.

## The commands

`why` carries eight commands. The usage, as it renders:

```
usage: why build [--externs] [directory]
       why check [directory]
       why run [--externs] [directory] [--] [arguments]
       why run monde.oo
       why test [--list] [--junit] [directory] [--] [filters]
       why play [ip:port]
       why defi [ip:port]
       why version
```

| Command | Effect |
|---|---|
| `why build [directory]` | Emits the C, calls `cc`, writes the `.wo` into the directory |
| `why check [directory]` | Checks the `.wc`; emits no C, calls no `cc`, writes no `.wo` |
| `why run [directory] [--] [arguments]` | That `why build`, then runs the `.wo`. The exit code is its own |
| `why run monde.oo` | Runs the `.wo` already written and passes the document. Does not compile |
| `why test [--list] [--junit] [directory] [--] [filters]` | Runs the proofs of the directory and renders the report |
| `why play [ip:port]` | The tour, on `127.0.0.1:8742` |
| `why defi [ip:port]` | The challenges, on `127.0.0.1:8743` |
| `why version` | The version injected at build, or `dev` |

The directory that is absent is `.`. An unknown command, or one argument too many, renders the usage and the code `2`. The surface is written in `cmd.md` of the repository; `why.md` §10 names the product, and `why.md` wins. The usage block above is the literal output of the command; the command does not translate it.

### `--externs`

`why build --externs` and `why run --externs` write the prototypes of the package's `extern` into a header pre-included before every sidecar compilation. A sidecar whose definition contradicts the Why signature then fails on `conflicting types`; without the word it compiles alone and the divergence passes.

The word is opt-in and covers the sidecars only: the emitted `unit.c` calls from the same source. `why check` calls no `cc`, so it cannot carry the word — the header is compared by the C. `--` ends the word: what follows belongs to the program.

### `why test`

The proofs of a directory. A subdirectory is a proof when one of its `.wc` holds a `main` that renders `42` on success; a server, a daemon, or a tool whose `main` renders something else is left aside. The rule is on the shape, not on the directory name.

Each proof is built with `--externs`, then launched from its own directory, as many as there are processors. The deadline is 30 seconds: it bounds the launched process and its children, not the C compilation. The report line carries the name, the exit code, then the name the source gives that code with `if e == error("word") { return n }`; `42` reads `ok`. The report ends with the count of failures, then the duration. `--list` only names the proofs, compiling nothing. `--junit` writes the JUnit report, where the case of a build that fails carries the whole diagnostic.

```
$ why test f4kvs-why
sondepromesse      42  ok
verif              42  ok
verifcles          42  ok
verifclesst        42  ok
verifcleswal       42  ok
veriffic           42  ok
verifhttp          42  ok
verifjson          42  ok
verifmoteur        42  ok
verifmoteurcles    42  ok
verifsst           42  ok
verifwal           42  ok
12 proofs: none fail (0.81 s)
```

The exit code of the command is `0` when every proof passes, `1` otherwise. The example is what the command renders on the `f4kvs-why` repository under a `fr` locale; without it the count reads `12 épreuves : aucune échoue`.

### `why play`

The tour. Each page is a fragment with a `main`: a title, a lesson, the fragment. The lesson and the page have a French and an English version, and `why play` follows the language of the page. The pages are grouped: Base, Tranches, Maps, Objets, Arène, Canaux, Garde, Pile, Génériques, Erreurs, Import, Étranger, Réseau. They compile.

The fragment stands alone: there is no directory to import. The only visible package is the fixed package `lib`, which reads the `data` file of the trial's folder and no other path. Two compilations run at once, at most; the third that arrives while they run receives `trop de compilations` and the HTTP code `429`. A fragment past 32 KiB is `fragment trop long`, code `413`.

### `why defi`

The game. One level at a time: the goal, the hints, the trial fixed on the server, and the body to write — and for the wall challenges, a second editor for the C shim. **Jouer** compiles, runs and shows the exit code. **Révéler** gives the reference. **Repartir** puts the skeleton back. Bilingual FR/EN.

The fourteen challenges are in `defi/`, in three gestures: `pur/`, `mur/` and `paquet/`. As with `why play`: two compilations at once, at most, then `trop de compilations` and the code `429`. A fragment past 64 KiB is `fragment trop long`, code `413`.

### `why version`

Renders `why <version> (<os>/<arch>)` on the standard output, and nothing else. The version comes from `git describe --tags --always --dirty` at build time, injected by `-ldflags "-X main.version=…"`. An ordinary build, without injection, renders `dev`.

## The parser

`internal/wc.Parse` reads a `.wc` and returns the definition. This is what `why check`, `why build`, the `why-lsp` server and the extension all agree to read. `testdata/` is the executable contract of that parser: a `.wc` that breaks is a test that fails.

There is no shared abstract syntax tree with the editor. There is no second grammar to maintain by hand.

## The language server

`why-lsp` serves navigation over `stdio`, in the Language Server Protocol. The client points it at the package to check; the diagnostics are the `why check` findings of that package. The parser it calls is the compiler's — not a second implementation of the rules.

```sh
go run ./cmd/why-lsp        # from the repository root
WHY_DIR=testdata/canal why-lsp
```

The server reads `WHY_DIR` for the package directory; without it, that is the current directory.

## Tree-sitter

The `tree-sitter-why` package describes the same grammar for editors that listen to it. The contract is twofold:

- **106 files** under `testdata/**/*.wc` parse without an `ERROR` node;
- **59 tests** in the `test/corpus/` corpus, all passing.

```sh
npx --no-install tree-sitter test
npx --no-install tree-sitter parse ../testdata/canal/main.wc
```

If a `.wc` in `testdata/` breaks, the grammar is what gets fixed, not the corpus. The corpus is the measure.

`queries/highlights.scm` is aligned with the TextMate grammar of the extension. Two choices are explicit there:

- the **type** `error` and the **call** `error("…")` are told apart. `@type.builtin` is bounded to a `type` node, never to the call;
- `@function.method` catches the member in `obj.method(…)` and in `obj.field`.

The queries are editor-agnostic: Neovim and Emacs read them as they are. The WebAssembly build (`tree-sitter build-wasm`, which requires Emscripten) is not produced here.

## The VS Code extension

The extension is local: the package is the directory of the file. Colouring reuses Go's scopes — `keyword.function`, `keyword.control`, `storage.type`, `entity.name.function`, `variable.parameter` — so the theme paints Why like Go. A tab is marked.

Navigation and live diagnostics come from `why-lsp`. Without that server, the extension falls back to `why check` on the command line: the analysis stays the compiler's either way.

| Command | Effect |
|---|---|
| Why: Verify the package | `why check` on the directory, underlines in the editor |
| Why: Build | `why build` in a terminal |
| Why: Run | `why run` in a terminal |
| Why: Test | `go test` for that directory, inside `testdata/` or `demos/` |

Above `func main`, the text offers **run**. Inside `testdata/` and `demos/`, it also offers **test**: the Go test of that directory, not the whole list.

`unreachable code` is a warning, not an error. Verification runs on open and on save, and `why.checkOnType` also runs it while typing.

Two settings, both empty by default:

- `why.lsp` — empty, looks for the open `github.com/noematic-eu/why` repository and runs `go run ./cmd/why-lsp`; otherwise the `why-lsp` binary on the PATH;
- `why.compiler` — empty, the same search for `go run ./cmd/why`; otherwise the `why` binary on the PATH.

## Installing the extension

From the repository root, link the directory into the extensions, then reload the window:

```sh
ln -sfn "$PWD/editors/vscode" "$HOME/.vscode/extensions/noematic.why-0.1.0"
```

Cursor uses `$HOME/.cursor/extensions` instead of `$HOME/.vscode/extensions`.

## What the server advertises

Four capabilities, no more:

```json
"capabilities": {
  "textDocumentSync": 1,
  "definitionProvider": true,
  "hoverProvider": true,
  "documentSymbolProvider": true
}
```

`textDocumentSync` is 1: the client sends the whole text back on every keystroke, there is no delta. No formatting, no renaming, no completion — the server does not advertise them. Hover returns the signature of the name under the cursor, resolved by scope the same way definition is: a declaration under the cursor, a local of the function, a field, or a name of the package.