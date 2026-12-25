# Copyright (C) 2026 The Angel OS Project
# SPDX-License-Identifier: Apache-2.0

$(call inherit-product, vendor/angel/config/version.mk)
$(call inherit-product, vendor/angel/icons/icons.mk)

PRODUCT_PACKAGES += \
    AngelStudio \
    Angel-Alegreya.ttf \
    Angel-AlegreyaSans-Bold.ttf \
    Angel-AlegreyaSans-Italic.ttf \
    Angel-AlegreyaSans-Medium.ttf \
    Angel-AlegreyaSans-Regular.ttf \
    Angel-BigShoulders.ttf \
    Angel-Caveat.ttf \
    Angel-IMFellEnglish.ttf \
    Angel-Inter.ttf \
    Angel-Outfit.ttf \
    Angel-PixelifySans.ttf \
    Angel-UnifrakturCook.ttf

# Glass needs SurfaceFlinger blur. The product partition is loaded last, so this wins over
# device trees that turn it off.
PRODUCT_PRODUCT_PROPERTIES += \
    ro.surface_flinger.supports_background_blur=1

PRODUCT_PACKAGE_OVERLAYS += vendor/angel/overlay

# The font of the first boot, before Angel Studio has a say.
PRODUCT_PRODUCT_PROPERTIES += \
    persist.sys.angel.font=angel-alegreya-sans

TARGET_BOOTANIMATION := vendor/angel/bootanimation/bootanimation.zip

# Paintings. The first is the wallpaper of a new installation; Angel Studio offers them all.
PRODUCT_COPY_FILES += \
    $(foreach f,$(wildcard vendor/angel/wallpapers/*.webp),$(f):$(TARGET_COPY_OUT_PRODUCT)/media/angel/wallpapers/$(notdir $(f)))
# Outlines of the figures in them, which the clock of the lock screen stands behind.
PRODUCT_COPY_FILES += \
    $(foreach f,$(wildcard vendor/angel/wallpapers/depth/*.webp),$(f):$(TARGET_COPY_OUT_PRODUCT)/media/angel/depth/$(notdir $(f)))
# Relief for painted app icons, read by the launcher.
PRODUCT_COPY_FILES += \
    vendor/angel/media/oil.webp:$(TARGET_COPY_OUT_PRODUCT)/media/angel/oil.webp

PRODUCT_PRODUCT_PROPERTIES += \
    ro.config.wallpaper=/product/media/angel/wallpapers/angel_lisa.webp

# Sounds, all synthesised by sounds/generate.py. The default ones are set in vendor/lineage.
PRODUCT_COPY_FILES += \
    $(foreach d,alarms notifications ringtones ui, \
        $(foreach f,$(wildcard vendor/angel/sounds/$(d)/*.ogg), \
            $(f):$(TARGET_COPY_OUT_PRODUCT)/media/audio/$(d)/$(notdir $(f))))
