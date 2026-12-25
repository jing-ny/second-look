# Public page

`index.html` and `style.css` are one static page that explains the project in plain words (issue #13).
No build step, no scripts, no web fonts, no tracking, no forms. Open `index.html` in a browser to preview it.

The three pictures in `img/` come from `make_figures.py`, which draws them from computer-generated textures (no real paper)
and prints the numbers quoted in the captions. To redraw them: `python site/make_figures.py` (needs numpy and Pillow).

`practice.html` is a second page: the nine practice pairs from `pairs/`, one at a time, with the answer shown after each.
It is the only page with a script (inline, no network, nothing stored). Its pair data is copied into the page so it works
from a plain file; `tests/test_practice.py` checks that the copy matches `pairs/pairs.json` and `pairs/answers.json`.
The page asks people to send their answers to the check-a-pair form first, because it shows the answers.

`authors.html` and `readers.html` are the two guides behind the main buttons: what to do, how to read the result, next step.
Neither has a script. The report they describe is written by `scripts/run_local.sh`.

Publishing the page is the owner's step: set Settings > Pages > Source to "GitHub Actions" once, then start the "publish site"
workflow from the Actions tab. Nothing is published on a push.
