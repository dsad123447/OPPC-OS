# OPPC OS v0.2.8 Alpha Preview

This archive contains the OPPC desktop and Windows installer sources, including the input, launcher and language tests. It does not contain Debian, Armbian, Linux, an SD image or home server pairing material. See Guide.txt for setup in Russian.

## Desktop
Use CPython 3.11 in the unpacked directory. Build from the original files, preserving LF line endings and UTF-8.

    python source/build/package.py desktop-python-all.deb
    python -X utf8 lab/desktop-test.py
    python -X utf8 lab/explorer-test.py
    python -X utf8 lab/locale-test.py source/desktop/usr

The archive builder assigns Unix executable modes from shebangs. The UI test requires an isolated disposable Debian VM with this package, xdotool, Xvfb, D-Bus and GTK installed. Use a fresh home folder.

    GTK_THEME=Adwaita:dark xvfb-run -a -s '-screen 0 800x480x24' dbus-run-session -- python3 lab/ui-alpha.py

    HOME=$(mktemp -d) GTK_THEME=Adwaita:dark xvfb-run -a -s '-screen 0 1000x640x24' dbus-run-session -- python3 lab/files-ui.py

On Debian with tzdata and iso-codes also run python3 lab/clock.py source/desktop/usr.

## Paired release

Build the armhf DEB using [the Rust build instructions](PREVIEW-028.md#rust). The Python-only build above uses the fallback and will have a different hash. Prepare a clean image of the same version with the ARM package and dependencies installed. Record the raw and gzip image hashes and sizes in Image.cs, the DEB name and hash in Update.cs, and both input hashes in Build.ps1. Check version strings in App.cs.

For every preview, publish a full installer and a separate DEB together. The Windows x64 helper also exports a USB-only tool and verifies both copies of the DEB before promoting the output directory. Use PowerShell 7 and .NET Framework 4 with a new destination.

    pwsh -NoProfile -File sd-installer/BuildPair.ps1 -ImagePath OPPC-v0.2.8-Preview-OrangePi-PC.img.gz -UpdatePath OPPC-v0.2.8-Preview-armhf.deb -OutputDirectory dist

Run Test.cs on a new temporary file with at least 5 GiB free. Never supply a physical device. Add sources, inventory, notes and checksums to the release. Check the uploaded assets against the local hashes before publishing. Label untested hardware features explicitly.
