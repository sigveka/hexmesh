# Fitting geometry and junction topology: literature notes

This document collects the mathematics hexmesh needs to describe pipe bends
and junctions, and the published block topologies for structured all-hex
junctions.  Each section ends with what it means for hexmesh under the rules
in [`DESIGN.md`](../DESIGN.md).

Citation keys refer to [`references.bib`](references.bib).  Local copies of
open-access papers are kept in `docs/papers/`, named by citation key.
That folder is local only (`*.pdf` is gitignored), so a fresh clone
won't have it.

---

## 1. Frames along a centreline

Every swept fitting (`Straight`, `Bend`, `SplinePipe`) places a cross-section
in a frame $(T, U, V)$ moving along a centreline $x(s)$.  The frame decides
where the cross-section's structural corners land at the outlet, which makes
it topology, not density.

**Frenet frame.**  It is undefined where curvature vanishes and flips at
inflection points, so it is unusable for general routes.

**Bishop (parallel-transport) frame** [`bishop_1975`].  $U, V$ are
transported without rotation about $T$:

$$
T' = k_1 U + k_2 V,\qquad U' = -k_1 T,\qquad V' = -k_2 T
$$

with $k_1 = \kappa\cos\theta$, $k_2 = \kappa\sin\theta$.  It needs only the
first derivative and is defined on straight segments.  This is the
rotation-minimizing frame (RMF).

**Double reflection method** [`wang_and_juttler_etal_2008`,
`wang_and_juttler_etal_2007`].  This is a discrete RMF.  Given samples
$x_i$, unit tangents $t_i$ and the frame vector $r_i$:

```
v1 = x[i+1] - x[i];          c1 = v1·v1
rL = r[i] - (2/c1)(v1·r[i]) v1      # reflect frame across bisector plane
tL = t[i] - (2/c1)(v1·t[i]) v1
v2 = t[i+1] - tL;            c2 = v2·v2
r[i+1] = rL - (2/c2)(v2·rL) v2      # second reflection aligns tangent
s[i+1] = t[i+1] × r[i+1]
```

Its global error is 4th order, against 2nd order for the projection and
rotation methods, at about the same per-step cost.

**Exact or rational RMFs.**  Pythagorean-hodograph (PH) curves have RMFs in
closed form [`farouki_2002`], with rational approximations in
[`farouki_and_han_2003`].  A subset of PH curves has exactly *rational* RMFs
[`farouki_and_gentili_etal_2017`].  This only matters if spline routes ever
need an analytically twist-free sweep.

**Closing twist.**  The RMF of a route that returns to its start direction
generally comes back rotated (holonomy).  When a fitting's outlet must match
a fixed interface frame, the remaining angle has to be spread linearly
along the sweep.

**For hexmesh.**  The shared sweep path (`Closure`, Spline pipe) should
compute frames with double reflection.  `Closure.stations` in
`hexmesh/assembly/fittings.py` currently uses the rotation method, which is
2nd order.  The outlet roll is then a well-defined function of the route.
Under DESIGN A3 the fitting absorbs the residual twist, modulo
$2\pi/n_\text{outer}$, and checks it in `validate()` before GMSH.

---

## 2. Bends

### 2.1 Torus bend (`Bend`)

For bend centre $C$, bend radius $R_b$, in-plane unit vectors $e_1, e_2$,
bend-plane normal $b = e_1\times e_2$ and pipe radius $\rho\le R$:

$$
N(\psi) = \cos\psi\,e_1 + \sin\psi\,e_2,\qquad
x(\psi,\rho,\varphi) = C + R_b N(\psi) + \rho\left(\cos\varphi\,N(\psi) + \sin\varphi\,b\right)
$$

with $\psi\in[0,\Psi]$.  On a circular arc the RMF is exactly $(T, N, b)$,
so a bend introduces no twist.  Validity requires $R_b > R_\text{outer}$;
cells on the intrados shrink by $(R_b - \rho)/R_b$.

Use this formula to place station-face nodes and the exact axial circular
arcs (`sweep.Arc`).  Don't use it as an OCC `revolve`: DESIGN §6 forbids
`extrude`/`revolve` fills, because filled OCC surfaces deviate from the
true torus.

### 2.2 Standard elbow proportions

ASME B16.9 long-radius elbows have centreline radius $1.5\times$ NPS.  The
former ASME B16.28 short-radius elbows have $1.0\times$ NPS.  For anything
beyond elbow radius (tee run and outlet dimensions, reducer lengths), use
the standard's tables, not secondary web sources.  The ones checked while
writing these notes disagreed with each other.

### 2.3 Miter bend (`MiterBend`)

For incoming and outgoing unit axes $t_1, t_2$ and deflection angle
$\theta = \arccos(t_1\cdot t_2)$, the joint plane passes through the
intersection point $P$ of the axes with normal

$$
n = \frac{t_1 + t_2}{\lVert t_1 + t_2\rVert}.
$$

Both cylinders cut this plane in the same ellipse.  Its semi-axes are $R$
(along $b = t_1\times t_2$) and $R/\cos(\theta/2)$ (in the bend plane).  A
point on the incoming pipe surface projects onto the plane along $t_1$:

$$
x_\text{plane} = x - \frac{(x - P)\cdot n}{t_1\cdot n}\,t_1 .
$$

**For hexmesh.**  The ellipse face is **internal** to a MiterBend fitting,
not an interface.  An interface must be a circular boundary normal to the
pipe axis (DESIGN A4), so the fitting's ports stay circular.  Each OH
corner keeps its angular position: on the plane, the corner at angle
$\varphi$ maps to $(R\cos\varphi\,/\cos(\theta/2),\; R\sin\varphi)$ in the
in-plane and $b$ directions.

The miter does not fit the current `Sweep` model.  `Sweep.validate`
rejects paths with `min_radius ≤ R` and chord slabs turning more than
`MAX_CHORD_TURN = 30°`, and station faces are assumed normal to the path.
A miter needs either an oblique-station concept in `Sweep` or its own
template.

### 2.4 Reducers

A concentric reducer has $R(s) = R_1 + (R_2 - R_1)\,s/L$.  An eccentric
reducer (flat on one side) also offsets the axis,
$e(s) = (R_1 - R(s))$ along the flat-side normal.  Both are fills between
two concentric interfaces with the same `n_outer` and layer stack.  Only the
radii differ, so the structured topology carries through unchanged.

---

## 3. Tee and lateral: the intersection curve

### 3.1 General branch (any angle, any offset)

Take the main (header) pipe along $x$ with surface $y^2 + z^2 = R^2$, and a
branch of radius $r$ whose axis passes through $(0, h, 0)$ in direction
$d = (\cos\alpha, 0, \sin\alpha)$.  Here $\alpha$ is the branch angle
($90°$ for a tee, $45°$ for a lateral) and $h$ is the axis offset.  With
$u = (-\sin\alpha, 0, \cos\alpha)$ and branch angle $\varphi$:

$$
P(\varphi) = h\,e_y + s(\varphi)\,d + r\cos\varphi\,u + r\sin\varphi\,e_y,
$$

$$
s(\varphi) = \frac{\sqrt{R^2 - (h + r\sin\varphi)^2} - r\cos\varphi\cos\alpha}{\sin\alpha}.
$$

It is valid for $|h| + r < R$ and $0 < \alpha \le 90°$.  This was checked
numerically: residual on both cylinder equations below $10^{-15}$ for
$R=1$, $r=0.4$, $h=0.2$, $\alpha=45°$.

**Special case: perpendicular, centred tee** ($\alpha=90°$, $h=0$):
$P(\varphi) = (r\cos\varphi,\; r\sin\varphi,\; \sqrt{R^2 - r^2\sin^2\varphi})$.

- Tips ($\varphi = 0, \pi$) sit at height $R$, at angle $0$ around the main
  axis.
- Sides ($\varphi = \pm\pi/2$) sit at height $\sqrt{R^2 - r^2}$, at angle
  $\pm\arcsin(r/R)$ around the main axis.

This is what `t_block.saddle_curve()` implements; see the θ_max note in
`CLAUDE.md`.

Derivations of the same curve: [`lloyd_2012`] (rotated axes, with offset
$h$), [`stockie_2015`] §3.1 (arbitrary joint angle; the original is in
MapleTech 1998).  The general theory of exact parametrization of
quadric–quadric intersections is in [`miller_1987`].

### 3.2 Consequences for block topology

- **Note (2026-10-29, decision 0031):** the side-corner split described
  in the next item is obsolete.  The block-layout tee (DESIGN §7.1) puts
  its saddle corners on the branch diagonals, so no sub-arc rule is
  needed.  The laterals-and-offsets item below still applies.
- **Tips and sides are not equivalent.**  For a perpendicular tee the
  tips land on main-pipe angle $0$, which is a structural corner when
  `n_outer = 8`.  The sides land at $\pm\arcsin(r/R)$, which is generally
  not a corner and not a transfinite node.  Making the side corners
  conformal means splitting the main pipe's outer arc at $\pm\arcsin(r/R)$
  in the topology layer.  The split angles depend only on $r/R$, so they
  can be computed before GMSH.  The split happens inside the tee
  template (DESIGN §7).  The template still needs a fixed rule assigning
  divisions to each sub-arc from the global `n_arc` (DESIGN A5); that rule
  is not defined yet.
- **Laterals and offsets** move both tips: tip angle around the main axis
  is $\arcsin(h/R)$, and the tip positions along $x$ become asymmetric
  ($s(0) \ne s(\pi)$ when $\alpha \ne 90°$).  The approach and departure
  T-zone steps then have unequal length.
- **The saddle edge between corners** is the curve $P(\varphi)$ above.
  Using it as the edge definition (sampled into a spline, as now) keeps the
  stub block exact for any $\alpha$ and $h$.

---

## 4. Y-junctions and n-furcations: published block topologies

Two recent papers build structured, all-hex bifurcations from centrelines
and cross-sections alone.  Both arrive at an explicit dividing surface
between daughter branches: the design Stage 6 is aiming for.

### 4.1 Separation-plane decomposition [`decroocq_and_frindel_etal_2023`]

**Geometry model** (after Zakaria).  Five cross-sections, each given by a
centre, radius and normal: inlet $C_0$, apical sections $AC_1, AC_2$ at the
apex $AP$, and outlets $C_1, C_2$ about one diameter downstream.  The radius
is linear along each centreline spline, and the apex is rounded with a
constant radius of curvature.

**Decomposition.**  The junction is split into one inlet and two outlet
branches by **three separation half-planes**.  They are defined by five
points:

- $AP$, the apex.
- $X$, the barycentre of $AP$ and the projections $pm_1, pm_2$ of the
  points where each centreline exits the other vessel.
- $SP_1, SP_2$: $X$ projected onto the surface, away from $AP$.
- $CT_0, CT_1$: $X$ projected onto the surface along the normal of the
  plane $(AP, SP_1, SP_2)$.

The three half-planes share the line $CT_0 \to X \to CT_1$.  Placing $X$ at
the barycentre pulls the split towards the smaller vessel, which keeps
plane angles moderate when the radii differ a lot.

**Cross-section template.**  The section node count $N$ must be a
multiple of 4 (they use $N=24$).  End sections start from a reference
vector chosen to minimize rotation relative to $SP_{1,2}$.  Separation
half-sections are sampled equally along the arcs $AP\!\to\!CT$ and
$SP\!\to\!CT$.  The interior is an O-grid: boundary, intermediate and
centre regions with radial fractions 0.2/0.3/0.5.

**Volume.**  Sections are swept from each end to its separation planes.
The hex volumes meet at the planes as $n+1$ half-grids.  A planar
$n$-furcation uses $n+1$ separation planes.  They finish with 5 Laplacian
relaxation steps plus radial reprojection; hexmesh should not copy this
step (see 4.4).

### 4.2 Hermite-curve butterfly [`marcinno_and_hinz_etal_2025`]

**Anchors.**  Each end section (inlet and two outlets) has four anchors at
$\theta_i = i\pi/2$ plus its centre.  The inlet frame takes
$n_\text{in} = (t_1\times t_2)$ projected onto the inlet plane.  Outlet
frames come from a discrete rotation-minimizing transport (§1).

**Hermite curves** join matching anchors $p, q$ of two branches:

$$
C(t) = H_{00}(t)\,p + H_{01}(t)\,\lVert p - q\rVert\,m_1 + H_{10}(t)\,q + H_{11}(t)\,\lVert p - q\rVert\,m_2
$$

The end tangents $m_{1,2}$ are the section normals.  Twelve curves are used
(right/left, top, centre and bottom anchors for each of three branch
pairs).  At $t=\tfrac12$ they give $SP_1, SP_2, AP$ and three collinear
points $X_\text{top}, X_\text{center}, X_\text{bottom}$.

**Butterfly (dividing face).**  Six ellipse quadrants centred at
$X_\text{center}$ make three petals, one per branch pair.  With
$x = SP_2 - X_c$, $y = SP_1 - X_c$, $z = AP - X_c$, $r = X_\text{top} - X_c$ and
$l = X_\text{bottom} - X_c$, the quadrants are $e(\lVert x\rVert,\lVert r\rVert)$,
$e(\lVert x\rVert,\lVert l\rVert)$, and likewise for $y$ and $z$.  Each is
placed by the rotation $[x, r]$, $[y, r]$ or $[z, r]$ plus $X_c$.

**Volume map.**  The inlet section $\Omega_\text{in}$ is blended to its
butterfly face by a Hermite map in $t$:

$$
V(r_1, r_2, t) = H_{00}(t)\,p + H_{01}(t)\,t_\text{in} + H_{10}(t)\,q + H_{11}(t)\,t_{BF}(r_1, r_2)
$$

$t_{BF}$ blends $H_1'(\tfrac12)$, $X_c - P_C^\text{in}$ and $H_2'(\tfrac12)$
with hat functions across the petal.  There is no smoothing step.

**Generalization.**  With $n_b$ branches, there are $4n_b$ Hermite curves
and $2n_b$ ellipse quadrants.  $C^1$ continuity at the centre point is lost
for $n_b = 5$.

**Reported quality** for a bifurcation of about 64k nodes:

| Mesher | min scaled Jacobian | mean | max NES |
|---|---|---|---|
| This method | 0.488 | 0.907 | 0.634 |
| VMTK | 0.078 | 0.627 | 0.883 |
| gmsh (unstructured) | 0.080 | 0.564 | 0.890 |

Worst cells sit at the extraordinary vertices next to the butterfly.  The
authors suggest targets of min scaled Jacobian > 0.6 and normalized
equiangular skewness

$$
\text{NES} = \max\!\left(\frac{\theta_\max - 90°}{90°},\;\frac{90° - \theta_\min}{90°}\right) < 0.5 .
$$

### 4.3 Earlier and related work

- [`zhang_and_bazilevs_etal_2007`]: the first skeleton-based decomposition
  of vessel trees into **branching templates**, each a mapped (sweepable)
  patch.  Conceptually the same as hexmesh's fitting block templates.
- [`desantis_and_debeule_etal_2011`]: structured, conformal bifurcation
  meshes from triangulated surfaces using cutting planes.  It treats the
  bifurcation as planar.
- [`livesu_and_muntoni_etal_2016`]: skeleton-driven hex meshing of
  tubular shapes, including junctions of higher valence: an octopus with
  eight limbs meeting at one point, without high-valence vertices.  Full
  text read 2026-10-28.  Relevant to crosses and multi-branch headers,
  and its refinement "cones" to density changes (§9.4).
- [`pietroni_and_campen_etal_2023`]: survey.  For tubular domains it
  concludes that the hard part is splitting the domain into sweepable
  sub-volumes, not meshing them.
- [`bosnjak_and_pepe_etal_2024`] (full text read 2026-11-09, CC BY):
  skeleton-based block structures for vessel trees, nodes placed by the
  authors' own transfinite maps.  **The junction template is a
  "structured cube" of seven hexahedra** (a centre hex and one block on
  each of its six faces) around the junction point, the distance to
  each side the junction radius.
  - Each side a branch enters gets a **port**: only that side's block is
    subdivided to match the branch's 5-block cross-section (their
    Fig. 6, 8b).  The other sides' blocks are untouched, so the order of
    subdivisions doesn't matter.
  - The cube is **oriented** to maximise the angle between each branch
    segment and its side, so branches meet sides as squarely as
    possible; weights may favour larger radii.
  - Small angles between branches: the branch blocks are subdivided and
    joined at the subdivision nearest the junction (Fig. 9).  Junction
    cubes that overlap are merged (Fig. 10).
  - Shown on bifurcations, non-planar bifurcations and a six-furcation.
  - The wall is a convolution surface (smooth blends, no sharp crease);
    surface nodes are moved onto it iteratively.  Quality is reported
    only as SJ and skewness histograms, with no minimum.
  - **For hexmesh:** every block is a 6-faced hex, so the template fits
    gmsh's transfinite volumes, unlike the separation-plane topology
    (§4.1, decision 0043 B).  It is today's hub with a free orientation:
    the fix task 0116 proposed for the equal lateral's sheared hub.  The
    equal tee is its natural case (ports on three faces, no turn).
    Design's geometric check for an equal tee: the crease lies in the
    planes x = ±z, which contain the cube's diagonal planes between the
    run and branch sides; on the ±y sides it crosses the middle of a
    side, so exact creases there would need more splitting.  Measured
    in task 0118:

    | case (`n_arc` 8) | cube: min SJ meshed (pred.) | cube: crease chord % R | hub (0116) |
    |---|---|---|---|
    | equal tee 0°/90° | 0.577 (0.577), 0 inverted, non-orth. 45° | 3.7 (4.1 shelled) | SJ 0.058 |
    | equal lateral 0°/45° | 0.134 (0.223), 0 inverted | 2.2 / 2.9 | folds (28) |
    | unequal ±30°, R/√2 | folds (54–78) | 5.5 / 5.3 | 0.133 |
    | control 60° | folds (56–104) | 5.1 / 7.7 | 0.156 |

    - The equal tee orients as the identity (three pipes square to
      sides); the lateral turns 22.5° (every pipe 67.5° to its side);
      the 60° wyes leave the inlet and one daughter 30° off square and
      fold in the centre hex and the inlet port's ring.
    - The tee's crease error sits where the crease crosses the ±y sides
      (as predicted) and falls at first order with `n_arc` (2.0 % at 16,
      1.4 % at 24; about 33 for 1 %).
    - The station's distance from the cube matters more than the centre
      hex's size.  The paper's small-angle step (their Fig. 9) wasn't
      measured: the folds aren't between the daughters.
    - **Reading:** the cube is the layout for tees (and builds laterals),
      the hub for symmetric wyes.  Neither meets the 1 % crease gate, so
      by decision 0043's rule task 0117 (B3) runs next.
    - **Then (task 0117):** B3 is feasible: hexmesh-written hexes
      between OCC transfinite straights pass every gate
      (`docs/integrations/gmsh.md`).  The user set it aside as a default
      (decision 0046: gmsh meshes), so the cube goes behind `Tee` with
      its crease error stated (decision 0043, amendment 2026-11-10), and
      B3 is an opt-in candidate for `Wye` (task 0124).
    - **Built (task 0122), the equal tee at 90°:** meshed min SJ 0.511 /
      0.399 / 0.330 / 0.305 and crease chord 3.7 / 2.0 / 1.1 / 0.7 % R at
      `n_arc` 8 / 16 / 32 / 48; the station's distance doesn't matter from
      0.25 to 4 outer radii.  The meshed quality falls with refinement
      because projection's move (up to 0.18 R, from the flat wall-side
      faces) is fixed by the geometry.  Equal laterals degrade faster
      (60°: 0.304 → 0.108 at 16; `checkMesh` skewness 4.6 at 8) and are
      deferred.  Hex27 inverts near the projected wall (72 of 4160).
    - **The slide, probed (task 0126;
      `validation/tools/projection_blend.json`):** projection moves only
      the wall faces' interiors (0.17–0.18 R; the wye the same; reduced
      tees and duct taps nothing measurable); the worst cell, at a wall
      face's edge, is sheared, not crushed.  Carrying the move into the
      internal faces (every weight tried, even negative) only lowers the
      min SJ.  The layout's own limit at the wall (block corners 0.665,
      along wall edges 0.707) is far above the meshed 0.305 at `n_arc`
      48, so the geometric angle doesn't explain it either.  Open: the
      projected wall grid's obliquity at the edges (unmeasured).
- [`verma_and_fischer_etal_2005`]: a bifurcation split into three
  tubes by Laplace-equation coordinates, then swept.  Abstract only.
  Its nodes come from PDE solves, which doesn't fit "fail before
  meshing".

### 4.3b Wall exactness at the wye's crease (task 0051, 2026-10-29)

With node projection (decision 0029) every wye wall node is on the
canal surface to 1e-15 R.  The remaining error is the chord across the
crease, where faces cut across it:

| `n_arc` | wye 60° | wye 90° |
|---|---|---|
| 4 | 2.9 % R | 3.2 % R |
| 8 | 0.95 % R | 0.88 % R |
| 16 | 0.26 % R | 0.24 % R |
| 32 | 0.07 % R | 0.06 % R |

- **Second order in `n_arc`, and under decision 0029's 1 % threshold at
  `n_arc` 8**, so no layout change for now.  The crease would be exact
  only on block edges (the separation half-planes of §4.4).  Revisit if
  a wye validation case is sensitive at the crotch.
- **Nearest-point projection folds the crotch:** the filled face is a
  sharper V than the wall.  A smoothed-normal projector (`TubeUnion`)
  avoids it.
- **The knee:** the hub's spherical cap was resolved by `n_run` only,
  with chords of 8–10 % R at any `n_arc` (task 0056).

### 4.4 What this means for Stage 6 (Y-junction redesign)

1. **The dividing surface is an internal block face.**  Both papers make
   the faces between daughter branches explicit and build them first.  In
   hexmesh terms each separation half-plane, or butterfly petal, is a face
   shared between the wye's internal blocks through the DESIGN §6.1 block
   registry.  It is not an assembler interface: DESIGN §7 keeps junction
   internals private, and only the three branch ends are interfaces.  That
   removes the need for `occ.fragment()` and bbox recovery.
2. **The split must land on corners.**  Decroocq needs $N \equiv 0
   \pmod 4$, and Marcinnó anchors at $i\pi/2$.  Both need structural
   corners at $0°, 90°, 180°, 270°$ in the branch frame.  `n_outer = 8`
   provides these.  But so does `n_outer = 4` with the interface roll
   offset by $\pi/4$: corner $k$ lies at $\pi/4 + \text{rot} + k\pi/2$
   (DESIGN §6.1).  Marcinnó reaches min SJ 0.49 on a 5-patch section with
   no fragment step.  That suggests the old SICN ≈ 0 seam came from
   `occ.fragment()`, not from `n_outer = 4`.  Whether `n_outer = 8` gives
   better cells at the extraordinary vertices is untested.
3. **Geometry recipe.**  Use Decroocq for the topology (which faces exist,
   how $X$, $SP$ and $CT$ are placed) and Marcinnó for the geometry
   (Hermite edges between anchors, elliptic petal edges).  Both are closed
   form, so the whole junction can be validated before GMSH.
4. **No smoothing.**  Decroocq's Laplacian relaxation contradicts "fail
   before meshing" and moves interface nodes.  Marcinnó shows explicit
   placement is enough for min SJ ≈ 0.5.
5. **n-furcations.**  The same construction with $n+1$ planes (or $n_b$
   petals) covers planar trifurcations and crosses.  Per DESIGN §6.1 ("not
   built on speculation"), wait for working tee and wye templates before
   generalizing.
6. **Quality limits.**  Marcinnó's suggested min SJ > 0.6 is above their
   own best bifurcation (0.49).  A hard global limit would reject the best
   published result.  This bears on DESIGN §10 "Reject or degrade?":
   consider limits set per fitting, or a warning at junctions.  Metric
   definitions and a flow-validation case are in §7.

### 4.5 Four- and five-port junctions: crosses and 4-into-1 collectors (surveyed 2026-12-24, design session)

The question was whether published work gives a structured hex 4-into-1
exhaust collector: four primaries that merge, nearly parallel, into one
pipe.  That is a five-port junction.  None does.  The four-port case, a
cross or planar trifurcation, is covered better; DESIGN §1 lists crosses
among the fittings, and there is no `Cross` yet.

**Exhaust collectors.**  Engine work models the collector in one
dimension: steady-flow loss coefficients for pipe junctions
[`bassett_and_winterbone_etal_2001`], pulse-converter junctions in
wave-action codes [`bassett_and_winterbone_etal_2000`], a multi-pipe
junction model that keeps the angles between pipes
[`bassett_and_pearson_etal_2003`], and a validated three-pipe
pressure-loss model [`fleck_and_long_etal_1998`].  These are possible
validation data for a collector, not meshing methods.  The one 3-D CFD
comparison of 4-1 and 4-2-1 manifolds found used tetrahedra (UniMAP's
journal; its site didn't answer, so it isn't in `references.bib`).

**What each junction method does with more ports:**

| Method | Ports | A 4-into-1 collector |
|---|---|---|
| Split into bifurcations [`livesu_and_muntoni_etal_2016`] | any (a valence-9 junction shown) | Works: a 4-2-1 with the wyes close together.  This is task 0251. |
| Separation planes [`decroocq_and_frindel_etal_2023`] §5.1.5 | planar n-furcations, $n+1$ planes | No: §8 says non-planar n-furcations ($n>3$) are not addressed, and a 2×2 bundle is non-planar.  Only a planar trifurcation is shown, without quality numbers. |
| Butterfly [`marcinno_and_hinz_etal_2025`] | $n_b$ branches, $4n_b$ Hermite curves | $C^1$ at the centre is lost at $n_b = 5$: exactly a 4-into-1. |
| Structured cube [`bosnjak_and_pepe_etal_2024`] | up to 6 sides | No: nearly parallel branches all enter one face. |
| Sphere split [`viville_and_kraemer_etal_2021`], [`viville_and_kraemer_etal_2023`] | any: one quad per branch | Named as a limitation (2023, §5, Fig. 24): branches "not sufficiently distributed on the sphere" give "spiky hexahedra with small angles that are hard to improve".  Proposed, not built: virtual branches to spread the directions. |
| Splitting lines [`moola_and_gupta_etal_2026`] | bifurcations and trifurcations (4 branches) | Not tested; acute angles give its worst cells. |

**The sphere split** [`viville_and_kraemer_etal_2021`] §3.1–3.2: every
branch is a chain of four-hex chunks.  At a branching point a sphere is
cut into one quad per branch: intersect the branches with the sphere,
triangulate the entry points, make every vertex degree 4, take the dual.
Each branch's four hexes attach to the four edges of its quad.  A
quad-only split exists for any number of branches (Euler: $e = 2f$,
$v = f + 2$).  Up to six branches that are nearly aligned or orthogonal
take an 8-hex chunk with no irregular edge (2023, §4).  The four-hex
section is not hexmesh's O-H, so a port would need its own design.

**Splitting lines for trifurcations** [`moola_and_gupta_etal_2026`]
§3.4.3–3.4.4: each branch is a *hollow* B-spline volume (an annulus, no
core).  At a trifurcation the four end sections are split along the
diameter closest to the normal of a best-fit plane through the four
endpoints (by SVD; the endpoints need not be coplanar).  The halves are
paired in a cycle, δ–γ2, γ2–γ1, γ1–γ3, γ3–δ, and the splitting lines
meet as one shared interface.  Gaps left after evaluation are closed by
averaging vertices (§3.4.5).  Table 1, element scaled Jacobian, by the
angles between neighbouring branches:

| Trifurcation angles | min | mean | P10 |
|---|---|---|---|
| 90°, 90°, 90°, 90° | 0.657 | 0.982 | 0.954 |
| 120°, 60°, 60°, 120° | 0.512 | 0.980 | 0.962 |
| 135°, 45°, 45°, 135° | 0.460 | 0.979 | 0.963 |
| 60°, 60°, 60°, 180° | 0.359 | 0.975 | 0.954 |
| 60°, 210°, 45°, 45° | 0.357 | 0.962 | 0.905 |
| 150°, 30°, 30°, 150° | 0.165 | 0.974 | 0.962 |

hexmesh's `Tee` scores 0.566 and the equal tee 0.575 on gmsh's `minSJ`
(task 0263).  That is not Moola's measure: `minSJ` ignores shear
(`docs/integrations/gmsh.md`), and Moola's is the corner scaled Jacobian.

**hexmesh's wye and tee on Moola's measure** (task 0268, measured
2026-12-25; `benchmarks/junction_moola.py`, results in
`benchmarks/junction_moola.json`).  Each case is one fitting after a
short straight, outer radius 1.  The numbers are over the junction
fitting's own cells.  Moola's mean and P10 also count their branches'
cells, which are near 1, so ours are the stricter.  The density is
`n_arc` 4: 16 cells round, nearest Moola's lattice of 14.  The outer
layer is the shell of a two-layer section, the closest match to Moola's
hollow branches:

| Angles | Fitting | Moola min / mean / P10 | One layer | Outer layer (core radius) | gmsh `minSJ`, one layer | min at `n_arc` 8, 16 |
|---|---|---|---|---|---|---|
| 165°, 30°, 165° | `Wye(angle=30)` | 0.305 / 0.971 / 0.937 | 0.065 / 0.698 / 0.209 | not built: `WYE_SHELL_MIN_ANGLE` 40° | 0.324 | 0.065, 0.064 |
| 150°, 60°, 150° | `Wye(angle=60)` | 0.634 / 0.985 / 0.979 | 0.156 / 0.757 / 0.395 | 0.235 / 0.852 / 0.486 (0.73) | 0.317 | 0.156, 0.156 |
| 135°, 90°, 135° | `Wye(angle=90)` | 0.740 / 0.988 / 0.979 | 0.164 / 0.766 / 0.455 | 0.217 / 0.879 / 0.651 (0.65) | 0.340 | 0.164, 0.164 |
| 120°, 120°, 120° | `Wye(angle=120)` | not in Table 1 | 0.117 / 0.756 / 0.429 | 0.159 / 0.880 / 0.613 (0.65) | 0.325 | 0.117, 0.060 |
| 90°, 90°, 180° | equal `Tee` | 0.598 / 0.985 / 0.974 | 0.577 / 0.870 / 0.667 | 0.597 / 0.865 / 0.631 (0.5) | 0.405 | 0.511, 0.399 |
| 60°, 240°, 60° | none | 0.328 / 0.969 / 0.948 | not buildable: both daughters fold back 150° from the flow, past `WYE_ANGLE_MAX` 120°, and a `Tee` branch can't lean upstream | | | |
| 45°, 45°, 270° | none | 0.238 / 0.964 / 0.925 | not buildable: an asymmetric wye (daughters 45° and 90° off the stem's line); a `Wye` is symmetric and a `Tee`'s run is straight | | | |

The inlet straight's cells, the section's own baseline at `n_arc` 4:
0.831 / 0.945 / 0.882 in one layer, 0.981 throughout the outer layer.

**What it shows.**  The equal tee matches Moola: 0.58 to 0.60 against
their 0.60.  The wyes are four to five times worse at the minimum: 0.16
against 0.63 and 0.74, and 0.065 against 0.31 at 30°.  The minimum
doesn't change with density, so it comes from the topology, not
resolution.

At 60° to 120° the worst cell is in the hub: the blocks between station
`Sa` and the hub's front face `F`, 0.6 to 1.0 R from the centre.  It
touches two irregular edges, where the hub's five blocks meet.  In the
outer layer it sits in the ring block over the same corner.  At 30°
(`n_arc` 4 and 8) it lies in a daughter's turn (`Sa` to `SR`), 2.7 R downstream, on one
irregular edge.

The equal tee's worst cell is in a wall-side block of the cube (centre
hex face `F` to cube corner `C`), about 1 R from the T-point.  Its
minimum falls with `n_arc` (0.58, 0.51, 0.40), the projection effect
`cube.py` records (task 0122).

The means and P10 are lower everywhere, for three reasons:
- an O-H section's corner cells score about 0.7 even in a straight;
- the numbers leave the branches out;
- the outer layer is thinner than Moola's annulus, because a `Wye`'s
  shells total at most R · min(0.65 tan(angle/2), 0.55).

A wye with Moola's half-thickness hollow branches isn't buildable.

One outlier: `Wye(angle=120)` at `n_arc` 16 drops to 0.060 (gmsh
`minSJ` 0.094), against 0.117 at 4 and 8.  The cell is near the left
daughter's station `SL`.

### 4.6 What this means for a `Cross` and a collector

1. **A `Cross` (four ports) has published templates.**  Moola's cyclic
   pairing of half-sections is Decroocq's planar n-furcation in other
   words: each pair of neighbouring branches shares a dividing surface,
   and the surfaces meet in one line.  In hexmesh terms each half-section
   is half an O-H face, cut along a grid line at 0°/90°/180°/270°
   (§4.4 point 2), and the dividing surfaces are internal block faces.
   Moola's best-fit plane gives a frame when the four ends aren't
   coplanar.  What doesn't transfer: hollow sections (hexmesh's core is
   the hard part), and closing gaps by moving vertices after
   evaluation, which DESIGN's conformal-by-construction rule and §4.4
   point 4 rule out.  Moola's Table 1 is a target: 0.66 at 90°×4.
