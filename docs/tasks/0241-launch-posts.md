# 0241 — Announcing 1.0: posts for CFD Online, r/CFD and LinkedIn

- **Status:** ready (the drafts below; final numbers and links at the
  1.0 tag)
- **Decision:** [0077](../decisions/0077-reach-at-1-0.md) item 7
- **Depends on:** 0236 part B (the tag), 0238's outcome (the install
  line), 0239 (the Colab link).
- **Blocks:** none.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Nothing announces hexmesh where its users are.  OpenFOAM users
who mesh pipe networks by hand (blockMesh) or accept tets at junctions
(snappyHexMesh, cfMesh) read the CFD Online forums and r/CFD; engineers
in HVAC, process plant and district heating read LinkedIn.

**Where.**  This file (the drafts).  Nothing in the repository changes;
the user posts.

**Do.**
1. **At the 1.0 tag, the design session** checks every claim of novelty
   against RESEARCH §15 (other open-source tools; its "safe" and "not
   safe" lines), then updates the drafts below:
   the version, the install line (0238), the Colab link (0239), and the
   numbers, each checked against the README's validation table on the
   tagged commit.
2. **The user** posts them, each with the hero animation
   (`docs/gallery/img/hero.webp`, or a GIF made from it if the forum
   won't take WebP), and links the posts under *Outcome*.
3. **For two weeks after,** answers questions in the threads, and turns
   repeated questions into issues or guide lines.

**Accept.**  The three posts are up, linked under *Outcome*.

### Draft 1: CFD Online, OpenFOAM → Meshing & Mesh Conversion

> **hexmesh 1.0: structured all-hex meshes for pipe networks, junctions
> included (Python, BSD-3)**
>
> I've released hexmesh 1.0, a Python library that builds structured,
> all-hexahedral meshes of pipe and duct networks with gmsh, and writes
> them for OpenFOAM.
>
> What it does differently from snappyHexMesh or cfMesh on a pipe
> network:
> - **all hex, junctions too:** tees, wyes, laterals and duct taps are
>   hex blocks, with no tets, pyramids or hanging nodes;
> - **conformal by construction:** each interface between fittings is
>   meshed once, so neighbours share faces;
> - **layers as regions:** fluid, steel and insulation as separate
>   regions for chtMultiRegionFoam;
> - **the cell count before meshing:** exact, per fitting;
> - **the same connectivity across a parameter sweep,** so studies
>   compare like with like;
> - **from a PCF isometric,** without code (`hexmesh build`).
>
> It's validated against exact solutions, DNS and experiments in
> OpenFOAM, with gates set before each run: for example Hagen–Poiseuille
> Δp within 0.05 %, the helical pipe's friction factor within 0.6 % of
> Ito, and reattachment behind the cosine constriction within 0.5 % of
> the DNS.  Where a case misses (the equal tee's loss coefficient), it
> says so.
>
> Install: `pip install hexmesh` *(or the wheel URL)*.  Try it in a
> browser: *(Colab link)*.  Docs and gallery:
> https://sigveka.github.io/hexmesh/.  Code: https://github.com/sigveka/hexmesh.
>
> If you have better hardware than mine, some validation levels are open
> to volunteers: one command runs a level, and the result is checked
> and credited.  Feedback, failing networks and questions are welcome
> in the repository's Discussions.

### Draft 2: r/CFD

> **hexmesh 1.0: open-source, structured all-hex meshes of pipe networks
> (tees and wyes included) for OpenFOAM**
>
> A Python library on gmsh.  You describe the network as fittings
> (straights, bends, tees, wyes, reducers) and get an all-hex,
> conformal mesh, with insulation and walls as separate regions for CHT,
> and the exact cell count before meshing.  It reads PCF isometrics too.
>
> *(N)* validation cases in OpenFOAM, with pass/fail gates set before the
> runs, are published with the code, the misses included.
>
> Try it in the browser: *(Colab link)* · docs:
> https://sigveka.github.io/hexmesh/ · code:
> https://github.com/sigveka/hexmesh (BSD-3).

### Draft 3: LinkedIn

> I've released **hexmesh 1.0**, an open-source tool that turns a pipe
> or duct network, written in Python or read from a PCF isometric, into
> a structured all-hex CFD mesh, junctions included.
>
> For HVAC, process plant and district heating, that means a
> conjugate-heat-transfer mesh (fluid, steel, insulation) with a known
> cell count before meshing, and the same mesh topology across a design
> study.
>
> Validated in OpenFOAM against exact solutions, DNS and experiments,
> with the results and the misses published.
>
> Docs and gallery: https://sigveka.github.io/hexmesh/
> *(hero animation)*

## Agent notes

## Questions for design

## Outcome
