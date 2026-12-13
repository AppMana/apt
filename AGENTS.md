# AGENTS.md — AppMana APT Repository (`AppMana/apt`)

## Overview

`AppMana/apt` publishes the GPG-signed Debian/Ubuntu APT repository at `https://appmana.github.io/apt` (`noble` and `resolute` suites) via `.github/workflows/publish-pages.yml`.

## How Upstream Packages Are Indexed

1. **Thunderbolt stack (`AppMana/forks-thunderbolt`):**
   - **Automated by Tekton (`release-thunderbolt-stack` in `appmana-cluster/src/clusters/appmana-cluster-03/appmana/thunderbolt/release-thunderbolt.yaml`):**
     When `PACKAGE_VERSION` is bumped on `pub/tbfix-v7.0` in `AppMana/forks-thunderbolt` via `./scripts/bump-version.sh <version>` and pushed, Flux `GitRepository/forks-thunderbolt-v70` triggers Tekton `Pipeline/release-thunderbolt-stack`. Tekton tags `v<version>` in `AppMana/forks-thunderbolt`, waits for GitHub Actions `release-artifacts.yml` to build, DKMS-verify (Ubuntu HWE `6.17` & `7.0`), and publish GitHub Release `v<version>`, and then commits & pushes the updated `v<version>` tag in `scripts/download-release-debs.sh` and `.github/workflows/publish-pages.yml` here on `main`, which automatically runs `publish-pages.yml`.
   - Do not hand-commit `.deb` files for `thunderbolt-*` or `usb4-rdma-provider` into `dist/`.
2. **`appmana-cpu-power-limit` (`harbor.appmana.com/appmana-shared/cpu-power-limit`):**
   - Pinned by OCI image digest and `.deb` SHA-256 in `scripts/download-image-debs.sh` and verified by `python3 -m unittest tests/test_image_debs.py`.

## Verification

Run unit tests before pushing manual changes:

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```
