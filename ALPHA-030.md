# OPPC OS v0.3.0 Alpha 1 · Orange Pi PC v1.3 · armhf

**RU** Обновление рабочего стола для 0.2.9 Dev 3. В Центре обновлений включите предварительные выпуски, проверьте GitHub и перезагрузите плату после установки. Для обновления без сети распакуйте Offline.zip на плате и выполните `sh Install.sh` из этой папки. Для одной проверки используйте `sh Install.sh --verify`. Сохраните резервную копию карты. Для новой microSD сначала нужен [установщик Dev 3](https://github.com/dsad123447/OPPC-OS/releases/tag/v0.2.9-dev3).

- Ускорены поиск в меню и заполнение списка файлов. Проводник сохраняет выделение при смене вида, обрабатывает Ctrl+A в русской раскладке и открывает путь к файлу из адресной строки.
- Исправлены обновление меню после установки программ, закрытие диспетчера задач, повторные имена ярлыков, выбор языка, часовые пояса и отображение установленной версии в магазине.
- По идее GLOR добавлены фоновая очередь Rust и видимый результат проверки SHA-256. Для проверки вручную положите оригинальный DEB и подписанный OPPC-armhf.json из одного выпуска в отдельную папку. Несовпадение или неверная подпись блокируют продолжение. Без эталона выводится предупреждение. Это не проверка на вирусы.
- Автоматическая проверка действует для новых обычных файлов .deb и .DEB до 2 ГиБ в стандартной папке загрузок при активном сеансе. Скрытые файлы пропускаются. Результат перепроверяется при открытии. Поддержка эталонов APT пока не добавлена.
- Тесты выполнены в QEMU. Установка и загрузка на физической плате ещё не проверены. Штатное ядро сохраняется.

**EN** Desktop update for 0.2.9 Dev 3. Enable prereleases in Update Center and check GitHub, or extract Offline.zip and run `sh Install.sh` on the board. Reboot after installation. Faster menu filtering and file lists, selection fixes and local Rust download checks. Keep the original DEB and signed OPPC-armhf.json together. An unknown checksum is not a successful verification. QEMU tested only. No kernel changes in the package.

**中文** 适用于 0.2.9 Dev 3 的桌面更新。在更新中心启用预发布版本并检查 GitHub，或在开发板上解压 Offline.zip 后运行 `sh Install.sh`。安装完成后重启。优化菜单搜索和文件列表，修复选择问题，新增 Rust 下载校验队列。请将原始 DEB 和已签名的 OPPC-armhf.json 放在同一文件夹。没有可信校验和时无法确认文件来源。仅在 QEMU 中测试，未替换内核。

## Benchmarks

QEMU x86-64, 2 vCPU, 1 GiB, Xvfb. Medians of two runs per build under background load, compared with Dev 3. CPU time for scripted actions does not measure click latency or FPS. The hardware, filesystem and kernel differ from the H3.

| Test | Dev 3 | Alpha 1 |
|---|---:|---:|
| Six menu searches, 40 apps | 1988.6 ms | 53.45 ms |
| Insert 1000 rows and filter four times | 1893.1 ms | 819.75 ms |
| Process refresh test | 683.75 ms | 648.05 ms |
| Directory scan, elapsed time | 34.85 ms | 35.65 ms |
| Peak benchmark RSS | 119828 KiB | 119666 KiB |
| Callbacks for 20 disk events | 20 | 1 |

[Raw results](lab/alpha-030.json) · [Test instructions](lab/PERFORMANCE.md) · [Kernel experiment](lab/kernel/README.md)

ARM queue tested in qemu-arm with a notification capture stub. GTK checks exercised three languages, valid and corrupted packages, missing and malformed manifests, partial downloads and a change during hashing. The offline installer was run in verification mode using the Dev 3 public key. The 10% Rust target, BORE, physical boot, idle RAM, browser/video and comparison against stock Armbian remain open.

Build from a checkout with a separate `before/` export of Dev 3 and the original Dev 3 armhf package as `dev3.deb` in the working directory. Use Debian 13, rustc 1.85.1 with the armv7-unknown-linux-gnueabihf standard library, arm-linux-gnueabihf-gcc and dpkg-deb. Run `sh lab/build-030.sh`. Set RUST_SYSROOT if the Rust target library uses a separate sysroot.
