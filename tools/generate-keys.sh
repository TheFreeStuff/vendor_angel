#!/bin/bash
# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0
#
# Creates private signing keys in ~/.angel-keys and installs them in the source tree.
# Never publish them, and back them up: without them installed phones cannot be updated.
set -euo pipefail

cd "$(dirname "$(readlink -f "$0")")/../../.."
STORE=${ANGEL_KEYS:-$HOME/.angel-keys}
DEST=vendor/lineage-priv/keys
umask 077
mkdir -p "$STORE"

for key in releasekey platform shared media networkstack nfc bluetooth sdk_sandbox testkey; do
    [ -f "$STORE/$key.pk8" ] && continue
    pem=$(mktemp)
    openssl genrsa -out "$pem" 2048 2>/dev/null
    openssl req -new -x509 -sha256 -key "$pem" -days 10000 \
        -subj "/O=The Angel OS/CN=The Angel OS $key" -out "$STORE/$key.x509.pem"
    openssl pkcs8 -in "$pem" -topk8 -nocrypt -outform DER -out "$STORE/$key.pk8"
    rm -f "$pem"
    echo "created $key"
done
echo "PRODUCT_DEFAULT_DEV_CERTIFICATE := $DEST/releasekey" > "$STORE/keys.mk"

mkdir -p "$DEST"
cp "$STORE"/*.pk8 "$STORE"/*.x509.pem "$STORE/keys.mk" "$DEST/"
echo "Installed in $DEST from $STORE"
