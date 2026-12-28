# OPPC OS 0.3.2 Dev 1

Use the [desktop build instructions](platforms/README.md) for the armhf update and portable DEBs. The Orange Pi desktop package uses the verified 0.3.0 Alpha 6 package as a build input. The [test report](platforms/DEV032-QA.md) covers the desktop update and the separate H3 kernel experiment.

## Full SD installers · 0.3.0 Alpha 3


On Debian 13, follow [A64](lab/A64.md), place the official OPPC-v0.3.0-Alpha2-armhf.deb in the project root and run `sh lab/build-030a3.sh`. This is a build input only. Users can flash Alpha 3 directly. Use LF checkouts and preserve file modes. The builder checks the input digest, cross-compiles the directory reader, adds the interpreter and samples, then checks the repacked tree.

The image was built on a disposable copy of the clean 5 GiB Dev 3 image. Install Debian trixie armhf gir1.2-vte-2.91, libvte-2.91-0 and libvte-2.91-common, then the Alpha 3 DEB. Verify the package inventory, first-login state and filesystem before compression. See [components](COMPONENTS.md). The installer builders pin the exact release bytes. For a rebuilt image set the matching size and hashes in sd-installer/Image.cs, Update.cs and Build.ps1. Run BuildPair.ps1 with -ImagePath, -UpdatePath and a new -OutputDirectory. Run `python3 unix-installer/build.py IMAGE.img.gz PACKAGE.deb OUTPUT` with the same inputs.

## Historical base build · v0.2.9 Alpha Dev 3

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

For release announcements, include the version, supported boards, a direct link to the release and the channel link below. Keep installers and checksums on GitHub.

    [Новости OPPC OS · Project news · 项目动态](https://t.me/oppc_os)

Build the armhf DEB using [the Rust build instructions](DEV-029.md). The Python-only build above uses the fallback and will have a different hash. Prepare a clean image of the same version with the ARM package and dependencies installed. Record the raw and gzip image hashes and sizes in Image.cs, the DEB name and hash in Update.cs, and both input hashes in Build.ps1. Check version strings in App.cs.

For every preview, publish a full installer and a separate DEB together. The Windows x64 helper also exports a USB-only tool and verifies both copies of the DEB before promoting the output directory. Use PowerShell 7 and .NET Framework 4 with a new destination.

    pwsh -NoProfile -File sd-installer/BuildPair.ps1 -ImagePath OPPC-v0.2.9-Dev3-OrangePi-PC.img.gz -UpdatePath OPPC-v0.2.9-Dev3-armhf.deb -OutputDirectory dist

Run Test.cs on a new temporary file with at least 5 GiB free. Never supply a physical device. Add sources, inventory, notes and checksums to the release. Check the uploaded assets against the local hashes before publishing. Label untested hardware features explicitly.
