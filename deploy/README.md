# deploy/ — the two images, one tree

Silica ships as two images built from the same commit:

| image | Dockerfile | what runs it |
|---|---|---|
| `silica-core:*` | `../Dockerfile` (upstream's) | the index pass — `silica-index.service`; the CLI |
| `silica-core:*-bridge` | `Dockerfile.bridge` | the MCP front end — `silica-bridge.service` (mcp-proxy → `silica-core mcp`) |

## Build

```sh
./deploy/build.sh                 # locally, tagged by deploy/version.sh
```

CI does the same on push to `deploy` and on any `v*` tag, and pushes to GHCR —
see `.github/workflows/images.yml`.

The version is derived once, by `deploy/version.sh`, and both callers use it,
because the two strings it produces are not interchangeable: the build arg must
be PEP 440 (`0.14.1.dev6+gd303587`) and a Docker tag may only use
`[A-Za-z0-9_.-]`, so the tag is `0.14.1.dev6_gd303587`.

## Deploy

Pin the **digest**, never the tag:

```sh
core=$(docker inspect --format '{{index .RepoDigests 0}}' ghcr.io/andoommi/silica-core:sha-<sha>)
# put that digest in the unit's ExecStart image reference
```

A tag is mutable. A digest is the exact bytes that were built and tested, which
is the whole point — it is how a host stops silently running something nobody
built.

## Rollback

Deploys are digests, so rollback is pointing the unit back at the previous
digest. Keep the last-known-good digest in the unit comment when you change it.

## Store and cache

The index store (`/data/.silica/index`) and the PDF page-map cache
(`/data/.silica/index/extract`) are **derived data** — rebuildable, never
authoritative. They are also version-sensitive: a build that changes their shape
must either migrate them or invalidate them, or a newer image reads older bytes
and fails at query time. That has bitten twice; the format carries a version
stamp so it cannot happen silently a third time.