2. **A 4-into-1 collector (five ports) is open.**  Every method that
   allows five ports either drops smoothness at the centre or names
   bunched branch directions as its failure.  A candidate, not from the
   literature: cut the outlet's O-H face along its 0°/90°/180°/270°
   grid lines (the lines the `n_outer = 8` sub-partition cuts, §9.2).
   Each quadrant takes one primary, and four half-planes meeting on the
   axis are the dividing surfaces.  Each primary would need to change
   from a circle to a quarter-disk before the merge.
3. **Order.**  A `Cross` first: it is in DESIGN's list, and the tee and
   wye templates it would build on work.  A collector only after it,
   measured against a 4-2-1 with close wyes, which may be good enough.
   Both are after 1.0, and both need a decision.
4. **Branches of unequal size (PTB, §15).**  PTB's blockMesh generator
   builds a T of two diameters by moving the junction block's O-grid
   core, so the smaller pipe's core lands inside the larger one's.  A
   `Cross` with four sizes meets the same problem; its design should
   compare this with the tee's own way (§4.4).

### 4.7 Short branches between junctions (surveyed and measured 2026-12-25, design session)

**Why.**  Task 0252's bronchial tree had to lengthen Weibel's
generations 2 to 4 (19.0 → 26.3 mm, 7.6 → 17.8 mm, 12.7 → 12.9 mm):
a wye's daughters need room to clear each other.  Real airways and
vessels branch sooner, and decision 0018 (vascular networks) will meet
the same limit.

**What sets the length** (`wye.py`, `Skeleton.placement`), for a wye of
inlet radius R and half-angle h:
- the daughter port sits at s_out = R (cot h + 1) from the split point:
  the crotch apex (R cot h, where the daughter tubes meet) plus one
  radius (`_OUT_MARGIN`);
- the inlet port sits at s_in = R (tan h + 0.1) before it (`_IN_MARGIN`);
- the daughters have the inlet's spec, so a tree whose daughters narrow
  needs a `Reducer` after each one (the tree used 0.6 D).

So the shortest generation is the parent's daughter, plus a reducer,
plus the next wye's inlet run.  The floor, with no margins and no
reducer, is r (cot h + tan h) = D / sin(angle).

**Measured on the tree** (70°, Weibel's diameters; mm; straight-edge
geometry from the formulas above, not meshed):

| gen. | Weibel L | L/D | as built (task 0252) | today's shortest | wye with smaller daughters | and margins halved | floor D/sin 70° |
|---|---|---|---|---|---|---|---|
| 1 | 47.6 | 3.90 | 38.7 | 30.4 | 19.7 | 16.3 | 13.0 |
| 2 | 19.0 | 2.29 | 26.3 | 20.6 | 13.4 | 11.1 | 8.8 |
| 3 | 7.6 | 1.36 | 17.8 | 14.0 | 9.0 | 7.5 | 6.0 |
| 4 | 12.7 | 2.82 | 12.9 | 9.9 | 7.3 | 6.0 | 4.8 |
| 5 | 10.7 | 3.06 | 8.1 | 6.5 | 4.2 | 3.4 | 2.5 |

("Today's shortest": no 1.1 safety factor, a reducer of 0.3 D, the
inlet run at its minimum.  "Smaller daughters": the daughter at the
child's radius, so no reducer and a shorter apex.)

**What the literature does:**
- Decroocq et al. [`decroocq_and_frindel_etal_2023`] cut a
  bifurcation's outlet sections "one diameter from the apex" (two
  apical radii): longer than hexmesh's one radius.  Their branch
  decomposition "enables us to handle large radius differences between
  the daughter vessels".  On the BraVa brain database, "challenging
  topologies with short connecting segments between bifurcations were
  successfully meshed"; their failures were small branching angles and
  misplaced centreline points.
- Bošnjak et al. [`bosnjak_and_pepe_etal_2024`]: "In case of two
  junction cubes which are too close to each other or overlap, we merge
  them together and perform corrections to their inside schemes."  A
  merged junction is a trifurcation-like block (§4.5–4.6).
- Today's wye layout, the hub (task 0116), has already been built with
  unequal daughters (±30°, r = R/√2) in task 0118 (§4.3's table): min
  SJ 0.133, about the symmetric wyes' (0.13–0.16, §7.21).

**What this means for hexmesh:**
1. **Smaller daughters in the wye are the main lever.**  They remove the
   reducer and shorten the apex: generations 2 and 4 fit Weibel's
   lengths, generation 3 comes to 9.0 against 7.6 mm.  The user put
   unequal daughter radii in the wye's scope on 2026-10-30 (decision
   0029, "Scope grown again"); no task builds them yet.  The Zhao and
   Lieber benchmark (§7.9) needs them too.
2. **The margins are the second lever.**  Halving both brings
   generation 3 to 7.5 mm.  Their effect on quality hasn't been
   measured; a sweep of `_OUT_MARGIN` and `_IN_MARGIN` against the
   crotch's cells (and its `checkMesh` skewness, §7.21) would say how
   far they can go.
3. **Below the floor** (D / sin(angle)), two bifurcations can't be two
   wyes; they would be one merged junction (Bošnjak), which belongs
   with the `Cross` work after 1.0.

### 4.8 Centreline graphs read back (task 0267, measured 2026-12-25)

`read_centrelines` (decision 0085) chooses each junction's fitting and
lengths itself.  On two graphs written by `write_centrelines`:

| graph | nodes | tees | wyes | splits | meshes from its graph |
|---|---|---|---|---|---|
| bronchial tree (task 0252) | 64 | 0 | 31 (70°) | 0 | yes: 101 844 cells (the example 98 928), `checkMesh` OK, max non-orthogonality 75.9°, skewness 2.06 |
| idealised aorta (task 0121) | 10 | 3 (90°) | 1 (45°) | 0 | no: the spline before the brachiocephalic tee bends at 1.7 mm on a 13.25 mm pipe |

1. **The tree round-trips** (decision 0085's dated note): the same graph,
   the same 31 wyes and 32 outlets, an equal topology key from the
   second build on.  The reader's wye stem trim, 1.43 R, is longer than
   the example's hand-chosen 1.2 R, so it has 66 straights against 35.
2. **A curved edge next to a junction can hook.**  The reader's tee run,
   1.1 × the `Tee`'s own (about 15 mm), is longer than the aorta
   example's hand-shortened 11 mm.  The arch's spline is cut short of
   the ball, and the points it keeps turn sharply into the run.  Re-fitting
   the points next to a ball (task 0279, after 1.0) is the fix; the
   example's prose already says its arch at the cited size can't carry
   three tees.
3. **A leg out of plane:** the fitted plane (Moola, Eq. 13 and 18)
   spreads a tilt over the three legs: one leg tilted 40° leaves 9.2° at
   worst, inside the 10° tolerance.

### 4.9 Can today's wye be improved? (design session, measured 2026-12-26)

**The hub's corners, moved** (one layer, `n_arc` 8, `n_radial` 4, task
0268's case; `_F_FRACTION` and `_IN_MARGIN` set through task 0276's
`knobs`; 45 cases, meshed corner SJ minimum over the wye's cells):

| angle | today (`_F_FRACTION` 0.65, `_IN_MARGIN` 0.1) | best found | at |
|---|---|---|---|
| 60° | 0.156 | 0.185 | `_F_FRACTION` 0.55 |
| 90° | 0.164 | 0.174 | 0.55 |
| 120° | 0.117 | 0.147 | 0.45 |

- Moving `Sa` further back (`_IN_MARGIN` 0.3, 0.5) lowers every case.
- Below `_F_FRACTION` 0.45 the layout is invalid (block 15, at `Sa`);
  at 0.85 the 60° wye's projection folds.
- The worst cell moves between the hub's blocks (`Sa`–`F`, `A`) as the
  corners move, every time on one or two irregular edges.  The minimum
  is a balance between them, and its ceiling is about 0.15–0.19.

So placement gains at most a quarter, against the 4–5× gap to Moola's
0.63–0.74 (§4.5).  The gap is the hub's topology (five blocks round
`H`'s back edges, the bifurcation plane through two arc midpoints), as
task 0268 found.  Task 0271's free-corner optimisation moves more
corners than these two, but this sets its expectation.

**The published topology on `n_outer = 8` ports** (not measured).
Decroocq's separation half-planes (§4.1) all contain the wye's `up`
direction: the inlet's and each daughter's section is halved along its
90°/270° line.  That is the midline split decision 0043 option B needs,
and the reason B was closed: with `n_outer = 4` the port's core is one
patch, and a block that follows a split has 7 faces (B1, B2).  An
`n_outer = 8` port is already cut along its 0°/90°/180°/270° grid lines
(decision 0005; DESIGN §7: "a template that needs corners at
0°/90°/180°/270° asks for `n_outer = 8` at no mesh cost").  On such
ports every half-section patch sweeps to its half-plane as a 6-face
block, gmsh meshes it, and P2 holds, because every neighbour already
has the cut.  Decision 0043 closed B1 for networks of `n_outer = 4`
only.

- **Gains, if it measures as published:** creases on block edges, so
  exact at every layer; cells no longer straddle the crease's shift
  between layers, the crotch skewness's cause (§7.21b); Marcinnó's
  0.49 and Moola's 0.63–0.74 are this family's numbers; unequal
  daughters are native (Decroocq's X).
- **Costs and unknowns:** a second wye template; the network must be
  `n_outer = 8`, and `Tee` takes only `n_outer = 4` ports today, so a
  network with both needs a tee on cut ports too; `n_outer = 8` sets
  its partition's nodes after `generate(2)` (`sub_partition`
  corrections), which the junction's internal faces would have to
  follow; shells through the half-planes are unmeasured.
- **The other routes stay as recorded:** written nodes (B3, task 0124,
  opt-in, held) and a rounded crotch (decision 0045, proposed).

### 4.10 Optimised block corners (task 0271, measured 2026-12-27)

classy_blocks' idea (§15), tried before gmsh: move each junction
corner that sits on no port face, wall or shell surface, by a fixed
grid then Nelder–Mead, one corner at a time, so one input gives one
output.  Port and wall nodes stay where they are (checked node for node
in every mesh).  `hexmesh/assembly/_corner_probe.py`,
`benchmarks/corner_probe.py` and its JSON; task 0268's cases plus the
45° wye and reducing tees at r/R 0.5 and 0.8, at `n_arc` 4, 8 and 16.

**Free corners:** 16 in a wye (`F`, `Sa`, `SL`, `SR`); 20 in the
equal tee; 12 in a reducing tee (`Sa`, `Sd`, `Z`); 28 in a duct tap
with a rectangular branch, 24 with a round one (its 4 arc corners stay
fixed).  Each moved freely in 3-D; none was held to a line or plane.
The moves come out close to the templates' mirror symmetry, not exact
(within about 0.05 R).

**The block-corner objective misleads.**  Raising the smallest
block-corner scaled Jacobian (`corner_jacobians`) lowers the meshed
minimum on every wye: the 60° wye 0.156 → 0.108, the 45° wye 0.133 →
0.080, the 30° wye 0.065 → 0.028.  With no limit on the move, the hub
corners go 0.8 R, nearly to the wall, and the wall projection folds.  A
block's straight edges don't see the curved wall.

**Predicted cells instead** (`BlockLayout.cells()` at `n_arc` 4, with
the moved corners' curved edges blended along; each corner within 0.25
of its shortest block edge).  Meshed corner SJ minimum, one layer,
`n_arc` 4 / 8 / 16:

| case | today | moved |
|---|---|---|
| wye 30° | 0.065 / 0.065 / 0.064 | 0.081 / 0.075 / 0.067 |
| wye 45° | 0.133 / 0.133 / 0.133 | 0.174 / 0.155 / 0.138 |
| wye 60° | 0.156 / 0.156 / 0.156 | 0.209 / 0.200 / 0.162 |
| wye 90° | 0.164 / 0.164 / 0.164 | 0.208 / 0.206 / 0.080 |
| wye 120° | 0.117 / 0.117 / 0.060 | 0.162 / 0.161 / folds |
| equal tee | 0.577 / 0.511 / 0.399 | 0.591 / 0.531 / 0.423 |
| tee r/R 0.5 | 0.258 / 0.258 / 0.258 | 0.396 / 0.396 / 0.396 |
| tee r/R 0.8 | 0.441 / 0.441 / 0.441 | 0.555 / 0.555 / 0.555 |

With shells (two layers) the tees gain less (r/R 0.8: 0.441 → 0.507 at
every `n_arc`), and at r/R 0.5 the moved tee's fill fails in OCC ("Could
not create line").  The wyes with shells behave as without: up to a
third at `n_arc` 4 and 8, nothing or a loss at 16 (the 120° wye 0.103
→ 0.021; the 30° wye isn't built with shells).  The worst cell stays on up to three irregular edges, as before.

- **The wyes:** the gain at `n_arc` 4 and 8 beats §4.9's two knobs
  (0.209 against 0.185 at 60°), but it doesn't survive density.
  Optimised on `n_arc` 8 cells it doesn't either (90°: 0.207 at 8,
  0.084 at 16; 60°: 0.155 at 8, 0.098 at 16).  The predicted cells
  aren't projected onto the wall, and at fine density the worst cell
  sits against it.  The ceiling is the hub's topology, as §4.9 found.
- **The reducing tees:** a steady gain at every density, and a simple
  one: every run-station corner (`Sa`, `Sd`) moves its full reach,
  0.2–0.24 R, away from the axis, the four under the branch towards it;
  the branch's own corners (`Z`) move under 0.08 R.  The optimiser stops
  at its limit, so a symmetric placement rule (the stations' core
  square, larger and raised) may gain as much or more, at no cost.
- **Cost:** 40–350 s per junction (4–6 sweeps), against 2–16 s to mesh
  it.  Too slow for `mesh()` as an option.

---

## 5. Filling blocks between fixed boundaries

**Transfinite interpolation** [`gordon_and_hall_1973a`,
`gordon_and_hall_1973b`].  For a block with known boundary faces (or
edges), the Boolean-sum (Coons) interpolant fixes every interior point.  In
2-D, with edges $c_{0,1}(u)$, $d_{0,1}(v)$ and corners $P_{ij}$:

$$
x(u,v) = (1-v)\,c_0(u) + v\,c_1(u) + (1-u)\,d_0(v) + u\,d_1(v)
       - \big[(1-u)(1-v)P_{00} + u(1-v)P_{10} + (1-u)vP_{01} + uvP_{11}\big]
$$

The 3-D form adds face terms and subtracts edge terms, then adds back
corner terms.  gmsh's transfinite meshing is this interpolant.  It
formally justifies "fittings are fills": once the interfaces and fitting
edges are fixed, the interior needs no further geometric decisions.

**Elliptic (Winslow) smoothing** [`winslow_1966`].  It solves the inverse
Laplace equations for the computational coordinates, and it fixes TFI
fold-over near extraordinary vertices.  hexmesh should not adopt it.  It
runs after point placement and moves nodes, which conflicts with DESIGN
A2 (port faces untouched) and with "a network that passes step 3 must
mesh".  If it is ever needed, it may only move nodes inside a single
fitting, with port and wall nodes pinned.  Better corner placement in the
block template is the preferred fix.

---

## 6. Default branching angles (optional)

Murray's law ($r_0^3 = r_1^3 + r_2^3$) and its angle extension
[`zamir_1976`] give optimal bifurcation angles for transport networks.
[`lubashevsky_and_gafiychuk_1999`] (arXiv preprint, read 2026-10-28)
shows two optimality principles leading to Murray's law are equivalent:
minimum work to maintain the flow, and minimum drag and lumen volume.
It also derives the law from flow redistribution in a symmetric
microcirculatory tree.  Useful for default radius ratios when hexmesh
generates idealised vascular trees (decision 0018).  A
closed form for a symmetric Y is in [`bennett_2025`]:
$\cos(\theta/2) = 2^{(m-p)/(m+p)}$, which tends to the Steiner angle
$120°$ as $m\to 0$.  These apply to biological and fluidic trees.
Industrial wyes and laterals use catalogue angles ($45°$, $60°$, $90°$).

---

## 7. Validation and quality metrics

### 7.1 Quality indicators [`sorgente_and_biasotti_etal_2023`]

This survey covers quality indicators for simplicial, quad/hex and
polytopal elements: aspect ratio, skew, taper, warpage, Jacobian-based
measures, and condition number.  For hexahedra, the Jacobian family in its
§4 is the relevant one.  At the corners $i$ of an element, with corner
Jacobian matrices $A_i$:

$$
\varsigma_3 = \frac{\min_i J_i}{\max_i J_i},\qquad
\varsigma_4 = \min_i \frac{J_i}{h_{e_{i-1}}\,h_{e_i}}
$$

The second is the **scaled Jacobian** [Knupp] used in §4.2.  Indicators
based on the condition number $\kappa(A_i)$ measure distortion
independently of size.  Most indicators are implemented in the Verdict
library (also exposed through Cinolib and HexaLab).  gmsh implements only a
subset.  The survey also stresses that a-priori geometric indicators
correlate only partly with solver accuracy.  That argues for checking
hexmesh output against a flow benchmark as well as against cell metrics
(§7.2).

**For hexmesh.**  SICN (gmsh), scaled Jacobian and NES measure different
things.  Name the metric in every quality limit, and compute them the way
Verdict does, so numbers can be compared with published meshes.

### 7.2 Equal-diameter T-junction benchmark [`stigler_and_klas_etal_2014`]

The paper reports measured and computed pressure-loss coefficients for
**equal-diameter** T-junctions with branch angle
$\gamma \in \{30°, 45°, 60°, 75°, 90°\}$, extended to $105°$–$150°$ by
exchanging branches.  It covers six flow configurations per angle
(dividing and combining), with coefficients given as functions of the
flow-rate ratio.  It uses Miller's loss-coefficient definition, e.g.

$$
K_{31} = \frac{\left(\frac{v_3^2}{2g} + h_3\right) - \left(\frac{v_1^2}{2g} + h_1\right)}{\frac{v_3^2}{2g}}
$$

and introduces a new model with geometry coefficients fitted to
experiment.  Their CFD used an all-hex GAMBIT mesh of about 2.3 M cells,
worst EquiAngle skewness 0.51 (the same formula as NES in §4.2), and the
realizable $k$–$\varepsilon$ turbulence model.  The paper gives no block
topology or mesh-construction details.

**For hexmesh.**

- It is a ready OpenFOAM validation case for the lateral template
  (§3.1): loss coefficients against branch angle test the mesh where it
  matters for CFD.
- It targets the equal-diameter tee ($r = R$), built since tasks 0122
  and 0127 (90° only; equal laterals are deferred, decision 0031's note
  of 2026-11-10).  Task 0162 is its flow validation; results below.
- Its worst skewness of 0.51 shows an industrial all-hex equal-diameter
  tee lands right at the NES < 0.5 target of §4.2.

**Read in full for task 0162 (2026-11-15).**
- **What it plots** (figures 5–16) are not Miller's K (eqs. 1–4, given
  but not plotted).  It plots the authors' geometry coefficients:
  - ξ_PG = ξ_P − ξ_PF (eq. 15): the total power coefficient of the
    energy balance (eq. 5), less its friction part (eq. 11);
  - ξ_MGb = ξ_Mb − ξ_MFb (eq. 16): the run-direction (n_b) component of
    the momentum balance (eq. 8), less its friction part (eq. 14).

  Both are scaled by the total flow's dynamic pressure,
  ρ Q_X² / (2 A_X²) for ξ_P and ρ Q_X² / A_X for ξ_M, where X is the
  branch carrying the total.  The friction parts use each branch's
  measured pressure gradient per metre and per unit flow (eq. 13), and
  its length to the station.  For a computed solution the gradients
  "are evaluated from the numerical solution" (section 3, after eq. 14):
  the model's own, not the experiment's or a correlation's.
- **ξ_MGb needs a reference pressure,** the branch carrying the total
  (p_a = 0 or p_c = 0); ξ_PG doesn't.  Measured pressures are wall-tap
  averages; computed ones are area averages (section 3.1).  The paper
  calls the difference slight.
- **Branches against hexmesh:** `a` and `b` are the run's ends and `c`
  the branch, with γ between `b` and `c`.  On `Tee`: `a` is the inlet
  port, `b` is `run` (`main` before task 0164), `c` is `branch`, and γ is `angle`.  hexmesh has
  only γ = 90° for equal tees (`EQUAL_LATERAL_ANGLE_MIN`).
- **Not given:** the Reynolds number or flow rates, the uncertainty, and
  the distances of the pressure stations.  Their CFD branches are 25 D
  from the junction's border.
- **Digitised:** `validation/junction_loss/reference/` (task 0162).  At
  90°, their CFD's largest miss from the measurements over q = 0.2–1.0
  is, for ξ_PG and ξ_MGb respectively:
  - Div a: 0.02 and 0.015;
  - Com a: 0.055 and 0.035;
  - Div c: 0.30 and 0.03;
  - Com c: 0.07 and 0.02.

  Div c's ξ_PG is the outlier: measured near 1.0 across q, computed
  near 0.7.  The text agrees ("very high turbulence", section 6.3).

**hexmesh's result (task 0162, 2026-11-16 to 18; status *missed*,
decision 0012's note of 2026-11-18).**  One point, Div a at q = 0.6,
k–ω SST with wall functions (Spalding, y⁺ ≈ 30), steady, uniform inlet
25 D upstream, Re 10⁵ (assumed; the paper gives none), OpenFOAM v2406.
Pressures are carried to the junction centre along each branch's own
fitted gradient, as the paper defines it for CFD.  An earlier run along
McKeon's correlation is reported beside it.
[`validation/junction_loss/RESULTS.md`](../validation/junction_loss/RESULTS.md)
has the full tables.

| | cells | ξ_PG own (McKeon) | ξ_MGb own (McKeon) |
|---|---|---|---|
| SST k = 1 | 65 792 | 0.672 (0.724) | 0.438 (0.461) |
| SST k = 2 | 526 336 | 0.616 (0.672) | 0.449 (0.469) |
| SST k = 3 | 1 776 384 | 0.605 (0.635) | 0.459 (0.469) |
| SST, Richardson | | **0.596**, order 1.90, GCI 0.012 | **0.468**, order 1.93, GCI 0.011 |
| realizable k–ε k = 2 | 526 336 | 0.575 (0.667) | 0.432 (0.472) |
| realizable k–ε k = 2, nutkWallFunction | 526 336 | 0.567 (0.650) | 0.433 |
| measured (their CFD) | | 0.50 (0.48) | 0.437 (0.435) |

- **ξ_PG misses** its gate (0.105 from 0.50 at k = 3, against 0.03).
  **ξ_MGb passes** at k = 3 (0.022, against 0.025), but its extrapolated
  0.468 lies just outside the band (0.412–0.462).  It moves away from
  the measurement as the mesh is refined.
- **The mesh isn't the cause:** both coefficients converge
  monotonically at order about 1.9, and the grid uncertainty is a tenth
  of ξ_PG's gap.  So hexmesh's equal tee gives a grid-converged answer
  at about 1.8 M cells; what it converges to is the model and set-up's.
  - **Correction (2026-11-20, found in task 0050):** the levels don't
    hold the wall cell fixed.  `assembly()` sets `first_cell` at k = 1
    and `refined(k)` splits every radial cell into k, the wall cell
    included, so the first-cell y⁺ falls as 1/k (about 30, 15, 10).
    The wall function therefore works in a different layer at each
    level, and the order 1.9 mixes mesh convergence with that change.
    The results store no y⁺, so how far it moved isn't known.  The bend
    at the same settings drifted its precursor f by +9 % at k = 3.
  - So "grid-converged" above is **not shown**.  The gap of about 0.1 to
    the measurement still stands, since every level and both models sit
    above it.  But how much of it is the mesh's isn't settled.  Task
    0186 reruns the tee with the wall cell fixed, as 0050 now does.
- **The pressure method matters at coarse levels:** each branch's own
  gradient sits 8–30 % above McKeon's at k = 2 and approaches it at
  k = 3 (1.08, 0.99, 1.17 for a, b, c).  Carried back over about 14 D
  of stations, that moves ξ_PG by about 0.05.  The paper's CFD
  definition is the own gradient.  McKeon's stands in for the
  experiment's measured one.
- **Realizable k–ε,** the paper's model, is 0.04 lower than SST at the
  same level and still 0.075 above the measurement.  Their k–ε, transient
  with non-equilibrium wall functions on 2.3 M cells, reached 0.48.
  - The run set up as theirs (transient, at k = 2) was estimated at
    about 800 h, so it wasn't run (task 0162, Q4).
  - In its place, a steady k–ε at k = 2 with their wall treatment's
    nearest equivalent (`nutkWallFunction`) gives **ξ_PG 0.567**
    (McKeon 0.650) and ξ_MGb 0.433.  It settles to 10⁻⁵ in 3 h 46 min on
    3 processes.
  - **The wall treatment's share** of ξ_PG is 0.008 (0.575 against
    0.567).  The value stays outside the 0.45–0.51 band fixed before
    the run, so the meshes don't reproduce their CFD's 0.48 in steady
    RANS.
  - The rest of the gap (about 0.07) is in what differs besides the
    mesh: steady against transient, the inlet, and their 2.3 M cells.
    A second code on the same mesh could separate the mesh's share from
    the model's (decision 0057, after 1.0).
- **Steady SST doesn't settle** at any level: the coefficients oscillate
  with a period of about 1200 iterations (ξ_PG ± 0.01 at k = 2), and the
  values are window means.  k–ε's steady solve settles (to 10⁻⁵).
- **Time-accurate SST cycles, and its mean differs from the steady
  plateau** (task 0186, 2026-11-28; the fixed-wall family, wall cell at
  50 viscous units, level 1, 54 848 cells):
  - pimpleFoam from a steady start, 12 flow-throughs (6.1 h on 4
    processes).  The coefficients swing with a steady band (ξ_PG
    0.6503–0.6558, ξ_MGb 0.4498–0.4531) and no trend.  The sampled peak
    is at 0.38 Hz, possibly an alias.  Whether the cycle is physical
    is checked next in 0186.
  - The time mean is stable to about 3 × 10⁻⁴: **ξ_PG 0.6531, ξ_MGb
    0.4514.**  The steady plateau on the same mesh gives 0.6704 and
    0.4483 (+2.6 %, −0.7 %).
  - So steady against transient, listed above as part of the gap to the
    paper's CFD, is worth about −0.017 in ξ_PG at level 1.  That's a
    fifth of the 0.07 left after the wall treatment.
  - In the bend (§7.17) the two agreed.  In the tee they don't.  Since
    0186, the tee's levels are read from the time mean.
- **The time mean depends on Δt; ξ_PG is unresolved at 0.65–0.77**
  (task 0186 Q2–Q4, 2026-11-28/29; level 1 of the fixed-wall family,
  each run 1.5 flow-throughs from the same state):

  | Co | `ddtCorr` | ξ_PG | ξ_MGb | note |
  |---|---|---|---|---|
  | 1 | on | 0.653 | 0.451 | the base |
  | 0.5 | on | 0.678 | 0.453 | |
  | 0.25 | on | 0.760 | 0.457 | a 21 Hz oscillation on top, band 4.8 % |
  | 1 | off | 0.774 | 0.453 | band 14 % |
  | 0.5 | off | 0.765 | 0.471 | band 44 %; means wander ±2 % |

  - **The cycle** is physical in the URANS sense: 0.378 Hz, St 0.038 on D
    and U_a.  Its frequency holds within 3.8 % at half the Δt.
  - **The mean doesn't converge in Δt** with `ddtCorr` on.  It rises
    toward the `ddtCorr`-off values, which agree within about 1 % at the
    two Δt but are noisy.  One reading, untested: the time-converged
    ξ_PG is near 0.77, and `ddtCorr` at Co 1 biases it about 15 % low.
  - **Where it enters:** the pressure level of a and c (fixed flow rates,
    zero-gradient p) floats against b (fixed p).  Every station layer in
    a or c has the same spread, and b's barely moves.  ξ_PG weights c
    heavily; ξ_MGb has no c term and moves 1–4 %.
  - **The pressure-outlet test** (c at its time-mean adjacent pressure):
    c's flow rose to 1.20 (Co 1) and 1.14 (Co 0.25) of the set value and
    was still creeping at 13 s.  **Inconclusive:** the outlet pair isn't
    ruled out.  The imposed pressure didn't reproduce its own flow,
    which points at the flow-rate outlet's pressure near c.
  - **Decided (the user, Q4):** ξ_MGb is gated at Co 1 for the
    fixed-wall family (0.451 at level 1, inside 0.437 ± 0.025, as is every
    `ddtCorr`-on run; the noisy off run at Co 0.5 reads 0.471, outside).
    ξ_PG is reported ungated with the five values above.  Level 2 runs at
    Co 1.  Task 0187 runs the same boundary pair in code_saturne at two
    Δt to separate OpenFOAM's flux interpolation from the set-up.
  - **For users** (0188, once 0187 has the cause): a time-accurate
    pimpleFoam run of a split-flow junction with flow-rate outlets can
    move a loss coefficient by over 15 % with Δt alone, while the
    residuals and the frequency look settled.  Check two Δt.
