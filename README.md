<p align="center"><img src="oppc.svg" width="76" alt="OPPC"></p>

# OPPC OS 2.5 Preview

**Orange Pi PC v1.3 · Allwinner H3 · armhf**  
Debian 13 / Armbian · Openbox · GTK 3 · Python 3

**[Поддержать OPPC · Support OPPC · 支持 OPPC](https://www.donationalerts.com/r/fredich_zar)**<br>DonationAlerts · fredich_zar

[Русский](#русский) · [English](#english) · [简体中文](#简体中文)

[Windows USB updater](https://github.com/dsad123447/OPPC-OS/raw/refs/heads/main/downloads/OPPC-2.5-USB.exe) · [Desktop package](https://github.com/dsad123447/OPPC-OS/raw/refs/heads/main/downloads/OPPC-Update-2.5.deb) · [Source and tests](https://github.com/dsad123447/OPPC-OS/raw/refs/heads/main/downloads/OPPC-2.5-Source.zip) · [SHA-256](https://github.com/dsad123447/OPPC-OS/raw/refs/heads/main/downloads/SHA256SUMS-2.5.txt) · [Startup sound](./orbit.wav)

> **2.5-2** · Update an existing OPPC installation. The USB updater exports a package. No bootable SD image is included here. Screenshots are from virtual tests. Physical board validation is still in progress.

| First start · Первый запуск | 简体中文 · Chinese |
| --- | --- |
| ![English setup](screenshots/oppc25-en.png) | ![中文设置](screenshots/oppc25-zh.png) |
| **Локальный профиль · Account** | **Mouse test · 鼠标测试** |
| ![Профиль](screenshots/oppc25-account.png) | ![Mouse input test](screenshots/oppc25-input.png) |
| **Часы · Lock screen** | **Вход · 登录** |
| ![Lock screen](screenshots/oppc25-clock.png) | ![Local sign-in](screenshots/oppc25-login.png) |
| **Хранилище · Drives** | **Приветствие · Welcome** |
| ![Drives](screenshots/oppc25-drives.png) | ![Первый запуск](screenshots/oppc25-welcome.png) |
| **File actions · Правая кнопка** | **Settings · 系统设置** |
| ![Right click](screenshots/oppc25-item.png) | ![Settings](screenshots/oppc25-opened.png) |

Known issue in the virtual session — PCManFM may show generic icons for .oppc shortcuts. Opening Settings with one click and using the context menu were verified.

## Русский

OPPC — лёгкий рабочий стол для Orange Pi PC. В версии 2.5 можно выбрать язык всей системы, проверить мышь до создания профиля и перенести обновление с Windows через флешку. Добавлены значки программ, команды для файлов и просмотр разделов ext4, NTFS, exFAT и FAT32.

**Требования**  
Плата с 1 ГБ ОЗУ, монитор HDMI, USB-клавиатура и мышь. Рекомендуем microSD от 16 ГБ. Для обновления нужны OPPC 2.4, пароль администратора и интернет для зависимостей. Для переноса через EXE нужны Windows x64 с .NET Framework 4.x и флешка.

1. Сохраните важные файлы. Скачайте EXE, сверьте SHA-256 и выберите «Сохранить обновление на флешку…». Можно сразу скачать DEB на плату.
2. Откройте **Win+I → Обновления → Центр обновлений → Проверить обновления системы**. Нажмите «Выбрать обновление OPPC…», укажите DEB и проверьте сумму. Подтвердите установку и перезагрузитесь.
3. Перейдите в **Оформление → Язык всей системы** и войдите заново. Личные файлы сохраняют названия. Перевод сторонних программ зависит от их языковых пакетов.

В мастере нажмите **F2** для теста обеих кнопок, **F5** для возврата курсора в центр, **Esc** для выхода из теста. **1–3** меняют язык, **Tab** перемещает фокус. При быстром входе сохраните пароль администратора для обновлений. Если войти в профиль невозможно, пакет сам по себе не восстановит доступ.

## English

OPPC is a lightweight Linux desktop for Orange Pi PC. Version 2.5 adds system language selection, a mouse test before account creation, application icons, file actions and a drive viewer for ext4, NTFS, exFAT and FAT32.

**Requirements**  
Target board with 1 GB RAM, HDMI display, USB keyboard and mouse. A 16 GB or larger microSD card is recommended. Use an existing OPPC 2.4 installation, an administrator password and internet access for dependencies. The optional USB updater needs Windows x64, .NET Framework 4.x and a USB drive.

1. Back up important files. Check SHA-256 before running the EXE. Select **Save desktop update to USB** or download the DEB directly on the board.
2. Go to **Win+I → Updates → Update Center → Check system updates**. Select **Choose OPPC update**, verify the DEB checksum, confirm installation and restart.
3. Choose **Appearance → System language** and sign in again. Personal files keep their names. Third-party translations depend on installed language packs.

During setup press **F2** to test both mouse buttons, **F5** to center the pointer and **Esc** to return. Use **1–3** for the language and **Tab** to move between controls. Keep an administrator password for updates even with quick sign-in. This package cannot recover a locked account.

## 简体中文

OPPC 是为 Orange Pi PC 设计的轻量级 Linux 桌面。2.5 版增加了系统语言选择、首次启动鼠标测试、应用图标、文件右键菜单和磁盘查看器，支持 ext4、NTFS、exFAT 和 FAT32。

**系统要求**  
目标开发板配备 1 GB 内存，需要 HDMI 显示器、USB 键盘和鼠标。建议使用至少 16 GB 的 microSD 卡。更新需要已安装的 OPPC 2.4、管理员密码和网络连接。可选的 U 盘更新工具需要 Windows x64、.NET Framework 4.x 和 U 盘。

1. 备份重要文件，核对 SHA-256。运行 EXE，选择「将更新保存至 U 盘」，也可以在开发板上直接下载 DEB。
2. 打开 **Win+I → 更新 → 更新中心 → 检查系统更新**。点击「选择 OPPC 更新包」，核对文件校验值，确认安装并重启。
3. 在 **外观 → 系统语言** 中选择语言并重新登录。个人文件不会被重命名。第三方应用的翻译取决于语言包。

首次设置时按 **F2** 测试鼠标左右键，按 **F5** 将指针移回中央，按 **Esc** 返回。用 **1–3** 选择语言，用 **Tab** 切换焦点。即使使用免密登录，也建议保留管理员密码以便更新。此软件包无法恢复被锁定的账户。

## Verify · Проверка · 校验

~~~powershell
Get-FileHash .\OPPC-2.5-USB.exe -Algorithm SHA256
~~~

~~~sh
sha256sum OPPC-Update-2.5.deb
dpkg-query -W lad-desktop
~~~

Expected version **2.5-2**. Avoid build 2.5-1 due to a PCManFM crash. The full Windows writer requires a separate matching image. Both installer sources are in the archive.

## Tests and feedback

[Build instructions](BUILD.md) · [Desktop](source/desktop) · [Windows installer](sd-installer) · [Previous release](https://github.com/dsad123447/OPPC-OS/releases/tag/v2.4-preview)

Run from the extracted source archive with Python 3.11.

~~~sh
python3 source/build/package.py OPPC-Update-2.5.deb
python3 lab/desktop25-test.py
python3 lab/locale25.py source/desktop/usr
~~~

To compare responsiveness, record idle memory after two minutes and dropped frames for the same local clip at the same resolution. Include the board model, version, resolution and steps to reproduce in [Issues](https://github.com/dsad123447/OPPC-OS/issues). Never include passwords or pairing keys.

**Privacy** · LAN reporting is off by default. If enabled, a successful check sends a daily random profile code to the paired server, which also sees the source IP.  
**Конфиденциальность** · Отправка статистики выключена. При согласии домашний сервер получает случайный код профиля на сутки и видит IP.  
**隐私** · 默认关闭活动统计。启用后，已配对的服务器会收到每天随机生成的用户标识，并能看到来源 IP。
