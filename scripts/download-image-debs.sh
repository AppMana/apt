#!/usr/bin/env bash
# Copy .debs out of package release images, pinned by image digest and deb sha256.

set -euo pipefail

out_dir="${OUT_DIR:-dist}"
image="${CPU_POWER_LIMIT_IMAGE:-harbor.appmana.com/appmana-shared/cpu-power-limit@sha256:29df8d226062845942d999fc1833399423f74c5cbc5ea548c11569d33545ec0a}"
deb="${CPU_POWER_LIMIT_DEB:-appmana-cpu-power-limit_1.0.5_amd64.deb}"
deb_sha256="${CPU_POWER_LIMIT_DEB_SHA256:-2a53ec1840bb1d956e88e6e2c5d944a08bbb6dce3908c4f088ff1d843d3a042f}"

stage="$(mktemp -d)"
container=""
cleanup() {
	[[ -z "$container" ]] || docker rm "$container" >/dev/null
	rm -rf "$stage"
}
trap cleanup EXIT

printf '==> Copying %s from %s\n' "$deb" "$image"
docker pull --quiet --platform linux/amd64 "$image" >/dev/null
container="$(docker create --platform linux/amd64 "$image" /none)"
docker cp "$container:/$deb" "$stage/$deb"
docker cp "$container:/SHA256SUMS" "$stage/SHA256SUMS"

actual="$(sha256sum "$stage/$deb" | awk '{print $1}')"
[[ "$actual" == "$deb_sha256" ]] || {
	printf 'error: %s sha256 %s differs from the pin %s\n' "$deb" "$actual" "$deb_sha256" >&2
	exit 1
}
grep -qx "$deb_sha256  $deb" "$stage/SHA256SUMS" || {
	printf 'error: the image SHA256SUMS does not list %s with %s\n' "$deb" "$deb_sha256" >&2
	exit 1
}

mkdir -p "$out_dir"
mv "$stage/$deb" "$out_dir/$deb"
printf '%s\n' "$out_dir/$deb"
