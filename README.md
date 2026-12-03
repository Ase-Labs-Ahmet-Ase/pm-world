# PM World – an open model calculation for 193 economies

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24759685.svg)](https://doi.org/10.5281/zenodo.24759685)

**What changes when hidden income becomes visible?** PM World is an open, reproducible model calculation for 193 countries.
It follows what happens to purchasing power, nutrition, public budgets and cities when wages and profits that are currently
hidden are recorded and a fixed share flows into a citizen fund.

- **Portal with all figures, countries and rules:** https://pm-world.pages.dev
- **Earlier 1.9.7 films on YouTube:** [English](https://youtu.be/KeyT9_ZeJgI) · [Deutsch](https://youtu.be/NJsFGmDE5i0) · [Türkçe](https://youtu.be/7ifpXZuguSg). The current correction edition is explained on the portal.
- **Data page:** https://pm-world.pages.dev/world/wirtschaft/daten-en

These are model calculations, not forecasts.

**Correction edition 1.9.8 (3 December 2026):** municipal investment refunds and ownership, B-04, earmarked infrastructure financing and municipal dividends are corrected. The author approved restarting only additional citizen-fund service financing in steps of 25 percentage points after S-08 clearance; the hunger pause for surcharges and voluntary projects remains strict. Comparative scenarios disclose the trade-offs and remaining oscillations. See `reproduktion/instrument/Methode.md`, `reichweite.csv`, and the scenario comparisons.

For the tested numerical environment use Python 3.10 and NumPy 2.2.6 (`python -m pip install -r requirements.txt`). Package verification itself uses only the standard library.


## What the model covers

- **Retrospective 2006–2024** for 193 model countries, checked against observed World Bank data for 185 countries
  (`reproduktion/vergleich185.csv`, weights in `gewichte185.csv`).
- **Projection 2027–2100.**
- **Six model series:** without reform, PM base run, and a PM run that additionally captures half of the hidden wage and
  profit base still reachable in the model. Each series exists for both periods.
- **Nutrition:** the number of people who lack the money for adequate food is estimated from purchasing power in seven income
  groups per country and calibrated to FAO data. It does not count meals.
- **Public budgets and cities:**
  - The state receives the general support of the citizen fund first.
  - From every 100 units of regular assessment base, 3 units are always collected: first for pensions and the state, as far as
    they still lack money, and the rest for the cities (rules S-08, stage 2 and stage 3 in `reproduktion/LESEN.md`).

## Contents

| Path | Content |
|---|---|
| `reproduktion/welt.csv` | 279 world years (all series) |
| `reproduktion/laender/*.csv.gz` | 53,847 country years in six files |
| `reproduktion/felder.json` | meaning and unit of every column |
| `reproduktion/instrument/` | rule modules and run script (`stufe2.py`, `stufe3.py`, `regel_b2.py`, `prueflauf.py`), method (`Methode.md`) |
| `reproduktion/nachweis.json` | checks that were run, and known limits |
| `reproduktion/pruefen.py` | verifies checksums and coverage of the package |
| `kern/` | model kernel 1.9.7 with inputs and reference runs (two archives, see below) |

The documentation inside `reproduktion/` is in German. The portal has English and Turkish versions of all pages.

## Check the package

Python 3.10 or newer:

```text
cd reproduktion
python -B pruefen.py
```

The success message reports the actual file count, 279 world years and 53,847 country years.
The checker also validates exact country/year keys, finite numbers, world/country sums, S-08,
three-point transfers, municipal investment balances, and all six model-index columns of the
185-country panel. Checksums alone do not establish these semantic properties.

## Recompute the series

You also need NumPy and the model kernel 1.9.7 with its inputs. Both archives are in `kern/` (also on the portal).
Unpack them into the same empty folder:

| Archive | SHA-256 |
|---|---|
| `kern/PM_World_1-9-7_reproduzierbar.zip` – kernel and inputs ([portal copy](https://pm-world.pages.dev/world/archiv/stand-vor-gesamtupdate/world/wirtschaft/pruefung197/PM_World_1-9-7_reproduzierbar.zip)) | `92c20fd3e69e1718474276ada60eec72eb5f848f6baf92e71acf8f0e69557657` |
| `kern/PM_World_1-9-7_Referenzlaeufe.zip` – reference runs and starting data ([portal copy](https://pm-world.pages.dev/world/archiv/stand-vor-gesamtupdate/world/wirtschaft/pruefung197/PM_World_1-9-7_Referenzlaeufe.zip)) | `383822bc79450580345090a08da96de5c818d2e079b7193ca1d019ec5f6d687f` |

First, from the unpacked `PM_World_1-9-7` folder, generate the two current without-reform baselines:

```text
python -B -X utf8 rechnen_197.py KR_ROHNE KR_OHNE2100
```

Then run the four PM series and table-export commands from `reproduktion/LESEN.md` (section „Die Reihen neu berechnen“). A run to 2100 takes about five minutes.

## Reproducibility and municipal corrections

The correction instrument fixes undelivered municipal-investment refunds and capital attribution,
the general-support assessment base, earmarked funds used before housing, and the municipal dividend basis.
New CSV fields expose the associated transfers, refunds, paid assets and stocks with explicit units.
These are corrections to the implementation of the documented rules; sensitivity scenarios and
empirical validity must be assessed separately.

The original kernel archives remain unchanged. The instrument verifies their extracted contents
before importing kernel code. Use all instrument files from the same package version, including
`kern_dateien_sha256.json` and `stadtanlagen.py`. Raw instrument archives use deterministic gzip;
`roh_inhalt_sha256` additionally fingerprints their uncompressed JSON contents.
`.gitattributes` preserves manifest bytes on Windows and other Git clients.

## Data sources

The kernel archive contains unchanged copies of public data, listed in its `QUELLEN.md`:

- World Bank World Development Indicators;
- FAO and World Bank Food Prices for Nutrition, via Our World in Data;
- UN IGME;
- UN World Population Prospects;
- Uppsala Conflict Data Program;
- World Inequality Database.

The terms of each source apply. Please cite the source when you reuse them.

## What these numbers do not say

- The nutrition figure is a purchasing-power estimate and does not observe meals.
- The additional capture of hidden income is an assumption. These runs cannot show what abolishing cash would do in reality.

## Cite

Ahmet Ase (2026): *PM World – open model calculation for 193 economies* (version 1.9.8-korrektur). Zenodo.
https://doi.org/10.5281/zenodo.24789873

- Always the latest version: https://doi.org/10.5281/zenodo.24759685
- Current correction release: https://github.com/Ase-Labs-Ahmet-Ase/pm-world/releases/tag/v1.9.8-korrektur
- Current correction edition (1.9.8-korrektur): https://doi.org/10.5281/zenodo.24789873
- Archived previous version (1.9.7-stufe3): https://doi.org/10.5281/zenodo.24759686
- Machine-readable: `CITATION.cff`

## License

- **Code** (`.py`): MIT License, see `LICENSE`.
- **Model results, documentation and texts:** CC BY 4.0, see `LICENSE-DATA.md`. Please credit „PM World, https://pm-world.pages.dev“.
- **Third-party source data** in the kernel archive stay under the terms of their original sources.

---

**Deutsch:** PM World ist eine offene, nachrechenbare Modellrechnung für 193 Länder. Alle Zahlen, Länderseiten und Regeln:
https://pm-world.pages.dev · Film zur früheren Fassung 1.9.7: https://youtu.be/NJsFGmDE5i0 · Anleitung zum Nachrechnen: `reproduktion/LESEN.md`.

**Türkçe:** PM World, 193 ülke için açık ve yeniden hesaplanabilir bir model hesabıdır. Tüm rakamlar, ülkeler ve kurallar:
https://pm-world.pages.dev · Önceki 1.9.7 sürümünün filmi: https://youtu.be/7ifpXZuguSg