- **Not run:** the other 19 points of the planned 20 (about 80 h at
  k = 2), the Com a convergence point and the Re check.  They would show
  the curves' shape, not change the verdict.

### 7.3 Smooth axisymmetric constriction (stenosis) benchmark [`varghese_and_frankel_etal_2007`]

**Geometry.**  A straight pipe of diameter $D$ with a cosine-shaped
constriction centred at $x_0$:

$$
R(x) = \frac{D}{2}\left[1 - s_0\left(1 + \cos\frac{2\pi(x - x_0)}{L}\right)\right],
\qquad |x - x_0| \le L/2
$$

With $s_0 = 0.25$ the throat radius is $D/4$: 50 % radius and 75 % area
reduction.  **$L = 2D$** (paper eq. 2.1; preprint in `docs/papers/`,
read 2026-10-28).  Domain: 3 D upstream and 16 D downstream of the
throat; parabolic inlet profile.

**Eccentric model** (eq. 2.2): the stenosis axis is offset by
$E(x) = \frac{s_0}{10}\left(1 + \cos\frac{2\pi(x - x_0)}{L}\right)$,
i.e. 0.05 D at the throat, in one plane.

**Reference data.**
- DNS of steady inlet flow (Part 1) at **Re = 500 and 1000** (not 750).
  - **Axisymmetric, Re 500:** laminar and steady; the peak velocity just
    after the throat exceeds 4 u_m, the flow reattaches at about
    x ≈ 10 D, and the peak is still above 3 u_m at 15 D.  Results are
    given as figures only: profiles at x/D = −2…15 (fig. 4).
  - The Ahmed & Giddens (1983a) experiment reattaches earlier (4–6 D);
    the authors attribute this to incomplete laminarity.
  - **Eccentric, Re 500:** laminar but asymmetric; the jet deflects
    toward the eccentric side and reattaches at about 14 D.
  - **Eccentric, Re 1000:** transitions to turbulence after about
    4–6 D and reattaches by about 10 D.
  - The local copy is the 2005 preprint; cite the 2007 article.
  - **Purdue database** (Axi_stdy/Re500, fetched 2026-10-28; no
    licence, not committed): radial velocity profiles at x/D = −2…15,
    no wall shear stress.  Peak centreline 4.596 u_m at x = 0;
    reattachment ≈ **11.0 D**, from the sign change of the near-wall
    axial velocity at r = 0.48 D.  The paper's text says ≈ 10 D.
  - **The whole database** (surveyed 2026-10-29, design session; every
    file downloads; Tecplot ASCII, one zone per station; normalised by
    u_i = 0.5; no licence statement, so download at run time and never
    commit):

    | Case | Files | Stations |
    |---|---|---|
    | axisymmetric steady, Re 500 | `Axi_stdy/Re500/vel.dat`: r, u, v, w; 101 radial points | x/D −2…15 |
    | axisymmetric steady, Re 750 and 1000 | `Axi_stdy/Re750/vel.dat`, `Re1000/vel.dat`: r, z, u, v, w; 501 points | x/D −2…15 |
    | axisymmetric pulsatile, mean Re 600 | `Axi_puls/vel_p1…p6.dat`: velocity at 6 phases | x/D −2…15 |
    | eccentric steady, time-averaged | `Ec_stdy_Re2000/{XZ,XY}-plane/timeavg_{vel,rms,tke}_*.dat` | x/D −2…22 |
    | eccentric pulsatile, mean Re 600 | `Ec_puls/{XZ,XY}-plane/phaseavg_{vel,tke}_*_p1…p6.dat` | x/D −2…22 |

    - **The eccentric steady case's Reynolds number is ambiguous:** the
      page says Re 1000, the folder `Re2000`.  The paper's transitional
      eccentric case (the one with RMS and TKE) is Re 1000, so the folder
      name is probably a mislabel.  Confirm before use.
    - **The pulsatile case** [`varghese_and_frankel_etal_2007b`]
      (Part 2; the 2005 preprint is in `docs/papers/`, read
      2026-10-29):
      - **Geometry:** the same as Part 1: cosine stenosis, s₀ = 0.25,
        L = 2D, 3D upstream and 16D downstream of the throat.
      - **Inlet:** the Womersley solution, eq. 2.1,
        u/u_c = (1 − r²) + A·[1 − J₀(i^{3/2} α r)/J₀(i^{3/2} α)]·sin(ωt)
        (r = r/R).  **As printed the oscillatory term is complex times
        sin(ωt); read it as A·Im{[1 − J₀(i^{3/2} α r)/J₀(i^{3/2} α)]
        e^{iωt}}.**  That reading gives a centreline of 0.337–1.663 u_c,
        peaking at t/T = 0.255: matching the text's "minimum and maximum
        Reynolds of approximately 200 and 1000" and the timing of
        fig. 1 (fig. 1 read by eye is about 5 % wider).
      - **Parameters:** α = (D/2)√(ω/ν) = 7.5; A = 0.667.  **Re = 600
        on D and the mean *centreline* inlet velocity u_c** (bulk-velocity
        Re 300: not Part 1's convention).  So with D = u_c = 1,
        ν = 1/600, ω = 4α²ν/D² = 0.375 and T = 2π/ω ≈ 16.76 time units.
      - **Data:** six phases at intervals of T/6; from fig. 1, about
        t/T ≈ 0.09 + k/6 (T1 … T6, read by eye, ±0.01), with T2 at peak
        flow and T5 at minimum.  The database's `vel_p1…p6` are taken to
        be T1 … T6 (to confirm against the phase-averaged profiles).
      - **Method:** spectral elements K = 1600, N = 9; Δt = 1e-3;
        started from the steady Re 500 solution; a periodic state after
        the initial transients left the domain.
      - **Result:** the axisymmetric model stays laminar.  Upstream
        profiles match Womersley; peak throat velocity above
        3.65 u_c.
      - **The database's upstream flow doesn't match eq. 2.1** (task
        0068, 2026-10-31):
        - the x = −2D profiles differ from Womersley by 0.03–0.145 u_c
          (max); hexmesh's own −2D differs by ≤ 0.028;
        - peak centreline 1.696 u_c, against the waveform's 1.663;
        - the paper's own text has the minimum below 0.3 u_c, against
          eq. 2.1's 0.337;
        - the database files' phases, recovered from their flow rates,
          are up to 0.04 T off the nominal T1…T6.

        So downstream profiles are compared, not gated (task 0068's
        design answer).
 `simpleFoam` / SIMPLEC plateau and
    leave the converged state.  Transient `pimpleFoam` reaches steady
    in 10–20 time units.  The coarsest hexmesh level (`n_arc` 6,
    15 k cells) has no steady axisymmetric state: the jet drifts off
    axis, a resolution artefact.  The medium level (123 k cells) gives
    reattachment 11.12 D (+0.9 %).
- The [Purdue CFD Lab database](https://engineering.purdue.edu/CFDLAB/DNS_stenoticflow_database/main.html)
  covers the axisymmetric and an eccentric model.
- Part 2 (JFM 582:281–318) covers pulsatile flow.
- [`griffith_and_leweke_etal_2008`] (read 2026-10-28, PDF in
  `docs/papers/`) studies a **different** geometry.  It is not the cosine:
  a blockage **semicircular in cross-section**, set by the stenosis degree
  b = 1 − (d/D)² (by area), with blockage radius r_b = (D/2)(1 − √(1 − b)).
  - **Range:** Re 50–2500, b 0.2–0.95.  Poiseuille inlet; axisymmetric
    spectral-element base flows, linear stability analysis, and dye
    experiments in water.
  - **The recirculation length L_R** (where the wall shear stress is 0)
    grows linearly with Re for every b, and collapses with
    L_R/D = C · [(1 − b/2)/(1 − b) − 1/√(1 − b)] · Re (eq. 4.3; the
    analogy is a cylinder wake).
  - **Converged values** (Table 1, polynomial order 9): L_R/D = 7.356
    (b = 0.5, Re = 2000), 18.38 (b = 0.75, Re = 800), 41.40 (b = 0.9,
    Re = 500).  These are tabulated numbers good to four digits, unlike
    Varghese's figures.
  - **For hexmesh:** a possible second laminar stenosis case.  It needs a
    semicircular profile, whose wall meets the tube at a right angle (a
    vertical tangent at the blockage ends).  A smooth R(x) sweep can't
    follow that without clustering stations at the ends; it would need a
    named `("semicircle", b)` profile with end clustering (not planned).
- Background: experiments with the same smooth cosine stenosis (Cassanova
  & Giddens 1978, cited by Griffith et al.; not checked).

**Local prior work.**  `../geometry_valve/` (a 2018 gmsh `.geo` model)
builds this profile as $R(x) = R\,[1 - \tfrac{f_0}{2}(1 + \cos(2\pi(x -
x_0)/L))]$, with $f_0 = 0.5$ (same as $s_0 = 0.25$).  But it uses
$L = D$, not $2D$.  Its old `mesh.msh`, checked 2026-10-24:
16,653 hexes, 17,856 nodes, no duplicated node positions.  It is
conformal, but only because the old `.geo` kernel merges coincident
points, which DESIGN P2 rules out for hexmesh.  Its topology keeps a
**constant-radius core square** (radius half the throat radius) and lets
only the ring follow $R(x)$.

**For hexmesh.**
- A good **first OpenFOAM validation case**: one axisymmetric fitting,
  laminar to transitional, with public high-fidelity data.  It is
  simpler than the tee benchmark (§7.2).  Natural after task 0005
  (OpenFOAM-readable output).
- It needs a varying-radius sweep (decision 0008, proposed).  The
  current `Reducer` handles only a linear $R(s)$.

### 7.4 Laminar Hagen–Poiseuille verification (task 0020)

Measured 2026-10-26: hexmesh `82147f4`, gmsh 4.12.1, OpenFOAM v1912.
D = 0.02 m, Re = 100, 30 D long, Δp measured from 15 D to 25 D.  Three
levels: `n_arc` 6/12/24, `n_radial` 3/6/12, 48/96/192 axial cells (5 184 /
41 472 / 331 776 cells).  Full tables: `validation/poiseuille/RESULTS.md`.

**Finding 1: plate-filled straight walls are not exact.**
- Δp error stuck at **+2.59 / +2.63 / +2.60 %**: it doesn't converge.
- Cause: a multi-layer `Straight` slab has OCC plate side surfaces, and
  gmsh puts the interior nodes on them.
  - Single-layer pipe: up to **1.08 % of R** inside the circle.
  - Two-layer pipe, 16 layers (design session check): −0.15 % to
    +0.69 % of R, on the outer wall and on the fluid/steel interface
    alike, the same at `n_arc` 6 and 24.
- The sagged cross-section's area predicts the measured Δp within 0.1 %
  (Δp ∝ 1/A² at fixed Q).
- Ruled side surfaces (`addBSplineFilling(type="Stretch")`) put the
  nodes on the cylinder to 4e-16 R.  Decision 0015 makes them the rule
  (DESIGN §6).

**Finding 2: with exact walls, the remaining error is two errors of
opposite sign.**  Diagnostic run, ruled walls patched in:

| Level | Δp error | inlet-flow deficit | polygon area deficit | Δp geometric part | remainder |
|---|---|---|---|---|---|
| coarse | +0.451 % | 1.138 % | 1.138 % | +1.151 % | −0.692 % |
| medium | +0.207 % | 0.285 % | 0.285 % | +0.286 % | −0.079 % |
| fine | +0.104 % | 0.071 % | 0.071 % | +0.071 % | +0.033 % |

- The mesh's cross-section is the inscribed $N$-gon, $N = 4\,$`n_arc`, with
  area deficit $1 - \frac{N}{2\pi}\sin\frac{2\pi}{N} \approx
  \frac{(2\pi/N)^2}{6}$.  The measured inlet-flow deficit (uniform
  inlet U) equals it to four digits.  Every finite-volume mesh with flat
  faces between wall nodes has this second-order error.
- At fixed inlet velocity, Δp ∝ 1/A, which gives the "geometric part"
  column.  The remainder is the discretisation error; it shrinks fast
  and changes sign between medium and fine.
- So the order from |e| against the circle (1.12, 0.99) means nothing.
  Richardson extrapolation of the three levels
  [`celik_and_ghia_etal_2008`]:

  | Quantity | observed order | extrapolated error |
  |---|---|---|
  | Δp | 1.25 | +0.030 % |
  | u_max (fitted centreline) | 1.91 | −0.007 % |

- Both converge to the exact solution.  u_max, which no competing
  geometric error affects, converges at about second order.

**Mesh metrics.**  min scaled Jacobian 0.79 / 0.75 / 0.73.  Max
non-orthogonality 23 / 33 / 38°, max skewness 0.43 / 0.48 / 0.51.  At an
inner-square corner of the O-H section the angles are 90° / 135° / 135°,
and refinement resolves that kink more sharply.  The maxima are expected
to level off near the kink's limit (about 45° non-orthogonality); not
yet measured.  If they don't, inner-square sizing (`OH_RATIO` = 0.6) and
bulged inner-square sides are the levers.

**For hexmesh.**
- Judge verification cases by signed errors against a reference for the
  meshed geometry, plus Richardson extrapolation (decision 0015).
- A uniform inlet into a polygonal section delivers less flow than
  Ū·πR².  Compare against the flow actually delivered.

### 7.5 Analytic validation cases: planned and tasked

Exact solutions that each test a specific part of hexmesh.  Judged by
signed errors and Richardson extrapolation (decision 0015,
[`celik_and_ghia_etal_2008`]); post-processing in Python, since function
objects abort on the local OpenFOAM build (`docs/integrations/openfoam.md`).

| Case | Exact result | Tests in hexmesh | Status |
|---|---|---|---|
| Hagen–Poiseuille | $\Delta p = 32\nu\bar U L/D^2$, $u_\max = 2\bar U$ | straight pipe, O-H core | task 0020 (§7.4) |
| Rod with uniform heat generation | $T = T_w + q'''(R^2 - r^2)/4k$ | O-H core, pure diffusion (no p–U coupling) | task 0033 |
| Heated rod with cladding (solids) | series resistances $\sum \ln(r_{i+1}/r_i)/2\pi k_i$, log profiles | layer stack, interfaces, `mappedWall` coupling | task 0034 |
| Heated multi-layer pipe, laminar | $dT_b/dx = q'/\dot m c_p$; Nu = 48/11 (uniform flux); log profiles | full CHT | task 0035 |
| Smooth cosine constriction | DNS data (§7.3) | profiled reducer | task 0032 (Re 500; Re 750 and 1000 as a follow-up step) |
| Pulsatile flow through the cosine stenosis, mean Re 600 (centreline-velocity Re) | Purdue DNS, velocity at 6 phases; inlet from [`varghese_and_frankel_etal_2007b`] (§7.3) | first time-dependent validation; vascular direction (decision 0018) | task 0068 (after 0067 and 0032) |
| Eccentric stenosis, steady (Re 1000, transitional) and pulsatile | Purdue DNS: mean, RMS, TKE in two planes (§7.3) | off-centre cores (decision 0021, stage 3); transitional flow | future: needs eccentric outlines and transition-resolving runs |
| Fully developed turbulent pipe | friction factor [`mckeon_and_zagarola_etal_2005`]; DNS profiles [`el_khoury_and_schlatter_etal_2013`] (Re_τ 180–1000) | wall grading for RANS (y⁺), k-ω SST | task 0049 |
| Turbulent 90° bend | hot-wire profiles, Re 6 × 10⁴ [`sudo_and_sumida_etal_1998`] | `Bend` in turbulent flow; basis for loss-coefficient studies | task 0050 |
| Uniform wall temperature | Nu = 3.66 | as 0035, wall BC variant | planned |
| Graetz problem | series solution for local Nu(x) | axial resolution and grading near an inlet | planned |
| Annular Poiseuille (solid core, fluid shell) | $u = \frac{G}{4\mu}\left[R_2^2 - r^2 + (R_2^2 - R_1^2)\frac{\ln(r/R_2)}{\ln(R_1/R_2)}\right]$ | a fluid region in a shell layer | planned |
| Taylor–Couette | $u_\theta = Ar + B/r$ | circumferential resolution in shells | planned |
| Rectangular duct | Fourier series; $f\,Re \approx 56.9$ for a square ($D_h$) | rectangular sections (task 0028) | task 0071 |
| Manufactured solutions, conduction, on every fitting | exact by construction (§7.9) | every feature's mesh, incl. projection and stack changes | task 0074 |
| Laminar helical pipe | De Amicis et al. 2014; Manlapaz & Churchill 1980 (§7.9) | `SplinePipe` | task 0075 |
| FDA benchmark nozzle | three-laboratory PIV (Hariharan et al. 2011; §7.9) | flow restrictions (decision 0021 stage 1), stack changes | planned, after stage 1 |
| Symmetric bifurcation (Zhao & Lieber 1994) | LDA, Re 518–2089 (§7.9) | `Wye` with unequal daughters | planned, after the wye redesign |
| Taylor bubble, stagnant liquid (VOF) | Nogueira et al. 2006, Table 1 (UB, δ; the 2004 conference paper has the same values); Viana et al. 2003 correlation (§7.10) | straight pipe, closed end; interface on an O-H mesh | task 0079 |
| Vertical bubbly pipe (Euler–Euler) | Hibiki et al. 2001; HZDR MT-Loop (§7.10) | straight pipe; tests closures more than the mesh | planned, later |
| Gas–liquid phase split at a tee | Conte 2000 and others (§7.10) | `Tee` | planned, later |
| Laminar 90° square bend, Re 790 | LDA profiles (Taylor, Whitelaw & Yianneskis 1982; §7.8) | duct bends | task 0072 |
| Circle-to-rectangle transition duct (turbulent) | Davis & Gessner 1992 (§7.8) | `Transition` | planned, after 0049 |
| Square-duct turbulence | KIT DNS (Pinelli et al. 2010; §7.8) | straight ducts; tests the turbulence model | planned, later |
| Dean flow, weak curvature | Dean's perturbation for the flow reduction at small Dean number (check coefficients against the source) | `Bend` | planned |
| Womersley flow | Bessel-function velocity profile | transient runs, the time-varying inlet; vascular direction (decision 0018) | task 0067 |
| Fusiform aneurysm (symmetric bulge) | in-vitro PIV wall shear stress for growing symmetric AAA models [`salsac_and_sparks_etal_2006`] (pulsatile; open access via UCL Discovery) | cosine profile with s0 < 0 (task 0055); vascular direction (decision 0018) | planned, after 0055 |

Order: 0033 → 0034 → 0035 (each reuses the previous one's setup).  The
planned cases get tasks when their fitting exists or the area is in
focus.

### 7.6 Heated rod: convergence order of the O-H section (task 0033)

Measured 2026-10-27: hexmesh `d71d0d8`, gmsh 4.12.1, OpenFOAM v1912.
Steady conduction with uniform generation, $T = T_w + q'''(R^2 -
r^2)/4k$; the same Poisson problem as Poiseuille, without p–U coupling.
Two series (uniform, wall-graded), `n_arc`/`n_radial` 6/3 → 48/24.  Full
tables: `validation/heated_rod/RESULTS.md`.

| Series | L2 order per refinement | ΔT₀ order | extrapolated ΔT₀ − exact | GCI fine |
|---|---|---|---|---|
| uniform | 1.77, 1.57, 1.34 | 1.58, 1.38, 1.22 | −0.020 % | 0.070 % |
| graded | 1.70, 1.61, 1.31 | 1.62, 1.45, 1.25 | −0.026 % | 0.075 % |

- Values converge to the exact solution; the **order falls** with
  refinement instead of approaching 2.
- Slowest in the **core square** (order 1.23 at k = 4 → 8; ring 1.41,
  ring near the diagonals 1.73).  The error is a near-uniform negative
  bias.
- Max non-orthogonality 23.5 / 33.2 / 38.9 / 41.9°, the worst faces
  moving onto the core-square corners (r/R 0.50 → 0.59), so the §7.4
  expectation that it levels off near 45° holds; the mesh family is not
  self-similar at those corners.
- Together with Poiseuille's Δp order 1.25 (§7.4), this suggests the O-H
  family converges at about 1.3–1.5 for `Gauss linear corrected`
  (correlation, cause unproven).

**For hexmesh.**  Order reported, not gated, on O-H sections; GCI with
the observed order (decision 0015, amended).  Whether the order levels
off: the k = 16 level (task 0033).  Corner-free control and a
self-similar core square: decision 0022 (proposed).

### 7.7 Build time (task 0036)

Measured 2026-10-27 on an idle machine (`benchmarks/build_time.py`,
serpentine of `Straight` + `Bend(180)` pairs, `n_arc` 4, one layer).

| volumes | cells | `synchronize` calls before → after | total s before → after | speed-up |
|---|---|---|---|---|
| 70 | 1 280 | 136 → 4 | 3.28 → 1.27 | 2.6× |
| 280 | 5 120 | 520 → 4 | 29.4 → 4.79 | 6.1× |
| 1 050 | 19 200 | 1 928 → 4 | 340.0 → 19.8 | 17.2× |
| 2 100 | 38 400 | — → 4 | — → 50.0 | — |

- Growth exponent of total time vs volumes: 1.73 before, **1.03** after
  (70–1050 volumes); 1.07 including 2100.
- `synchronize` is now called 4 times per assembly, 0 per fitting;
  hexmesh records the end points and kinds of the curves it creates
  instead of reading the model back.
- Remaining super-linear term: `occ.remove` of construction points,
  whose cost per point grows with the model (19.7 s for 2900 points at
  2100 volumes).
- B-spline "Stretch" side faces cost 1.6 ms against 6.4 ms for a plate
  filling, with identical meshes on one-layer slabs.
- `pipe_rack`: 61.7 s → 6.2 s.  Test suite: 687 s → 328 s.
- Facts about OCC/gmsh synchronization: `docs/integrations/gmsh.md`.

---

### 7.8 Duct validation references (surveyed 2026-10-30, design session)

For hexmesh's rectangular sections (task 0028), duct bends,
circle ↔ rectangle transitions (task 0029) and duct taps (task 0070).
Category labels as decision 0012's amendment (V1 exact, V2
high-fidelity simulation, V3 experiment, V4 correlation).

- **V1: fully developed laminar flow in a rectangular duct.**  The
  Poisson problem for the axial velocity in a rectangle has an exact
  Fourier series.  Shah & London (1978) compile f·Re and Nu against
  aspect ratio; f·Re ≈ 56.9 for a square on the hydraulic diameter.  The
  polynomial fits quoted in handbooks are fits; compute the series
  ourselves (task 0071).
- **V3: laminar and turbulent flow in a 90° square bend.**
  - **Source:** Taylor, Whitelaw & Yianneskis, *J. Fluids Eng.* 1982,
    and NASA contractor report (NTRS 19820016574).  Imperial College
    water tunnel.
  - **Geometry:** hydraulic diameter 40 mm, mean bend radius 92 mm
    (R/D_h ≈ 2.3), thin inlet boundary layers after a straight section.
  - **Data:** laser-Doppler profiles at **Re 790 (laminar)** and 40 000
    (turbulent), through and after the bend.
  - **Companions:** an S-duct (two 22.5° sectors), and a laminar
    strongly curved square duct (Humphrey, Taylor & Whitelaw, *JFM*
    1977).
  - **Note:** later CFD agreed qualitatively, less well at 60° and 77.5°
    (secondary sources).  Task 0072 uses the laminar case.
- **V3: circle-to-rectangle transition duct.**
  - **Source:** Davis & Gessner (NASA TM 105210, 1991; *AIAA J.* 30,
    1992).
  - **Geometry and flow:** superellipse cross-sections, length 4.5 D,
    equal inlet and outlet areas, turbulent, Re 3.9 × 10⁵.
  - **Data:** static pressures, mean velocities and all six Reynolds
    stresses.
  - **Note:** the authors caution against standard wall functions.  A
    second-moment closure study matched the mean flow but not the
    downstream decay of the stresses.
  - Planned after the turbulent pipe (task 0049).
- **V2: turbulent square-duct DNS.**
  - **Source:** Pinelli, Uhlmann, Sekimoto & Kawahara, *JFM* 644, 2010;
    Uhlmann et al., *JFM* 588, 2007.
  - **Data:** KIT, `https://www.iwu.kit.edu/nfm/dns_data/duct/`:
    statistics binaries over a range of low bulk Reynolds numbers, a
    data sheet, friction factors.  No licence statement, so download at
    run time.
  - **Caution:** the secondary flows of the second kind are missed by
    linear eddy-viscosity RANS (k-ω SST included), so this tests the
    turbulence model more than the mesh.  A reference for later.
  - Rectangular-duct DNS by Orlandi & Pirozzoli (*J. Turbul.* 2020;
    arXiv 1907.07987) has no data release found.
- **V3/V4: duct T-junction loss coefficients.**  An Ohio State thesis
  (Christian) measured junctions with square, rectangular and oval side
  branches at several area and aspect ratios.  Its snippets say the
  losses are independent of Reynolds number and depend little on the
  branch shape.  Read before use; a comparison for duct taps (task
  0070), not a gate.  Handbook coefficients (ASHRAE Duct Fitting
  Database, Idelchik) are commercial or book-only: V4 comparisons.

**The laminar square-duct bend, measured** (task 0072, done
2026-11-06, `6f836a7`; Taylor, Whitelaw & Yianneskis, Re 790,
[`taylor_and_whitelaw_etal_1981`]):
- **Inlet:** a plug whose development length (12.6 D_h) is fitted to the
  X_H = −0.50 profile alone; that station is the calibration, not
  gated.  The rig's own 7.5 D_h plug is too flat: the measured inflow is
  more developed.  As a sensitivity run it fails in part (θ = 60° peak U
  not converging; the peak position missed at X_H −0.50 / −0.25 and
  77.5°).
- **Gated, all passing:** the peak U converges (order 3.84, GCI 0.05 % at
  θ = 60°; order 5.25, GCI 0.01 % at 77.5°), and the peak's gapwise
  position matches at the six stations from X_H = −0.25 on
  (0.5 → 0.3 → 0.1: the outward shift).
- **Reported:** the RMS against the measurement (V_c), k = 1 / 2 / 3.  It
  misses 5 % at five of seven stations; the upstream mismatch (0.047)
  is its floor.

  | station | RMS k = 1 / 2 / 3 | peak g |
  |---|---|---|
  | X_H = −0.50 | 0.081 / 0.048 / 0.047 | 0.5 |
  | X_H = −0.25 | 0.114 / 0.082 / 0.076 | 0.5 |
  | θ = 30° | 0.098 / 0.050 / 0.048 | 0.5 |
  | θ = 60° | 0.084 / 0.077 / 0.093 | 0.3 |
  | θ = 77.5° | 0.168 / 0.109 / 0.098 | 0.1 |
  | X_H = +0.25 | 0.203 / 0.114 / 0.082 | 0.1 |
  | X_H = +0.40 | 0.197 / 0.109 / 0.081 | 0.1 |

- **Mesh:** the H section, 12 / 24 / 36 cells per side, 23k / 184k /
  622k cells, non-orthogonality ≤ 1°.  About 15 min on 4 MPI processes
  for the inlet match and all three levels.
- **First data for the fittings' axial limit** (task 0098 Q7,
  `MAX_AXIAL_ASPECT_FITTING`): this case's bend cells can be read
  against it.

### 7.9 Validation candidates for uncovered features (surveyed 2026-10-30, design session)

Task 0073's coverage matrix shows eight features with no validation
case: `miter`, `spline`, `transition`, `tee`, `duct-tap`, `wye`,
`stack-changes`, `projection`.  Candidates, by feature (categories as
decision 0012):

