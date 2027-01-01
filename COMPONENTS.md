# OPPC OS v0.3.2 Dev 5 components

The microSD image targets Orange Pi PC v1.3 (Allwinner H3, armhf). OPPC is an independent desktop distribution. Hardware validation is pending. Keep the original card or a full backup.

* Base image — [Armbian community 26.11.0-trunk.137](https://github.com/armbian/community/releases/tag/26.11.0-trunk.137), file `Armbian_community_26.11.0-trunk.137_Orangepipc_trixie_current_6.18.64_minimal.img.xz`. The base is a community nightly.
* Kernel, bootloader and board support — [Armbian build tree](https://github.com/armbian/build/tree/1ce67c259) identified by the image build metadata. The OPPC v0.3.2 Dev 5 desktop update does not replace the kernel or bootloader. [Linux stable sources](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/tree/?h=v6.18.64).
* Full image — clean OPPC 0.3.0 Alpha 3 base updated to lad-desktop `2.6-8~dev5.1`, oppc-card-grow 0.3.2-1 and Debian VTE 0.80.1-1 (runtime, common files and GTK bindings). The desktop-only package does not bundle VTE.
* Userspace — Debian 13 armhf. [Package and source version inventory](OPPC-v0.3.2-Dev5-Packages.csv) with upstream lookup links. Version references generated from dpkg metadata may point to an unavailable snapshot. Installed license and copyright notices are in `/usr/share/doc/<package>/copyright`. See [Debian sources](https://sources.debian.org/) and [Debian snapshot](https://snapshot.debian.org/).
* OPPC — [desktop and package builder](source), [Windows installer source](sd-installer), [tests](lab), [build notes](BUILD.md). The source ZIP contains OPPC code. Third-party programs retain their own licenses.
* Installers for Windows x64, Linux and macOS write to microSD. See [Unix scripts](unix-installer). Windows and Microsoft accounts are not required on the Orange Pi. The clock uses the system tzdata database and systemd-timesyncd. Connecting a network allows time servers to see the client network address.

## PC x86-64

See [installer build and verification](platforms/easy/README.md), [base image pins](platforms/profiles.json), and [Debian main package records](platforms/easy/catalogs/amd64.gz). The net installer fetches packages at installation time. The offline ISO carries an indexed Debian package set. Installed notices are available under /usr/share/doc.
