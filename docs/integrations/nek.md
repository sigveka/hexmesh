# Nek5000

## Role

**Export check** (decision 0057): `validation/exports/nek/` (task 0189)
checks that hexmesh's second-order mesh (Hex27) reaches Nek5000 through
Nek's own `gmsh2nek`, with its boundaries, periodic pair and curved
edges, and solves an exact laminar flow on it.  The ladder's step 5
(decision 0058): a spectral-element code separates discretisation error.
Nek5000 is **not** a hexmesh dependency; it runs in Docker, locally only
(decision 0055).

## Versions

| Nek5000 | Image | Status |
|---|---|---|
| v19.0 (2019-12-28, the latest release) | `hexmesh-nek5000:19.0`, built from `validation/exports/nek/Dockerfile`: the release's `Nek5000-19.0.tar.gz` (sha256 `5f20cacd…3ce3`, checked in the build) on `ubuntu:24.04@sha256:008173c2…3ca3`, with gcc/gfortran 13 and MPICH 4.2 from Ubuntu | **Tested** 2026-12-14, task 0189 |

NekRS (v26.0, 2026-01-27) wasn't tried: Nek5000 builds on the CPU with
the distribution's compilers, and the task needs no GPU.

## Getting it

- **No official image** (2026-12-14).  The Dockerfile pins the base
  image (digest) and the tarball (SHA-256);
  `docker build -t hexmesh-nek5000:19.0 validation/exports/nek` (about
  3 minutes; 0.9 GB).
- **The image keeps the compilers:** Nek compiles each case
  (`makenek <case>`, with the case's `SIZE` and `.usr`), so the tools
  and the case's build both run in the container.
- **Four build fixes** (2026-12-14, each found by a failed build):
  - `FFLAGS=-fallow-argument-mismatch`: gfortran 10 and later reject
    v19's MPI calls (INTEGER and REAL buffers to one routine).
  - `-mcmodel=medium` **and** `-fno-lto` in `FFLAGS`, `CFLAGS` and
    `USR_LFLAGS`: the link failed with "relocation truncated to fit:
    R_X86_64_PC32 against `.lbss`" (and, with only `-mcmodel`, "failed
    to convert GOTPCREL relocation").  Ubuntu's MPICH wrappers add
    `-flto=auto -ffat-lto-objects` (`mpif77 -show`), and the link-time
    objects don't keep the medium model.  `-fno-lto` after the
    wrapper's flags wins.
  - `NEK_SOURCE_ROOT=/opt/Nek5000`: `makenek` otherwise looks in
    `$HOME/Nek5000`.
  - The source tree writable (`chmod -R a+w /opt/Nek5000`): `makenek`
    rewrites `3rd_party`'s BLAS/LAPACK archive and copies files into
    `core/` on every case, and the container runs as the user
    (`docker run --user`), so the files it writes are theirs.  The
    image builds the shipped turbPipe example once, so the third-party
    libraries are compiled already.
- A case that failed to build leaves a `makefile` and `obj/`; a rebuild
  after a flag change then stops at "configuration change detected" with
  no `build.log`.  Delete them and build again.

## Reading hexmesh's mesh: `gmsh2nek`

Checked 2026-12-14 (Nek5000 v19.0's `tools/gmsh2nek`, its README and
source):
- **MSH 2.x only, Hex20 or Hex27** (and Quad8/Quad9 in 2-D).  hexmesh's
  `write()` gives MSH 4.1 by default; in a `Session`,
  `gmsh.option.setNumber("Mesh.MshFileVersion", 2.2)` then
  `asm.write("pipe.msh", order=2)`.  The `$Comments` provenance block
  hexmesh adds is skipped: `gmsh2nek` reads until `$PhysicalNames`.
- **Interactive:** it asks the dimension, the file name without `.msh`,
  the number of periodic pairs, and for each the two boundary tags and
  the translation from the first to the second.  Scripted with
  `printf '3\npipe\n1\n2 3\n1.5 0 0\n' | gmsh2nek`.
- **Boundaries:** every boundary face is written as type `MSH` with the
  gmsh physical group's tag in `bc(5)`; it prints the names and tags
  ("Boundary info summary").  The case's `usrdat` sets the real types
  from the tags (`W  ` for the wall), as its README says.
- **Curvature:** it writes each of the 12 edges' midside node as an
  `m` curve when the edge isn't straight (relative sag over 10⁻⁴); the
  face and volume centre nodes of the Hex27 are dropped.  Nek rebuilds
  the element by Gordon-Hall blending from the edges.  On the pipe the
  meshed section is −7.8 × 10⁻⁴ from πR² at 8 arcs a circle (a1) and
  −4.9 × 10⁻⁵ at 16 (a2): what quadratic arcs give.  With the edges
  blanked in `usrdat` (the straight-sided geometry) it is −10 % and
  −2.5 %, the inscribed polygons.
- **Periodic pairs need three or more elements across:** a pipe two
  layers long converted cleanly but Nek stopped with "Vanishing Jacobian
  near the 73th node" in every element; three layers run.  With two,
  both layers share both of their end faces, which Nek's vertex
  numbering can't tell apart.
- `genmap` (`printf 'pipe\n0.01\n' | genmap`) writes the `.ma2`.

## Running

- `SIZE`: `lx1 = N + 1`, `lelg` the element count, `lpmin = 1` for one
  rank; `lx2 = lx1` (P_N–P_N).  The static arrays are large: `lelg 2000`
  at N = 5 makes a 2.6 GB `.bss`.
- `mpirun -np 1 ./nek5000` after `SESSION.NAME` holds the case name and
  its folder.
- Nek's log: `nelgt/nelgv/lelt:` gives the element counts,
  "Right-handed check complete for N elements. OK." the orientation.
