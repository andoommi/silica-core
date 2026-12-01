#!/usr/bin/env bash
# Build the two images silica ships — core and bridge — from ONE committed tree,
# tagged by version and commit. Same recipe locally and in CI
# (.github/workflows/images.yml), so a build on your laptop and a build in
# Actions produce the same thing.
#
#   ./deploy/build.sh                 # build, tagged locally
#   REGISTRY=... ./deploy/build.sh    # build, tagged for a registry
#
# Deploy by DIGEST (docker inspect ... | grep sha256), never by tag: a tag is
# mutable and that is how a host silently ran something nobody built.
set -euo pipefail

cd "$(dirname "$0")/.."

DOCKER="${DOCKER:-docker}"
REGISTRY="${REGISTRY:-ghcr.io/atkar-na/silica-core}"
VERSION="$(git describe --tags --always)"
SHA="$(git rev-parse --short=12 HEAD)"

core="${REGISTRY}:${VERSION}"
core_sha="${REGISTRY}:sha-${SHA}"
bridge="${REGISTRY}:${VERSION}-bridge"
bridge_sha="${REGISTRY}:bridge-sha-${SHA}"

echo "== core   ${core}  (commit ${SHA})"
"${DOCKER}" build \
  --build-arg "SETUPTOOLS_SCM_PRETEND_VERSION_FOR_SILICA_CORE=${VERSION}" \
  -t "${core}" -t "${core_sha}" .

echo "== bridge ${bridge}"
"${DOCKER}" build \
  --build-arg "CORE_IMAGE=${core_sha}" \
  -f deploy/Dockerfile.bridge \
  -t "${bridge}" -t "${bridge_sha}" .

echo
echo "built:"
"${DOCKER}" images --format '  {{.Repository}}:{{.Tag}}  {{.ID}}  {{.Size}}' \
  | grep -E "(${VERSION}|sha-${SHA})" || true
