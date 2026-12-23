# vendor_angel

Product configuration that adds The Angel OS components to a build.

Part of **The Angel OS**, a custom ROM based on LineageOS 24 (Android 17).
Reference device: Xiaomi Redmi Note 13 4G (sapphire / sapphiren).

> Early development.

Place it at `vendor/angel` in the source tree.

Licensed under Apache-2.0.

## What is inside

| Folder | Contents |
|---|---|
| `art/` | The painter: turns a picture into oil strokes. Used by everything below. Needs numpy and Pillow. |
| `bootanimation/` | `generate.py` paints the portrait stroke by stroke. |
| `wallpapers/` | Output of `art/wallpapers.py`. |
| `fonts/` | Typefaces offered by Angel Studio, all under the SIL Open Font License. |
| `overlay/` | Branding of LineageOS apps. |
| `patches/` | Changes to LineageOS projects, one folder per project. |
| `tools/` | Signing keys and builds. |

`vendorsetup.sh` applies the patches whenever `build/envsetup.sh` is sourced. After `repo sync` puts a project back to its original state, sourcing it again is enough.

## Mascot

The portrait is *Calamardo Lisa*, the avatar of the project's owner: a fan parody of a character that belongs to Paramount. It is not covered by the Apache license. To build without it, replace `art/mascot.jpg` and `art/mascot-face.webp` and run the scripts in `art/` and `bootanimation/` again.
