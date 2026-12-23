# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0

$(call inherit-product, vendor/angel/config/version.mk)

PRODUCT_PACKAGES += \
    AngelStudio

# Glass needs SurfaceFlinger blur. The product partition is loaded last, so this wins over
# device trees that turn it off.
PRODUCT_PRODUCT_PROPERTIES += \
    ro.surface_flinger.supports_background_blur=1

TARGET_BOOTANIMATION := vendor/angel/bootanimation/bootanimation.zip
