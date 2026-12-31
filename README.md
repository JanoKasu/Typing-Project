# Keystroke

A live typing experiment that visualizes character and bigram patterns. All
analysis happens in your browser; no text is uploaded or saved.

## Project structure

- `typing_project/` contains the reusable Python analysis, optimization,
  training, and desktop visualization code.
- `web/` contains the deployable static application and saved model.
- `data/corpus/` is the local Project Gutenberg download cache.
- `data/generated/` contains frequency and graph exports from custom
  experiments.
- `tests/` contains Python checks; `web/tests/` contains browser checks.

## Run and deploy

Run the included local server with Python:

```text
python Main.py
```

Visit `http://localhost:8001`. Use `python Main.py --port 9000` to select a
different port. Deploy the contents of `web/` to any static web
host. The app can also be embedded in a portfolio with an iframe pointing to
its hosted URL.

To run the browser checks, start the static server above and visit
`http://localhost:8001/tests/browser.html`.

Type or paste text into the input to update the statistics and visualizations,
including a keyboard layout optimized for your text by gradient descent (run
in the browser). The text is never stored or uploaded; it only drives the
displayed layout.
Use **Clear text** to start over, or **Try sample text** for a quick demo. Your
typing sits beside the trained model, with the same data for each: stats, the
eight most common pairs (as a share of all pairs), a network of the 60
strongest connections, and a keyboard layout. A match score shows how similar
your pair frequencies are to the model's.

Letters are lowercased, and only ASCII letters and `,./;` are counted. Other
characters, including spaces, are removed before pairs are counted, so pairs
can cross spaces but not new lines. A pair and its reverse share one frequency.

## Train on Project Gutenberg

The included `web/data/model.json` is trained on five public-domain Project
Gutenberg books. The browser loads this saved model after the page starts and
displays the trained keyboard under **The trained model**.

To reproduce or refresh it:

```text
python TrainGutenberg.py
```

The trainer downloads and caches the clean book bodies in
`data/corpus/gutenberg/`, counts them with the same rules as the browser, trains
the relaxed gradient-descent layout, and saves `web/data/model.json`. Supply
`--book-id` repeatedly to choose a different corpus. A local server is required
to load the saved model, so use `python Main.py` rather than opening the HTML
file directly.

Run `python Optimizer.py --data data/generated/data.json` to experiment with a
custom frequency file and compare the result against QWERTY. The desktop
prototype is optional and uses the same reader and optimizer.

## Tests

```text
python -m unittest discover -s tests -p "test_*.py"
```

The browser checks can also run from the command line:

```text
python -m pip install playwright
python -m playwright install chromium
python tests/browser_check.py
```

GitHub Actions runs both sets of checks on every push.
