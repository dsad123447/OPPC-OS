<p align="center"><img src="oppc.svg" width="76" alt="OPPC"></p>

# OPPC OS 0.3.2 Dev 5

**Orange Pi PC v1.3 · Allwinner H3 · armhf** · Debian 13 / Armbian · Openbox · GTK 3 · Python · Rust

**[Скачать 0.3.2 · Download · 下载 DEB][deb]** · [Подпись · Signature · 签名][manifest] · [GitHub Release][release] · [SHA-256][sha]

**[Windows x64][win] · [Linux][linux] · [macOS][mac]** · [Контрольные суммы · Checksums · 校验和][sums]

### Meridian · Dev 5

**RU** Перемещайте виджеты и меняйте их форму. В меню откройте **Freedoom · OPPC H3**. Начните с «800×600 · Прямой вывод». Если игра тормозит, выберите «Быстрый режим». Картинка станет менее детальной, размер окна сохранится. [Что проверяли](platforms/DEV5-QA.md).

**EN** Move and reshape desktop widgets. Open **Freedoom · OPPC H3** and select 800×600 Direct. Fast mode doubles a 400×300 frame to the same window size. [Test results](platforms/DEV5-QA.md).

**中文** 可移动桌面小组件并调整形状。打开 **Freedoom · OPPC H3** 选择 800×600 直接输出。快速模式将 400×300 放大两倍，窗口大小不变。[测试结果](platforms/DEV5-QA.md)。

