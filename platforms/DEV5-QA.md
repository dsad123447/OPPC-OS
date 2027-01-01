# OPPC OS 0.3.2 Dev 5 · Meridian

## Orange Pi PC v1.3

The signed desktop update is `lad-desktop 2.6-8~dev5.1` for armhf. It supersedes the local `~dev5` package. The card image also contains `oppc-card-grow 0.3.2-1` for the first boot. Installing the desktop update leaves the partition table, kernel and bootloader untouched.

- The offline suite passed 15/15 test groups, including the launcher, cancelled launches and preservation of the original DSDA profile. The separate partition guard tests passed.
- Tested the Update Center from 0.3.0 Alpha 6, 0.3.2 Dev 1 and local Dev 5. GTK displayed the offer and supported cancellation and download handoff at 800×480 with a simulated feed. The tests used the actual DEB and signature and rejected altered metadata. The tests substituted the network and privileged APT install.
- Installed the signed package over local Dev 5 on a disposable image under Debian and QEMU user-mode ARM emulation. Checked dpkg, all 178 installed files, GTK, VTE, SVG loading, welcome and LightDM units, first-user state, card growth unit and two filesystem checks. The installer targets Orange Pi PC with Allwinner H3. A physical board boot and a hardware frame-rate comparison are pending.

## Freedoom 1

On Orange Pi PC choose **Freedoom · OPPC H3**. The first entry keeps the original 800×600 draw size. The second keeps the same window and draws at 400×300, at the cost of detail. The last entry restores the old command line. The launcher applies SDL settings to the selected game process only. The 2× profile copies the existing controls on first use and then keeps separate settings in `$XDG_CONFIG_HOME/oppc/dsda-2x.cfg` (default `~/.config/oppc/dsda-2x.cfg`). Debian’s own shortcuts can use other engines.

The 20 → 12 FPS report is a 40% drop. Its cause on the board is still unconfirmed. We isolated a costly SDL presentation path in a virtual X server. Forcing just the software renderer still took 1,924 realtics for 350 gametics at 800×600. With framebuffer acceleration disabled as well, the same test took 231 realtics. This specific bottleneck may differ on Mali hardware.

The packaged launcher was then replayed in forward and reverse order using Debian 13 amd64 under QEMU TCG, Xvfb 1024×768, DSDA-Doom 0.29.0 and Freedoom 0.13.0. Each run starts from a clean profile on E1M1, rotates for 140 gametics and disables sound. The image build ran concurrently. These are short, uncapped timedemo samples with a software display. They cannot predict live gameplay or board performance.

| Window | Rendering | Pass 1 FPS | Pass 2 FPS |
|---|---|---:|---:|
| 800×600 | Original | 4.6 | 4.4 |
| 800×600 | Direct, 800×600 | 36.3 | 43.4 |
| 800×600 | Direct, 400×300 doubled | 53.8 | 58.3 |

Run from the repository with Debian packages `dsda-doom`, `freedoom` and Python 3 installed. For a hardware comparison use the board's normal graphical session. Leave the display mode, clock policy, background load and temperature comparable. The benchmark uses temporary directories and needs no root access.

```sh
python3 lab/freedoom-bench.py --root source/desktop --ticks 140 --rounds 2
```

The optional host tool uses [Blood](https://github.com/anomalyco/blood) 0.0.30. It takes two FPS measurements in hundredths and prints frame times in microseconds. Exit codes are 0 within a 5% tolerance or faster, 1 for a larger drop and 2 for out-of-range values. The two calculation tests passed in Blood's VM. Native builds require the Blood compiler's C toolchain. OPPC has no Blood runtime dependency.

```sh
cd lab/framebudget
blood test --engine vm
blood run -- 2000 1200
```

## PC x64

The two [Easy installer](easy/README.md) images contain the earlier portable desktop `2.6-8~dev5`. The updated H3 launcher targets the Orange Pi build. Both x64 images were installed onto empty 20 GiB virtual drives under BIOS in QEMU and booted into a desktop. The VM512 r2 image needs a working internet connection for Debian packages. The larger offline ISO was tested with 2 GiB RAM. Both are installers. Back up files before partitioning. Physical laptop, UEFI and Secure Boot compatibility are unconfirmed.
