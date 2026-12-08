---
title: "Tools"
weight: 45
status: "published"
description: "The parser, the language server, the tree-sitter grammar and the VS Code extension."
---

# Tools

The parser is written by hand, recursive descent. There is no generator, and tree-sitter is not the definition: it derives from it. The editor, the language server and the tree-sitter grammar all read the same source — the one that decides, `internal/wc`.

The order follows that rule: the parser is stable first, the tooling comes after, derived. A grammar change does not change the language; a parser change spreads through all three.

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

- **88 files** under `testdata/**/*.wc` parse without an `ERROR` node;
- **60 tests** in the `test/corpus/` corpus, all passing.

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

`code non exécuté` is a warning, not an error. Verification runs on open and on save, and `why.checkOnType` also runs it while typing.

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