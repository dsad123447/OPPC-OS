<p align="center"><img src="oppc.svg" width="76" alt="OPPC"></p>

# OPPC OS v0.2.7 Alpha

**HF1 · 14.12.2026**  
RU — Только полный установщик microSD. Ожидание HDMI, ограниченные повторы LightDM и резервный вход GTK без ускорения при повторном запуске службы. Загрузка рабочего стола не ждёт DHCP. Сборка без тестирования. Запись стирает карту.  
EN — Full microSD installer only. HDMI readiness, bounded LightDM retries with a software graphics and GTK fallback, no DHCP wait. Untested build. Flashing erases the card.  
中文 — 仅完整安装程序。等待 HDMI 就绪，限制 LightDM 重试次数，重试时使用软件图形和 GTK 登录，启动无需等待 DHCP。未经测试，写入将清空存储卡。

**Orange Pi PC v1.3 · Allwinner H3 · armhf**  
Debian 13 / Armbian · Openbox · GTK 3 · Python 3

**[Поддержать OPPC · Support OPPC · 支持 OPPC](https://www.donationalerts.com/r/fredich_zar)**<br>DonationAlerts · fredich_zar

[Русский](#русский) · [English](#english) · [简体中文](#简体中文)

### [Скачать установщик для microSD · Download the SD installer · 下载完整安装程序](https://github.com/dsad123447/OPPC-OS/releases/download/v0.2.7-alpha/OPPC-OS-v0.2.7-Alpha-OrangePi-PC.exe)

[USB updater](https://github.com/dsad123447/OPPC-OS/releases/download/v0.2.7-alpha/OPPC-OS-v0.2.7-Alpha-USB.exe) · [Desktop DEB](https://github.com/dsad123447/OPPC-OS/releases/download/v0.2.7-alpha/OPPC-OS-v0.2.7-Alpha-Update.deb) · [Source and tests](https://github.com/dsad123447/OPPC-OS/releases/download/v0.2.7-alpha/OPPC-OS-v0.2.7-Alpha-Source.zip) · [SHA-256](https://github.com/dsad123447/OPPC-OS/releases/download/v0.2.7-alpha/OPPC-OS-v0.2.7-Alpha-SHA256SUMS.txt) · [Packages](https://github.com/dsad123447/OPPC-OS/releases/download/v0.2.7-alpha/OPPC-OS-v0.2.7-Alpha-Packages.csv) · [Startup sound](./orbit.wav)

> **Alpha · lad-desktop 2.6-3** · The full installer targets Orange Pi PC v1.3 with Allwinner H3. A clean installation erases the selected card. Screenshots are from virtual tests. Physical board validation is in progress.

![Проводник](screenshots/OPPC-OS-v0.2.7-Alpha-files.png)

![OPPC region and time setup](screenshots/OPPC-OS-v0.2.7-Alpha-region.png)

| First start · Первый запуск | 简体中文 · Chinese |
| --- | --- |
| ![English setup](screenshots/OPPC-OS-v0.2.7-Alpha-en.png) | ![中文设置](screenshots/OPPC-OS-v0.2.7-Alpha-zh.png) |
| **Локальный профиль · Account** | **Mouse test · 鼠标测试** |
| ![Профиль](screenshots/OPPC-OS-v0.2.7-Alpha-account.png) | ![Mouse input test](screenshots/OPPC-OS-v0.2.7-Alpha-input.png) |
| **Часы · Lock screen** | **Вход · 登录** |
| ![Lock screen](screenshots/OPPC-OS-v0.2.7-Alpha-clock.png) | ![Local sign-in](screenshots/OPPC-OS-v0.2.7-Alpha-login.png) |
| **Проводник · Files** | **文件管理器** |
| ![Files](screenshots/OPPC-OS-v0.2.7-Alpha-files-en.png) | ![文件管理器](screenshots/OPPC-OS-v0.2.7-Alpha-files-zh.png) |

*На снимках Проводника используются тестовые тома. Drive capacities are simulated. 截图使用模拟磁盘。*

## Русский

**Первая установка**  
Загрузите полный EXE для Windows x64 и проверьте SHA-256. Подключите microSD через кардридер. Выберите «Чистая установка на microSD…», сохраните копию карты и проверьте модель и объём. **Запись сотрёт карту.** Дождитесь проверки, затем вставьте карту в отключённую плату и подайте питание.

**Регион и время**  
На втором шаге выберите страну и часовой пояс. Часы показывают местное время с секундами. Интернет нужен для сверки минут и даты. Без сети можно продолжить установку. После обновления щёлкните правой кнопкой по часам или откройте **Win+I → Система → Регион и время → Применить и синхронизировать**. Если панель осталась в старом поясе, войдите заново.

**Проводник и диски**

Нажмите **Win+E** и откройте папку одним щелчком. Правая кнопка показывает действия. Звезда добавляет папку в избранное. **Ctrl+T** открывает вкладку, **Ctrl+L** переводит курсор в адрес, **Ctrl+F** фильтрует текущую папку. Копируйте и переносите файлы между вкладками одного окна. В разделе «Диски» доступны свободное место и отключение поддерживаемых томов. Перед отключением закройте файлы. [Подробная инструкция](Guide.txt)

**Требования**  
Плата с 1 ГБ ОЗУ, монитор HDMI, USB-клавиатура и мышь. Рекомендуем microSD от 16 ГБ. Для обновления нужны OPPC 2.4–2.6 Preview, пароль администратора и интернет для зависимостей. Для переноса через EXE нужны Windows x64 с .NET Framework 4.x и флешка.

1. Сохраните важные файлы. Скачайте EXE, сверьте SHA-256 и выберите «Сохранить обновление на флешку…». Можно сразу скачать DEB на плату.
2. Откройте **Win+I → Обновления → Центр обновлений → Проверить обновления системы**. Нажмите «Выбрать обновление OPPC…», укажите DEB и проверьте сумму. Подтвердите установку и перезагрузитесь.
3. Перейдите в **Оформление → Язык всей системы** и войдите заново. Личные файлы сохраняют названия. Перевод сторонних программ зависит от их языковых пакетов.

В мастере нажмите **F2** для теста обеих кнопок, **F5** для возврата курсора в центр, **Esc** для выхода из теста. **1–3** меняют язык, **Tab** перемещает фокус. При быстром входе сохраните пароль администратора для обновлений. Если войти в профиль невозможно, пакет сам по себе не восстановит доступ.

## English

**First installation**  
Download the full Windows x64 EXE and check its SHA-256. Insert a microSD card in a reader, select **Clean installation on microSD**, save a backup and verify the model and capacity. **Writing erases the selected card.** Wait for readback verification. Insert the card into the powered-off board and connect power.

**Region and time**  
Choose the country and time zone on step two. Check the local clock including seconds. Setup works offline. Connect to the internet to correct the minutes and date. After upgrading, right-click the clock or use **Win+I → System → Region and time → Apply and sync now**. Sign in again if the panel still shows the old time zone.

**Files and drives**

Press **Win+E**. Click once to open an item or right-click for actions. Star a folder to pin it. **Ctrl+T** opens a tab, **Ctrl+L** focuses the address and **Ctrl+F** filters the current folder. Copy and move files between tabs in the same window. Drives shows free space. Close open files before unmounting supported volumes.

**Requirements**  
Target board with 1 GB RAM, HDMI display, USB keyboard and mouse. A 16 GB or larger microSD card is recommended. Use an existing OPPC 2.4–2.6 Preview installation, an administrator password and internet access for dependencies. The optional USB updater needs Windows x64, .NET Framework 4.x and a USB drive.

1. Back up important files. Check SHA-256 before running the EXE. Select **Save desktop update to USB** or download the DEB directly on the board.
2. Go to **Win+I → Updates → Update Center → Check system updates**. Select **Choose OPPC update**, verify the DEB checksum, confirm installation and restart.
3. Choose **Appearance → System language** and sign in again. Personal files keep their names. Third-party translations depend on installed language packs.

During setup press **F2** to test both mouse buttons, **F5** to center the pointer and **Esc** to return. Use **1–3** for the language and **Tab** to move between controls. Keep an administrator password for updates even with quick sign-in. This package cannot recover a locked account.

## 简体中文

**首次安装**  
下载 Windows x64 完整安装程序，核对 SHA-256。将 microSD 卡插入读卡器，选择「全新安装到 microSD」，备份并核对型号和容量。**写入操作会清空所选存储卡。** 验证完成后，将卡插入已断电的开发板，再接通电源。

**地区和时间**  
在第二步选择国家或地区和时区，确认显示的当地时间。可以离线完成设置，联网后将自动校准分钟和日期。升级后请右键单击时钟，或打开 **Win+I → 系统 → 地区和时间 → 应用并立即同步**。如果面板仍显示原来的时间，请重新登录。

**文件管理器与磁盘**

按 **Win+E** 打开文件管理器。单击打开文件，右键显示操作菜单。点击星标收藏文件夹。**Ctrl+T** 打开新标签页，**Ctrl+L** 定位地址栏，**Ctrl+F** 筛选当前文件夹。支持在同一窗口的标签页之间复制和移动文件。「磁盘」显示可用空间。卸载支持的卷之前，请先关闭文件。

**系统要求**  
目标开发板配备 1 GB 内存，需要 HDMI 显示器、USB 键盘和鼠标。建议使用至少 16 GB 的 microSD 卡。更新需要已安装的 OPPC 2.4–2.6 Preview、管理员密码和网络连接。可选的 U 盘更新工具需要 Windows x64、.NET Framework 4.x 和 U 盘。

1. 备份重要文件，核对 SHA-256。运行 EXE，选择「将更新保存至 U 盘」，也可以在开发板上直接下载 DEB。
2. 打开 **Win+I → 更新 → 更新中心 → 检查系统更新**。点击「选择 OPPC 更新包」，核对文件校验值，确认安装并重启。
3. 在 **外观 → 系统语言** 中选择语言并重新登录。个人文件不会被重命名。第三方应用的翻译取决于语言包。

首次设置时按 **F2** 测试鼠标左右键，按 **F5** 将指针移回中央，按 **Esc** 返回。用 **1–3** 选择语言，用 **Tab** 切换焦点。即使使用免密登录，也建议保留管理员密码以便更新。此软件包无法恢复被锁定的账户。

## Verify · Проверка · 校验

~~~powershell
Get-FileHash .\OPPC-OS-v0.2.7-Alpha-OrangePi-PC.exe -Algorithm SHA256
~~~

~~~sh
sha256sum OPPC-OS-v0.2.7-Alpha-Update.deb
dpkg-query -W lad-desktop
~~~

Expected Debian package version **2.6-3**. The public version is **v0.2.7 Alpha**. Debian keeps the existing upgrade order from 2.6-1. The full installer embeds the image and DEB. The smaller USB edition only extracts the update package. [Image provenance and third-party components](COMPONENTS.md).

## Tests and feedback

[Build instructions](BUILD.md) · [Desktop](source/desktop) · [Windows installer](sd-installer) · [v0.2.6 Alpha · legacy 2.6 Preview](https://github.com/dsad123447/OPPC-OS/releases/tag/v2.6-preview)

Run from the extracted source archive with Python 3.11.

~~~sh
python3 source/build/package.py OPPC-OS-v0.2.7-Alpha-Update.deb
python3 lab/desktop-test.py
python3 lab/explorer-test.py
python3 lab/locale-test.py source/desktop/usr
~~~

To compare responsiveness, record idle memory after two minutes and dropped frames for the same local clip at the same resolution. Include the board model, version, resolution and steps to reproduce in [Issues](https://github.com/dsad123447/OPPC-OS/issues). Never include passwords or pairing keys.

**Privacy** · LAN reporting is off by default. If enabled, a successful check sends a daily random profile code to the paired server, which also sees the source IP.  
**Конфиденциальность** · Отправка статистики выключена. При согласии домашний сервер получает случайный код профиля на сутки и видит IP.  
**隐私** · 默认关闭活动统计。启用后，已配对的服务器会收到每天随机生成的用户标识，并能看到来源 IP。
