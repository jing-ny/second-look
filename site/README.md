# Public site

Five static pages that explain the project in plain words, send each reader to the right guide (issue #13), and say how
the tool is tested.
No build step, no tracking, no forms, and nothing loads from another server. To preview, open `index.html` in a browser.
Opened as a file, the browser's console shows two blocked font preloads; the fonts still load, and a web server does not show them.

| Page | What it is | Script in the page |
|---|---|---|
| `index.html` | Home page. The figure at the top is a small exercise: pick the two panels that show the same cells | lays the two picked panels onto each other |
| `authors.html` | Guide: check your own figures before you submit | Copy buttons for the commands |
| `readers.html` | Guide: check a paper you are reviewing or reading | Copy buttons for the commands |
| `found.html` | For anyone with two panels that look alike, found in any way: what to do next | Puts one message together from blanks; sends and stores nothing |
| `testing.html` | Method: five questions, each with how it is asked and the number so far; the details and limits of each fold open |
| `roadmap.html` | What is defined but not finished, and ideas not started |
| `example-report.html` | The report `scripts/run_local.sh` wrote for `img/example-figure.jpg`, with a box added on top: links back to the site and the guides, and which printed panels its pair is | none |

Each script is written into its page, sends nothing and stores nothing. `tests/test_site.py` checks this, and that every
picture, font and stylesheet a page uses is a file in this folder. The header and footer are repeated in the five pages:
change them in all five.

`testing.html` states numbers. Each one comes from `docs/STATUS.md`, `docs/LESSONS.md` or `docs/METHOD.md`, and
`tests/test_site.py` holds the list of what the page says beside the words of the note it comes from. When a note changes,
the test fails until the page says the same. The list "Not started, and possibly useful" on that page is ideas only:
an idea that someone takes up moves to `EXPERIMENTS.md` and to the list above it.

Every page starts with a "Skip to main content" link, which shows when the Tab key reaches it. A link that leaves the site
carries a small arrow. The links at the top and the step bar of a guide wrap onto a second row when they do not fit: a
row that scrolls sideways would cut off the ring that a focused link draws around itself. A window narrower than 640 pixels
shows all six links at the top in two rows, in smaller type.

## Pictures

Every picture is computer-made. None comes from a paper.

`python site/make_figures.py` (needs the packages in `requirements.txt`) draws the six panels of the home page's figure and
assembles them into `img/example-figure.jpg`. Panels B and F are cut from one made-up field of cells, so that 45% of each
shows the same cells. It then runs the tool on that figure and writes `example-report.html`, the two pictures of the report
preview, and `img/example.json` with the numbers the home page quotes. If those numbers change, change them in `index.html`
too, in the report preview and in the words the top figure shows for a match; `tests/test_site.py` compares them.

`img/og.jpg` is the picture shown when someone shares a link to the site (1200 by 630 pixels). It is a screenshot: the
headline beside panels B and F laid onto each other. Redo it by hand if the headline changes.

`img/favicon.svg` is the mark in the browser's tab. `img/favicon-32.png` is the same mark for a browser that does not take
an SVG there, and `img/apple-touch-icon.png` (180 by 180 pixels, on white) is for a phone's home screen.

`img/looks-*.jpg` are three made-up pairs shown on the Method page: the same picture mirrored, two parts that share a
strip, and two pictures that are only alike. A script drew them for a practice page that has been removed (it is in the
Git history as `site/pairs/make_pairs.py`).

After an answer, the verdict and the Next button take the place of the three answer buttons, so nothing above them moves.
Because they share one place, a click within 0.4 s of the last one is ignored: a double click neither skips an answer nor
answers the next pair. The page scrolls at most once, at the first answer that does not fit in the window.

At the end the page draws a card ("I took a second look") on a canvas. It carries no score and no name, and the page
sends it nowhere: "Save the picture" hands the visitor a PNG file.

The home page gives one count of outcomes ("So far: 2 confirmed as a mix-up by the authors"). The number lives in
`docs/OUTCOMES.md`, totals only and without names; `tests/test_site.py` fails when the two differ.

## Look

`style.css` is the one stylesheet. The colours are variables at its top: the light set first, then the dark set twice, once
for a system in dark mode and once for `data-theme="dark"` on the `<html>` element. Magenta marks a match and the main button. Green
is the second colour when two panels are laid onto each other, and the colour of a tick and of a right answer. The fonts are in `fonts/`, with their licences
([fonts/README.md](fonts/README.md)).

## Publishing

Publishing is the owner's step: set Settings > Pages > Source to "GitHub Actions" once, then start the "publish site"
workflow from the Actions tab. Nothing is published on a push. The link preview in the five pages names
`https://jing-ny.github.io/second-look/img/og.jpg`; change it there if the site moves to another address.
