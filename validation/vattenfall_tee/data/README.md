# Data: the OECD/NEA–Vattenfall T-junction benchmark

**Owner.**  The measurements are the property of Vattenfall Research
and Development AB, Älvkarleby, Sweden.  Vattenfall R&D permitted
citing the experimental data directly, provided it is acknowledged as
the owner (NEA/CSNI/R(2011)5, §2.2, the work of the organising committee).  We
acknowledge it here and in the case's README.

**Sources** (`docs/references.bib`; the PDFs aren't in the repository):
- the benchmark specification, *OECD/NEA–Vattenfall T-junction
  benchmark specifications* (final version, July 2009)
  [`oecdnea_2009`]: the rig, the water's properties and the upstream
  LDV tables;
- the synthesis report, B. L. Smith, J. H. Mahaffy et al., *Report of
  the OECD/NEA–Vattenfall T-Junction Benchmark exercise*,
  NEA/CSNI/R(2011)5 [`smith_and_mahaffy_etal_2011`]: the downstream
  measurements, as figures only.

## Upstream: the inlet profiles (tables, as given)

Copied from the specification's tables, "Upstream digital data"
(pp. 18–24).  Each file's header comments give the station and the
scaling.  The source's `########` cells (a spreadsheet's overflow) are
left empty.

| File | What |
|---|---|
| `inco_ldv.csv` | Cold main inlet, x = −3 D2: U/Ubulk, urms, skewness, flatness and the transverse component, on the zcl and ycl lines (Fig. A5) |
| `inco_uw.csv` | Its Reynolds shear stress, and the source's linear fit (Fig. A6) |
| `inco_wall.csv` | U+ against y+, as measured and with the wall shifted by −0.7 mm (Fig. A7) |
| `inho_ldv_u.csv` | Hot branch inlet, z = −3.1 D1: U/Ubulk and its moments on ycl and xcl, hot and cold (Fig. A8) |
| `inho_ldv_w.csv` | Its transverse component and shear stress (Fig. A9) |

- **Scaling.**  The profiles come from an earlier test with 12 l/s in
  the main pipe.
  - The cold profile is fully developed, so it scales to the
    benchmark's 9.0 l/s: Ubulk = 0.5846 m/s in D2 = 140 mm.
  - The hot inlet ran at the benchmark's 6.0 l/s: Ubulk = 0.7639 m/s in
    D1 = 100 mm.
- **Uncertainty:** 6–8 % for the LDV quantities (the specification).
- **Two slips in the source**, kept as they are and noted in the files'
  headers:
  - the zcl table's U column is headed `U/Ubulk-ycl`;
  - in the hot xcl table, the W/Ucl column repeats wrms/Ucl.

## Downstream: digitised from the report's figures

The report gives the downstream data only as figures.  They are
greyscale rasters at about 185 dpi, with the measured points as black
filled circles carrying error bars.  The figures were digitised on
2026-12-11 for task 0120.

| File | What | Figures |
|---|---|---|
| `downstream_velocity.csv` | Mean U at 1.6 D and 4.6 D on the horizontal (z = 0) and vertical (y = 0) lines; mean W at 1.6 D and 4.6 D (vertical); RMS v at 1.6 D (horizontal).  PIV, over Ubulk | 13–18, 25–29 |
| `downstream_temperature.csv` | Mean and RMS T* at the thermocouples, 1 mm from the wall, at 0°, 90°, 180° and 270° | 30–37 |

- **Not in the figures, so not here:** 2.6 D and 3.6 D, V, and the RMS
  of u and w.
- **Ubulk:** the report's figures don't define it.  It is taken to be
  the outlet's, (9.0 + 6.0) l/s in D2: 0.9745 m/s.
- **Coordinates:** the report's.
  - The origin is where the centrelines cross, x is downstream, and z
    runs along the branch, towards it.
  - The thermocouples' 0° is the top, z = +70 mm.  Angles increase
    counter-clockwise looking downstream.

### Method

1. `pdfimages` extracted the figures as they are stored in the PDF,
   with no rendering.
2. **Axes.**  Each plot's frame is the rows and columns that are more
   than 60 % dark.  Matplotlib's frame lies at the axis limits, which
   were read from the corner tick labels and checked against the ticks.
3. **Velocity points.**
   - **Circles:** a disk of radius 3 px correlated with the pure-black
     pixels (grey value below 30).  The other submissions' squares are
     grey (54) and their stars too small, so neither passes.  A centre
     needs at least 85 % of the disk black and must be a local maximum.
     The legend is excluded by its frame.
   - **Hidden circles:** where another marker covers the circle, the
     error bar's midpoint is used instead.  A bar is two caps,
     horizontal runs of 5–11 px with light pixels two rows above and
     below them, on one column, joined by a dark line.  Where the
     circle and its bar are both visible, the midpoint and the circle's
     centre agree within 2.5 px (mean 0.05 px).
   - **Duplicates:** Figs. 13–16 and 25–28 plot the same data under
     different submissions.  Each station's readings were merged,
     preferring circles over bars.
4. **Temperatures.**  The thermocouple stations' x is known, so each
   station was read on its own column:
   - a circle: rows of at least 5 black pixels;
   - a bar: the dark run in the station's three central columns, with
     breaks of up to 4 px under markers joined.
   - Each station was then checked from its pixels.
   - Eight stations are covered by S20's star or other markers and
     have no value.  Two are marked uncertain.  `read_from` says which
     reading each value is.

### Uncertainty of the digitising

- **Velocity.**  Where both figures read a point by its circle (105
  points), they differ by a median of 0.0012 Ubulk, 0.006 at the 95th
  percentile and 0.023 at most.  The `spread` column gives each point's
  difference.  One pixel is 0.003–0.004 Ubulk.
- **Temperature.**  One pixel is 0.0004–0.0013 in T*.  A circle's or a
  bar's centre is read to ±1 px.  A half circle at the frame is read to
  ±2 px.
- **The measurements' own uncertainty** is larger than the digitising:
  - PIV: about 5 % of the mean velocity plus 0.02 m/s, and double that
    for RMS values (the report, §3.2.3);
  - mean temperature: ±0.5 °C, or 0.03 in T* (§3.2.2).
  - The plotted error bars are ±0.03 at 0°, 90° and 270°, but ±0.044
    at 180°.
