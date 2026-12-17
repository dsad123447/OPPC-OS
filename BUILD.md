# OPPC OS v0.2.7 Alpha

This archive contains the OPPC desktop and Windows installer sources, including the input, launcher and language tests. It does not contain Debian, Armbian, Linux, an SD image or home server pairing material. See Guide.txt for setup in Russian.

## Desktop
Use CPython 3.11 in the unpacked directory. Build from the original files, preserving LF line endings and UTF-8.

    python source/build/package.py OPPC-OS-v0.2.7-Alpha-Update.deb
    python -X utf8 lab/desktop-test.py
    python -X utf8 lab/explorer-test.py
    python -X utf8 lab/locale-test.py source/desktop/usr

The archive builder assigns Unix executable modes from shebangs. The UI test requires an isolated disposable Debian VM with this package, xdotool, Xvfb, D-Bus and GTK installed. Use a fresh home folder.

    GTK_THEME=Adwaita:dark xvfb-run -a -s '-screen 0 800x480x24' dbus-run-session -- python3 lab/ui-alpha.py

    HOME=$(mktemp -d) GTK_THEME=Adwaita:dark xvfb-run -a -s '-screen 0 1000x640x24' dbus-run-session -- python3 lab/files-ui.py

On Debian with tzdata and iso-codes also run python3 lab/clock.py source/desktop/usr.

## Windows x64 USB updater

    pwsh -NoProfile -File sd-installer/BuildUSB.ps1 -UpdatePath OPPC-OS-v0.2.7-Alpha-Update.deb -OutputPath OPPC-OS-v0.2.7-Alpha-USB.exe

## Windows x64 installer
Use PowerShell 7, .NET Framework 4 and the matching compressed image. Build.ps1 checks both input hashes. Use a new output file.

    pwsh -NoProfile -File sd-installer/Build.ps1 -ImagePath OPPC-OS-v0.2.7-Alpha-OrangePi-PC.img.gz -UpdatePath OPPC-OS-v0.2.7-Alpha-Update.deb -OutputPath OPPC-OS-v0.2.7-Alpha-OrangePi-PC.exe

ExportTest.cs checks the embedded update without using a drive. Test.cs exercises the image against a new scratch file. Never pass a device name as a test destination.

HF1 image delta: as root run sh lab/display-hotfix.sh /mnt/oppc on an offline copy of the original v0.2.7 Alpha root partition. Unmount before packing. Image hashes are specific to the shipped filesystem and gzip stream.
