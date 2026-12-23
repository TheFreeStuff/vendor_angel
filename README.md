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
| `art/` | The painter: turns a picture into oil strokes. Used by everything below. Needs numpy and Pillow. `living.py` takes the pupils out of La Lisa for the live wallpaper of Angel Studio. `glass.py` draws the wallpapers of the iOS UltraTheme. |
| `bootanimation/` | `generate.py` paints the portrait stroke by stroke. |
| `wallpapers/` | Output of `art/wallpapers.py`. |
| `fonts/` | Typefaces offered by Angel Studio, all under the SIL Open Font License. |
| `overlay/` | Branding of LineageOS apps. |
| `patches/` | Changes to LineageOS projects, one folder per project. |
| `tools/` | Signing keys, builds and releases. |

`vendorsetup.sh` applies the patches whenever `build/envsetup.sh` is sourced. After `repo sync` puts a project back to its original state, sourcing it again is enough.

## Releases

The Updater app reads `updates/<device>.json` in the [manifest](https://github.com/TheFreeStuff/manifest) repository. After uploading a zip somewhere with a direct https link:

```bash
vendor/angel/tools/release.py TheAngelOS-….zip https://…/TheAngelOS-….zip path/to/manifest/updates/sapphire.json
```

Phones see the update once that change is pushed. They only install it if it is signed with the same keys.

## Mascot

The portrait is *Calamardo Lisa*, the avatar of the project's owner: a fan parody of a character that belongs to Paramount. It is not covered by the Apache license. To build without it, replace `art/mascot.jpg` and `art/mascot-face.webp` and run the scripts in `art/` and `bootanimation/` again.
