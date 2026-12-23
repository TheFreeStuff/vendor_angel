#!/bin/bash
# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0
#
# Applies the changes The Angel OS makes to LineageOS projects. Each folder is named after the
# project, with underscores instead of slashes. Patches already in place are skipped, so it is
# safe to run it again.

top="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
failed=0
for patch in "$top"/vendor/angel/patches/*/*.patch; do
    folder="$(basename "$(dirname "$patch")")"
    project="$top/${folder//_//}"
    if git -C "$project" apply --reverse --check "$patch" 2>/dev/null; then
        continue
    elif git -C "$project" apply --check "$patch" 2>/dev/null; then
        git -C "$project" apply "$patch" && echo "Applied $folder/$(basename "$patch")"
    else
        echo "Does not apply: $folder/$(basename "$patch")" >&2
        failed=1
    fi
done
exit $failed
