# Nek5000 for the Hex27 export check (task 0189, decision 0057): the v19.0
# release (the latest, 2019-12-28) built from its tarball on Ubuntu 24.04,
# both pinned.  The image holds the compilers too: Nek compiles each case
# (makenek), so the tools and the case build both run inside it.
# Nek5000 publishes no container image (docs/integrations/nek.md).
#
#     docker build -t hexmesh-nek5000:19.0 validation/exports/nek
FROM ubuntu:24.04@sha256:008173c23f95b170204355c12626cb5a965d779a7e1283b09e9cffbb1bf33ca3

ARG NEK_TGZ=https://github.com/Nek5000/Nek5000/releases/download/v19.0/Nek5000-19.0.tar.gz
ARG NEK_SHA256=5f20cacd39349955a16b72b22ece5c166618e23ef2da56fbe96f10a66c9a3ce3

RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl make gcc gfortran \
        libmpich-dev mpich \
 && curl -fsSL -o /tmp/nek.tgz "$NEK_TGZ" \
 && echo "$NEK_SHA256  /tmp/nek.tgz" | sha256sum -c - \
 && tar xzf /tmp/nek.tgz -C /opt \
 && rm -rf /tmp/nek.tgz \
 && apt-get purge -y curl && apt-get autoremove -y && rm -rf /var/lib/apt/lists/*

# gfortran 10 and later reject v19's MPI calls without this (argument
# mismatch between INTEGER and REAL buffers).  -mcmodel=medium and
# -fno-lto, or the link fails ("relocation truncated to fit" against
# .lbss, 2026-12-14): Ubuntu's MPICH wrappers add -flto=auto, and the
# link-time objects don't keep the medium model.  makenek looks for the
# source in $HOME/Nek5000 unless NEK_SOURCE_ROOT says otherwise.
ENV FFLAGS="-fallow-argument-mismatch -mcmodel=medium -fno-lto" \
    CFLAGS="-mcmodel=medium -fno-lto" \
    USR_LFLAGS="-mcmodel=medium -fno-lto" \
    NEK_SOURCE_ROOT=/opt/Nek5000 \
    PATH=/opt/Nek5000/bin:$PATH
# The tools, and one example case built once: its first makenek compiles
# the third-party libraries (gslib, BLAS/LAPACK) into the source tree, so
# a case built later only compiles itself.  makenek still rewrites the
# BLAS/LAPACK archive and copies files into core/ on every case, so the
# tree is writable for a non-root user (docker run --user)
RUN cd /opt/Nek5000/tools && ./maketools gmsh2nek genmap \
 && cd /opt/Nek5000/examples/turbPipe && makenek turbPipe > /dev/null \
 && cd / && rm -rf /opt/Nek5000/examples /opt/Nek5000/short_tests \
 && chmod -R a+w /opt/Nek5000
WORKDIR /work
