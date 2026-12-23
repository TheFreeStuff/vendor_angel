# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0

ANGEL_VERSION := 0.3
ANGEL_STAGE := alpha

PRODUCT_PRODUCT_PROPERTIES += \
    ro.angel.version=$(ANGEL_VERSION) \
    ro.angel.stage=$(ANGEL_STAGE)
