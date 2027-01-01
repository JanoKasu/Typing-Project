# Keystroke

**[Try it in your browser](https://janokasu.github.io/Typing-Project/)**

[![Keystroke: a blue keyboard with yellow threads joining the letters of a sentence](docs/keystroke.png)](https://janokasu.github.io/Typing-Project/)

Type anything and watch it become threads on a keyboard. Each thread joins two
characters you typed one after the other. Then see the keys rearrange to suit your
text, and find out which pairs set it apart from five classic books.

It is a way to explore typing patterns, not a pitch for a new keyboard layout. Your
text is analyzed in your browser and is never uploaded or saved.

## What is interesting inside

- **An optimizer that runs as you type.** It places all 30 keys at once with gradient
  descent, then polishes the result with swaps ([`core/optimize.blood`](core/optimize.blood)).
- **A model from real books.** Training downloads five classics from Project Gutenberg
  and counts 2,466,978 characters ([`train/`](train/main.blood)).
- **One language throughout.** The training, the page, its server and its tests,
  including the one that drives a real browser, are all written in Blood.

Keystroke is written in [Blood](https://github.com/anomalyco/blood). The page is
a static file plus a WebAssembly module, using the
[blood-web](https://github.com/anomalyco/blood-web) framework and its small
JavaScript runtime.

## Project structure

| Folder | What it holds |
| --- | --- |
| `core/` | Pair counting, the match score, the keyboard optimizer, and the saved model format |
| `app/` | The interactive page, compiled to WebAssembly |
| `site/` | The static page around it, its styles, and the build program |
| `train/` | The program that trains the model |
| `data/model.json` | The trained model |
| `serve/` | A local web server for the built site |
| `browser/` | A check that drives the finished site in Chrome |

## Set up

Blood is pre-alpha and changes often, so this project pins version **0.0.28**.
Install that version by following the
[Blood instructions](https://github.com/anomalyco/blood#readme). You also need
Clang 16 or newer and `wasm-ld`, which comes with LLVM's `lld`. Blood's Windows
support is experimental.

## Build and run

```text
blood build app.bw_call -o target/keystroke.wasm --emit cdylib --target wasm32-unknown-unknown --opt z --lto full
blood run site.main
blood run serve.main
```

Create the `target` folder first if it does not exist. The site is written to
`target/site` and served at `http://localhost:8001`.

## Test

```text
blood test
```

To check the finished site in Chrome or Chromium, build it for a path, as GitHub
Pages serves it:

```text
blood run site.main -- /Typing-Project
blood build serve.main -o target/serve
blood run browser.main
```

Set `CHROMIUM_PATH` if your browser is not found.

## Publish

Every push runs all the tests. A push to `main` also publishes the site to GitHub
Pages, but only if they pass. In the repository's **Settings > Pages**, the source must be
**GitHub Actions**.

## Train the model

```text
blood run --release train.main                    train on the five default books
blood run --release train.main -- 11 84           choose books by Project Gutenberg ID
blood run --release train.main -- --retrain       solve again from the saved counts
blood run --release train.main -- --try mine.txt  see a layout for your own text, saving nothing
```

Books come from Project Gutenberg's mirror, `gutenberg.pglaf.org`, because its main
site [does not allow programs](https://www.gutenberg.org/policy/robot_access.html).
They are downloaded with `curl`, with a pause between books, and cached in
`data/corpus/`. GitHub Actions repeats the training when `train/` changes.

## How it works

Letters are lowercased, and only ASCII letters and `,./;` are counted. Other
characters are skipped, so pairs can cross spaces but not new lines. A pair and
its reverse share one count and are named in their more common order. The match
score is the cosine similarity between your pair counts and the model's. The lists of
pairs you use more and less compare each pair's share of your text with its share of
the books.

The optimizer gives every key a slot on a 3 by 10 grid. It lowers a cost made of
finger travel between common pairs and the effort of reaching each slot, using
gradient descent over a relaxed assignment and then pairwise swaps.
