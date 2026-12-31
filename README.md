# Keystroke

A live typing experiment that shows which character pairs you reach for, next to
a model trained on public-domain books. It is a way to explore typing patterns,
not a pitch for a new keyboard layout. Your text is analyzed in your browser and
is never uploaded or saved.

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
| `tests/` | A browser check of the finished site (Python and Playwright, used only for testing) |

## Set up

Blood is pre-alpha and changes often, so this project pins version **0.0.28**.
Install that version by following the
[Blood instructions](https://github.com/anomalyco/blood#readme). You also need
Clang 16 or newer and `wasm-ld`, which comes with LLVM's `lld`. Blood's Windows
support is experimental.

## Build and run

```text
blood test
blood build app.bw_call -o target/keystroke.wasm --emit cdylib --target wasm32-unknown-unknown --opt z --lto full
blood run site.main
```

Create the `target` folder first if it does not exist. The finished site is in
`target/site`. Serve it with any static file server, for example
`python -m http.server 8001 --directory target/site`, then visit
`http://localhost:8001`.

## Publish

Every push runs the tests. A push to `main` also publishes the site to GitHub
Pages. In the repository's **Settings > Pages**, the source must be
**GitHub Actions**.

## Train the model

```text
blood run --release train.main                    train on the five default books
blood run --release train.main -- 11 84           choose books by Project Gutenberg ID
blood run --release train.main -- --retrain       solve again from the saved counts
blood run --release train.main -- --try mine.txt  see a layout for your own text, saving nothing
```

Books are downloaded with `curl` and cached in `data/corpus/`.

## How it works

Letters are lowercased, and only ASCII letters and `,./;` are counted. Other
characters are skipped, so pairs can cross spaces but not new lines. A pair and
its reverse share one count and are named in their more common order. The match
score is the cosine similarity between your pair counts and the model's.

The optimizer gives every key a slot on a 3 by 10 grid. It lowers a cost made of
finger travel between common pairs and the effort of reaching each slot, using
gradient descent over a relaxed assignment and then pairwise swaps.
