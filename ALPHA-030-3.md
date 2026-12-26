# OPPC OS v0.3.0 Alpha 3 · Orange Pi PC v1.3 (H3, armhf)

### Русский
**Для новой карты достаточно одного файла. Ставить 0.2.9 не нужно.** Скачайте `OrangePi-PC.exe` для Windows x64 или полностью распакуйте архив для Linux или macOS и запустите в терминале `bash Install.sh` или `bash Install.command`. Выберите запись образа, сверьте карту по размеру и дождитесь проверки. **Запись стирает карту.** Вставьте её в выключенную Orange Pi PC и включите питание. Рекомендуется microSD от 16 ГБ.

Для сохранения профиля 0.2.9 Dev 3 или 0.3.0 Alpha 1–2 сделайте резервную копию. Откройте **Параметры → Обновления**, разрешите предварительные выпуски, проверьте GitHub и перезагрузитесь после установки. Если не работает терминал, распакуйте папку OPPC из Offline.zip в домашнюю папку, нажмите Win + R и введите `sh -c 'python3 -I ~/OPPC/Install.py'`. Для установки зависимостей может понадобиться интернет. Маленький USB.exe только сохраняет DEB.

В образ уже включён терминал VTE. В Проводнике чтение каталогов перенесено на Rust с резервным вариантом на Python. OPPC Bridge получил экспериментальный интерпретатор ARM64 для нескольких небольших программ. Steam и полноценные ARM64-приложения пока не поддерживаются.

### English
Flash directly with the Windows x64 OrangePi-PC.exe or the extracted Linux or macOS ZIP. Run `bash Install.sh` or `bash Install.command` respectively. **Flashing erases the selected card.** No previous version is required. To keep your profile on Dev 3 or Alpha 1–2, back up your data and enable prereleases in Settings → Updates, check GitHub, install and reboot. USB.exe only exports the DEB. Offline.zip includes a graphical installer and signed metadata. Dependencies may require internet.

The image includes VTE. Files now scans folders in Rust with a Python fallback. The experimental AArch64 interpreter supports small demos only.

### 简体中文
新卡可用 Windows x64 完整版 OrangePi-PC.exe 直接写入，无须先安装 0.2.9。Linux 和 macOS 请完整解压并分别执行 `bash Install.sh` 或 `bash Install.command`。**写入会清空所选存储卡。** 已使用 Dev 3 或 Alpha 1–2 的用户请先备份，在设置的更新中心开启预发布版本，检查 GitHub，安装后重启。USB.exe 仅导出 DEB。离线包内含图形安装程序和已签名的元数据，安装依赖可能需要联网。

镜像已包含 VTE 终端。文件管理器使用 Rust 读取目录，并保留 Python 备用方案。实验性 ARM64 解释器仅支持小型示例。

### Verification
QEMU and GTK tests only. No physical H3 boot or macOS hardware test for this release. On 1,500 entries, median process CPU time across six trials was about 122 ms for Python and 96 ms with Rust in the test VM. These are not board timings. The signed release manifest covers the armhf DEB. Compare installer downloads against SHA256SUMS.

[Tests and demo sources](https://github.com/dsad123447/OPPC-OS/tree/v0.3.0-alpha3/lab) · [Image components](https://github.com/dsad123447/OPPC-OS/blob/v0.3.0-alpha3/COMPONENTS.md)
