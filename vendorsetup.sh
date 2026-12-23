# Sourced by build/envsetup.sh.
bash "$(gettop)/vendor/angel/patches/apply.sh" ||
    echo "The Angel OS: some patches are missing, the build will not be complete." >&2