| Feature | Candidate | Cat. | Fit and caveats |
|---|---|---|---|
| **all features, incl. `projection`, `stack-changes`** | **method of manufactured solutions (MMS)** for conduction (and later flow) on each fitting's mesh: choose a smooth T(x), add the source −k∇²T, impose T on the boundaries, measure the error and its order | V1 | Verifies the discretisation on junction, miter, spline and projected meshes, which no single physical case does.  Needs a spatially varying source: `codedFvOption` must compile in the v2406 container (check), or a field-based source.  Recommended as the backbone of feature verification. |
| **`stack-changes`** (as flow geometry), flow restrictions (decision 0021) | **FDA benchmark nozzle**: 12 mm pipe, sudden contraction to a 4 mm, 40 mm throat, 10° conical diffuser; PIV at three laboratories; throat Re 500–6500 (Hariharan et al., *J. Biomech. Eng.* 133, 2011); a 28-simulation CFD round-robin (Stewart et al.); data free at fdacfd.nci.nih.gov | V3 | Laminar at Re_throat 500 (inter-lab ±10 %).  The sudden contraction is a ring layer stopping (decision 0021, stage 1) and the diffuser a profiled reducer.  Needs stage 1 (layer name vs material split).  Best single target for restrictions. |
| **`wye`** | **Zhao & Lieber 1994**: steady inspiratory and expiratory flow in a symmetric 70° bifurcation, two-component LDA, Re 518–2089 (*J. Biomech. Eng.* 116); later called the experimental benchmark | V3 | **Area-preserving daughters** (smaller than the parent), so it needs unequal-radius daughters: a scope item for the wye-layout redesign (decision 0029 item 5 / 0031's amendment). |
| **`tee`** (reduced branch) | Dividing- and combining-flow loss coefficients by area ratio (Miller; the BHRA data; Gardel); the Vattenfall T-junction (OECD/NEA, r/R ≈ 0.71, thermal mixing, LDV; LES needed) | V4; V3 later | RANS comparisons after 0049/0050.  Vattenfall needs LES: future.  The equal-diameter Štigler tee (§7.2) needs the wye family (decision 0031's amendment). |
| **`duct-tap`** | Ohio State thesis (Christian): loss coefficients of T-junctions with square, rectangular and oval side branches (§7.8); ASHRAE Duct Fitting Database | V3 / V4 | Read the thesis; comparisons, not gates. |
| **`spline`** | **Laminar helical pipes**: De Amicis et al. (2014) [`deamicis_and_cammi_etal_2014`], measured friction factors; Germano (torsion) theory | V3 / V4 | A `SplinePipe` through helix points approximates the helix.  Tasked as 0075; the paper's facts are below the table. |
| **`miter`** | No velocity dataset found for mitred *pipe* bends; loss coefficients by number of cuts and angle in Idelchik and Miller | V4 | Comparison only; low priority. |
| **`transition`** | Davis & Gessner circle-to-rectangle duct (§7.8) | V3 | Planned, after 0049. |
| **`bend`** (pipe, laminar) | Dean flow in a torus at weak curvature (§7.5, planned) | V1 | A `Bend` is an exact torus section; complements Sudo (0050, turbulent). |

**The helical-pipe reference** (task 0075, read 2026-11-06)
[`deamicis_and_cammi_etal_2014`]:
- **The SIET coil** (its Table 2): d = 12.53 mm, helix diameter 1 m,
  pitch 0.8 m per turn, 32 m of tube (about 10 turns).  κa = 0.0118,
  τa = 3.00e-3, λ = τ/κ = 0.255.  Water, single phase.  The other coils
  (Table 6) are Cioncolini & Santini's (2006).
- **Laminar range:** Re ≈ 1750 to the transition at Re ≈ 3200, so
  De ≈ 200–360.
- **The measured f isn't tabulated**: only Figs. 3, 4 and 12, with error
  bars of about ±10–15 % at the lowest Re and about 5 % scatter about
  the correlations.
- **Correlations against the data** (Table 3, Re ≤ 3200, RMS): Hasson
  3.40 %, Prandtl 3.57 %, White 3.70 %, Ito 4.14 % (named best overall),
  Mori & Nakayama 4.88 %, Barua 6.56 %, Srinivasan 9.53 %.  The CFD
  (Table 7): OpenFOAM 2.56 % RMS on SIET, and about 5 % maximum for
  every code.
- **hexmesh's spline** through the helix (hexmesh's `_cubic_spline`,
  clamped ends): the maximum deviation falls as h⁴, from 8.8e-2 d at 8
  points per turn to 3.4e-4 d at 32 and 6.7e-5 d at 48.  It is largest
  at the clamped ends.  The faceted centreline then sags s²κ/8 between
  stations (2.9e-3 d at s = 1 d), which is axial discretisation.
- **Gate** (decision, task 0075 Q2): f within 5 % of Ito at Re 1800,
  2400 and 3000; the digitised points reported.
- **Result** (task 0075, accepted 2026-11-18; v2406, `simpleFoam`,
  n_arc 12, 16, 24; the n_arc 24 levels mapped from n_arc 16):

  | Re | f, n_arc 24 | vs Ito | order | GCI |
  |---|---|---|---|---|
  | 1800 | 0.06633 | −0.27 % | 1.93 | 0.55 % |
  | 2400 | 0.05557 | +0.26 % | 1.90 | 0.95 % |
  | 3000 | 0.04856 | +0.53 % | 1.84 | 1.44 % |

  - The order of about 1.9 is close to second order, so the meshes
    converge as designed.  The n_arc 8 levels were too coarse at these
    Dean numbers (order 0.04 at Re 2400, diverging at 3000) and stay
    outside the series.
  - The error against Ito grows with Re, and it lies inside Ito's own
    4.1 % RMS against the data.  The digitised measured points lie 3.7 %
    below Ito on average.
  - The spline is 3.4e-4 d from the helix at 32 points per turn: well
    under the gate of 0.1 % of d.
  - The Re 3000 n_arc 24 level was a volunteer run on Windows (task
    0173).  Its re-solved n_arc 16 source matched the stored Linux value
    to 1e-9.

**Priorities** (design's view):
1. **MMS conduction harness** (V1, every feature);
2. **laminar helical pipe** (V3, spline; runs now);
3. **FDA nozzle** (V3, restrictions and stack changes; after decision
   0021 stage 1);
4. **Zhao & Lieber** (V3, wye; after the redesign adds unequal
   daughters);
5. **tee and duct-tap loss coefficients** (V4, after the RANS cases).

### 7.10 Multiphase validation references (surveyed 2026-11-01, design session)

**Order:**
1. **Interface-resolving (VOF), no closures:** tests the mesh.  First.
2. **Euler–Euler bubbly flow:** tests drag, lift and wall-lubrication
   closures more than the mesh, as RANS does for secondary flows (§7.8).
3. **Junction and bend phase split:** regime-dependent.  Last.

No open, downloadable pipe dataset was found.  The data below are
tables or figures in papers.

**1. A Taylor bubble rising in stagnant liquid** (a long gas bubble in a
closed vertical tube; `interFoam`).

- **Rise velocity, V4:** [`viana_and_pardo_etal_2003`] (*JFM* 494; PDF
  in `docs/papers/`).
  - 262 experiments, viscosities 1–3900 mPa s.
  - Variables: Fr = U/√(gD); buoyancy Reynolds number
    R = √(D³g(ρl−ρg)ρl)/μ; Eo = ρl g D²/σ.
  - **The correlation:**

    $$\mathrm{Fr} = \frac{A}{\left(1 + (R/B)^C\right)^{G}}, \qquad
    G = m/C,$$

    each of A, B, C being $L[\mathrm{Eo}; \cdot] = a/(1 + (\mathrm{Eo}/b)^c)^d$, with:
    - A: (0.34, 14.793, −3.06, 0.58);
    - B: (31.08, 29.868, −1.96, −0.49);
    - C: (−1.45, 24.867, −9.93, −0.094);
    - m = −1.0295.
  - **Limits:** for R > 200, Fr = 0.34/(1 + 3805/Eo^3.06)^0.58.  Above
    Eo ≈ 40, surface tension doesn't matter.
  - **Accuracy:** most data within 10 %, all within 20 %.
  - **Classical inviscid values:** Fr = 0.351 (Dumitrescu 1943) and
    0.328 [`davies_and_taylor_1950`].
  - **Model:** an ellipsoidal-cap model reproduces the rise velocity
    [`funada_and_joseph_etal_2005`] (PDF).
- **Rise velocity and film thickness, V3:**
  [`nogueira_and_riethmuller_etal_2004`] (ENCIT 2004; PDF).
  - 32 mm acrylic column, 6 m tall; aqueous glycerol.
  - Rise velocity UB timed by two photocells 0.25 m apart.
  - PIV plus pulsed shadowgraphy of the nose; the film thickness δ
    measured.
  - **Table 1, stagnant cases** (ρ in kg/m³; R and Fr computed here;
    Viana evaluated at σ = 0.065 N/m, which hardly matters at Eo ≈ 155–195):

  | μ (Pa s) | ρ | UB (m/s) | δ (mm) | δ/D | R | Fr measured | Fr Viana | Viana − measured |
  |---|---|---|---|---|---|---|---|---|
  | 1.500 | 1262.0 | 0.120 | 5.14 | 0.161 | 15 | 0.214 | 0.129 | −40 % |
  | 0.200 | 1232.8 | 0.188 | 3.84 | 0.120 | 111 | 0.336 | 0.306 | −9 % |
  | 0.109 | 1221.8 | 0.197 | 3.27 | 0.102 | 201 | 0.352 | 0.324 | −8 % |
  | 0.043 | 1199.9 | 0.197 | 2.40 | 0.075 | 500 | 0.352 | 0.336 | −5 % |
  | 0.014 | 1169.9 | 0.197 | 1.84 | 0.058 | 1500 | 0.352 | 0.339 | −4 % |
  | 0.001 | 1000.0 | 0.197 | 1.17 | 0.037 | 17 900 | 0.352 | 0.340 | −3 % |

  - **The two references disagree at 1.5 Pa s by 40 %**, far outside
    Viana's stated scatter.  Unresolved: check Viana's data near
    R ≈ 15, Eo ≈ 200, and Nogueira's viscosity.
  - In the inertial range they agree within 3–9 %, Viana lower.
  - Four stagnant cases give UB = 0.197 m/s (Fr 0.352), Dumitrescu's
    value.  They are measured, not assumed.
  - The co-current cases test UB = c·UL + Fr√(gD) with c ≈ 2.0
    (laminar).
- **Local field, V3:** [`bugg_and_saad_2002`] (*IJMF* 28; paywalled).
  - PIV ahead of the bubble, in the falling film and in the wake; olive
    oil, Eo 100, Mo 0.015, Re 27.
  - The bubble shape was traced by hand from the PIV images, so the
    near-interface velocities and the shape are uncertain (as Nogueira
    et al. note).
  - Figures only: digitise if used.
- **Turbulent counterpart (later):** van Hout et al. 2002, in water at
  Re ≈ 4350.

**2. Vertical bubbly pipe flow, Euler–Euler** (later).
- [`hibiki_and_ishii_etal_2001`] (*IJHMT* 44; paywalled): air–water,
  50.8 mm, upflow; void fraction, interfacial area, bubble size and
  liquid velocity at 15 radial positions on 3 axial stations.
- HZDR MT-Loop and TOPFLOW (wire-mesh sensors, 50 and 200 mm): the
  basis of HZDR's baseline closures.  The RODARE record 2578 is
  restricted: ask HZDR.

**3. Tees and bends** (later).
- **Tee phase split:** Conte (PhD, Nottingham 2000; core.ac.uk blocked
  the download); an inclined air–water tee with PIV (Loureiro, UFRJ
  2019; the link now returns an HTML page); a UTP CFD study validated
  on Wren's data.
- **90° bend:** an IAEA gamma-CT study (Euler–Euler with k-ε); an RMIT
  thesis (150 mm vertical-to-horizontal bend, tomography).  The Zakho
  bend record on Zenodo (3510163) holds only the paper, no data.

### 7.11 Rectangular duct: the O-H face against a Cartesian grid (task 0071)

Measured 2026-11-02 (design session): hexmesh `8b0dc98` plus the
uncommitted task 0071 driver, gmsh 4.12.1, OpenFOAM v2406 (Docker).
Fully developed laminar flow, Re 100 on D_h, exact inlet profile;
`n_height` 6 · k, `n_width` = `n_height` · a/b, `n_radial` 3 · k, k = 1, 2, 4.

**OpenFOAM, the O-H section (signed f·Re error against Shah & London):**

| a/b | k = 1 | k = 2 | k = 4 | three-level order |
|---|---|---|---|---|
| 1 | +2.65 % | +1.97 % | **+1.16 %** | undefined: differences grow (0.39, 0.46) |
| 2 | +0.45 % | +0.70 % | +0.48 % | undefined: non-monotone |
| 4 | −0.66 % | +0.08 % | +0.15 % | sign change |

- Max non-orthogonality 39.8° / 42.5° / 43.8° (square): it doesn't fall
  with refinement.  Min scaled Jacobian 0.707 at every level (the 45°
  corner cells).
- The square fails task 0071's fine-level gate (< 1 %), and Richardson
  extrapolation (decision 0015) has no asymptotic range to work with.

**OpenFOAM Cartesian control** (task 0071, accepted 2026-11-02; a
four-block `blockMesh` with square cells, about the O-H's cells per
section: 100 / 162 / 324 against 108 / 180 / 324 at k = 1; the same
axial cells):

| a/b | control, k = 1 / 2 / 4 | p | extrapolated − exact | O-H ÷ control at k = 4 |
|---|---|---|---|---|
| 1 | −3.92 / −1.02 / −0.26 % | 1.93 | +0.011 % | 4.50 |
| 2 | −3.09 / −0.80 / −0.20 % | 1.94 | +0.008 % | 2.36 |
| 4 | −2.65 / −0.68 / −0.17 % | 1.95 | +0.006 % | 0.85 |

- The control converges at second order in 3-D as in the 2-D model, so
  the case setup is verified and the O-H behaviour is the section's.
- **u_c:**
  - Control: order 1.90–1.91.  Extrapolated +0.080 / +0.096 /
    +0.083 %, just inside the 0.1 % gate.  Almost all of it is the
    centre fit's own bias (+0.06–0.09 % when applied to the exact
    field); net of it, +0.012 / +0.006 / +0.003 %.  Gated net since
    task 0089 (decision 0015 amendment 3; §7.12).
  - O-H: oscillatory at every ratio, and 3–9× the control's error at
    k = 4.
- **Max field error at k = 4:** O-H 1.0–1.2 % of u_c, control
  0.10–0.18 %.
- At coarse levels the O-H looks better than the control: its corner
  error has the opposite sign and cancels part of the discretisation
  error.  That's luck, not accuracy; it doesn't survive refinement.
- **Cost:** the finest levels (415 k cells) took 28 min (O-H) and 18 min
  (control), serial.

**Controlled comparison (2-D).**  The fully developed problem is the
2-D Poisson problem ∇²u = −G/ν with u = 0 on the walls.  A Python
finite-volume solver with OpenFOAM's `Gauss linear corrected` Laplacian
(over-relaxed, explicit non-orthogonal correction iterated to
convergence, boundary `nonOrthDeltaCoeffs`) was run on the O-H face
(`build_oh_rect`'s geometry: uniform ring, `OH_RATIO` 0.6) and on a
uniform Cartesian grid with the same cell count.  It reproduces
checkMesh's non-orthogonality exactly (39.8°, 42.5°, 43.8°) and
OpenFOAM's f·Re errors in sign and trend (+2.2 / +1.8 / +1.1 % against
+2.65 / +1.97 / +1.16 %); the 3-D runs add p–U coupling.

Square, f·Re error and observed order per refinement:

| cells | O-H | p | Cartesian | p |
|---|---|---|---|---|
| ~110 | +2.23 % | | −3.65 % | |
| ~440 | +1.77 % | 0.33 | −0.86 % | 2.08 |
| ~1 750 | +1.06 % | 0.74 | −0.22 % | 1.99 |
| ~6 900 | +0.58 % | 0.88 | −0.06 % | 1.96 |
| ~27 600 | +0.30 % | 0.94 | −0.014 % | 2.00 |

- a/b = 2 and 4: the O-H errors are smaller when coarse (cancellation:
  +0.19 %, −0.78 %) but change direction under refinement (p = −1.5,
  −2.3, as OpenFOAM shows); Cartesian p = 2.00 at every ratio.
- `OH_RATIO` 0.4 / 0.6 / 0.8: order 0.50 → 0.92 / 0.33 → 0.88 / erratic
  (4.0, −0.5, 0.2).  The inner-square size doesn't fix it.
- Cost: the Cartesian grid at ~1 750 cells is more accurate than the
  O-H face at ~27 600 (16× the section cells; more in 3-D).

**Why.**  The O-H face on a rectangle has 8 irregular vertices (4
interior, valence 3; 4 wall corners split 45/45) that a rectangle
doesn't need.  The faces along the corner diagonals stay ~45°
non-orthogonal at every level, so the corrected scheme's error there is
not second order.  This is decision 0022's option B (a corner-free
control) obtained for free: same solver, same cell count, the only
difference is the corners, and the order goes from ≈ 0.3–0.9 to 2.  It
supports, for rectangles, the corner explanation that decision 0022
left as a correlation for circles.  It does not prove that the circle's
order 1.25–1.5 has the same cause (the circle's corners are 135°
kinks, not 45° diagonals).

**The O-H face is a pillowed Cartesian face.**  Pillowing an nx × ny
grid along its whole boundary inserts one ring of cells with a diagonal
edge at each corner: exactly the 5-patch O-H face with `n_width` = nx,
`n_height` = ny, `n_radial` = 1.  So H ↔ O-H is a class-1 change (§9.6): the
O-H face has `n_radial` closed chords (the ring) on top of the H face's
open ones.  In 3-D the ring's tube sheets end in the switch fitting,
capped (a cup open toward the O-H side) or turned out to the wall.

**Turned out is impossible on a flat wall** (task 0085's question;
design session, 2026-11-04; decision 0036 amendment).
- Call a wall edge regular when two hexes meet at it.  On a flat wall
  with only regular edges, two neighbouring wall hexes share a face
  normal to the wall.  That face's two wall-normal edges are wall-normal
  edges of both hexes, so both hexes lie in the same wall-normal sheet.
- By induction, all hexes along one flat side are in one wall-normal
  sheet.
- On the O-H side that sheet is the outer ring, so the outer ring stays
  the wall layer through the whole switch.
- A ring sheet can leave the wall only at an irregular wall edge: three
  hexes (60° wedges against the wall) or one (a 180° angle).
- Task 0069's dome is not a counterexample: its sheets end on the edge
  of the hole, a real wall feature.
- What remains:
  - **capped:** the outer ring stays the wall layer to the H port and
    closes as a cup through a frustum end block;
  - **hybrid** (`n_radial` ≥ 2): inner sheets cross the outer one and end
    crosswise on the wall, which is valid; the outer sheet is capped.
- Corollary: any fitting that changes which sheet lies along a flat wall
  needs irregular wall edges.  The O-H ↔ H change can sit only at a
  wall feature (a junction's hole edge), or be capped away from the
  wall.

**The capped switch, measured** (task 0085, `07c38de`, 2026-11-04).
- **Construction: 6 blocks.**
  - A core: the O-H face's centre rectangle, extruded to a level C at
    L − t, where t is the ring thickness.
  - A cap: a frustum from C to the whole H face, `n_radial` cells along the
    axis.  All `n_radial` ring sheets close in it: its axial cell layers are
    the sheets.
  - Four side blocks: the ring patches, running along the wall to the H
    port and closed by the slants from C.
  - Cells: `nw·nh·(n + n_radial) + 2(nw + nh)·n_radial·n`.
- **Quality depends on the slant alone.**  Three slants meet at each
  corner of C, as at a cube O-grid's corner.  At 45° the corner's min SJ
  is 1/√3 = 0.577, whatever a/b, `n_radial` or the length.

  | d / t (cap depth / ring thickness) | slant | min SJ | max non-orth |
  |---|---|---|---|
  | 0.5 | 63.4° | 0.333 | 68.0° |
  | 0.75 | 53.1° | 0.469 | 58.8° |
  | **1** | **45°** | **0.577** | **51.1°** |
  | 1.5 | 33.7° | 0.485 | 55.4–57.2° |
  | 2 | 26.6° | 0.408 | 60.4–63.2° |
  | 3 | 18.4° | 0.302 | 69.4–70.7° |

  (a/b 2, `n_radial` 3, graded ring and H end.)  Over a/b 1 / 2 / 4 and
  `n_radial` 1 / 3 / 6 at d = t, min SJ is 0.577 everywhere and max non-orth
  is 39–52°.  Max skewness is 0.84–2.50 and grows with `n_radial` and a
  graded ring.
- **Length rule:** `L ≥ 1.25 t` (`limits.SWITCH_MIN_LENGTH`): the cap is
  d = t plus a short core.  The rule scales with the ring thickness, not
  with `n_radial` or a/b.  From 1.25 t to 5 t the quality doesn't change.
  Skewness grows 1.64 → 2.18 as the core's cells lengthen.
  - **Correction (task 0086, Question 2, 2026-11-05): this holds only
    for a uniform H face.**  0085's graded rows were all at L = 3t, which
    hid the problem.
  - On a graded H face, the side blocks' wall edges go from the O-H
    face's uniform spacing to the H face's Bump over L.  The cells shear
    by about Δ/L, where Δ is the largest wall-node shift between the
    two distributions.  Δ is computable before GMSH.
  - At a/b 2, n 8, first cell 0.002, by L/t:

    | L / t | 1.25 | 1.5 | 2 | 3 | 4 |
    |---|---|---|---|---|---|
    | min SJ | 0.122 | 0.231 | 0.387 | 0.523 | 0.563 |

    Non-orthogonality reaches 79–81° at the short lengths.  The layer
    count and the ring's `radial_grading` don't matter.
  - By shear, over a/b 1 and 2, n 8 and 16, first cell 0.001–0.004:
    - Δ/L ≤ 0.4 gives min SJ ≥ 0.50;
    - 0.5–0.8 gives 0.23–0.52;
    - above 1 gives 0.10–0.24.
  - `validate()` had predicted 1/√3 from straight-edge corners, so no
    tier fired.  A graded `Switch` could mesh at SJ ~0.1 with no
    warning (since `07c38de`).
  - **The widened measurements** (task 0086, 450 meshed switches):
    - a/b 1, 2 and 4; n 8–24; first cell down to h/200; `n_radial` 2–9 and
      6; L/t 1.25–16.
    - The side shear alone does not hold min SJ ≥ 0.5.  Where 1.25 t
      sets the length, the core block is only 0.25 t long and carries
      the same change of grading.  Example: a/b 1, n 24, h/25 meshes at
      0.481 at a side shear of 0.286.
    - The core shear Δ/(L − t) separates the cases.  Side shear ≤ 0.4
      with core shear ≤ 1.0 gives min SJ ≥ 0.501 over 188 cases.
  - **The rule** (the user agreed, 2026-11-05):
    L ≥ max(1.25 t, Δ_max / `SWITCH_MAX_SHEAR`, t + Δ_max /
    `SWITCH_MAX_CORE_SHEAR`), with the constants 0.4 and 1.0.
    - The core term sets the length for 0.25 t < Δ < 0.67 t, which is 5
      of 36 cases.  The longest switch is unchanged (12 t).
    - A side-shear limit alone would have needed 0.28, making every
      graded switch 1.43× longer.
  - **The prediction:** `validate()` reports the measured bound for the
    shear used (`limits.SWITCH_SHEAR_SJ`: 0.1 → 0.577, 0.2 → 0.550, 0.3
    → 0.548, 0.35 → 0.546, 0.4 → 0.501), not 1/√3.
  - **Safety net:** `mesh()` measures the meshed min SJ and max
    non-orthogonality of `Switch`, `Transition`'s H end and taps on a
    graded H main, on task 0047's tiers.
    - Over the sweep, the SJ check fired at 0.039–0.085 (1.25 t, h/100).
    - **Non-orthogonality is the switch's own** (plain H gives 0°,
      pillowed O-H 44°).  It rises with the wall grading, the switch
      length and the ring's `n_radial`.  At a/b 4, n 8, first cell h/200:

      | `n_radial` | at 12 t (shortest) | at 20 t |
      |---|---|---|
      | 3 (derived) | < 70° | 76.2° |
      | 6 | 74.2° | 79.5° |

      So lengthening a switch doesn't lower it.  Past 80° the error
      points to a gentler H-face grading or a smaller `n_radial` instead
      (`mesh()`, `d5e503f`).
- **Graded H end:** the grading change goes in the core, so that C
  already carries the H side grading.  Min SJ is then 0.547–0.577.  In
  the cap it would be 0.39–0.49.
- **gmsh:** opposite transfinite edges may differ in grading, as long
  as their node counts match (`docs/integrations/gmsh.md`).  hexmesh's
  edge classes had forced one grading; the `own_grading` flag in
  `blocks.py` lifts that.
- **`Transition` to an H rectangle** embeds a `Switch` at its
  rectangular end: min SJ 0.577 and non-orth 46.7° at a/b 1 and 2.
- **Flow check** (v2406, simpleFoam, laminar Re 100, a/b 2).
  - Setup: 10 D_h of O-H (`n_width` 24, `n_height` 12, `n_radial` 6), then a
    switch of 0.3 D_h, then 14 D_h of H; 47 376 cells.
  - f·Re matches each mesh's plain run.  O-H: 62.627 against 62.627.
    H: 61.122 against 61.082 (exact 62.192).
  - The velocity profile recovers within about 3 D_h.  The RMS error
    against exact is 1.85 % at 0.5 D_h past the switch, 0.98 % at 1,
    0.62 % at 3, and 0.60 % beyond, against 0.59 % for the plain H run.
  - **The loss defect is negative:** K = −0.073 on ½U², or −0.12 D_h of
    duct (−39 % of the developed Δp over the switch).  That is about the
    2.4 % gap between the two meshes' pressure gradients.  The likely
    cause is the change between the two discrete developed profiles,
    not a physical effect.
  - **Explained** (task 0086 step 5, the user agreed, 2026-11-05):

    | balance | prediction | share of K |
    |---|---|---|
    | kinetic energy, α_H − α_OH | −0.0663 | 91 % |
    | momentum, 2(β_H − β_OH) | −0.0476 | 65 % |

    - The energy balance is the right measure.  The momentum balance
      leaves out the changed wall shear.
    - About 45 % of the β gap is plane quadrature: the exact profile
      sampled on the two grids' faces already differs by Δβ = −0.0107.
    - **The switch has no loss of its own.**  The defect is the change
      between the two meshes' discrete developed profiles: a
      discretisation effect, which shrinks as both meshes converge.
  - simpleFoam never met `residualControl`, but the fields were frozen
    from iteration 2500 (`docs/integrations/openfoam.md`).

**For hexmesh.**  Decision 0015 amendment 2 (rectangular sections are
gated on a Cartesian control mesh); decision 0036 (accepted
2026-11-02: a Cartesian rectangular section, the default for ducts, and
an O-H ↔ H switch; tasks 0084–0087).

### 7.12 Judging convergence: one Richardson with a status (task 0089)

Task 0089 (done 2026-11-02, `4938e32`) replaced the validation cases'
Richardson extrapolation with one shared function,
`validation/tools/convergence.py`, used by all eight cases.

