# OPPC OS 0.3.2 Dev 5

Use the [desktop build instructions](platforms/README.md) for the armhf update and portable DEBs. The Orange Pi desktop package uses the signed 0.3.2 Dev 1 armhf package as a build input. The [test report](platforms/DEV5-QA.md) covers the desktop update, game profiles and PC installers.

## Publishing Orange Pi releases

Every preview and stable release ships **one signed update and a matching full installer set**. Use PowerShell 7.3+, .NET Framework 4.x x64, Python 3.11 and Git Credential Manager on the signing PC. Keep the existing signing key and credentials outside the repository. Work in a fresh directory per release.

1. Build the armhf package and test the upgrade from the previous release. Sign the DEB once. The channel, tag, notes and package must be identical throughout the build. Keep the resulting `OPPC-armhf.json` next to the DEB.
2. Prepare and verify the clean image as described below. Update the image lengths and hashes in `sd-installer/Image.cs`, the DEB name and both hashes in `Update.cs`, and the release label in `App.cs`. Update the inventory, QA report and all seven download links on the main README (DEB, signature, four executables/archives and checksums).
3. Run [BuildRelease.ps1](sd-installer/BuildRelease.ps1) with absolute paths and a new output directory. Reserve space for a 5 GiB temporary disk and all four outputs. The script tests the Windows exporters, checks both archives, writes and reads back a disposable file and tests corruption detection. Test the Linux writer on a disposable device and check the macOS script before release.
4. Push the reviewed sources to the default branch. Prepare a GitHub draft at that commit, including the source archive. Use [PublishArmhf.ps1](sd-installer/PublishArmhf.ps1) to verify the signature, package, installers and checksums, upload them to the draft, publish and check the public feed. A missing installer or mismatched asset stops publication.

```powershell
# Define $deb, $tag, $notes, $image, $installers and $draftId for the release.
./sd-installer/SignRelease.ps1 -Package $deb -Tag $tag -Channel preview -Notes $notes
# Prepare the image and pins before building.
./sd-installer/BuildRelease.ps1 -ImagePath $image -UpdatePath $deb -OutputDirectory $installers
# After testing, committing and preparing the draft
./sd-installer/PublishArmhf.ps1 -Package $deb -Tag $tag -Channel preview -InstallerDirectory $installers -PublishDraft -ReleaseId $draftId -Notes $notes
```

Anonymous verification of the latest signed preview, using a local copy of the complete set in `Installers`. Omit `-InstallerDirectory` for update-only verification.

```powershell
./sd-installer/PublishArmhf.ps1 -Package ./Installers/OPPC-v0.3.2-Dev5-armhf.deb -Tag v0.3.2-dev5-orangepi -Channel preview -InstallerDirectory ./Installers
```

Check for `OPPC_UPDATE_OK`. If GitHub takes time to refresh the public feed, rerun the verification command without `-PublishDraft`. Test with the previous updater in a disposable Debian environment. Supply the previous package's extracted root, the downloaded DEB and manifest, and a snapshot of the public releases list from the same API as Update Center.

```sh
OPPC_TEST_FROM='2.6-6~alpha6' LANGUAGE=ru HOME=$(mktemp -d) xvfb-run -a -s '-screen 0 800x480x24' dbus-run-session -- python3 -B lab/github-test.py old-root OPPC-v0.3.2-Dev5-armhf.deb OPPC-armhf.json releases.json
```

## Full SD installers · 0.3.2 Dev 5

Use a disposable copy of the clean 5 GiB 0.3.0 Alpha 3 image. It contains Debian VTE and the Armbian 6.18.64 kernel. Confirm the original digest against [the Alpha 3 pins](https://github.com/dsad123447/OPPC-OS/blob/v0.3.0-alpha3/sd-installer/Image.cs). Use Debian with an isolated armhf chroot and QEMU user-mode support. Validate the signed package with the installed updater, install it with `dpkg -i`, process pending triggers and check `dpkg --audit`. For fresh images include the separate first-boot helper built with `bash platforms/oppc-card/build.sh oppc-card-grow.deb`. Verify the DEB contents, [package inventory](OPPC-v0.3.2-Dev5-Packages.csv), empty first-login state, welcome and LightDM units, GTK and VTE imports. Preserve the bootloader, kernel and partition layout.

Clear build logs and temporary files inside the image. Unmount it, check the filesystem, zero unused blocks and check it again. Compress using gzip and verify both hashes. Images rebuilt at other times can differ at byte level, so record new hashes after reviewing the image. See [components](COMPONENTS.md) and [QA](platforms/DEV5-QA.md).

## Historical base · 0.3.0 Alpha 3

On Debian 13, follow [A64](lab/A64.md), place the official OPPC-v0.3.0-Alpha2-armhf.deb in the project root and run `sh lab/build-030a3.sh`. This is a build input only. Users can flash Alpha 3 directly. Use LF checkouts and preserve file modes. The builder checks the input digest, cross-compiles the directory reader, adds the interpreter and samples, then checks the repacked tree.

The image was built on a disposable copy of the clean 5 GiB Dev 3 image. Install Debian trixie armhf gir1.2-vte-2.91, libvte-2.91-0 and libvte-2.91-common, then the Alpha 3 DEB. Verify the package inventory, first-login state and filesystem before compression. See [components](COMPONENTS.md).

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

## Release announcements

Include the version, supported boards, download links, test limits and [the project channel](https://t.me/oppc_os). Use the current paired release process at the top of this document. Keep older builds under their original tags.
