#!/usr/bin/env sh
# Derive the version for the current commit, as KEY=VALUE lines on stdout, so
# deploy/build.sh and the CI job cannot disagree about what "this build" is.
#
#   ./deploy/version.sh >> "$GITHUB_OUTPUT"      # in a workflow step
#   tag=$(./deploy/version.sh | sed -n 's/^tag=//p')
#
# Two different strings are needed, and conflating them is a build failure:
#
#   pyver  the version handed to SETUPTOOLS_SCM_PRETEND_VERSION. It must be a
#          valid PEP 440 version, because setuptools-scm parses it. A git
#          describe string is NOT one: `v0.14.1-3-g5735b22` raises
#          `InvalidVersion`, so it is rewritten to `0.14.1.dev3+g5735b22`.
#   tag    the Docker image tag. Docker allows only [A-Za-z0-9_.-], so the
#          local-version separator '+' becomes '_'.
#
#   v0.14.1             -> pyver=0.14.1               tag=0.14.1
#   v0.14.1-3-g5735b22  -> pyver=0.14.1.dev3+g5735b22  tag=0.14.1.dev3_g5735b22
#   5735b22 (no tags)   -> pyver=0.0.0+g5735b22        tag=0.0.0_g5735b22
set -eu

raw="$(git describe --tags --always)"
sha="$(git rev-parse --short=12 HEAD)"

pyver="$(printf '%s' "$raw" | sed -E 's/^v//; s/-([0-9]+)-g([0-9a-f]+)$/.dev\1+g\2/')"
case "$pyver" in
  [0-9]*) ;;
  *) pyver="0.0.0+g${sha}" ;;   # no reachable tag: describe fell back to the sha
esac
tag="$(printf '%s' "$pyver" | tr '+' '_')"

echo "pyver=${pyver}"
echo "tag=${tag}"
echo "sha=${sha}"
