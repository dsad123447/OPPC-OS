# OPPC OS 2.5 Preview

This archive contains the OPPC desktop and Windows installer sources, including the input, launcher and language tests. It does not contain Debian, Armbian, Linux, an SD image or home server pairing material. See Guide.txt for setup in Russian.

## Desktop
Use CPython 3.11 in the unpacked directory. Build from the original files, preserving LF line endings and UTF-8.

    python source/build/package.py OPPC-Update-2.5.deb
    python -X utf8 lab/desktop25-test.py
    python -X utf8 lab/locale25.py source/desktop/usr

The archive builder assigns Unix executable modes from shebangs. The UI test requires an isolated disposable Debian VM with this package, xdotool, Xvfb, D-Bus and GTK installed. Use a fresh home folder.

    GTK_THEME=Adwaita:dark xvfb-run -a -s '-screen 0 800x480x24' dbus-run-session -- python3 lab/ui25.py

## Windows x64 USB updater

Use PowerShell 7 with .NET Framework 4.x on Windows x64. The USB edition embeds the verified DEB and hides all card-writing controls. Use the supplied DEB for this build because the installer checks its exact SHA-256.

    pwsh -NoProfile -File sd-installer/BuildUSB.ps1 -UpdatePath downloads/OPPC-Update-2.5.deb -OutputPath OPPC-2.5-USB.exe

## Windows x64 installer
Use PowerShell 7, .NET Framework 4 and the matching compressed image. Build.ps1 checks both input hashes. Use a new output file.

    pwsh -NoProfile -File sd-installer/Build.ps1 -ImagePath OPPC-2.5-OrangePi-PC.img.gz -UpdatePath OPPC-Update-2.5.deb -OutputPath OPPC-2.5-OrangePi-PC.exe

ExportTest.cs checks the embedded update without using a drive. Test.cs exercises the image against a new scratch file. Never pass a device name as a test destination.