**The fault.**  Three implementations (poiseuille's, stenosis's,
womersley's) turned growing differences into a positive order.  Two
took |ln|e32/e21||; womersley's extrapolated with a negative order.
When |e32| ≤ |e21| there is no asymptotic range, but they reported one
and extrapolated in the wrong direction.  Task 0071 met it: the O-H
square duct's "order 0.24" came from differences 0.39 → 0.46.

**The rule now** [`celik_and_ghia_etal_2008`]:
- the function returns a status: `converging` (same sign, |e32| >
  |e21|), `oscillatory` (opposite signs) or `diverging` (same sign,
  |e32| ≤ |e21|), and says so for a zero difference;
- only `converging` gives an order, an extrapolated value and a GCI;
- an extrapolated-value gate on any other status fails with that
  reason.  Report-only rows show the status.

**Recheck of every accepted case** from stored results (31 rows; the
table is in task 0089's Outcome):
- **No gate flips.**  Every gated row is `converging`, with the same
  order as before.
- **Report-only rows that change:**
  - stenosis u_peak, and both reattachment points (wall shear and
    u(0.48 D)), are oscillatory.  They had shown orders 2.84, 11.3 and
    1.17;
  - rect_duct's O-H rows: f·Re diverging (a/b 1) and oscillatory
    (a/b 2); converging through a sign change (a/b 4); u_c oscillatory.
- Stenosis's centreline gate, rebuilt from its stored fields: the same
  3 of 18 stations, the same 0.929 %.

**Point values net of their extraction bias** (decision 0015
amendment 3):

| case | quantity | extraction | bias |
|---|---|---|---|
| rect_duct (control) | u_c | quadratic centre fit | +0.065 / +0.085 / +0.072 % at k = 4 (a/b 1 / 2 / 4) |
| poiseuille | u_max | c₀ of c₀ + c₂r² | 0 (≤ 4.4e-16): exact on the parabola |
| heated_rod | ΔT₀ | c₀ of c₀ + c₂r² | 0 (≤ 2.2e-16) |
| layered_conduction | T₀ | c₀ of c₀ + c₂r² | 0 (≤ 2.2e-16) |
| womersley | centreline | mean of 4 faces | already gated against the exact profile at the same faces |
| stenosis, stenosis_pulsatile | centreline | interpolation to DNS stations | n/a: V2, no exact field |

- rect_duct's control u_c, net: +0.012 / +0.006 / +0.003 %, against
  +0.080 / +0.096 / +0.083 % raw.  The gate now has a margin of 8× or
  more, where before it had almost none.

**Lessons.**
- **Rounded tables aren't enough for a recheck.**  heated_pipe's
  dT_b/dx gives order 1.54 from RESULTS.md's rounded errors (−0.0074,
  −0.0014 %) against 2.03 measured.  It is converging either way and not
  gated.  The coding session proposes storing each case's results JSON
  next to RESULTS.md (pending with the user).
- **Not rerun:** Poiseuille's three-level OpenFOAM test (over 30 min).
  Its gate path is covered by the unit tests and the recheck of stored
  values.

**The refinement axis: use h/h₁ = 1/k, not N^(−1/3)** (task 0099,
2026-11-07, `0dd0102`).  A representative cell size from the cell count,
h = (V/N)^(1/3), assumes every direction refines by the same factor.
`layered_conduction` refines only across the layers, not axially, so
N^(−1/3) gave an observed order of 3.02 where the true order is 2.01.
With h/h₁ = 1/k from the refinement factor, every observed order in the
graphs equals the recheck's.  The rule: compute orders from the
refinement factor of the directions that refine, never from N.  It
applies anywhere an order or a class is read off cell counts (the
advisor, task 0098, calibrates on k; keep it so).

**The graphs** (task 0099): 16 PNGs, 35–83 kB each, deterministic
(256-colour), drawn from `results.json` by `validation/tools/plots.py`.
Each carries `sources` and `source-sha256` chunks, and a meta test fails
on a stale one with the command to redraw it.  Not drawn: the time-step
levels, `square_bend`'s rig-inlet sensitivity run, and its gapwise peak
positions.

### 7.13 Turbulent pipe flow with k-ω SST (task 0049)

Task 0049 (done 2026-11-06, `adc540f`): a periodic fully developed pipe,
OpenFOAM v2406, k-ω SST, against McKeon et al. (2005)
[`mckeon_and_zagarola_etal_2005`] and the DNS at Re_τ 550 and 1000.

| Re_b (Re_τ) | variant | f vs McKeon | f vs DNS | U_c/U_b vs DNS | first-cell y⁺ |
|---|---|---|---|---|---|
| 19 000 (550) | wall-resolved, k = 4 | +2.41 % (extrap. +4.6 %) | +1.22 % | −3.98 % | 0.12 |
| 37 700 (1000) | wall-resolved, k = 2 | −0.55 % | −0.48 % | −4.68 % | 0.24 |
| 10⁵ | wall-resolved, k = 2 | −1.60 % | — | — | 0.24 |
| 19 000 / 37 700 / 10⁵ | Spalding wall functions | −0.37 / −2.04 / −3.27 % | | −7.2 / −6.4 % | 48 |
| same | `nutk` wall functions | −7.26 / −7.08 / −7.22 % | −8.3 / −7.0 % | −7.6 / −6.7 % | 46–48 |
| same | `nutU` wall functions | −5.34 / −6.53 / −7.29 % | | −7.5 / −6.7 % | 48 |

- **Gated, and passing:** f within 3 % of McKeon (wall-resolved, finest
  level); f within 5 % with Spalding's wall function; f and U_c/U_b
  converging at Re_τ 550 (orders 0.84 and 0.98, GCI 2.7 % and 0.1 %).
- **The model, not the mesh:** U_c/U_b is 4–5 % low.  k-ω SST's outer
  wake is weak: u⁺ at the centre is about 1 below the DNS, while the
  sublayer matches (u⁺(1) = 1.00; u⁺(10) 8.29 against 8.47).  Reported
  against the 3 % comparison, not gated (the 0049 design answers).
- **f converges slowly** from below (order 0.84).  The finest level
  passes; the extrapolation (+4.6 %) is reported beside it.
- **Wall functions:** the `nut` wall function alone moves f by up to 7
  points.  OpenFOAM's standard `nutkWallFunction` under-predicts f by
  about 7 % at y⁺ ≈ 45 in developed pipe flow
  (`docs/integrations/openfoam.md`).  Spalding's law is the validated
  set.
- **A trap:** with R − r as the wall distance, the wall-resolved u⁺
  reads wrong by about a viscous unit at n_arc 12, because the wall is
  faceted.  Use the distance to the faceted wall.
- **Cost:** 2 h 50 min for the set on 4 MPI processes; Re_τ 550 at k = 4
  (184k cells) took 15 400 SIMPLE steps.
- **Held** (the user, 2026-11-06): letting the advisor (task 0098)
  give Spalding wall-function advice at y⁺ ≈ 50 in pipe flow.  Decision
  0040 keeps it wall-resolved first.

### 7.14 Manufactured solutions: what limits the order at fittings (task 0074)

Task 0074 (done 2026-11-08): conduction with a manufactured T on every
fitting, OpenFOAM v2406 `laplacianFoam`, L2 error of T in the fitting,
order from k 2→4 (§7.12).  Accepted on what is verified: the straight
(1.60), bend (1.72), spline (1.90), stack change (1.81) and H rectangular
duct (1.99) converge at the straight's order, and the wyes outside their
split region.  Numbers and tables: `validation/mms/RESULTS.md`.

The fittings below the straight's order, and why (the design checks):

| fitting | order | geometry error left by refinement? | least-squares gradient | wall-face non-orthogonality (median) |
|---|---|---|---|---|
| miter | 1.14 | no | **recovers** (1.67 vs 1.83 straight) | — |
| reducer (cosine) | 0.95 | no (chord gap falls at 2nd order) | 0.97 | 21–24° |
| transition | 0.97 | no (ruled blend, exact wall) | 1.24 | 12–14° |
| tee, with/without shells | 1.06 / 1.07 | no | 1.30 / 1.51 | 9° |
| straight / bend | 1.60 / 1.72 | — | 1.83 (straight) | ≈ 0° / 1.3° |

- **The miter** is the scheme on kinked grid lines: least squares
  recovers it.
- **The other four share a wall-face non-orthogonality that refinement
  doesn't shrink**, and OpenFOAM's `fixedValue` boundary snGrad has no
  non-orthogonal correction.  `skewCorrected` interpolation changes
  nothing there.  **A scheme property, verified for the reducer** (task
  0109, 2026-11-09): expect a first-order local error next to sloped
  walls with `fixedValue` in OpenFOAM, at any refinement.  The reducer's
  slope series:

  | s0 | max slope | wall non-orth. median, k = 4 | order k 2→4 | control (exact wall flux) |
  |---|---|---|---|---|
  | 0.05 | 4.5° | 3.1° | 1.27 | 1.80 |
  | 0.1 | 8.9° | 5.8° | 1.17 | 1.85 |
  | 0.2 | 17.4° | 10.9° | 0.99 | 1.68 |
  | 0.4 (0074's) | 32.1° | 15.3° | 0.95 | 1.84 |

  - The order falls monotonically with the wall angle, and even 3°
    costs 0.5 against the control.  Any nonzero angle leaves a
    first-order term whose coefficient grows with tan θ, so these orders
    are a blend.
  - The control (a Neumann wall with the exact flux, same meshes) holds
    1.68–1.85 with no trend: nothing else in the near-wall grid limits
    the order.  Its absolute errors are 1.7–5.6× larger (it fixes the
    flux, not the level), so it is a check, not a remedy.
  - Off the wall the order falls with the angle too (1.20 → 0.98).
  - **Cause, in v2406's source:** the non-orthogonal correction vectors
    are zero on non-coupled patches and the patch delta is normal, so a
    `fixedValue` wall's snGrad ignores the cell centre's tangential
    offset (`docs/integrations/openfoam.md`).
  - The wall angle isn't the slope: at the throat thin sheared cells
    push it above; elsewhere it is below.
  - Not run: the same control on the transition and the tee (the tee
    also has interior kinks).  Held; no change to the reducer's grid.
- **The duct taps** (0.78, k 1→2): their aspect doesn't grow with k
  (edge ratio max 13.1 → 12.3), so it isn't a refinement defect.
- **The wyes** (0.34–0.51): `n_split` isn't refined with k, so the split
  region isn't verified.
- **gmshToFoam's orientation test** flips valid warped hexes
  (`docs/integrations/openfoam.md`, 2026-11-06); the drivers use
  `-keepOrientation` where every hex is right-handed (task 0108).
- **The same meshes in a second code (task 0181, 2026-11-20).**
  code_saturne solved the same manufactured problem on the 16 meshes of
  `validation/mms` at k = 1, 2, 4, imported through `.unv`
  (`validation/exports/code_saturne/RESULTS.md` has the table).
  - **12 fittings reach order 1.85–1.99 (k 2→4),** including the five
    OpenFOAM left near first order on the same meshes:

    | fitting | code_saturne | OpenFOAM |
    |---|---|---|
    | miter | 1.97 | 1.14 |
    | reducer | 1.85 | 0.95 |
    | transition | 1.94 | 0.97 |
    | tee | 1.97 | 1.06 |
    | tee_shells | 1.95 | 1.07 |

    The OpenFOAM tee orders are from the levels rerun in task 0178
    (2026-11-23): 1.06 and 1.07, against 1.03 and 1.04 stored before.
    The stored levels had gone stale after mesh changes.  The reading is
    unchanged.

  - **That settles 0109's cause from the other side.**  The meshes
    support second order on sloped and kinked walls.  The first-order
    error is OpenFOAM's `fixedValue` wall gradient, which ignores the
    cell centre's tangential offset, not the geometry.  The reducer
    control (held above) is no longer needed to tell the two apart.
  - **The duct taps** reach 1.87 at k = 4 in code_saturne, where
    OpenFOAM's didn't converge.  So their aspect isn't the limit.
  - **The wyes stay low in both codes:** code_saturne 0.27–0.49 and
    OpenFOAM 0.34–0.51.  That fits the cause given above (`n_split`
    isn't refined with k), and it's a property of the mesh family, not
    of either solver.
  - **For users:** on sloped walls, OpenFOAM's Dirichlet walls are
    first-order at any mesh density, so a convergence study there
    shows order about 1, which is not a mesh defect.  A wall
    treatment that corrects for non-orthogonality is out of scope here.

### 7.15 Second-order export verified with FEniCSx (task 0077)

Task 0077 (done 2026-11-11): Poisson with a manufactured solution,
dolfinx (container), on hexmesh's `mesh(order=2)` Hex27 and on the same
meshes' Hex8, straight, bend and tee, `n_arc` 6, 12, 24 (864 to 138 240
cells).  L2 order of the error, k 1→2 and 2→4:

| case | data | Q2 on Hex27 | Q2 on Hex8 | Q1 on Hex8 |
|---|---|---|---|---|
| straight | Dirichlet | 2.91, 2.98 | 2.90, 2.98 | 1.96, 1.99 |
| straight | Neumann (exact normal) | 2.87, 2.98 | 2.50, 2.28 | 2.08, 2.02 |
| bend | Dirichlet | 2.81, 2.96 | 2.81, 2.96 | 2.06, 2.01 |
| bend | Neumann (exact normal) | 2.80, 2.96 | **2.00, 2.03** | 2.13, 2.04 |
| tee | Dirichlet | 2.80, 2.95 | 2.79, 2.95 | 2.02, 2.01 |
| tee | Neumann (exact normal) | 2.78, 2.95 | 2.64, 2.50 | 2.09, 2.03 |

- **Hex27 reaches order 3** on every fitting, so the curved high-order
  nodes (wall projection, the bend's arcs) are right.
- **Only data on the exact wall shows the geometry error.**  With
  Dirichlet data, or Neumann data using the mesh's own facet normal,
  straight-sided Hex8 also converges at order 3: the error those data
  see lives on the discrete boundary.  With the exact wall's normal, Hex8
  falls to order 2 on the bend (error 10× Hex27's at k = 4), and is still
  falling on the straight and tee (2.5× and 1.7×).  A verification of
  curved elements needs exact-geometry boundary data.
- **dolfinx reads Hex27, not Hex20** (gmsh type 17).
- Cost: 22 min serial; 4.4 GB peak per solve (Q2, tee, k = 4, 1.13 M
  dofs).  Details: `validation/exports/fenicsx/RESULTS.md`,
  `docs/integrations/fenicsx.md`.
- **Still unverified:** second order on wyes and equal tees (rejected
  today), flow (a Stokes MMS on the same meshes is the proposed next
  step), and second-order OpenFOAM output (`gmshToFoam` reads first
  order).

### 7.16 High-fidelity validation candidates (surveyed 2026-11-18, design session)

The user asked for more high-fidelity validations, and for volunteer
cards where data exist (decision 0055).  The search's rule was **open
data first**: most bend and coil DNS have no public statistics.  Already
planned or done, so left out here: the FDA nozzle and Zhao & Lieber
(§7.9), the KIT square duct (§7.8), Vattenfall (0120), the PTB bend
(0050), the Taylor bubble (0079); El Khoury's pipe DNS (turbulent_pipe)
and Varghese's stenosis (stenosis).

**Open data, tasked (0180):**
- **KTH rectangular-duct DNS** (Vinuesa et al.; Nek5000).  Data page:
  `https://www.mech.kth.se/~rvinuesa/DuctData/` (checked 2026-11-18).
  - Turbulent, streamwise-periodic ducts.  Aspect ratios 1, 3, 5, 7, 10
    and 14.4 at Re_τ 180, and 1 and 3 also at Re_τ 360.
  - Per case, `.prof` text files: the mean velocities U, V, W and all six
    Reynolds stresses on the cross-section coordinates.
  - **Access:** FTP (`ftp.mech.kth.se/pub/rvinuesa/DuctData/`), and a
    newer KTH SharePoint folder.  The page asks users to cite the
    original papers.  No licence is stated, so download at run time,
    as for the KIT data.
  - **Fit:** `section:rect` straight ducts at six aspect ratios, in the H
    and O-H layouts (decision 0036), plus the periodic set-up of
    turbulent_pipe (cyclic plus `meanVelocityForce`).  With KIT's square
    duct (Pinelli et al. 2010) it gives two independent DNS at AR 1.
  - **What it tests:** the secondary flows of the second kind, which are
    a few per cent of U_b and set by the corner cells.  Linear
    eddy-viscosity RANS (SST) gives none, so the mesh is tested properly
    only by a model that resolves them: wall-resolved LES (heavy, a
    volunteer card), or a Reynolds-stress RANS (OpenFOAM's `LRR`/`SSG`,
    cheap, reported).

**Documented experiments; not tasked yet** (data in figures only, and the
geometry needs decision 0021's stage 1, which is still proposed):
- **ERCOFTAC UFR 4-14, sudden pipe contraction**
  (`https://kbwiki.ercoftac.org/w/index.php/UFR_4-14_Test_Case`):
  - **Test case 1:** σ 0.286, D 19.1 mm, LDA at Re_D 23–1213, laminar
    (Durst & Loy 1985).  Global uncertainty 2 % at 95 % confidence;
    separation length ±30 %.
  - **Test case 2:** σ 0.332, D 110.17 mm, two-component LDA at Re_D
    1.54 × 10⁵.  Mean velocities, k and Reynolds stresses at 12
    stations; wall pressure for the loss coefficient.  Axial velocity
    ±0.35 % in the core, ±6 % near the wall.
  - The KB pages carry no data files: the values are in the papers.
- **ERCOFTAC UFR 3-11, sudden pipe expansion with heat transfer**
  (`https://kbwiki.ercoftac.org/w/index.php/UFR_3-11_Test_Case`):
  - d/D 0.267–0.8, D 95.25 mm, air.
  - **1984 series:** Re 5300–87 000, uniform heat flux, Nusselt only
    (±6.6 % at the peak).
  - **1989 series:** d/D 0.4, uniform wall temperature; mean velocity
    and temperature at Re 4100–17 400.
  - No data files on the KB.
- Both fit flow restrictions (decision 0021), beside the FDA nozzle.
  UFR 4-14's laminar case 1 is the simplest restriction validation with
  stated uncertainty.  They become tasks when stage 1 is accepted and the
  values are digitised or obtained.

**High fidelity, data on request** (all from the KTH group whose pipe DNS
turbulent_pipe uses; one request could cover them all):
- **Turbulent 90° bend, DNS:** Wang, Örlü, Schlatter & Chung, *Int. J.
  Heat Fluid Flow* 73 (2018) 199–208.  Re_D 5300, curvature 0.4, a
  recycled turbulent inflow, 40 D downstream.  This would give 0050 a DNS
  reference, and an LES of it is a realistic volunteer level.
- **Straight to curved pipes (torus), DNS:** Noorani, El Khoury &
  Schlatter, *IJHFF* 41 (2013) 16–26.  Re_b 5300 and 11 700, several
  curvatures; a `Bend` is an exact torus section.
- **Helical pipes, DNS:** Lupi, Örlü & Schlatter, ERCOFTAC Series 31
  (2023) 362–367.  The turbulent continuation of 0075.
- **Bend exit, stereo PIV:** Kalpakli & Örlü (2013); Kalpakli Vester,
  Örlü & Alfredsson (*Exp. Fluids*, 2015, doi 10.1007/s00348-015-1926-6).  Re_D about 34 000, curvature 0.31, swirl
  switching, steady and pulsatile.

**Weaker fits, recorded so they aren't searched again:**
- **Concentric annulus DNS** (Chung et al. 2002, Re_b 8900), the
  pipe-in-pipe reference (decision 0035): no public data found.
- **Conjugate heat transfer DNS** (Flageul et al.): open, GPLv3
  (Mendeley `3c7v3cnwvg`), but a channel at Re_τ 150, not a pipe.
  Straub et al. (KIT) have pipe heat-transfer DNS, but without a solid
  wall.
- **Carotid bifurcation PIV:** validation studies exist, but no open
  benchmark.  A Zenodo set of 79 carotid geometries is CFD only.
- **ERCOFTAC AC3-02** (a T-junction): it measures vortex penetration,
  not velocity profiles.
- **More straight-pipe DNS** (Yao et al. 2023 to Re_τ 5200; Eggels
  Re 5300, open on 4TU) adds little to turbulent_pipe.

### 7.17 Turbulent 90° bend against the PTB LDA (task 0050)

Re 5 × 10⁴, R_c/D 1.425, k–ω SST with Spalding wall functions; the LDA
of Straka et al. 2020 via Ekat et al. 2023 at six planes to 31 D.
Reported with two levels on 2026-11-22.  Details are in
`validation/turbulent_bend/RESULTS.md`.

**The verdict.**  The wall cell is fixed at 50 viscous units, and
pimpleFoam runs time-accurately to a steady state.
- **Level 2 (450 k cells):** all twelve gates pass.  The RMS of w/U_b
  is 0.060–0.096 against 0.10, and every peak is on the outer side.
  Level 2 isn't the finest planned level: level 3 (1.49 M) is left for
  a volunteer (task 0190).
- **K:** 0.2201 at level 1 and 0.2623 at level 2, against Ito (1960)
  0.2626 (via Villegas-León et al. 2021).  No gate, and no GCI from two
  levels.  The −0.1 % at level 2 is one level's agreement, inside the
  solver-side spread below; it isn't a converged result.

**How it got there: four studies, each fixing what the last showed (the
diagnosis ladder's step 1, decision 0058).**

| study | wall cell | outcome |
|---|---|---|
| `refined(k)`, k = 1–3 | split with the mesh: y⁺ 23 → 11.6 → 7.8 | gates pass at k = 3, but f drifts +0.55 → +9.0 % and K oscillates: the model changed with the level |
| fixed at 50 units, steady SIMPLE | y⁺ 23 at every level | f holds (+0.55, +0.77 %), but level 2 plateaus; K 0.227–0.271 with the start |
| fixed at 25 units | y⁺ 12 | plateaus too, and f +5.9 %: the buffer layer |
| fixed at 50 units, time-accurate | y⁺ 23 | settles to a steady state (K band 8 × 10⁻⁷): the plateau was SIMPLE's |

**Solver-side uncertainty.**  At level 1, four converged algorithms with
the same schemes and mesh give K = 0.2201 (pimpleFoam, time-accurate),
0.2223 (SIMPLE), 0.2257 (localEuler) and 0.2269 (SIMPLEC).  That is a
3 % spread, with `ddtCorr` on (the default).  It is small beside the
level 1 → 2 change (0.22 → 0.26), but much larger than the 0.1 % gap to
Ito.  So on a coarse mesh, a K from any one OpenFOAM algorithm carries a
few percent of solver-side uncertainty.
- **`ddtCorr` isn't the cause** (task 0190 step 1, 2026-11-22).  With it
  off at level 1, pimpleFoam time-accurate gives 0.2127 (−3.4 %) and
  localEuler 0.2225, so the spread widens to 0.2127–0.2269 (6.5 %).
  `ddtCorr` is a PIMPLE switch, on by default, and simpleFoam doesn't
  have it (v2406).  The verdict's runs keep it on, as the default a user
  gets.  The cause of the spread is still open.  At level 1 it is about
  a sixth of the change to level 2.

**Level 3 is open to volunteers** (task 0190): a resumable transient
started from a coarser level by `mapFields`.  Measured at 4 processes:
45–67 s per step, 2.4 GB peak memory, 3.5 GB peak disk, 30–150 h.

**Cost.**  Time-accurate runs grow much faster than the cell count:
about 10× per step from level 2 to 3 for 3.3× the cells (the pressure
solve's iterations grow).  Level 3 would be 40–150 h on 4 processes
here.  Local time-stepping wasn't cheaper (30 min against 5.5 at
level 1).

**Lessons for users** (in the GUIDE, task 0188):
- with wall functions, fix the wall cell and refine the rest;
- keep the first cell's centre at y⁺ ≳ 20 with Spalding and SST;
- a steady solver's plateau isn't proof of unsteady flow;
- K from different OpenFOAM algorithms differs by a few percent on a
  coarse mesh.

**The case's status stays "in progress"** (design, 2026-11-22).  Its
finest planned level is pending.  "Accepted" would claim a converged
study, and "missed" a failed gate; neither is true.  The headline says
"two levels; level 3 left for volunteers".  Decision 0058's 1.0
criterion ("reported") is met by RESULTS.md, not by the status word.

### 7.18 Thermal mixing in the Vattenfall T-junction, stage (a) (task 0120)

The OECD/NEA–Vattenfall benchmark: cold water, 9.0 l/s at 19 °C, in a
140 mm pipe meets hot water, 6.0 l/s at 36 °C, from a 100 mm branch on
top (r/R 0.714).  Wall-function LES (WALE) in `buoyantPimpleFoam`
(v2406) with Boussinesq buoyancy; the measured inlet profiles; 5 s to
settle and 25 s averaged.  Done 2026-12-13.  Details are in
`validation/vattenfall_tee/RESULTS.md`.

**The status is "in progress"** (decisions 0074, 0075).  The gates are
judged at k2 (1.39 M cells), a volunteer run (task 0202, about 120 h on
4 cores).  k1 is stored and reported, not judged.  One level can't make
the case `missed` (decision 0074, item 4).

**k1 (288 432 cells, wall cell 0.6 mm, y⁺ ≈ 30), against the gates:**

| gate | k1 | |
|---|---|---|
| G1 mean U, 1.6 D, horizontal | 75 % of 36 within 2 × their bar | miss |
| G1 mean U, 1.6 D, vertical | 56 % of 34 | miss |
| G2 mean T* | 90 % of 21 (both misses at 2 D: 0° cool, 90° warm) | pass |
| G3 RMS T* | 100 % of 18 (0° is 1.4–1.6 × the measured, 2–8 D) | pass |

- At 4.6 D (reported only), the mean U is within 2 × the bar at 100 %
  (horizontal) and 93 % (vertical) of the points.  k1's velocity
  misses are at 1.6 D only.  Whether k2 closes them is 0202's question.
- RMS T* at 2 D, 180° is 0.032 against 0.002 measured.
- Where along the 1.6 D lines the misses sit isn't recorded:
  `results.json` keeps each line's summary.  A profile figure is
  proposed for 0202, with k2.

**Cost.**  36 190 steps at Courant 0.8 (mean Δt 8.3 × 10⁻⁴ s, steady at
8.2–8.5 × 10⁻⁴ through the developed mixing, so the k2 card's
start-of-run step holds); 1.34 s per step; 13.8 h of wall time on 4
processes, including mesh and setup.  k2 measured 6.4–6.6 s per step at
4 processes, hence its 120 h estimate.  The job scratch peaked at about
1.5 GB.

**Tool findings** (in `docs/integrations/openfoam.md`):
- `buoyantPimpleFoam` with Boussinesq needs `dpdt no;` (v2406);
- `postProcess -dict` needs `-fields`;
- v1912's buoyant solvers diverge on these non-orthogonal meshes, so the
  case needs v2406.

**A fix found by the first stored run.**  `python3 -m validation run
--store` stored after the stages, so its clock gave k1 a wall time of
0.0002 s.  It now stores the stamped stages' seconds.  No earlier level
had been stored this way.

**Proposed follow-ups** (from the task):
- the volunteer tool's peak-memory meter, moved where timing runs
  outside the tool can use it;
- a tee warning when `branch_length` leaves the branch run much shorter
  than `n_branch` cells of the section's size;
- the 1.6 D profile figure (0202).

### 7.19 A Taylor bubble rising in stagnant liquid (task 0079)

interFoam (OpenFOAM v2406) on a 20 D closed tube (D = 32 mm), the
bubble started as a 5 D cylinder with a hemispherical nose; levels
`refined(k)` from n_arc 8 at k = 1 (128 000 cells) to k = 2 (1.02 M).
The reference is Nogueira et al. 2006, Table 1 (U_B and δ in stagnant
glycerol–water), with Viana et al.'s 2003 correlation beside it.  Done
2026-12-13.  Details are in `validation/taylor_bubble/RESULTS.md`.

**The verdict: `missed` on U_B at k = 2** (decision 0073, rule 1).

| case | U_B at k = 2 | δ at k = 2 | U_B, k = 1 → 2 |
|---|---|---|---|
| μ = 0.200 Pa s | −9.7 % (gate 5 %): miss | −3.1 % (gate 10 %): pass | falls 0.5 % |
| μ = 0.043 Pa s | −8.1 %: miss | +0.0 %: pass | falls 1.4 % |

- Axisymmetry passes (0.22 cells against one); the liquid volume drifts
  less than 4 × 10⁻⁶; the mesh's min scaled Jacobian is 0.74–0.77.
- **No k = 3, no GCI.**  k = 3 (8.19 M cells) would take about 200 h
  and 18 GB on 4 cores per case.  U_B moves away from the measured value
  under refinement, so 0073 records the miss without the volunteer
  level, and no card is offered.
- **Against Viana's correlation** (reported): −0.9 % (μ = 0.200) and
  −3.7 % (μ = 0.043) at k = 2; the latter moved from −2.4 % at k = 1.
  The simulation sits near the correlation without converging onto it.

**The reference doesn't resolve the gate.**  Table 1 gives
U_B = 0.197 m/s for every stagnant run from μ = 0.002 to 0.111 Pa s,
where Viana's correlation falls about 5 % over that range, and the paper
gives no uncertainty for U_B.  A 5 % gate asks more than the measurement
shows.  The gate stays (decision 0015), and the finding is recorded with
the miss.  A per-run U_B with an uncertainty would reopen the case.

**Other levels** (k = 1 only, reported): μ = 0.109 Pa s, U_B −9.4 %,
δ −3.2 %; μ = 1.5 Pa s, U_B −37.6 % (Viana −39.7 %), still creeping up
about 1 % at t = 1 s.

**Cost.**  k = 1: 19–44 min of solver time on 4 cores; k = 2: 10.0–10.7
h, 2.3 GB peak.  Meshing and setup add 1–2 min (k = 1) and 6–8 min
(k = 2).

**Reference housekeeping.**  The 2006 journal paper is now the primary
reference (`nogueira_and_riethmuller_etal_2006`).  Its Table 1 agrees
with every value the case holds except T for μ = 0.200 (20.4 °C against
2004's 20.0 °C).  T is recorded, not used, so no result changed.

### 7.20 Hex27 in Nek5000: the curved geometry's effect on flow (task 0189)

Task 0189 (done 2026-12-14): Nek5000 v19.0 (container pinned by digest)
reads hexmesh's `mesh(order=2)` through `gmsh2nek` (MSH 2.2 only).  The
case is the start-up of Poiseuille flow from rest under a constant body
force in a periodic pipe (Szymański 1932, a Bessel series), at t = 2;
ν = 0.01, R = 0.5, steady U_b = 1.  Two meshes (a1, 60 elements; a2,
480), polynomial order N = 3–9, each mesh once with the Hex27's curved
edges and once with them blanked (the Hex8 geometry).

| measure | curved edges (Hex27) | straight edges (Hex8) |
|---|---|---|
| decades per order in N, fixed mesh | 1.45 (a1), 1.54 (a2), N 3→6 | 0.8–0.9, N 5→7 |
| order a1 → a2 (area, u_c, U_b) | 3.98, 3.97, 3.98 | 1.97, 2.25, 1.99 |
| U_b error, same mesh | 130× (a1) to 530× (a2) smaller | |
| gate, a2 N = 9 (10⁻³) | u_c −3.31 × 10⁻⁶, U_b −6.29 × 10⁻⁵ | |

- **Why not steady Poiseuille:** it is quadratic in r, held exactly by
  any N ≥ 2, so it tests neither N nor the geometry except through the
  area.  The start-up flow is not polynomial.
- **From N = 4 on, the error is the geometry's:** order 4 with curved
  edges (the quadratic edge's area error), order 2 with straight ones.
  Straight edges also slow spectral convergence: the wall polygon's
  corners make the solution singular.
- **Nek keeps only the edges:** the curved edges arrive as midside `m`
  curves; the Hex27's face and centre nodes are dropped.  For a pipe
  the edges carry the geometry.
- **Not varied:** Δt (RESULTS.md says so).  The clean order 4 in the
  area-limited error suggests time error sits below it.
- Cost: 20 levels, 4.5 h of solves; a2 at N = 9 an hour alone.
  Details: `validation/exports/nek/RESULTS.md`, `docs/integrations/nek.md`.
- **With 7.15:** second-order export is now verified for a Poisson MMS
  (FEniCSx) and for flow in a straight pipe (Nek).  Still unverified:
  flow on a curved fitting (no cheap laminar bend reference at Nek's
  cost) and second-order OpenFOAM output.

### 7.21 Cell quality, `checkMesh` and solution error (surveyed and measured 2026-12-25, design session)

**Why.**  hexmesh's limits and predictions use the corner scaled
Jacobian (Knupp; `quality_hex.corner_scaled_jacobians`) and gmsh's
`minSICN`.  Users judge a mesh by OpenFOAM's `checkMesh`.  Two of the
hardest limits came from `checkMesh`'s skewness, not from the corner
measure:
- the exhaust header's wyes, 45° instead of 40° (task 0251);
- equal laterals, 90° only (`limits.EQUAL_LATERAL_ANGLE_MIN`).

So: how do the measures relate, and what does each say about error?

**The literature: shape measures don't predict error.**
- Diskin and Thomas [`diskin_and_thomas_2012`], on finite-volume
  schemes over regular, stretched and randomly perturbed grids: "the
  most widely-used mesh quality metrics are geometric", while CFD
  practice computes "accurate solutions … on practical meshes that
  would be characterized as unacceptable by most geometric mesh quality
  metrics".  Their conclusion: "relations between mesh characteristics
  and solution accuracy are complicated".  Irregular quadrilateral
  grids dropped their schemes to first order.
- Syrakos et al. [`syrakos_and_varchanis_etal_2017`], tested in
  OpenFOAM and an in-house code: the common Gauss (divergence-theorem)
  gradient "is zeroth-order accurate on general unstructured meshes",
  so "the discretisation error does not decrease with grid refinement".
  The least-squares gradient restores second order.  The scheme sets
  the error's order on a skewed mesh, not the size of a shape measure.
  This agrees with §7.14: on the miter, least squares recovered the
  order the Gauss gradient lost.
- Cortellessa et al. [`cortellessa_and_giacomini_etal_2025`] list
  "non-orthogonal, stretched, and skewed meshes" as where cell-centred
  finite volumes (`simpleFoam`, `pimpleFoam`) "exhibit shortcomings";
  the abstract gives no magnitudes.
- Jasak [`jasak_1996`] (OpenFOAM's discretisation) names
  non-orthogonality and skewness as the mesh-induced errors of the
  method.

**What `checkMesh` measures** (`docs/integrations/openfoam.md`,
2026-12-25):
- **Non-orthogonality:** the angle between a face's normal and the line
  joining the two cell centres (already reproduced, task 0047).
- **Skewness:** how far the face centre lies from where that line
  crosses the face, over the face's size.  It covers **boundary faces
  too**: there, the distance is that of the cell centre sideways from
  the face centre, over the larger of 0.4 × its normal distance and
  the face's size.
- Above 4, `checkMesh` prints "highly skew faces" and **"Failed 1 mesh
  checks"**.  A user reads that as a broken mesh.

Both are reproduced in Python to the printed digits: 4.37494 on a wye,
2.40837 on an equal tee, 80.5545° non-orthogonality.  The definitions
are the same in v1912 and v2406.

**Measured** (scratch script; gmsh 4.12.1; R 20 mm core, `n_radial`
4; "sh" = 1 mm steel and 3 mm wrap, the exhaust header's; wyes with
40 mm run and 110 mm daughters).  Columns: min corner SJ; max
`checkMesh` skewness on interior faces and on boundary faces, with the
count past 4; max non-orthogonality.

| case | `n_arc` | cells | min SJ | skew, interior | skew, boundary (> 4) | non-orth. |
|---|---|---|---|---|---|---|
| wye 40°, sh | 8 | 12 416 | 0.108 | 1.00 | **4.37 (12)** | 80.6° |
| wye 45°, sh | 8 | 13 440 | 0.133 | 0.99 | 3.65 | 79.8° |
| wye 45°, sh | 12 | 30 240 | 0.133 | 1.19 | **5.56 (8)** | 80.8° |
| wye 45°, sh | 16 | 57 344 | 0.133 | 1.42 | **5.95 (40)** | 81.3° |
| wye 45°, no shells | 8 | 10 112 | 0.133 | 0.99 | 2.43 | 79.8° |
| wye 45°, no shells | 16 | 46 080 | 0.133 | 1.36 | **4.55 (16)** | 81.3° |
| wye 60°, sh | 8 | 15 232 | 0.156 | 0.93 | 2.43 | 78.1° |
| wye 60°, sh | 16 | 65 024 | 0.156 | 1.31 | **4.35 (32)** | 79.7° |
| wye 90°, sh | 8 | 16 256 | 0.164 | 0.90 | 1.36 | 76.9° |
| wye 90°, sh | 16 | 71 424 | 0.164 | 1.25 | 2.41 | 78.2° |
| tee 90°, r/R 0.5, sh | 8 | 5 504 | 0.258 | 2.15 | 0.70 | 64.6° |
| tee 90°, r/R 0.8, sh | 8 | 5 504 | 0.441 | 2.39 | 0.55 | 48.4° |
| equal tee, sh | 8 | 6 528 | 0.511 | 2.41 | 0.59 | 47.6° |
| bend 90°, sh | 8 | 4 096 | 0.771 | 0.45 | 0.16 | 28.1° |

Per cell, over each case (Spearman rank correlation of low SJ against
each `checkMesh` measure):
- **non-orthogonality: 0.76–0.92.**  The corner measure is a fair proxy
  for it, which is why task 0104's prediction works.
- **interior skewness: 0.34–0.52.**  The worst interior skewness sits in
  cells whose SJ is 0.58–0.99.
- **boundary skewness: −0.22 to 0.15,** no relation.

**What the table shows:**
1. **The wye's skewness failures are on its wall, in the crotch:** the
   12 faces at 40° are the insulation's outer surface where the
   daughters meet, on cells the crotch pinches into wedges (SJ 0.30).
2. **They grow with refinement:** 45° shelled passes at `n_arc` 8
   (3.65) and fails at 12 and 16; the bare 45° wye fails at 16; 60°
   fails at 16.  Only 90° passed at both densities.  So the shell rule
   (`WYE_SHELL_TAN_FACTOR`) is not the cause: shells make it worse, but
   the bare crotch fails too.  The exhaust header passes `checkMesh`
   at its shipped density; `refined(2)` would fail.
3. **The corner measure can't see it:** the min SJ is the same at every
   `n_arc` (0.133 at 45°), and it barely changes with angle, while the
   boundary skewness grows from 1.4 to 4.4 from 90° to 40°.
4. **Tees and bends are far from the limit** (interior skewness ≤ 2.4,
   boundary ≤ 0.7).

**What boundary skewness costs** (reasoning, not measured here): at a
wall, OpenFOAM's face-normal gradient uses only the normal component
of the centre-to-face vector, so a sideways offset is ignored; the
error is that offset times the gradient along the wall, on the few
crotch faces.  For the pipe wall's shear or heat flux this is local.
The real cost may be that `checkMesh` says "Failed".

**For hexmesh:**
1. **Report `checkMesh`'s skewness, interior and boundary,** from the
   meshed cells, beside the corner SJ and non-orthogonality, and warn
   past 4.  The Python reproduction makes this cheap and exact.
2. **The wye's crotch wall cells need a look:** a layout change near
   the crease, or a refinement rule (the crotch's wall cells grow
   thinner relative to their faces as `n_arc` rises).  Decision 0043
   measured wye alternatives for non-orthogonality only.
3. **Say which gradient scheme to use** on junction-heavy meshes: the
   least-squares gradient keeps second order where the Gauss gradient
   loses it (Syrakos; §7.14).  The study runner's `fvSchemes` and the
   guide's *What to watch* are the places.
4. **Claims:** "`checkMesh` passes" is true at the densities shipped,
   not at any density, for wyes below 90°.

### 7.21b Why the wye's crotch fails `checkMesh`, and the widest wye at density (task 0276, gmsh 4.12.1)

`benchmarks/wye_crotch.py` (JSON beside it; 233 cases): the wye alone,
in §7.21's stack (R 20 mm, `n_radial` 4; "shelled" with 1 mm steel and
3 mm wrap, one cell each), `checkMesh`'s skewness from
`quality_hex.checkmesh_skewness` (task 0275).  It sets `wye.py`'s
constants for one case and puts them back; the library is unchanged.

**Where.**  Every face past 4 is on the outer wall, in a narrow strip
along the crease at the crotch apex, next to the daughters' plane (about
3.4 R downstream of the bifurcation point at 45°, 2.4 R at 60°).  The
cells are the outer layer (the wrap, or the core's outer ring when
bare) of the crotch patch's blocks: the `crotch` ring, and at lower
density the daughters' `crotch` rings beside it.

**Why.**  A boundary face's skewness is the cell centre's sideways
offset over the larger of the face's extent and 0.4 × the centre's
normal distance.  At the crease, each layer boundary is an offset of
the wall, and the offset surface's crease lies further downstream: its
apex is at ρ cot(h) along a daughter, h half the wye's angle.  So a
cell of thickness T on the crease has its outer face T cot(h) further
along than its inner face.  Its centre is about dn · cot(h) sideways of
its wall face, dn being half the thickness.  The worst face's offset
over its normal distance tends to cot(h): 2.48 at 45° (cot 2.41), 1.74
at 60° (1.73), 1.60 at 64° (1.60), 0.98 at 90° (1.00), shelled.

As `n_arc` rises, the thickness and the offset stay (45° shelled: dn
1.45–1.61 mm, offset 3.42–3.64 mm from `n_arc` 8 to 24).  Only the
face shrinks (0.94 to 0.37 mm).  Once it is smaller than 0.4 dn, the
skewness stops at **2.5 cot(h)**, whatever the density or thickness:

| angle | shelled, `n_arc` 8 / 12 / 16 / 20 / 24 | bare, the same | 2.5 cot(h) |
|---|---|---|---|
| 40° | **4.37** / **6.41** / **6.41** / **7.14** / **7.12** | 2.66 / 3.25 / **4.66** / **5.89** / **6.30** | 6.87 |
| 45° | 3.65 / **5.56** / **5.95** / **6.20** / **6.20** | 2.43 / 3.19 / **4.55** / **5.46** / **5.82** | 6.04 |
| 50° | 3.17 / **4.66** / **5.45** / **5.47** / **5.47** | 2.25 / 3.09 / **4.39** / **5.04** / **5.29** | 5.36 |
| 60° | 2.43 / 3.38 / **4.35** / **4.34** / **4.35** | 2.00 / 2.84 / **4.01** / **4.34** / **4.34** | 4.33 |
| 64° | 2.11 / 3.10 / 4.00 / 4.00 / 4.00 | 1.92 / 2.74 / 3.86 / **4.15** / **4.15** | 4.00 |
| 70° | 1.69 / 2.90 / 3.54 / 3.55 / 3.55 | 1.82 / 2.59 / 3.63 / 3.91 / 3.92 | 3.57 |
| 90° | 1.36 / 2.32 / 2.41 / 2.43 / 2.44 | 1.61 / 2.13 / 2.98 / 3.35 / 3.36 | 2.50 |

- **Shelled, a wye of 64° or wider passes at any density;** narrower,
  it fails once refined.  The bare core's outer ring tilts a little
  more than the crease alone gives (1.34 against cot 1.00 at 90°): 64°
  bare fails at `n_arc` 20, and 70° stops at 3.92.
- **Before the ceiling,** the skewness is about cot(h) · dn / extent:
  thicker outer cells, or a coarser `n_radial`, fail at a lower
  `n_arc`.  The densities in the table hold for this stack only; the
  ceiling holds for any.
- §7.21's guess, "the wall cells thin relative to their faces", is half
  right: the cells keep their thickness, and the faces shrink below it.
  The offset is the crease's shift between layers.

**Fixes tried** (45°, each at `n_arc` 8 / 12 / 16, shelled | bare;
min corner SJ over the six; the wall nodes stay on the wall, within
3e-17 R, in every case that meshed):

| change | shelled | bare | min SJ |
|---|---|---|---|
| none (`n_split` 6, `_W_OFFSET` 0.3, `_BULGE` 0.3, `_KINK` 45) | 3.65 / **5.56** / **5.95** | 2.43 / 3.19 / **4.55** | 0.133 |
| `n_split` 2 / 4 | 2.19 / 4.00 / **5.95**; 2.91 / **4.25** / **5.95** | 1.84 / 3.19 / **4.55** | 0.133 |
| `n_split` 8 / 12 | **4.15** / **5.67** / **5.95**; **4.79** / **5.79** / **5.95** | 3.11 / 3.72 / **4.55**; **4.21** / **5.06** / **5.05** | 0.099 |
| `_W_OFFSET` 0.15 | 2.10 / 3.79 / **5.66** | 1.77 / 3.18 / **4.73** | 0.070 |
| `_W_OFFSET` 0.4 | 2.16 / 3.11 / **4.82** | **4.59** / **5.69** / **5.85** | 0.100 |
| `_W_OFFSET` 0.5 | 1.35 / 2.54 / 3.96 | **7.07** / **6.97** / **6.97** | 0.058 |
| `_BULGE` 0.1 / 0.2 | **6.57** at 16; **6.27** at 16 | **5.38**; **5.06** at 16 | 0.081 |
| `_BULGE` 0.45 | **4.77** / **5.80** / **5.76** | 2.86 / 3.69 / **4.14** | 0.133 |
| `_BULGE` 0.6 | the wall projection folds | 3.24 / **4.74** / **5.78** | 0.133 |
| `_KINK` 40 / 50 | **6.12**; **5.58** at 16 | **4.83**; **4.22** at 16 | 0.108 |
| `_KINK` 25 / 65 | the wall projection folds | the wall projection folds | — |
| crotch edges graded across the crease, Bump 2 | 3.65 / **5.56** / **5.79** | 2.43 / 2.82 / 3.82 | 0.133 |
| the same, Bump 0.5; along it, Bump 0.5 or 2 | **6.13**; **5.66**; **6.20** at 16 | **5.57**; **4.25**; **4.83** at 16 | 0.133 |

- **`n_split` doesn't touch the ceiling:** 5.9533 at `n_arc` 16
  shelled for every count.  Fewer layers help at 8 and 12 and cut
  the non-orthogonality (74° at 2); more make it worse.
- **No change passes both stacks at all three densities.**  `_W_OFFSET`
  0.5 passes shelled to 16 but fails bare at every density, at a
  corner SJ of 0.058.  Grading across the crease passes bare to 16,
  and leaves shelled where it was.  The extremes of `_BULGE` and
  `_KINK` fold the wall projection.
- They move where the skewness meets 4, not the ceiling.  The ceiling
  is the crease's geometry.  Below it, a fix must keep the cells on the
  crease from straddling the shift between layers.  That is a template
  change (the crotch's shell nodes off their own creases, against
  decision 0029's exact walls, or a block boundary along the crease).
- Task 0271's corner optimisation isn't done yet, so it isn't measured.

**The 120° wye at density.**  In task 0268's specs (radius 1; one
layer with `n_radial` = `n_arc` / 2, two with the thickest shell and
`n_arc` / 4 cells each), the min corner SJ:

| `n_arc` | 4, 8 | 10 | 12 | 14 | 16 | 20 | 24 | 28 | 32 |
|---|---|---|---|---|---|---|---|---|---|
| one layer | 0.117 | 0.117 | 0.061 | 0.039 | 0.060 | folds | folds | folds | folds |
| two layers | 0.117 | 0.117 | 0.117 | 0.117 | 0.103 | 0.052 | 0.034 | 0.058 | 0.004 |

- **It heads for zero, then folds:** `mesh()` raises
  ("wall projection folded").  The worst cell is at the wall, in a
  daughter's top or bottom ring block (`Sa` to `SL` or `SR`), about
  0.6 R upstream of the bifurcation point.
- **The driver is the wall cells' size, not `n_arc` alone.**  The
  projection moves that region's wall nodes 0.15 R at every density.
  With `n_radial` 4, the wye keeps 0.093–0.117 to `n_arc` 32.  At
  `n_arc` 8 it holds to `n_radial` 10 (wall cells 0.04 R thick), at 16
  to 6 (0.067 R), at 32 to 4 (0.1 R); past that it drops below 0.1, and
  `n_radial` 16 folds at `n_arc` 8.
- **Nobody is warned.**  `Wye.validate` scores the layout's block
  corners: 0.401 for the 120° wye, against 0.06–0.117 meshed.  The
  wye has no meshed SJ check, and `check_quality()` says OK (minSICN
  0.016 at `n_arc` 12).  The only warning is the predicted
  non-orthogonality one every wye gets.  Task 0268's wyes, predicted
  against meshed: 30° 0.065 / 0.064–0.065; 60° 0.211 / 0.156; 90° 0.361
  / 0.159–0.164; 120° 0.401 / 0.060–0.117.

## 8. Proposed hexmesh actions

| Area | Action | Source |
|---|---|---|
| Sweep frames (`Closure`, Spline pipe) | Replace the rotation-method transport with double reflection | §1 |
| `MiterBend` | Ellipse joint face internal to the fitting; decide oblique stations in `Sweep` vs. own template | §2.3 |
| Tee and lateral | Replace the perpendicular saddle with general $s(\varphi)$ (angle $\alpha$, offset $h$) | §3.1 |
| Tee side corners | Split main-pipe outer arc at $\pm\arcsin(r/R)$ inside the template; define the `n_arc` sub-arc rule | §3.2 |
| Y-junction (Stage 6) | Separation half-planes / butterfly as internal block faces; Hermite anchor edges | §4.4 |
| `n_outer` choice | Test whether `n_outer = 4` + π/4 interface roll suffices at the wye | §4.4 |
| Quality gates | Report min scaled Jacobian and NES next to SICN; set limits per fitting | §4.2, §4.4, §7.1 |
| Flow validation | OpenFOAM loss-coefficient runs for laterals (30–90°) against the Štigler data; acceptance test for equal-diameter tee | §7.2 |
| `n_outer` | Done (task 0088): `n_outer = 8` is the sub-partition; connectivity unchanged, nodes set after `generate(2)` | §9.2 |
| Density change | Refinement-transition fitting (×2 per direction) or declared non-conformal break; design decision first | §9.3–9.4 |
| Local refinement | Single-sheet (pillow) insertion inside a fitting, ending on the outermost wall; ports unchanged | §9.5 |
| Port-face compatibility | Classify port-face pairs (classes 0–3) by mesh signature in `validate()`; decision 0011 (proposed) | §9.6 |
| Stenosis benchmark | Varying-radius sweep (decision 0008); OpenFOAM validation against the Varghese/Purdue data | §7.3 |
| Wye wall projection (speed) | Vectorise `Skeleton.to_wall`: march and bisect a curve's points together with the vectorised `Skeleton.distance`, instead of scalar `nearest` (83 392 calls for 4 layouts; one layout 0.55–0.67 s after 0112's cache).  **Moves wye wall nodes by rounding**, so it is a deliberate, changelogged mesh change after a release: measure the speed-up first; replace the byte-identical gallery check by a node-position tolerance for wye meshes; say in CHANGELOG that wye meshes change (0115's stability statement).  Held by design, 2026-11-08 | task 0112, Q1 |

---

## 9. Changing topology along a network

What can change between two interfaces of a network, and at what cost.
Organized by the dual view of a hex mesh from
[`harris_and_benzley_etal_2004`].

### 9.1 The dual view: twist planes and hex sheets

Every hex is the intersection of three **twist planes**, the surfaces of
the mesh's dual (the "spatial twist continuum").  The cells cut by one
twist plane form a **hex sheet**.  In 2-D the planes reduce to **chords**,
each running through one row or column of quads.  A twist plane either
ends on the domain boundary or closes on itself.  It cannot end inside
the mesh.

Two consequences matter for hexmesh:

- **Changing block boundaries changes nothing in the mesh** if the new
  boundaries lie along existing grid lines.  No twist plane is added or
  removed.
- **Changing a node count changes the twist planes.**  New planes have to
  start somewhere inside the domain.  The only way to do that is to turn
  a plane back 180°, which creates *transition* cells with irregular
  vertices.

### 9.2 `n_outer` as a sub-partition (no mesh change)

With `n_arc` even, the `n_outer = 4` face already has grid lines through
0°/90°/180°/270°: the middle line of each ring patch, and the two centre
lines of the core.  Cutting along them gives 8 ring patches and a 2×2
core, with **the same twist planes**, so the same node connectivity.
Node positions on the new cut lines may move slightly once they become
explicit curves.

This differs from the current `build_oh_circle8`.  It builds an 8-arc
inner boundary and one 8-sided centre patch (`faces/oh_circle.py:34–36`).
That's a different mesh, and it's the DESIGN §9 deviation.

If `n_outer = 8` is defined as the sub-partition:

- `n_outer` stops being a mesh-topology parameter and becomes a block
  partition, chosen per fitting as the finest any of its ports needs;
- the DESIGN §10 question "`n_outer` per network or per interface"
  becomes moot;
- tee tips and wye split planes land on block corners without a
  π/4 roll.

**Measured 2026-11-02** (design session; gmsh 4.12.1, hexmesh
`6309d2c`).  Reference: `build_oh_circle` (`OH_RATIO` 0.6, bulged inner
sides), meshed in 2-D.  Candidate: the same face cut along the 0°/90°/
180°/270° grid lines into 8 ring patches and a 2×2 core, every cut a
straight line, counts and grading as the full patches imply.  Nodes
matched by position, then element→node sets compared.

| `n_arc` / `n_radial` / `radial_grading` | nodes, quads | connectivity | max shift, core | max shift, ring |
|---|---|---|---|---|
| 4 / 2 / 1.0 | 57, 48 (both) | identical | 4.2e-3 R | — |
| 8 / 4 / 1.2 | 209, 192 | identical | 4.2e-3 R | 2e-15 R |
| 16 / 8 / 1.1 | 801, 768 | identical | 4.2e-3 R | 2e-15 R |
| 24 / 12 / 1.05 | 1 777, 1 728 | identical | 4.3e-3 R | 2e-15 R |
| 48 / 24 / 1.0 | | | 4.3e-3 R | 2e-15 R |

- **Connectivity is identical** at every resolution: the sub-partition
  adds no twist planes, as §9.1 predicts.
- **The ring cuts are exact.**  A ring patch's middle isoline is the
  straight radial on the axis, with the radials' own distribution
  (progression included), so a straight cut line meshed like the
  radials reproduces it.
- **The core cuts are not.**  The core's middle isoline is straight but
  its nodes aren't uniform: with the bulged sides (arc radius ρ about
  the opposite axis point, half-angle θ₀, corner half-width
  c = `OH_RATIO`·R/√2, side midpoint x_m), the isoline is
  y(s) = ρ sin(θ₀ s) + s (x_m − c), s ∈ [−1, 1].
  A uniform straight cut misses it by up to 0.0043 R (s ≈ 0.57).  That
  is a fixed absolute offset: 2 % of the local spacing at `n_arc` 4,
  10 % at `n_arc` 24.
- **Placing the cut nodes exactly is enough** (for a Coons patch; not
  for gmsh's fill: see *Built* below).  A Coons patch restricted
  to a sub-rectangle is the Coons patch of that sub-rectangle (the
  part not interpolated from the u-boundaries is linear in u).  So
  with the cut-line nodes on the full patch's isoline, every interior
  node matches.  The ring halves, whose cuts are exact, confirm it to
  round-off.

So decision 0005 B holds, on one condition: the core cut-line nodes are
placed at the full patch's (discrete) TFI isoline.  That isoline is
known before GMSH from the boundary nodes, for any O-H shape.

**Built (task 0088, 2026-11-11; `tests/core/test_n_outer_partition.py`).**
- **gmsh's transfinite fill isn't a Coons patch.**  It parametrises a
  patch by the averaged segment lengths of opposite sides, so a
  sub-patch isn't the restriction of the full patch: exact cut lines
  alone leave the sub-patch interiors 1.3e-4 R off.  hexmesh sets the
  partition's nodes after `generate(1)` (cut lines), `generate(2)`
  (sub-patch interiors) and `setOrder(2)`, and records them as
  `corrections[...]["sub_partition"]`.  Largest move: 2e-4 m on R
  0.05 m (4e-3 R, 0.04–0.14 local edge lengths); 0.026 R with `arc_bump` 1.3
  (gmsh meshes the halves uniformly, then they take the full sides'
  nodes).  `docs/integrations/gmsh.md` has the fill convention.
- **Same mesh:** connectivity identical and nodes ≤ 2.7e-15 R in 2-D
  (circle, 2:1 rectangle, `n_arc` 8 and 24, graded, bumped, a miter
  station, a blend station) and ≤ 4e-15 R in one-layer 3-D slabs (bend,
  miter, rectangle bend, reducer, transition, spline).
- **Multi-layer `Straight`:** identical connectivity, 1.4e-7 R apart.
  The exact extrusion is 1.3e-7 R from the 4-corner mesh and 2.7e-9 R
  from the 8-corner one: gmsh fills a curved face's interior in that
  face's own parameter space, and the cut faces are closer to flat.
- **Order 2:** arcs identical to 3.7e-13 R; an `n_outer = 8`
  `Transition`'s mid-face nodes differ by up to 4e-4 R.
- Every `n_outer = 4` example mesh is byte-identical to before.

### 9.3 Node-count changes: twist-plane insertion [`harris_and_benzley_etal_2004`]

The paper refines all-hex meshes conformally by inserting twist planes
that close on themselves (3-D "spheroids") or end on the boundary.  Each
refinement direction is a separate step inside one sheet or a pair of
sheets:

| Operation | Edge split | Hexes per target hex | Templates |
|---|---|---|---|
| Single sheet | 1 → 3 | 27 | main (8 marked nodes), face transition (4), edge transition (2) |
| Parallel sheets | 1 → 2 | 8 | main (4 marked nodes on a face), edge (2), corner (1) |
| Combination | parallel, then single | — | parallel templates split at ⅓ edge length, then single-sheet |

Transition cells sit where the inserted plane turns back.  They always
have lower quality than the original cells.  Quality is worst where two
transition zones overlap.

**Restrictions** in the paper:

- the target region must be **convex**, because a concave region forces
  the inserted plane to self-intersect;
- parallel-sheet refinement needs the two sheets to stay **parallel**.
  Sheets that cross or diverge, common in unstructured meshes, force
  early turn-backs.

**Quality** (shape metric: 1 ideal, 0 degenerate; min before → after,
then after Mesquite mean-ratio smoothing):

| Case | Original min | Refined min | Smoothed min |
|---|---|---|---|
| Single sheet, element group (Fig. 7b) | 0.726 | 0.294 | 0.312 |
| Combination, along a curve (Fig. 17b) | 0.612 | 0.306 | 0.447 |
| Parallel sheets, along a curve (Fig. 17c) | 0.612 | 0.417 | 0.416 |
| Single sheet, along a curve (Fig. 17d) | 0.612 | 0.166 | 0.257 |

The base meshes in the paper are unstructured, and the authors rely on
smoothing.

### 9.4 What this means for a density change in a pipe

- **Axial count** (`n_layers`) is already per fitting (A5).  Axial twist
  planes are cross-sections, and they can end at any slab.  No
  transition is needed.
- **Angular count (`n_arc`)** and **radial count (`n_radial`)** form sheet
  families that run along the whole pipe:
  - angular sheets cross the core and end on the wall at both sides;
  - radial sheets are the concentric O-rings.
  Doubling one of them means inserting new planes that come in through
  the downstream interface and turn back inside a **transition slab**.
  That is the paper's parallel-sheet case (×2), and the single-sheet
  case gives ×3.
- **The paper's restrictions largely vanish in hexmesh.**  In a
  structured O-grid pipe, every sheet family is regular and parallel,
  and the transition region (a full cross-section slab) is convex.  The
  paper's difficulties come from unstructured base meshes.  This is
  reasoning, not tested.
- **Quality without smoothing** is the open risk.  Smoothing is ruled out
  (§5, DESIGN A2).  The paper's best unsmoothed transition minimum was
  0.417, from an unstructured base.  A structured base with analytically
  placed template nodes might do better, but that is unmeasured.
- **Realisation in GMSH** needs one of:
  - each transition cell as its own one-cell transfinite block, built
    through the §6.1 block registry (could mean thousands of OCC volumes
    per slab);
  - or the slab's elements written directly into a discrete GMSH volume,
    with nodes shared with the neighbouring interfaces.
  Either is a new fitting kind.
- **DESIGN A5** says density is "solved globally".  A transition fitting
  would change that to "solved per zone".  Zones would be separated by
  declared refinement fittings, with fixed ratios (×2 or ×3) between
  them.
- **The alternative** is a declared non-conformal break, coupled with
  OpenFOAM AMI.  That is the same scope question as decision 0003,
  option C.
- **Published precedent for refinement transitions along a tube**
  [`livesu_and_muntoni_etal_2016`] (full text read 2026-10-28, §5):
  - "cones" are conforming **2×2 → 4×4** (and 1×1 → 2×2) cross-section
    subdivision transitions placed along a skeleton limb.  Two in series
    give a 4² scaling.
  - Where to subdivide is solved globally as an integer linear program:
    neighbours split equally, and a cone's base splits once more than
    its tip.
  - Cones are allowed only on terminal limbs, so no loop can make the
    system unsolvable.  That's the same issue a density switch in a
    looped hexmesh network would meet.
  - Their meshes are smoothed afterwards (the interior is optimised), and
    their sections are polycube-like quads, not O-H.  So the scheme is a
    pattern to adapt, not a drop-in.

### 9.5 Single-sheet insertion in swept meshes: cleave and fill [`borden_and_benzley_etal_2000`]

**Method.**  Refinement aimed specifically at **swept** meshes:

1. Choose a path of nodes across the source or target mesh.  The paper
   uses a weighted Dijkstra search that prefers few nodes, few turns, and
   paths away from the surface.
2. Project the path along the sweep over a chosen range of sweep layers.
   This gives the "cleaved plane".
3. Split ("cleave") the mesh along that plane, and fill the gap with a
   **pillow**: one new layer of hexes with the same connectivity as the
   cleaved surface.

In dual terms (§9.1), each operation inserts **one** new sheet (+1 cell
across it), not a ×2 or ×3 multiplication as in §9.3.  The sheet ends
where it emerges on a surface, or closes on itself.  Variants:

- cleaving along the sweep or across it;
- *internal* cleaving: a closed loop of nodes at a fixed number of
  intervals from the linking surfaces, projected through the volume, so
  the linking (side-wall) surfaces stay untouched;
- *totally contained*: the cleaved volume and pillow sit inside the mesh,
  so no boundary changes at all.

**Motivating case.**  Tapered sweeps.  With the same intervals at both
ends of a sweep whose cross-section changes size, cells on one side get
poor aspect ratios.  Inserting sheets where the section is large fixes
that.  The paper reports, for a wedge model, average aspect ratio 1.956
before and 1.441 after cleave, fill and smoothing; maximum 2.683 before
and 1.857 after.  The table is garbled in the text extraction, so check
these against the PDF.  Smoothing is part of the method throughout.

**What it means for hexmesh.**

- **Local refinement without touching interfaces.**  A sheet that runs
  over only part of a sweep must end somewhere.  If it ends on the
  **outermost wall** (a true boundary), or closes on itself, the fitting's
  port faces are unchanged.  A fitting could then add resolution inside
  itself, e.g. near a tee or bend exit, while A5's global `n_arc`/`n_radial`
  stays intact at every interface.  In a multi-layer (CHT) pipe the sheet
  must cross *all* layers out to the outermost wall.  Ending on the
  fluid/wall interface would make that interface non-conformal.
- **Extra O-rings locally.**  In an O-grid, the paper's internal loop at k
  intervals from the wall is an O-ring.  Pillowing it over a few slabs
  adds a ring layer there.  This adds +1 radial cell per radius inside
  the segment, and +1 axial cell at each segment end where the pillow
  closes.  Grading (tasks 0000–0002) covers most near-wall needs more
  cheaply.
- **High-ratio reducers and head nozzles** (decision 0003, cases 1–2) are
  tapered sweeps, the paper's motivating case.  Sheets that start inside
  the large end and end on the wall would reduce the circumferential size
  jump without changing either port.
- **Path search is not needed.**  In a structured O-grid every candidate
  path is a known grid line or ring.  The Dijkstra step, which is most of
  the paper, doesn't transfer.
- **Same open risk as §9.3.**  Pillow corners are irregular vertices, and
  the paper smooths afterwards.  Quality with analytic node placement and
  no smoothing is unmeasured.
- **Limits** (stated by the authors):
  - internal cleaving must lie in one sweep layer, i.e. along the sweep;
  - it doesn't handle holes;
  - coarsening is future work.
  The 2004 paper (§9.3) calls pillow-based refinement limited in "control
  and scale".

**Compared with §9.3.**  Twist-plane templates multiply a region's counts
(×2 or ×3), which suits *density breaks* between zones.  Cleave and fill
adds single sheets along sweeps, which suits *local refinement inside a
fitting* with unchanged ports.  The two are complementary.  Both put
irregular vertices where a sheet turns or ends.

### 9.6 Connecting two faces of different topology

**Question.**  Can a fitting have port faces whose quad meshes differ,
and still fill the volume between them with conformal hexes?  On a
single interface the answer is always no: under A1 both sides share one
face mesh.  The question is only about fittings.

**Existence: settled, but not practical.**
- **Ball-shaped volumes** [`mitchell_1996`]: a quad mesh of a sphere
  admits a compatible all-hex fill **iff it has an even number of
  quads**.  The proof is not constructive.
- **Size** [`eppstein_1999`]: a fill with O(n) hexes always exists.  Its
  buffer-layer construction gives unusable cell quality.
- **Non-ball volumes** [`erickson_2014`]: a fill exists iff the quad
  count is even **and no odd cycle of the boundary mesh bounds a surface
  inside the domain**.  It can be built in polynomial time.  This matters
  for hexmesh: every shell layer of a pipe (wall, insulation) is a
  **solid torus** (annulus × length), not a ball, so Erickson's
  condition, not Mitchell's, is the right check per layer.  For hexmesh's
  annuli the loop around the pipe has 4·`n_arc` quads, which is even.
- **Small cases** [`verhetsel_and_pellerin_etal_2019`,
  `verhetsel_2024`]: computer search for minimal fills.
  - All 54,943 even quadrangulations of the sphere with up to 20 quads
    were filled with at most 72 hexes.
  - The general bound improves to 78n hexes (from 5396n).
  - The thesis builds the first geometric meshes with planar faces for
    Schneiders' pyramid and the tetragonal trapezohedron.
  The technique (quad flips ≙ hexes glued to the boundary, plus shelling)
  is a way to **find** small transition templates by machine instead of
  designing them by hand.

**Practice: matching two existing meshes** [`staten_and_shepherd_etal_2008`,
`staten_and_shepherd_etal_2010`, `chen_and_gao_etal_2016`].
- "Mesh matching" makes a non-conforming hex-to-hex interface conforming
  by locally changing one or both meshes.  Chords of the two interface
  meshes are paired.  Sheets whose chords lie on the interface are then
  inserted or extracted recursively until every chord has a partner.
- The operations used:
  - pillowing;
  - **sheet inflation**, an extension of pillowing for sheets that
    intersect or touch themselves;
  - sheet extraction, dicing and column collapse.
- Chen et al. extend it to interfaces with internal loops and
  self-intersecting sheets.
- **Difference from hexmesh:** chords are paired by a geometric
  **distance threshold**, because the two meshes were built
  independently.  DESIGN P2 forbids that.  In hexmesh both port faces are
  generated from known specs, so chords can be paired **combinatorially**,
  by layer, family and index (§9.1).

**Transition templates for count changes** [`pitzalis_and_livesu_etal_2021`,
`livesu_and_pitzalis_etal_2022`].
- Grid-based hex meshing converts adaptively refined (2:1) grids into
  conforming hexes with dual transition schemes.
- Livesu et al. 2022 list every transition configuration, show that
  earlier schemes miss some and are asymmetric, and choose a minimal set
  that always gives edge valence 3–6.  Edge valence bounds the achievable
  scaled Jacobian (their Fig. 2).
- Pitzalis et al. 2021 (read in full) define the two conditions an
  adaptive grid must meet before dual transition schemes can turn it
  into conforming hexes:
  - **balancing:** adjacent cells differ by at most one refinement
    level (×2).  It is local and enforced by iterative splitting.
  - **pairing:** every cluster of face-adjacent cells of equal size has
    an **even number of cells along all its sides**.  It is non-local.
    Octree methods enforce it with tree rules that over-refine.
  - Their method assigns refinement to grid **vertices** (each controls
    its 2×2×2 incident cells, so clusters are even by construction) and
    resolves conflicts with linear constraints.  This gives a binary
    integer program, solved locally and interleaved with balancing
    (Gurobi).
  - Result: never more refinement than octree pairing, and about half
    the extra cells on average.
  - **Stated limitation, relevant to pipes:** a **closed ring** of
    refined cells may be thickened unnecessarily.  A ring exposes no
    side with an odd count, but the local vertex formulation can't see
    the global cycle.  The authors conjecture an edge-based formulation
    might fix it, and leave that open.
  - Input grids are Cartesian (regular, adaptive, or polycube-sampled).
    Whether the schemes carry over to irregular vertices, such as an
    O-grid's core corners, is not addressed.
- Code is public (`gen-adapt-ref-for-hexmeshing`).  These are the modern
  successors of Schneiders- and Harris-style templates (§9.3), for
  Cartesian grids.  Inside one block of a structured pipe, the local
  structure is Cartesian, so the schemes should apply per block.  This is
  unverified at block corners (valence 3/5).

**Classification of a port-face pair** (my framework, built on the dual
view of §9.1 and the operations above):

| Class | Chords of A vs B | Fitting must | Examples |
|---|---|---|---|
| 0 | identical (only geometry or block boundaries differ) | sweep; every sheet continues | Reducer; circle ↔ rectangle (0009); `n_outer` sub-partition (0005) |
| 1 | differ by closed loops | insert or remove a capped sheet (pillow / sheet inflation) | O-H face ↔ single-patch square; layer termination (0006, sheets end on the end-annulus wall) |
| 2 | same pattern, different counts | sheets start inside by turning back: refinement templates, fixed ratios | `n_arc`/`n_radial` density breaks (0003) |
| 3 | no acceptable conformal fill | declared non-conformal joint | equipment, 0003 option C |

**For hexmesh.**
- The class is pure combinatorics on the two port faces' chords, so
  `validate()` could compute it **before GMSH**.  It would then either
  pick the required transition (class 0: any sweep; 1/2: a named template
  or a rejection) or demand a declared joint (class 3).  This would
  replace "port types must match exactly" with a check that explains
  *what* is missing.
- **Existence is never the blocker** for pipe sections: even counts hold
  by construction (4·`n_arc` around, `n_arc`² core).  The blockers are
  template availability and cell quality without smoothing.
- **Machine-searched templates** (Verhetsel) are a route to class 1/2
  transition templates with known minimal hex counts.  Geometric quality
  would still need checking.
- A **density solve over the whole network as an integer program**
  (Pitzalis) is a natural formulation if A5 ever moves to
  density-per-zone with fixed transition ratios (decision 0003).
- **Pairing gives checkable parity rules for a ×2 density break**
  (derived here, untested).  Refining everything downstream of a
  transition slab makes the refined cluster a full cross-section:
  - around the pipe, every ring is a **closed ring**, so it exposes no
    side and the angular direction is free.  This is the case Pitzalis's
    local solver handles poorly, so don't reuse their solver for it;
  - across the section, the cluster's sides are each layer's radial span
    and the core's sides, so **`n_radial` (per refined layer) and `n_arc` must
    be even** on the coarse side;
  - along the pipe, the refined zone must be an even number of coarse
    cells long, or reach the network boundary.
  All three can be checked in `validate()` before GMSH.  The irregular
  core corners (valence 3/5) are not covered by the paper.

**Status:** the classification and its use in `validate()` are my
proposal and are untested.  The cited results come from abstracts and
the downloaded papers.  The Staten papers were read only through their
abstracts and patent text: no open copy was found (OSTI refused the
connection).

### 9.7 A shorter switch between the O-H and H layouts (surveyed and measured 2026-12-25, design session)

**Why.**  Task 0251's intake plenum stayed O-H: on an H plenum, the
switch legs a duct tap embeds at its main ports made each tap take
233 mm, against a 90 mm bore spacing.

**What sets the length** (`switch.py`, `limits.py`): L ≥ max(1.25 t,
Δ / 0.4, t + Δ / 1.0), t the O-H ring's thickness, Δ the largest shift
of a wall node between the O-H face and a graded H face.
- **1.25 t:** the cap block is one t deep, so that the three slants
  meet at C's corners at 45°, a cube O-grid's corner, min corner SJ
  1/√3; the core block needs some length (task 0085).
- **Δ / 0.4:** on a graded H face the wall nodes cluster at the corners,
  and the side blocks shear by Δ / L (task 0086).

**Measured** on the plenum (120 × 80 mm, `n_width` = `n_height` = 8, a
round 45 mm tap on the wide face; `validate()`, run length per side):

| plenum | switch leg | shortest run per side that validates |
|---|---|---|
| O-H | none | 45 mm |
| H, uniform | 20 mm (1.25 t, t = 16 mm) | 60 mm |
| H, graded (first cell 2 mm) | 54 mm (shear: Δ = 21.5 mm) | 100 mm |

So the graded wall's shear term, not the topology, costs most.

**What the literature offers.**  Pillowing (§9.6;
[`mitchell_and_tautges_1995`]) inserts a sheet of cells inside existing cells, with no length of
its own; the quality of the new layer depends on how far the old cells
are shrunk to make room.  hexmesh's switch is such a pillow, given an
axial length so that its corner cells keep 1/√3.  Nothing in the
literature read gives a better corner than the cube's.

**The trade, estimated** (straight edges, not meshed): a cap of depth
d < t makes the slant at C's corner (t, t, d), and that corner's scaled
Jacobian d / √(2t² + d²):

| d / t | 1 (today) | 0.75 | 0.5 | 0.25 |
|---|---|---|---|---|
| corner SJ | 0.577 | 0.469 | 0.333 | 0.174 |

A tee's junction cells are 0.26–0.51 (§7.21's table), so a cap of
0.5 t would cost no more than the junction next to it.

**What this means for hexmesh:**
1. **A cap depth below t** is the lever for uniform H walls: at 0.5 t
   the plenum's leg falls from 20 to about 12 mm.  It needs a probe:
   the estimate ignores the core block and the mesh.
2. **For graded H walls, the grading change is the cost.**  Two ideas
   to measure: carry the H face's wall grading on the O-H face's outer
   ring inside the junction, so that no wall node shifts (the shear
   moves into the ring, in the face); or let the shear limit follow
   the measured SJ table (`SWITCH_SHEAR_SJ` drops to 0.501 at 0.4, so a
   higher limit means a lower floor).
3. **Order:** after 1.0.  O-H plenums work today; the gain is for H
   ducts with many taps.

---

## 10. Flow restrictions: how the literature handles them

Context: decision 0021 (staged plan for orifices, nozzles, venturis and
beyond).  Searched 2026-10-27.  Most sources were read through
abstracts and repository records, not full text; the claims below are
marked where they rest on snippets.

### 10.1 Standards and the reference text

- **ISO 5167** (parts 1–4: general, orifice plates, nozzles and Venturi
  nozzles, Venturi tubes) and **ISO/TR 15377** (non-standard devices:
  quarter-circle, conical-entrance, eccentric orifices) set geometry,
  installation and discharge coefficients.
- The orifice discharge coefficient is the **Reader–Harris/Gallagher
  equation**, a function of β, Re_D and tapping positions; background
  in NEL's 1996 paper
  ([NFOGM copy](https://nfogm.no/wp-content/uploads/2019/02/1996-24-The-Orifice-Plate-Discharge-Coefficient-Equation-Reader-Harris-NEL.pdf)).
- [`reader_harris_2015`] (Springer) explains the reasoning behind the
  ISO 5167 rules, which the standard itself rarely gives.
- **Validity limits:** orifice correlations hold for turbulent flow
  (Re_D ≳ 5 000).  For ISO 5167-4 Venturi tubes two summaries give
  different lower limits (2 × 10⁴ and 2 × 10⁵); check the edition before
  relying on either.  The standard also notes machined-convergent
  Venturis outside its predicted coefficients by 2 % or more.

### 10.2 How devices are simulated

- **Concentric devices are usually 2-D axisymmetric.**  OpenFOAM users
  build wedge meshes with `blockMesh`; commercial studies use 2-D
  axisymmetric RANS.  Full 3-D is used when symmetry is broken:
  installation effects, eccentric plates, V-cone supports, valves.
- **Turbulence models (RANS):**
  - SST k-ω tracks the ISO coefficients better than realizable k-ε,
    whose deviation reached about 4.9 % in one study; mesh uncertainty
    there was assessed by GCI (up to about 4 %)
    ([report hosted at Unicamp](https://sites.fem.unicamp.br/~phoenics/EM974/PROJETOS/Temas%20Projetos/ORIFICE%20PLATE%20FLOW%20METER/402%20orifice%20plates%20Balino.pdf);
    snippet).
  - [`shah_and_joshi_etal_2012`] used OpenFOAM 1.6 with standard k-ε,
    validated against the LDA measurements of Nail (1991) and Morrison
    et al. (1993) from Texas A&M, plus their own pressure-drop data.
  - Other RANS studies report the discharge coefficient within about
    4–6 % of experiment, usually under-predicted (snippets).
- [`tukiman_and_ghazali_etal_2017`] (read 2026-10-28, CC-BY, PDF in
  `docs/papers/`): a commercial-code RANS study of an orifice.
  - **Setup:** D = 12.3 mm, d = 5 mm (β ≈ 0.41), plate 2 mm thick;
    246 mm upstream and 494 mm in total; water, uniform inlet at
    0.38 m/s (Re_D ≈ 4 700).  Standard k-ε, first-order schemes,
    740 000 unstructured hexahedra.
  - **Weak as a reference:** results are qualitative only (velocity and
    pressure along the centreline, the vena contracta position).  There
    is no discharge coefficient, no grid-convergence study and no
    measured data.
  - **Useful as:** a concrete orifice configuration for a hexmesh example
    once decision 0021 stage 1 exists.  It also leads to Shan et al.
    (2016, Chem. Eng. Sci. 152:497–506), PIV of orifice flows across β
    (not checked).
- **What is reported:** discharge coefficient against Re and β; vena
  contracta position; the downstream jet, recirculation and reattachment;
  pressure-loss coefficients.

### 10.3 Low Reynolds numbers and laminar flow

- [`johansen_1930`]: the classic measurements of pipe-orifice
  discharge coefficients at low Reynolds numbers.
- [`hollingshead_and_johnson_etal_2011`]: RANS plus experiments for
  Venturi, standard concentric orifice, V-cone and wedge meters at low
  Re.  Venturi, V-cone and wedge coefficients fall quickly with
  decreasing Re; the orifice's coefficient first **rises to a maximum,
  then drops sharply**.
- A 2023 study tests cylindrical orifices in laminar flow at β = 0.5,
  Re about 450–1 400, noting the coefficient varies strongly with Re
  below about 10 000
  ([Scientific Reports](https://www.nature.com/articles/s41598-023-42451-0)).
- Plate thickness matters more at low Re (thin plates show a stronger
  Re dependence; snippet).

### 10.4 Installation effects: the upstream network matters

- Bends upstream of a meter distort the profile and create swirl.  Two
  close-coupled out-of-plane 90° elbows give a single-direction swirl
  that persists far downstream; a single elbow gives a counter-rotating
  pair.  Errors of several per cent are reported for high-β orifices,
  and straight-length recommendations reach 40–60 D (industry and vendor
  sources; to check against ISO 5167-2 tables and AGA-3).
- Headers produce similar 3-D disturbances
  ([IMEKO TC9 2003](https://www.imeko.org/publications/tc9-2003/IMEKO-TC9-2003-042.pdf)).
- CFD is used to quantify these errors, including uncertainty
  quantification over elbow distance and meter orientation (polynomial
  chaos; [PTB-related study](https://www.researchgate.net/publication/305820958_Simulation-based_determination_of_systematic_errors_of_flow_meters_due_to_uncertain_inflow_conditions)):
  the sickle-shaped profile behind elbows rotates with the inflow.

### 10.5 Perforated plates, flow conditioners, valves, eccentric plates

- **Perforated plates:** [`malavasi_and_messa_etal_2012`] measured
  pressure-loss coefficients against equivalent diameter ratio, hole
  thickness and number of holes, compared with ISO 5167-2 single-hole
  values.
- **Flow conditioners** (19-tube bundle in ISO 5167, Zanker, NOVA, NEL,
  others): judged by the ISO criteria (axial velocity within ±5 % of
  fully developed, swirl below 2°).  Tube bundles kill swirl but leave a
  flatter profile; Zanker plates have a loss coefficient above 5.
  Experimental LDA profiles behind five perforated plates
  ([PTB, IMEKO 2000](https://imeko.org/publications/tc9-2000/IMEKO-TC9-2000-008.pdf));
  a numerical comparison of NOVA, NEL and Zanker plates at Re 2.5 × 10⁵
  ([Metrologie 2015](https://cfmetrologie.edpsciences.org/fr/articles/metrology/pdf/2015/01/metrology_metr2015_03005.pdf)).
- **Valves:** butterfly-valve CFD predicts flow coefficients well at
  mid openings (30–60°) and poorly at small openings; meshes are
  hex-dominant unstructured, refined at the disc; convergence checked by
  Richardson extrapolation in some studies (snippets; vendor validation
  cases follow Song and Park's butterfly-valve study).
- **Eccentric and segmental plates:** mostly experimental.  ISO/TR 15377
  gives C = 0.629 for a fully eccentric plate at β = 0.6
  ([NEL 2005](https://nfogm.no/wp-content/uploads/2019/02/2005-04-Estimation-of-the-Measurement-Error-of-Eccentrically-Installed-Orifice-Plates-Barton-National-Engineering-Laboratory.pdf));
  about 600 tests on eccentric and segmental plates in a
  [Surrey thesis](https://openresearch.surrey.ac.uk/esploro/outputs/doctoral/Flow-measurement-with-eccentric-and-segmental/99512020602346).
  No CFD study of them was found.

### 10.6 What this means for hexmesh

1. **The niche is the network, not the device.**  For a concentric
   device alone, a 2-D axisymmetric wedge mesh is the academic baseline,
   and hexmesh's 3-D mesh adds cost, not accuracy.  hexmesh's value is
   the device *in its piping*: elbows, headers and the meter in one
   conformal all-hex mesh, which is exactly what installation-effect
   studies need (10.4).
2. **A laminar orifice case is possible before any turbulence model.**
   Johansen (1930), Hollingshead et al. (2011) and the 2023 laminar
   study give low-Re data, so stage 1 of decision 0021 can be validated
   with the laminar pipeline of tasks 0020/0033–0035.
3. **Turbulent accuracy is limited by RANS, not the mesh.**  Typical
   discharge-coefficient errors are 2–6 % with SST k-ω doing best, so
   turbulent gates should be set from that, and judged with GCI
   (decision 0015).
4. **A showcase case:** two out-of-plane elbows upstream of an orifice,
   compared against the ISO straight-length requirements and published
   installation-effect data.  It uses only bends, straights and the
   stage-1 orifice.
5. **Stage 4 is confirmed as outside the swept model:** perforated
   plates, conditioners and valves are meshed unstructured in the
   literature, and judged by loss coefficients and profile criteria.
6. **Eccentric and segmental plates** have experimental data but no
   CFD literature found: an opportunity, but low priority.

---

## 11. Pipe-in-pipe, umbilicals and rod bundles (surveyed 2026-11-01, design session)

Three cross-sections beyond a single pipe with concentric shells.  No
published method gives a conformal all-hex 3-D mesh of an umbilical.
Rod bundles have one: slice-and-stack, then mesh deformation.

### 11.1 Two topologies

- **Concentric (pipe-in-pipe):** one core, nested annuli.  The layer
  stack covers it.
- **Multi-core:** N circular inclusions inside one outer boundary.
  - The region between the inclusions is multiply connected.
  - The 5-patch O-H face can't represent it: it needs a new section
    type.
  - Umbilicals, nuclear rod bundles, tube-bundle heat exchangers and
    multi-core cables are all this topology.  **What differs is which
    regions are fluid:**

| | inclusions | between them | outer boundary | axial features |
|---|---|---|---|---|
| **Umbilical** | tubes: **fluid** inside a steel wall; cables: solid layered | solid filler (PVC, PE profiles) | circular sheath | helical lay; terminations, bend stiffeners |
| **Rod bundle** (nuclear fuel) | solid rods (fuel, gap, cladding) | **fluid**: coolant in narrow gaps (pitch/diameter 1.1–1.3) | hexagonal or square duct (wrapper) | helical wire wraps or spacer grids |
| **Tube-bundle heat exchanger** | fluid (tube side) | fluid (shell side) | circular shell | baffles |

### 11.2 Pipe-in-pipe

**Construction:**
- an inner flowline;
- an annulus: air, a partial vacuum, a different gas, or microporous
  insulation;
- an outer carrier pipe.

**Axial features:** bulkheads seal the annulus at intervals, and
spacers or centralisers carry the inner pipe; they are designed to
limit heat transfer ([USPTO 10221983], [USPTO 11280442]).

**Performance:** an overall U of 0.5–1 W/m²K, below 0.5 with a partial
vacuum or another annulus gas (OE Digital, "Pipe-in-pipe solutions").

**Bundles:** a carrier pipe may hold several inner pipes and
umbilicals, free to slide axially.  Subsea 7 quotes depths of about
1100 m with a carrier and 1400+ m for open carrierless bundles (*Deep7*,
May 2013).  A carrier bundle is multi-core.

**Fit with hexmesh:**
- the section is a layer stack;
- a gas annulus is a second fluid region (CHT with two fluids; check
  that a shell may be a fluid);
- a bulkhead is a layer changing material along the run (decision 0021
  stage 1: layer name vs material);
- spacers are local features.

### 11.3 Umbilicals

**Thermal analysis is 2-D:**
- coupled electro-thermal-fluid models, where the fluid inside the
  tubes changes the section temperature strongly; insulation ageing
  mainly shifts the maximum temperature (CAST journal);
- steady thermal analysis, then thermo-elastic, which differs from a
  purely mechanical one (OMAE 2019-96195);
- finite elements over a central pipe, a PVC matrix, metal tubes, power
  and fibre-optic cables (IEEE ECCE 2015);
- J-tube studies improve with convection inside the filler (OMAE
  session 04-01-05).

**Tools:** COMSOL cable cross-sections (JDR); SINTEF UFLEX for stress.

**Mechanics:**
- helical armours and tubes as slender beams with penalty contact,
  validated against tests (Sævik & Gjøsteen, *J. Appl. Math.* 2012);
- full 3-D FE with friction and contact (Lu et al., ASME 2017, DUT);
- the lay angle controls tensile and torsional stiffness, friction the
  bending stiffness (power-umbilical sensitivity study);
- CableCAD auto-meshes cable sections; large lay angles make
  non-circular "bean" sections (Sea Technology reprint).

**Helical geometry in general meshers:**
- pre-processors fall back to free triangulation (Edinburgh, helical
  shells, *Computers & Structures* 2014);
- long-pitch helices give huge tet meshes (eng-tips);
- sweep meshing can follow a helix when the section is constant
  (COMSOL, ANSYS forums).

### 11.4 Rod bundles

**Hex meshing methods:**
- **slice-and-stack:** a structured 2-D cross-section, extruded and
  stacked axially (KNS, M&C 2017);
- **straight first, then deform:** mesh the bare-rod bundle, then
  deform the mesh to follow the helical wire with radial basis
  functions.  Wire-wrapped assemblies are hard to mesh with good
  quality (*Front. Energy Res.* 2020, 10.3389/fenrg.2020.616890);
- **marked-and-separated:** the wire is described by locus equations
  rather than meshed geometry (sodium-cooled fast-reactor literature).

**DNS:** Nek5000 in hexagonal subchannels (arXiv 2308.15561) and a 5×5
square bundle at Re 19 000.  High-resolution validation data for
wire-wrapped bundles is scarce (INL NEUP abstract CFA-17-12502).

**What sets rod bundles apart from umbilicals:**
- the fluid is the narrow gaps, needing near-wall resolution on every
  rod, in every gap;
- the outer boundary is a polygon;
- lattices are large (37–271 rods);
- wire contact points are singular;
- spacer grids aren't sweepable at all.

It's a mature field with established tools and its own benchmarks.

### 11.5 Proposed hexmesh method (design session; not from the literature)

**Cell-decomposed sections:**
- give each inclusion a cell: the Voronoi cell of the inclusion
  centres, clipped by the outer boundary;
- mesh each cell as an O-grid around its circular inclusion, with the
  cell polygon as its outer outline.  That generalises decision 0026's
  circle-in-rectangle to circle-in-polygon;
- neighbouring cells share edges with equal counts, so the section is
  conformal by construction.

For a lattice the cells are the regular polygons: hexagons for a
triangular lattice, squares for a square lattice.  These are the
*rod-centred* cells.  Subchannel-centred cells are the dual.

**Helical lay as a twist:**
- every axial station is rotated by 2π per lay length;
- umbilical lay lengths of about 5–30 m against 0.1–0.3 m diameters
  give little skew;
- per-station frames already carry a roll.

**Scope:**
- umbilicals need straights, bends and splines, but no tees;
- rod bundles need straights only, but wire wraps (contact) and spacer
  grids are out of reach of a sweep.

**The hard part:** fittings sweep the 5-patch O-H face today.  A
multi-core section needs fittings that sweep **any** blocked section:
new port signatures, and the "topology must match" rule generalised to
a section's block graph.

### 11.6 Assessment

- **Pipe-in-pipe:** near-term, on the layer stack plus decision 0021
  stage 1 (bulkheads).
- **Umbilical bundles:** a new capability with no published competitor
  for 3-D conformal hex meshes.  3-D matters at terminations, bend
  stiffeners, J-tube entries and burial transitions; elsewhere 2-D is
  industry practice.
- **Rod bundles:** the same section machinery, but a crowded field.
  The value is narrower: bare or helically twisted bundles, for
  verification and teaching.  The production cases (wire contact,
  spacer grids) are beyond sweeping.  Nek5000 users are the audience
  (decision 0034).

## 12. Code structure: coupling and cohesion (surveyed 2026-11-02, design session)

hexmesh `8b0dc98`, 16 900 lines in `hexmesh/`, 671 tests.  Measured
with an AST import graph (module and package edges, cycles, fan-in and
fan-out, function-level imports, private names imported across
modules) and greps for shape-specific code.  The target is loosely
coupled capabilities, each with high cohesion.

### 12.1 What holds

- **The package graph is layered.**  `core` (shapes, specs, cross
  sections) depends on nothing above it: `core.shape` has fan-out 0 and
  fan-in 16.  `faces` → `core`; `assembly` → `core`, `faces`;
  `interchange` → `assembly`; `study` → `assembly`, `io`.  No two
  packages import each other.
- **GMSH is confined.**  The fitting descriptions (`fittings.py`,
  `tee.py`, `wye.py`, `duct_tap.py`) make no `gmsh` calls; they describe
  sweeps and `BlockLayout`s, and shared builders realise them (DESIGN
  §6.1).  `core` makes none.  GMSH calls live in `assembler.py` (30),
  `_occ.py` (15), `blocks.py`, `corners.py`, `faces/`.
- **The fitting contract is duck-typed** (`resolve`, `validate`,
  `cell_count`, `fill`): new fittings don't edit the assembler, with
  one exception (§12.2, item 6).

### 12.2 Where it doesn't hold (ranked by what it blocks)

1. **Section topology is not a capability.**  The O-H face is described
   in nine places that must agree:
   - `core/shape.py`: `OH_RATIO`, `oh_core_wall_span`, `ring_corners`;
   - `core/cross_section.py`: `CrossSection` *is* the O-H face (inner
     points, radials, corner angles: 22 references);
   - `faces/oh_circle.py`, `oh_rect.py`, `oh_blend.py`, `annulus.py`:
     one GMSH builder per shape, each rebuilding the layout;
   - `assembly/interface.build_face`: `isinstance` dispatch to builders;
   - `assembly/blocks.face_vertices`, `_rect_face_vertices`,
     `face_patches`: a **second, independent** description of the same
     face for block fittings.  The rectangle's ring inset
     `(1 − ratio) · min(half_w, half_h)` is written twice, in
     `oh_rect.py` and `blocks.py`;
   - `assembly/corners.py`, `assembly/signature.py` (`"oh_core"`),
     `core/spec.py` (`n_outer`, the `n_arc` constraint).

   A new section type (decision 0036's H face, decision 0035's
   multi-core sections) touches all nine.

2. **Shape behaviour is switched on type, not owned by the shape.**
   About 108 shape-specific sites in 17 modules (`isinstance` on
   shapes, `shape.radius` / `half_w` / `n_width` reach-ins); 89 of them
   outside the shape and face builders.  Most: `interchange/build.py`
   25, `assembly/tee.py` 15, `core/spec.py` 13, `assembly/wye.py` 8,
   `io/readers/pcf.py` 6, `assembly/interface.py` 6.  Questions a shape
   should answer (outer radius, half extent at an angle, hydraulic
   diameter, side counts) are free functions in `interface.py`.

3. **Contracts leak across packages.**  `interchange/build.py` imports
   `assembly.fittings._with_radii` and `assembly.wye._IN_MARGIN`;
   `blocks.py` imports `sweep._ruled`; `fittings.py` imports
   `sweep._check_n_layers`.  `hexmesh._occ` is imported by 8 modules in
   two packages: shared, so it is a public internal API in all but
   name.

4. **`io` straddles the layers.**  `assembly.assembler` imports
   `io.writers.openfoam_boundary` (below the assembly), while
   `io.readers.pcf` imports `interchange.build` (above it).  At package
   level that is the cycle `assembly → io → interchange → assembly`;
   only the readers/writers split keeps the modules acyclic.  Decision
   0032 §8 already places importers with the interchange.

5. **Low-cohesion modules.**
   - `interchange/build.py`, 1 309 lines, ~45 private functions: parts
     graph analysis, insulation planning, equipment ends, junction
     choice and the mapping to fittings in one module.
   - `assembly/fittings.py`, 1 033 lines: seven fittings plus spline
     maths and layer-stack helpers.
   - `Assembly`, 45 methods: graph editing, validation, GMSH build,
     physical groups, wall projection, meshing, output and quality.
     A façade is right; doing the work itself (30 GMSH calls) is not.
   - `assembly/tee.py`: the duct taps' blocks are in `duct_tap.py`, but
     their front end (geometry, resolution, checks) is methods of the
     pipe tee's class, branching on shape 15 times.  DESIGN §6: "new
     fitting variants are new templates, not special cases inside
     existing ones."

6. **Smaller.**
   - Two module cycles, hidden by function-level imports:
     `assembler` ↔ `intent`, `interchange.build` ↔ `interchange.model`.
     Further function-level imports `blocks` → `corners`, `intent` →
     `equipment`, `interface` → `limits` are worth checking for the
     same.
   - The assembler names fitting types (`isinstance(fitting, (Bend,
     Elbow, MiterBend))` for the radians warning; `prepend` takes
     `Straight` only).
   - DESIGN §9's deviations table lists legacy modules deleted in task
     0017 (`Network.add`, `y_block.py`, `connect()`), and none of the
     deviations above, so it no longer tracks the code.

### 12.3 Assessment

Not spaghetti: the layering, the GMSH boundary and the fitting contract
hold.  The weakness is concentrated: a missing **section** capability
(items 1–2), which every planned section type runs into, and two
oversized modules at the edges (`interchange/build.py`,
`fittings.py`).  Items 3–4 are cheap to fix and stop the leaks from
growing.  Decision 0037 (accepted 2026-11-02) sets the boundaries.

### 12.4 After task 0081 (2026-11-02)

`tests/project/test_architecture.py` now enforces DESIGN §3.1 (task 0081,
`942184c`).
- **Shape sites: 69** by the test's AST definition (§12.2's grep said 89).
  - By file: tee 17, spec 14, interface 9, wye 8, corners 6,
    section_quality 6, fittings 3, interchange.build 3, blocks 2,
    equipment 1.
  - The cap is 69.  `core/spec.py`'s 14 count: they ask a shape about
    itself, which task 0083's protocol removes (design answer,
    2026-11-02).
- **Private crossings:** the two of §12.2 item 3, plus one the survey
  missed (`assembler` → `faces._gmsh_helpers.add_physical_group`).  All
  three are fixed.  A `_`-prefixed *module* imported from another
  package now counts too; `_occ` is exempt.
- **Cycles:**
  - `interchange.build` ↔ `model` is removed: the model calls the
    builder through `model.BUILDERS`.
  - `intent` ↔ `assembler` was type-only (`TYPE_CHECKING`).  The cycle
    rule ignores such imports; the other rules still count them.
- **No behaviour change:** 28 examples and 93 interchange calls were
  identical.  Suite 2189 passed (+24).

### 12.5 After task 0082 (2026-11-03)

`hexmesh.sections` now describes the O-H layout once (task 0082,
`26ccf2c`): `sections/oh.py` has the pure layout and
`sections/oh_gmsh.py` the builders.  `hexmesh.faces` is removed.
- **Shape sites: 69 → 59** (the architecture-test cap).
- **Size:** the face code went from 1045 to 807 lines.  The modules
  involved went from 3259 to 2942 lines in total.
- **An agreement test** (`tests/core/test_sections.py`, 27 tests, 13 specs)
  checks every declared corner, edge division and patch against the
  gmsh face.
- **A latent disagreement it found:** the old block declaration did not
  match the face for mixed stacks.
  - It put outline shells around a circle at `r + dR` along the core's
    angle.
  - It took every level's direction from the inner corners, where the
    face chains from the previous ring.
  - On a 2:1 duct in a circular casing, the casing corners were 0.0168
    apart.
  - No fitting built junction blocks on such a spec, so no mesh
    changed.  The agreement test covers it now.
- **Where a new layout must touch:** `sections/`, four adapter lines
  (`blocks.face_vertices`, `face_patches`, `corner_shift`,
  `corners.side_counts`), `signature.py`'s kinds, and the junction
  fittings.  Before 0082 it touched nine modules.
- **Drift:** two builds moved more than 1e-12.
  - The oblique 3-layer tee in the kit moved 1.29e-10, and
    `skewed_network` moved 1.23e-11.
  - Cause: a circle vertex computed as `p + u·right + v·up` instead of
    `p + r·(cos a·right + sin a·up)`.  The two differ by at most 9e-16.
  - Design answer: restore the old expression.  Refactor acceptance
    stays bit-exact.
  - Done in `6546043`: both builds are back to 0.0.  All 473 meshes are
    within 1.1e-15 of `8fc5a49`.
- **Open observation:** the oblique tee amplifies vertex round-off by
  about 10⁵.  The source is not traced.  It matters if meshes must be
  reproducible bit for bit across platforms (decision 0039).
- **Design answers (2026-11-03):**
  - The O-H formulas that 0082 left in `core/shape.py` move to
    `sections` once the shape protocol (0083) lets `core` ask without
    importing it.
  - The junctions take their inner square from `sections.oh` (0086,
    step 4).

### 12.6 After task 0083 (2026-11-03)

`Shape` is a `typing.Protocol`, implemented by all three shapes (task
0083, `146bf9b`, `712e5a7`).  Its new members are `is_round`,
`is_station`, `hydraulic_diameter`, `angular_counts` and `label`.
- **Shape sites: 59 → 15**, all in `tee.py` (the duct-or-pipe dispatch,
  the branch shorthand, main radius reads).  Task 0060's tee split
  removes them.  Against the survey's starting count of 89 (§12.2,
  grep) or 69 (§12.4, AST), this leaves the shape coupling in one
  module.
- **The O-H formulas moved to `sections.oh`:** ring thickness, inner
  corners, inner arc centres, the inner outlines (the blend's
  included).  `core` keeps the outer outlines, `OH_RATIO` and
  `oh_core_wall_span`, which `first_cell` needs when the spec is built.
- **Design answers:**
  - The wall span becomes a per-layout table of scalars in `core`
    (a step of 0084).
  - A shape's structural corners are shape geometry.  They follow from
    `n_outer` and `rot`, so they stay in `core`.
- **No behaviour change**, by an extended 0065 method.  The recorder
  also stored every exception a test expects (`pytest.raises`, 332) and
  every warning.
  - 1168 meshes, 439 distinct.  Nodes, tags, `to_dict` and cell counts
    are identical.
  - All 634 messages are identical, once temporary paths are masked
    and sets sorted.
- **Found:** two `LayoutError` messages in `assembly/blocks.py` print a
  `set`, so their order follows `PYTHONHASHSEED`.  On unchanged code,
  `test_port_not_tiled` reported five different port faces across
  eight seeds.  Fix: sort them (a small commit).  Deterministic
  messages matter to the agent SDK (decision 0019).
- **Suite:** 2326 passed, 15 skipped.

### 12.7 After task 0084, steps 1–7 (2026-11-03)

The H section is a second layout in `sections` (`sections/h.py`; task
0084, `244a55b` … `52ffc40`).  `SectionLayout` is the interface both
layouts implement, and `CrossSection` is now generic.  Step 8, the
rect-duct series on OpenFOAM, waits for task 0090.
- **No behaviour change for O-H.**  All 439 distinct meshes from before
  are identical, node for node.  The 50 new meshes all come from H
  cases.  The suite grew by 272 tests, to 2597, mostly the kit's H
  cases.
- **Measured:**
  - The meshed H wall cell is the requested `first_cell` to 2.5e-8,
    relative.
  - `core.grading.bump` matches gmsh's `Bump` to 1.3e-8 for
    coefficients 0.05–0.9.  Above 1 it matches to 3.3e-7.
  - A graded H face predicts scaled Jacobian 1 and non-orthogonality 0.
- **Refinement of a graded H core** (0084's Question 1):
  - The grading is stored as per-side `Bump` coefficients
    (`wall_bump`), which `first_cell=` and an explicit `radial_grading` resolve to
    at `core()` time.
  - Refining keeps the coefficients, so the series nests to 1e-12.
  - O-H's one-sided `radial_grading ** (1/k)` already nested: the design session
    measured it at gmsh's ~1e-9 node floor (gmsh 4.12.1, Progression 1.3
    and 0.85, k = 2 and 4).  Only H's two-sided ratio did not.
- **The wall-span table** (0083's Question 1) stores the O-H ratio, not
  a fraction of R.  A fraction of R would have changed the last bit of
  `first_cell`'s `radial_grading` for 86 % of radii.
- **The known remainder:** `assembly` still branches on the layout in
  two places, the slab connection and the face grading.  They move
  behind `SectionLayout` when a third layout or decision 0035's
  multi-core sections need them.
- **Gap found:** `validation/heated_rod/run.py` imported a renamed
  `core` name, and only the validation meta test caught it.  Task 0090
  adds an import test for every driver.
- **Step 8: the rect duct on H** (`73ec9da`; v2406, 2 processes; uniform
  H at the control's counts per section).
  - The H mesh is the control's grid cell for cell.  f·Re agrees with
    the control to 1.1e-9 over all nine levels.
  - The V1 gates pass at a/b = 1, 2 and 4.  Extrapolated f·Re is
    +0.011, +0.008 and +0.006 % from exact, and the order is 1.93–1.95.
  - `case.json` now gates H as hexmesh's accepted rectangular result;
    O-H stays reported.
- **Step 9: a graded H core in OpenFOAM** (`6570b8b`; a/b = 2, reported,
  not gated; the user: "Let us do a").
  - Setup: `first_cell` = D_h/30 = 6.67e-4 m at k = 1, which is 0.40 of
    the uniform wall cell, giving `wall_bump` (0.2223, 0.1751).
    Refined with `refined(k)` to k = 1, 2 and 4 (3 240, 25 920 and
    207 360 cells).
  - The nested wall cell is 0.37 / 0.36 of the uniform level's at
    k = 2 / 4 on the wide side, and 0.34 / 0.32 on the narrow one.
    `first_cell` is exact only at the level where it's given, as API.md
    says.

  | quantity | status | order | extrapolated vs exact | uniform H |
  |---|---|---|---|---|
  | f·Re | converging | 1.93 | +0.014 % | 1.94, +0.008 % |
  | u_c, raw | converging | 2.03 | +0.117 % | |
  | u_c, net of the fit's bias | converging | 1.97 | −0.0002 % | |

  - **The stored grading nests and converges cleanly** in a solver,
    which is what storing `wall_bump` was for.
  - f·Re's error is about 8 % larger than uniform at each level, because
    the centre cells are wider.  The field's largest error is half the
    uniform one's (0.062 % against 0.124 % at k = 4).
  - **The u_c fit's bias grows on graded grids.**  The centre fit sees
    fewer faces (12 / 40 / 200 against 24 / 112 / 392), and its bias
    reaches +0.12 % at k = 4.  The raw u_c then extrapolates to
    +0.117 %, against −0.0002 % net.  This is the case decision 0015
    amendment 3 (gate net of the fit's bias) was written for.  A gate
    on raw u_c would have failed on a correct solution.

## 13. A closed, layered body: the Apollo command module (surveyed 2026-11-14, design session)

**Why.**  The user (2026-11-14) asked whether a reentry capsule's body,
heat shield included, could be a hexmesh application: the solid only,
for conduction through the thermal protection into the structure, not
the air around it.  It is a closed vessel with a layer stack, so it
needs decision 0003's `Head` (a single-port fitting that closes a
section).  Kept for after 1.0.

### 13.1 Outer shape

From `moss_and_glass_etal_2006`, figure 1 (the outer mould line used
for their DSMC work, "which does not account for thermal protection
thickness variations between the leeward and windward sides"), in
metres:

| quantity | value | / $D_b$ |
|---|---|---|
| maximum diameter $D_b$ | 3.9116 | 1 |
| forebody (heat shield) spherical radius $R_n$ | 4.6939 | 1.20 |
| shoulder (toroid) radius $R_s$ | 0.1956 | 0.050 |
| afterbody nose radius $R_a$ | 0.2311 | 0.059 |
| afterbody cone half-angle | 33° | |
| length along the axis | 3.4306 | |

The heat shield's spherical cap ends 23.0° from the axis (point 1 at
$y$ = 1.8368 m), where the toroidal shoulder takes over; the cone then
runs to the afterbody's rounded nose.  `bertin_1966` gives the same
maximum radius (77 in. full scale) and the 33° cone.  The real module's
forward compartment and docking tunnel are replaced here by the
rounded nose.

**Geometrically, both ends are torispherical heads:** a spherical crown
with a toroidal knuckle, as on a dished drum head.  The aft head joins
the 33° cone, not a cylinder; the forward head closes the cone's narrow
end.  One `Head` fitting with a crown radius, a knuckle radius and the
half-angle of the shell it closes would cover drum heads and both
capsule ends.

### 13.2 The layer stack

From `pavlosky_and_stleger_1974` (NASA TN D-7564), figure 4 (read from
the page image), outside in:

| layer | aft heat shield (A-A, stagnation region) | conical side (B-B, leeward) |
|---|---|---|
| Avcoat 5026-39G ablator in a phenolic honeycomb (31 lb/ft³) | 2.7 in. | 0.9 in. (the text says 0.7) |
| brazed stainless-steel honeycomb substructure | 2.0 in. | 0.5 in. |
| fibrous insulation (TG15000, 3.5 lb/ft³) | 0.8 in. | 1.33 in. |
| aluminium honeycomb (the cabin's pressure structure) | 1.5 in. | 0.5 in. |
| total | 7.0 in. (0.178 m) | 3.23 in. (0.082 m) |

- **The same four materials everywhere**; only the thicknesses change.
  In hexmesh terms that is density and radii, not topology: a `Reducer`
  (radii only) carries the stack along the cone.
- The ablator's thickness "varies with the local thermal environment",
  thickest at the stagnation region, and differs between windward and
  leeward sides (the centre of gravity is offset to fly at an angle).
  hexmesh's shells are offsets of constant thickness around the
  section, so an example would be axisymmetric, as Moss et al.'s shape
  is.
- The conical heat shield is attached to the cabin through fibreglass
  slip stringers, which a layer model replaces by the insulation layer.

**A geometric limit found here:** the aft stack (0.178 m) is nearly as
thick as the shoulder radius (0.1956 m).  Offsetting the four layers
inward around the shoulder leaves the innermost surface a knuckle radius
of 0.018 m, about a tenth of the outer one.  The cells there are
strongly curved and thin in the turn.  A `Head` must check the offset
knuckle radius stays positive (a coded error if not), and the example
should taper the stack to the cone's 0.082 m on the cone, not in the
shoulder; where the real taper sits isn't in the report (its figure 2,
the ablator-thickness map, is a scan without numbers).

### 13.3 The heat shield's face: 5 patches or 12 (`n_outer` 4 or 8)

The user asked whether a 12-patch O-H (`n_outer = 8`: 8 ring patches and
a 2×2 core) would suit the heat shield better than the 5-patch one
(`n_outer = 4`).

**For the mesh itself, it makes no difference.**  In hexmesh,
`n_outer = 8` is the 4-corner face cut along its own grid lines
(decision 0005, task 0088): node connectivity is identical, and the
nodes are placed back where the 4-corner mesh has them (§9.2; task
0088's measurements, ≤ 2.7e-15 R on 2-D faces).  The cells, their
quality and the four singular corners of the core (where three cells
meet, instead of four) are the same.  A heat shield over a `Head` would
inherit them either way.

**What 12 patches would add:** more surface and volume entities,
splitting the shield into 8 sectors.  That helps only where something
must land on a 45° line: a port or a boundary between regions at 45°.
A windward/leeward heat flux doesn't need it: a solver applies a
non-uniform boundary value on one patch (OpenFOAM: a coded or tabulated
`fixedGradient`).  It would cost the `Head` the `n_outer = 8`
node-placement step (task 0088), and junctions take only 4.

**What does matter for the shield's mesh:**
- **Through the thickness:** `n_radial` per layer, with the ablator graded
  toward the heated surface (`radial_grading`), since the steep gradients are in
  the first millimetres of char.  This is the resolution an ablation
  or conduction study needs, and it is independent of the face layout.
- **The core's size on the cap:** the O-H core square sits over the
  stagnation region.  On the shallow cap (23°) the face is nearly
  flat, so the core keeps its 2-D quality; its singular corners lie at
  about 0.6·R/√2 from the axis (`OH_RATIO`), where the heating varies
  slowly.  Worth measuring once `Head` exists, not before.
- **The inner knuckle** (§13.2): the binding quality limit, whatever
  the face.

**A different 8-corner topology** (an octagonal centre patch, so the
core's corners are 135° rather than 90°) would change the cells.  It is
not what hexmesh's `n_outer = 8` is: the old `build_oh_circle8` built
one, and decision 0005 replaced it by the sub-partition; 12 corners
and up are rejected (`section_not_supported`).  Nothing here argues for
reopening it.

**Answer:** keep 5 patches (`n_outer = 4`) for a heat shield.  Spend
the effort on the through-thickness grading and the knuckle.

## 14. Heads and spheres: the cubed-sphere O-grid (surveyed 2026-12-24, design session)

hexmesh meshes no sphere and no vessel head.  `Drum`
(`hexmesh/assembly/equipment.py`) knows hemispherical, 2:1 ellipsoidal
and torispherical head profiles, but only to place nozzles: it "builds
no geometry".  A `Head` fitting, "half a cubed-sphere O-grid", with a
sphere as two heads, was discussed on 2026-10-26 and put on hold
without a record (decisions README).  This section is the survey for
it.

### 14.1 The layout

**The cubed sphere** [`sadourny_1972`, `ronchi_and_iacono_etal_1996`]
splits a sphere's surface into six patches, the faces of an inscribed
cube projected outward.  Ronchi et al. add the *equiangular* projection,
which spaces the grid more evenly than the plain gnomonic one.  The
volume version is the standard all-hex ball: a centre cube and six
blocks, each between a cube face and its patch of the sphere.  It is
the same seven blocks as Bošnjak's junction cube (§4.3).  Practitioners
use it as the default: gmsh's mailing list (an inner cube "of about 0.5
radius per side", [2016](http://onelab.info/pipermail/gmsh/2016/010554.html)),
ANSYS forum advice, and a recent open-source implementation
([FieldCraft PR 1313](https://github.com/tangency-labs/fieldcraft/pull/1313):
inner-cube circumradius 0.5 R by default, central projection after
Ronchi, min scaled Jacobian 0.725 on 3,400 hexes, one ratio only).  No
paper found studies the best inner-cube size, joins a hemisphere to a
pipe's O-grid, or puts nozzles in a head.  One code does join them:
classy_blocks' `Hemisphere` chains onto its cylinder (§15, found the
same day).

**It fits hexmesh's section.**  Cut the ball through its centre,
parallel to a cube face: the centre cube leaves a square, and the four
side blocks around it leave four patches between the square and the
circle.  That is the five-patch O-H face, corners on the diagonals
(`n_outer` = 4).  So a head is six blocks: the half cube, the four side
blocks cut in half, and the cap block.  Its counts match a pipe's: each
cube edge carries `n_arc` cells, so the equator has 4·`n_arc`, as the
pipe's circle; the core is `n_arc` × `n_arc`; the side blocks carry
`n_radial`.

**One mismatch: the core's sides.**  hexmesh's circle core is not a
straight-sided square: its corners lie at 0.6 R (`OH_RATIO`) and its
sides are circular arcs (`sections/oh.py`, `inner_arc_centre`).  A
textbook cube has flat faces.  A head that joins hexmesh's port needs a
half cube whose side faces contain those arcs (spheres or cylinders
through them); the port face itself would come from the pipe, as every
fitting's does.  The user's hand-built dome (below) already curves its
inner block's bottom face.

### 14.2 Measurements (scratch scripts, gmsh 4.12.1, transfinite, no smoothing)

Two measures, because they disagree (`docs/integrations/gmsh.md`,
"`minSJ` doesn't see shear"): gmsh's `minSJ`, and the corner scaled
Jacobian (Knupp; hexmesh's `quality_hex`), which papers report.

**Straight-edged cubed sphere** (flat inner cube, straight radial
lines, sphere patches by `addSurfaceFilling` on a sphere), `n_arc` 8,
radial 8; *a* = the inner cube's half side over R:

| *a* | gmsh `minSJ`, ball (3,584 hexes) | gmsh `minSJ`, head (3,072) | corner SJ, head: min / mean / P10 |
|---|---|---|---|
| 0.30 | 0.689 | 0.689 | 0.577 / 0.926 / 0.798 |
| 0.35 | 0.691 | 0.691 | 0.577 / 0.924 / 0.792 |
| 0.40 | 0.674 | 0.674 | — |
| 0.424 (corners at 0.6 R, as hexmesh's) | 0.656 | 0.656 | 0.577 / 0.923 / 0.788 |
| 0.45 | 0.629 | 0.629 | — |
| 0.50 | 0.532 | 0.532 | 0.577 / 0.924 / 0.785 |
| 0.55 | 0.302 | 0.302 | — |

- At `n_arc` 16 (*a* 0.424): gmsh `minSJ` 0.795; corner SJ 0.577 / 0.943
  / 0.834.
- **The corner floor is geometric.**  The corner measure's minimum is
  1/√3 = 0.577 at every size and density: at each inner-cube corner,
  the straight radial line runs along the cube's diagonal, at a fixed
  angle to the cube's edges.  Refining doesn't move it; curving the
  radial lines, or the inner faces, does.
- **The 2:1 ellipsoidal head** (the hemisphere squashed axially by
  half): corner SJ 0.333 / 0.868 / 0.664 at `n_arc` 8, 0.333 / 0.890 /
  0.710 at 16.  gmsh's `minSJ` didn't change, which is how its blind
  spot was found.
- Torispherical heads: not measured here; §14.4 has them (task 0270).

**The user's hand-built dome** (`half_dome.geo`, 2024, outside the
repository): a spherical bowl, radius 6.64, depth 4.4, under a flat
O-H face of radius 6.25 in its `n_outer` = 8 form.  Sixteen blocks:
the core column (4), the ring (8) and the cap (4), which is the six-block
head with each block cut along the grid lines.  The inner block's bottom
face is curved (z 2.49 at the centre, 2.93 at the sides).  Result: 1,400
hexes, all hex; gmsh `minSJ` 0.572 (mean 0.795, P10 0.680); corner SJ
**0.657** (0.912, 0.838), above the straight-edged floor.  The bowl's
interior nodes lie up to 0.65 % inside the sphere (radius 6.596 to
6.639): gmsh's fill of four arcs isn't exactly spherical.  DESIGN's exact
walls (decision 0015) would place them on it.

### 14.3 What this means for a `Head`

1. **The topology is settled:** six blocks, the O-H face as the port, no
   transition piece.  A sphere is two heads joined on an internal O-H
   face; a closed drum is head, straight, head.
2. **Quality is good, and one dial helps.**  The straight-edged layout's
   worst cell (corner SJ 0.577, gmsh 0.66 to 0.80) is better than
   hexmesh's junctions; curving the radial lines or the inner block
   raises it, as the user's dome shows (0.657).  The 2:1 ellipsoid drops
   to 0.333 with straight lines, so ellipsoidal and torispherical heads
   need the curved version.
3. **Open questions** for a decision: the inner block's surfaces so its
   trace is hexmesh's core arcs; wall nodes on the exact head surface
   (the profiles exist in `equipment.py`); nozzles: a centred nozzle
   could replace the cap block's core, but off-centre head nozzles have
   no published layout; whether `Drum` becomes a meshed body (decision
   0003, proposed).
4. **Order:** a new fitting, after 1.0 unless the user wants it sooner.
   A prototype measures the curved version against the table above.
5. **A blind tee** (PTB builds them, §15) is a tee with a head on one
   run: a dead leg, and an installation effect upstream of flow meters
   (§10.4).  Once task 0270's head joins a pipe, it makes an example
   and a possible validation case; a task after 0270.

### 14.4 The prototype measured (task 0270, gmsh 4.12.1)

`hexmesh/assembly/_head_probe.py` builds the six blocks on hexmesh's O-H
port, from `BlockLayout`, and closes a `Straight` with it.  Numbers from
`benchmarks/head_probe.py` (JSON beside it; both at commit 9fe0370, and
replaced by `Head` and `benchmarks/head.py` in task 0273): a pipe of radius 1,
torispherical crown 2 R and knuckle 0.12 R (ASME flanged and dished:
crown D, knuckle 6 % of D).  Corner scaled Jacobian over the heads' cells.

- **The inner block:** its bottom is the port's core patch, its sides
  the core's arcs swept straight up, its top flat, a cube's half-height
  high (0.424 R).  With the core's arcs on the top as well, the worst
  cell drops to 0.446 (0.547 at a top 0.6 R high).
- **Two versions.**  *Squash* maps the whole hemisphere's layout onto
  the profile, as §14.2 did.  *Fit* (the dial) keeps the wall corners
  and lowers the inner block until each straight radial line leaves its
  top corner at a cube's angle, atan(1/√2): 0.424 R for the hemisphere,
  0.136 R for the 2:1 ellipsoid, 0.064 R for the torispherical head.
- **Cells up the inner block:** `ceil(n_arc / 2)` at 0.424 R, in
  proportion to the block's height, at least 1 (decision 0087's note).

| Profile | Version | `n_arc` 8: min / mean / P10, `minSICN` | `n_arc` 16: min / mean / P10, `minSICN` |
|---|---|---|---|
| hemispherical | either | 0.577 / 0.925 / 0.795, 0.568 | 0.577 / 0.953 / 0.869, 0.568 |
| 2:1 ellipsoidal | squash | 0.333 / 0.805 / 0.565, 0.310 | 0.333 / 0.848 / 0.643, 0.310 |
| 2:1 ellipsoidal | fit | 0.577 / 0.839 / 0.699, 0.568 | 0.577 / 0.871 / 0.750, 0.568 |
| torispherical | squash | 0.227 / 0.666 / 0.408, 0.210 | 0.226 / 0.699 / 0.460, 0.209 |
| torispherical | fit | 0.554 / 0.693 / 0.564, 0.399 | 0.557 / 0.757 / 0.633, 0.359 |

- **The hemisphere meets §14.2's floor**, 1/√3, at both densities; the
  squashed ellipsoid repeats §14.2's 0.333.  The fit lifts both other
  profiles above decision 0017's warning tier (0.3); the squashed
  torispherical head is below it.
- **Shells** (wall 0.1 R, insulation 0.2 R) keep each minimum; the mean
  rises.  `minSICN` drops in some: 0.457 for a two-layer hemisphere at
  `n_arc` 8, and 0.164 for the torispherical fit.
- **The torispherical fit's height count:** at `n_arc` 8 the rule gives
  1 cell.  Swept by hand, `n_height` 1, 2, 3, 4 give `minSICN` 0.399,
  0.431, 0.332, 0.264 at one layer and 0.164, 0.339, 0.332, 0.264 at
  two; the corner minimum stays 0.554–0.557.  One cell is too few for
  the shells' side blocks, which climb the knuckle; 2 is best in both.
- **Closed shapes** (`Assembly.prepend` of a head, decision 0087 point
  3): a drum (head, straight, head) and a sphere (two heads on the start
  interface), each profile fitted, one and two layers at `n_arc` 8.
  Each head's numbers are its pipe's; no open end is left.
- **Every case**, 48 of them: all hex, conformal with the straight
  (`removeDuplicateNodes` removes nothing), the boundary closed by wall
  and open-end groups, `cell_count()` equal to the mesh.
- **Exact walls:** gmsh places wall nodes up to 3.2e-4 R off the
  hemisphere, 0.013 R off the ellipsoid and 0.088 R off the squashed
  torispherical head (its knuckle).  After the projection the farthest
  is 2.8e-7 R, against a meridian sampled 200,001 times.

### 14.5 `Head` as shipped (task 0273, gmsh 4.12.1)

`Head` is §14.4's fitted version with at least 2 cells up the inner
block, and wall nodes projected in closed form (arcs, and the ellipse by
Newton's method) instead of onto a polyline.  `benchmarks/head.py` (JSON
beside it): 30 cases, pipes at `n_arc` 8 and 16 with 1–3 layers, and
drums and spheres at 8 with 1–2.

| Profile | `n_arc` 8: min / mean / P10, `minSICN` | `n_arc` 16: min / mean / P10, `minSICN` |
|---|---|---|
| hemispherical | 0.577 / 0.925 / 0.795, 0.568 | 0.577 / 0.953 / 0.869, 0.568 |
| 2:1 ellipsoidal | 0.577 / 0.839 / 0.699, 0.568 | 0.577 / 0.871 / 0.750, 0.568 |
| torispherical (ASME F&D) | 0.557 / 0.714 / 0.610, 0.431 | 0.557 / 0.757 / 0.633, 0.359 |

- One layer shown; the two- and three-layer minima are the same, and
  `minSICN` drops to 0.339–0.457 with a thin shell at `n_arc` 8.
- **Every case** is all hex, conformal, closed by its wall and open-end
  groups (none on the drums and spheres), with `cell_count()` equal to
  the mesh.  Wall nodes end within 7.5e-16 R of their surfaces.
- **The closed-form projection is fast:** the 30 cases take 35 s, where
  the probe's polyline took about 7 minutes for 21.
- **The gallery's vessels** (`n_arc` 24): the 4 m sphere, 89,856 cells,
  `minSICN` 0.197 in its 25 mm steel (cells 8 times wider than thick);
  the tank, 130,176 cells, 0.260.  `checkMesh`: Mesh OK for both, with
  non-orthogonality at most 45.5° and 49.4°.

## 15. Open-source tools that mesh pipes with hexes (surveyed 2026-12-24, design session)

Why: the 1.0 posts (task 0241) and WHY.md say what hexmesh does that
others don't.  This survey checks those claims against the tools a
reader could name.  Read from each tool's own README, source or report
on 2026-12-24; nothing below was run.

| Tool | What it is | Junctions | Walls through junctions | Joins pipes to junctions | Output |
|---|---|---|---|---|---|
| [classy_blocks](https://github.com/damogranlabs/classy_blocks) (MIT, about 240 stars, active in 2026) | Python classes that write OpenFOAM's `blockMeshDict` | `TJoint` and `LJoint` at right angles; `NJoint`, *n* branches evenly spaced in a plane; one radius for every branch (`construct/assemblies/joints.py`).  The README also names an X-joint; no such class in the source. | No: rings (annuli) exist for straight pipes, not at joints | Pipes chain to pipes (`Elbow` to `Cylinder`); a joint's holes are patches, joined to pipes by hand | `blockMeshDict` (blockMesh meshes it) |
| [PTB's pipeline mesh generator](https://oar.ptb.de/resources/show/10.7795/530.20230512) (J. Polanský, v2.5, 2020; report 2023, DOI 10.7795/530.20230512; code printed in the report; the PDF for personal use) | An OpenFOAM `codeStream` script inside `blockMeshDict` | T and + junctions with branches along the axes; a T with two diameters by moving the O-grid core; blind tees; Venturi parts | Not mentioned | Planes the user lists; duplicate points removed | `blockMesh` |
| [SALOME HEXABLOCK](https://docs.salome-platform.org/latest/gui/HEXABLOCK/tui_blocks_for_cyl_pipe.html) (LGPL, in SALOME) | A blocking module, by script or GUI | `makeCylinders`: two solid cylinders in a T, one bigger than the other; `makePipes`: two hollow pipes in a T | `makePipes` meshes the annulus only (no fluid inside) | By hand in SALOME | SALOME's mesher |
| [SwiftBlock](https://swiftblock.readthedocs.io/en/latest/swift.html) (Blender add-on) | Blocks drawn as a Blender mesh, written as `blockMeshDict` | Whatever the user draws | Whatever the user draws | By hand | `blockMeshDict` |
| HexBlocker (GPL, alpha in 2013–2014) | A Qt/VTK GUI for `blockMeshDict` | By hand | By hand | By hand | `blockMeshDict` |
| [HexMeshCylinders](https://github.com/gui-miotto/HexMeshCylinders) | Stacks of cylinders for OpenFOAM | None | — | — | OpenFOAM mesh |

Research codes for vessels (RESEARCH §4: Decroocq, Marcinnó, Bošnjak,
Livesu, Viville) mesh bifurcations as hexes from centrelines.  Their
sections are one material, and their junctions use their own templates.

**classy_blocks has a `Hemisphere`** (`construct/shapes/sphere.py`):
four eighth-spheres, each a core block and three shell blocks; its flat
face is built like the cylinder's four-core disk, and `Hemisphere.chain`
puts it on the end of a `Cylinder`, `Elbow` or `Frustum`; the outer
blocks are projected onto a sphere.  The source marks it "TODO: TEST".
It is the same layout as task 0270's head (RESEARCH §14).

**What this means for the claims:**
1. *Parametric hex meshing of pipes* is not new: classy_blocks and PTB's
   script make blockMesh parametric.  WHY.md's "hours of manual
   blocking, redone for each variant" is true for blockMesh by hand, not
   for them.
2. What none of them does, from what was read:
   - tees with a branch of another diameter at any angle up to 90°
     (laterals), wyes at a chosen angle, duct taps, transitions between
     circle and rectangle;
   - wall and insulation layers carried conformally through a junction;
   - a network joined conformally by construction, from code or a
     plant isometric (PCF), with the cell count before meshing;
   - output beyond OpenFOAM's blockMesh (hexmesh writes through gmsh to
     several solvers);
   - a validation suite against published data.
3. **Safe lines for the posts:** "conformal all-hex meshes of whole pipe
   networks, junctions and wall layers included" and "tees, laterals,
   wyes and taps, parametric".  **Not safe:** "the first parametric hex
   mesher for pipes", "no other tool meshes junctions as hexes".
4. Not checked: commercial tools (ICEM CFD, Pointwise, Cubit, HEXPRESS)
   beyond what WHY.md says; whether classy_blocks' `NJoint` holes can be
   chained to pipes with some effort.

## Source availability

Downloaded to `papers/`: `bennett_2025`, `decroocq_and_frindel_etal_2023`
(arXiv v2), `farouki_and_gentili_etal_2017` (arXiv),
`farouki_and_han_2003`, `lloyd_2012`, `marcinno_and_hinz_etal_2025`
(arXiv v2), `miller_1987`, `pietroni_and_campen_etal_2023` (arXiv),
`sorgente_and_biasotti_etal_2023`, `stigler_and_klas_etal_2014`,
`stockie_2015`, `wang_and_juttler_etal_2007` (tech report of the 2008 TOG
paper), and `zhang_and_bazilevs_etal_2007` (author preprint).
`sorgente_and_biasotti_etal_2023` and `stigler_and_klas_etal_2014` were
already in the repository root and have been moved here, and so were
`harris_and_benzley_etal_2004` and `borden_and_benzley_etal_2000` (from
`docs/`).  Added later: `mitchell_1996` and `eppstein_1999` (supplied by
the user; the latter is the arXiv preprint), and `erickson_2014` (author
copy), `verhetsel_and_pellerin_etal_2019` (arXiv), `verhetsel_2024`
(thesis) and `livesu_and_pitzalis_etal_2022` (arXiv), all downloaded.
`pitzalis_and_livesu_etal_2021` was supplied by the user (publisher PDF).
Supplied by the user 2026-10-28 and filed under their keys:
`staten_and_shepherd_etal_2008`, `chen_and_gao_etal_2016`,
`livesu_and_muntoni_etal_2016`, `wang_and_juttler_etal_2008` (the TOG
version), `griffith_and_leweke_etal_2008`,
`varghese_and_frankel_etal_2007` (the 2005 preprint),
`tukiman_and_ghazali_etal_2017`, `lubashevsky_and_gafiychuk_1999`
(arXiv) and `rushdi_and_mitchell_etal_2015` (IMR24, not cited yet).
Downloaded: `salsac_and_sparks_etal_2006` (UCL Discovery) and
`mckeon_and_zagarola_etal_2005` (Caltech).  The §9.6 mesh-matching
description was checked against the Staten 2008 and Chen 2016 full
texts: chords are paired "within a tolerance".  Still not downloaded:
`staten_and_shepherd_etal_2010` (paywalled).

Not downloaded:

- Paywalled, with no open copy found: `bishop_1975`,
  `desantis_and_debeule_etal_2011`, `gordon_and_hall_1973a`,
  `gordon_and_hall_1973b`, `winslow_1966`, `zamir_1976`.
- Open copy exists but the download failed: `farouki_2002` (the server
  returned a corrupt multipart response).

The double-reflection listing (§1) and §4.1–4.2 were checked against the
full papers.  The formulas in §2, §3.1 and §5 are standard results or
derived here: §3.1 was verified numerically, the rest were not.  The
descriptions of the paywalled items, and of `zhang_and_bazilevs_etal_2007`,
rest on abstracts and secondary citations.