**PC x64 · ISO** · [VM512 r2 · Internet](https://github.com/dsad123447/OPPC-OS/releases/download/v0.3.2-dev5-orangepi/OPPC-v0.3.2-Dev5-x64-VM512-r2.iso) · [Offline · 2 GiB RAM](https://github.com/dsad123447/OPPC-OS/releases/download/v0.3.2-dev5-orangepi/OPPC-v0.3.2-Dev5-x64-offline.iso) · [SHA-256](https://github.com/dsad123447/OPPC-OS/releases/download/v0.3.2-dev5-orangepi/OPPC-v0.3.2-Dev5-x64-SHA256SUMS.txt) · [Build](platforms/easy/README.md)

Для ПК с x86-64. Перед разметкой диска сделайте резервную копию. · PC installers can erase the selected disk. Back up your files. · 仅适用于 x86-64 电脑，安装前请备份数据。

### Обновление с 0.3.0 Alpha 6 · Update from Alpha 6 · 从 Alpha 6 升级

**RU** Откройте **Параметры → Обновления**. Включите **«Включать предварительные выпуски»** и нажмите **«Проверить обновления на GitHub» → «Скачать и установить»**. Перезагрузите плату. С 0.3.0 Alpha 6 можно сразу перейти на 0.3.2 Dev 5, сохранив карту и ядро.

**EN** Open **Settings → Updates**, enable **Include prereleases**, then select **Check GitHub for updates → Download and install**. Restart the board. Upgrade directly from Alpha 6 without reflashing the card or replacing the kernel.

**中文** 打开**设置 → 更新**，勾选**包含预发布版本**，点击**检查 GitHub 更新 → 下载并安装**，完成后重启。可从 Alpha 6 直接升级，无需重刷存储卡，内核保持不变。

| Сценарий · Task · 测试 | 0.3.1 Dev 2 | 0.3.2 Dev 1 |
| --- | ---: | ---: |
| Поиск в «Пуске» · Start search · 开始菜单搜索 | 50.7 ms | 34.1 ms |
| 1000 файлов и 4 фильтра · 1000 files and 4 filters · 1000 个文件和 4 次筛选 | 809.0 ms | 536.5 ms |

Медиана времени ЦП в Debian amd64 под QEMU. Проверка на плате ещё предстоит. · Median CPU time in QEMU, hardware tests pending. · QEMU 中的 CPU 时间中位数，实机测试尚未完成。

[Отчёт · Test results · 测试报告](platforms/DEV032-QA.md) · [Исходники рабочего стола · Desktop source · 桌面源码](https://github.com/dsad123447/OPPC-OS/releases/download/v0.3.2-dev5-orangepi/OPPC-v0.3.2-Dev5-Source.zip) · [План · Roadmap · 开发计划](ROADMAP.md)

[deb]: https://github.com/dsad123447/OPPC-OS/releases/download/v0.3.2-dev5-orangepi/OPPC-v0.3.2-Dev5-armhf.deb
[manifest]: https://github.com/dsad123447/OPPC-OS/releases/download/v0.3.2-dev5-orangepi/OPPC-armhf.json
[release]: https://github.com/dsad123447/OPPC-OS/releases/tag/v0.3.2-dev5-orangepi
[sha]: https://github.com/dsad123447/OPPC-OS/releases/download/v0.3.2-dev5-orangepi/SHA256-OrangePi.txt

**[Telegram · @oppc_os](https://t.me/oppc_os)** — новости, обои и эксперименты · News, wallpapers and experiments · 动态、壁纸与实验

**[Обои · Wallpapers · 壁纸](wallpapers/)** · [Орби / Orbi](wallpapers/Orbi.png) · [1080p](wallpapers/live/Orbi-1080p.mp4) · [720p Lite](wallpapers/live/Orbi-720p-Lite.mp4)

**[Поддержать OPPC · Support OPPC · 支持 OPPC](https://www.donationalerts.com/r/fredich_zar)**<br>DonationAlerts · fredich_zar

[Русский](#русский) · [English](#english) · [简体中文](#简体中文)

## Чистая установка · First install · 全新安装

**0.3.2 Dev 5** · Полные установщики для новой карты · Full SD card installers · 完整安装程序

Запись сотрёт выбранную карту. Сохраните резервную копию. Для обновления уже установленной Alpha 6 используйте Центр обновлений выше.

Writing an image erases the selected card. Back it up first. On Alpha 6, use Update Center above.

写入镜像会清空所选存储卡，请先备份。已安装 Alpha 6 的用户请使用上方的更新中心。

| Windows x64 | Linux | macOS 12+ · experimental |
| --- | --- | --- |
| [EXE][win] | [ZIP · Install.sh][linux] | [ZIP · Install.command][mac] |

Все три установщика создают карту для Orange Pi PC. Для Linux и macOS полностью распакуйте ZIP и запустите скрипт в терминале. / All three installers write an Orange Pi PC card. Extract the entire ZIP before running the script. / 三个平台的安装程序均用于制作 Orange Pi PC 启动卡，请完整解压 ZIP 后在终端中运行脚本。

[win]: https://github.com/dsad123447/OPPC-OS/releases/download/v0.3.2-dev5-orangepi/OPPC-v0.3.2-Dev5-OrangePi-PC.exe
[linux]: https://github.com/dsad123447/OPPC-OS/releases/download/v0.3.2-dev5-orangepi/OPPC-v0.3.2-Dev5-Linux.zip
[mac]: https://github.com/dsad123447/OPPC-OS/releases/download/v0.3.2-dev5-orangepi/OPPC-v0.3.2-Dev5-macOS.zip
[sums]: https://github.com/dsad123447/OPPC-OS/releases/download/v0.3.2-dev5-orangepi/OPPC-v0.3.2-Dev5-SHA256SUMS.txt

[Windows · USB.exe](https://github.com/dsad123447/OPPC-OS/releases/download/v0.3.2-dev5-orangepi/OPPC-v0.3.2-Dev5-USB.exe) · Перенести DEB и подпись на флешку без записи образа · Export the DEB and signature to a USB drive · 将 DEB 和签名复制到 U 盘

[SHA-256][sums] · [Список пакетов · Package inventory · 软件包清单](OPPC-v0.3.2-Dev5-Packages.csv)

<details>
<summary>Архив 0.3.0 · Earlier releases · 历史版本</summary>

[Alpha 6](https://github.com/dsad123447/OPPC-OS/releases/tag/v0.3.0-alpha6) · [Alpha 6 guide](ALPHA-030-6.md) · [Alpha 3 guide](ALPHA-030-3.md) · [Терминал · Terminal · 终端](ALPHA-030-2.md)

## OPPC OS v0.3.0 Alpha 3 · Orange Pi PC v1.3 · armhf

**[Обновление / Update / 更新包 · DEB](https://github.com/dsad123447/OPPC-OS/releases/download/v0.3.0-alpha3/OPPC-v0.3.0-Alpha3-armhf.deb)** · [USB export](https://github.com/dsad123447/OPPC-OS/releases/download/v0.3.0-alpha3/OPPC-v0.3.0-Alpha3-USB.exe) · [SHA-256](https://github.com/dsad123447/OPPC-OS/releases/download/v0.3.0-alpha3/OPPC-v0.3.0-Alpha3-SHA256SUMS.txt)

**Alpha** · Verified package installation and filesystem in QEMU. No physical board or Mac test for this release. [Rust demos](lab/A64.md) · [Results](ALPHA-030-3.md)

[Guide / Инструкция](https://github.com/dsad123447/OPPC-OS/blob/v0.3.0-alpha3/ALPHA-030-3.md) · [Sources](https://github.com/dsad123447/OPPC-OS/releases/download/v0.3.0-alpha3/OPPC-v0.3.0-Alpha3-Sources.zip) · [Inventory](https://github.com/dsad123447/OPPC-OS/releases/download/v0.3.0-alpha3/OPPC-v0.3.0-Alpha3-Packages.csv) · [Components](https://github.com/dsad123447/OPPC-OS/blob/v0.3.0-alpha3/COMPONENTS.md) · [0.2.8](https://github.com/dsad123447/OPPC-OS/releases/tag/v0.2.8-preview)

</details>

| Центр обновлений · Update Center | 商店 · Store (Dev 2 preview) |
| --- | --- |
| ![GitHub updates](screenshots/updates-ru.png) | ![Testing catalog](screenshots/store-ru.png) |

[English UI](screenshots/updates-en.png) · [简体中文](screenshots/updates-zh.png) · [GPIO · GLOR](PREVIEW-028.md)

### Рабочий стол · Desktop · 桌面 (0.2.7)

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
Плата с 1 ГБ ОЗУ, монитор HDMI, USB-клавиатура и мышь. Рекомендуем microSD от 16 ГБ. Для установки обновления нужны права администратора и интернет для зависимостей.

1. Сохраните важные файлы. На Alpha 6 используйте проверку обновлений на GitHub.
2. Для ручной установки сохраните [пакет][deb] и [подписанный файл OPPC-armhf.json][manifest] в одну папку. Нажмите **«Выбрать обновление OPPC…»**, выберите DEB и после установки перезагрузите плату.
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
Use a board with 1 GB RAM, HDMI display, USB keyboard and mouse. A 16 GB or larger card is recommended. Updates require administrator privileges and internet access for dependencies.

1. Back up your files. On Alpha 6, check for updates on GitHub in Update Center.
2. For a manual update, save the [DEB][deb] and [signed OPPC-armhf.json][manifest] in one folder. Select **Choose OPPC update…**, pick the DEB and restart after installation.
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
开发板需配备 1 GB 内存、HDMI 显示器、USB 键盘和鼠标。建议使用至少 16 GB 的 microSD 卡。更新需要管理员权限和网络连接以安装依赖。

1. 备份重要文件。Alpha 6 用户可以在更新中心检查 GitHub 更新。
2. 手动升级时，将 [DEB][deb] 和[签名文件 OPPC-armhf.json][manifest] 保存在同一目录。点击**选择 OPPC 更新包**，选中 DEB，安装完成后重启。
3. 在 **外观 → 系统语言** 中选择语言并重新登录。个人文件不会被重命名。第三方应用的翻译取决于语言包。

首次设置时按 **F2** 测试鼠标左右键，按 **F5** 将指针移回中央，按 **Esc** 返回。用 **1–3** 选择语言，用 **Tab** 切换焦点。即使使用免密登录，也建议保留管理员密码以便更新。此软件包无法恢复被锁定的账户。

## Проверка · Verify · 校验

~~~sh
sha256sum OPPC-v0.3.2-Dev5-armhf.deb
dpkg-query -W lad-desktop
~~~

[SHA256-OrangePi.txt][sha] · **lad-desktop `2.6-8~dev5.1`** · OPPC OS 0.3.2 Dev 5

The signed manifest binds the version, release tag, architecture, package size and SHA-256. All three full installers include OPPC OS 0.3.2 Dev 5. Compare your installer with the [SHA-256 list][sums] using `Get-FileHash` on Windows, `sha256sum` on Linux or `shasum -a 256` on macOS. The manifest authenticates the DEB only. [Image provenance and third-party components](COMPONENTS.md).

## Благодарности · Acknowledgements · 致谢

Спасибо **GLOR** за идею графической утилиты GPIO, предложение показывать результат проверки контрольных сумм и идею [сравнить BORE со штатным планировщиком](ROADMAP.md#bore) на Orange Pi PC.

Thanks to **GLOR** for suggesting a GPIO control panel, visible checksum verification results, and a [comparison of BORE with the default scheduler](ROADMAP.md#bore) on Orange Pi PC.

感谢 **GLOR** 建议开发 GPIO 图形控制面板、显示校验和验证结果，并在 Orange Pi PC 上[对比 BORE 与默认调度器](ROADMAP.md#bore)。

## Tests and feedback

[Build instructions](BUILD.md) · [Desktop](source/desktop) · [Windows installer](sd-installer) · [v0.2.6 Alpha · legacy 2.6 Preview](https://github.com/dsad123447/OPPC-OS/releases/tag/v2.6-preview)

Build the current desktop using [platform builds](platforms/README.md). Run the offline regression tests with `python3 -B lab/check-dev2.py`. The [Rust and ARM notes](DEV-029.md) cover the earlier base build.

To compare responsiveness, record idle memory after two minutes and dropped frames for the same local clip at the same resolution. Include the board model, version, resolution and steps to reproduce in [Issues](https://github.com/dsad123447/OPPC-OS/issues). Never include passwords or pairing keys.

**Privacy** · LAN reporting is off by default. If enabled, a successful check sends a daily random profile code to the paired server, which also sees the source IP.  
**Конфиденциальность** · Отправка статистики выключена. При согласии домашний сервер получает случайный код профиля на сутки и видит IP.  
**隐私** · 默认关闭活动统计。启用后，已配对的服务器会收到每天随机生成的用户标识，并能看到来源 IP。
