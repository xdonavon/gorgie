# src

The working record, as it was run. Paths are those of the machine it was made
on, and the scan crops are not included, so it will not run unchanged.

- `trace/` cuts letters from scans and traces them (`project.json` lists every
  crop).
- `finish/` redraws, builds the italic, evens heights, adds accents and
  weights, and exports (`final.py`).
  It also draws the `$` (`dollar.py`), the roman `&` (`amp.py`), the `ct`
  ligature (`ligature.py`) and the spacing (`space.py`).
- `finish/release.py` stamps the version and writes `fonts/`.
