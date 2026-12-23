#!/bin/bash
# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0
#
# usage: vendor/angel/tools/build.sh <device> [user|userdebug] [targets...]
# Set JOBS to limit parallelism. With no targets it builds the flashable zip.
cd "$(dirname "$(readlink -f "$0")")/../../.." || exit 1
DEVICE=${1:?device name required}
VARIANT=${2:-userdebug}
shift; [ $# -gt 0 ] && shift

if [ ! -f vendor/lineage-priv/keys/releasekey.pk8 ]; then
    echo "No signing keys. Run vendor/angel/tools/generate-keys.sh first." >&2
    exit 1
fi

source build/envsetup.sh
breakfast "$DEVICE" "$VARIANT" || exit 1
# Some Qualcomm audio HALs depend on this folder before the kernel build creates it.
mkdir -p "$OUT/obj/KERNEL_OBJ/usr"

if [ $# -gt 0 ]; then
    m ${JOBS:+-j$JOBS} "$@"
    exit
fi

m ${JOBS:+-j$JOBS} bacon || exit 1
version=$(sed -n 's/^ro.angel.version=//p' "$OUT/product/etc/build.prop")
stage=$(sed -n 's/^ro.angel.stage=//p' "$OUT/product/etc/build.prop")
zip="TheAngelOS-$version-$stage-$(date -u +%Y%m%d)-$DEVICE.zip"
ln -f "$OUT/lineage_$DEVICE-ota.zip" "$OUT/$zip" || exit 1
(cd "$OUT" && sha256sum "$zip" > "$zip.sha256sum")
echo "Ready: $OUT/$zip"
