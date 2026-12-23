# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0

# Linked as vendor/extra/product.mk, which vendor/lineage inherits first. This adds
# The Angel OS to any LineageOS device without editing its device tree.
$(call inherit-product, vendor/angel/config/common.mk)
