# OPPC OS 0.3.2 Dev 5 · Тестовое обновление

В Dev 5 появились виджеты Meridian и профили вывода Freedoom на H3. [Проверки Dev 5](DEV5-QA.md) · [Установочные ISO для x64](easy/README.md).

## Выбор пакета

| Система | Файл |
|---|---|
| Orange Pi PC v1.3, установленная OPPC v0.3.1 Dev 2, Dev 1 или v0.3.0 Alpha 6 | OPPC-v0.3.2-Dev5-armhf.deb |
| Debian x86-64 | OPPC-v0.3.2-Dev5-amd64.deb |
| Debian ARM64 | OPPC-v0.3.2-Dev5-arm64.deb |
| Debian x86 32-bit | OPPC-v0.3.2-Dev5-i386.deb |

[Обновление armhf на GitHub](https://github.com/dsad123447/OPPC-OS/releases/tag/v0.3.2-dev5-orangepi) подписано. На Orange Pi PC сохраните резервную копию карты. В «Параметрах» откройте «Обновления», включите предварительные выпуски, выберите «Проверить обновления на GitHub» и нажмите «Скачать и установить». Пакет имеет версию `2.6-8~dev5.1`. После установки перезагрузите плату. Для ручной установки сохраните DEB и OPPC-armhf.json в одну папку и выберите DEB в Центре обновлений. Автоматический откат не проверялся.

Пакет меняет рабочий стол и приложения. Ядро, загрузчик и разделы карты не затрагиваются. Физическая установка на Orange Pi и обновление рабочей системы требуют отдельной проверки. В Debian сначала проверьте зависимости командой `apt-get -s install ./имя-файла.deb`. Графические испытания проведены в изолированной Debian amd64 через Xvfb. Для Orange Pi PC есть [полные установщики microSD](../README.md) под Windows, Linux и macOS. Для x64 в выпуске есть два установочных ISO. Для i386 и arm64 приведены имена файлов для локальной сборки.

## Быстрые проверки

Из корня исходников запустите «python3 -B lab/check-dev2.py» для 15 изолированных наборов тестов. Требуются Python 3.11+ и sh. В Windows подходит Git for Windows. Для проверки Проводника в одноразовой Debian с GTK, Xvfb, xdotool и D-Bus используйте отдельный домашний каталог.

```sh
HOME=$(mktemp -d) xvfb-run -a -s '-screen 0 1280x720x24' dbus-run-session -- python3 -B lab/files-ui.py --checkout
xvfb-run -a -s '-screen 0 1280x720x24' dbus-run-session -- python3 -B lab/desktop-perf.py . --strict --ui-search
```

## Игры

- Half-Life находится по HL1, Half Life, Half-Life или «Халф Лайф» во вкладках «Все» и «Игры». Для запуска нужен установленный Xash3D с совместимыми игровыми модулями и собственная папка valve с liblist.gam. На x86-64 с установленным Steam есть выбор клиента.
- Mindustry по предложению GLOR. Сначала ищется установленный порт mindustry в /usr/local/bin, /usr/bin или /usr/games. Для amd64 с Java есть выбор официального Mindustry.jar 160.9 и проверка его SHA-256. По списку файлов релиза для armhf и i386 отсутствует Arc, для arm64 нет отдельного SDL Arc. Игра в OPPC не протестирована. Ссылка — https://github.com/Anuken/Mindustry/releases/tag/v160.9
- «Тяжело, но идёт» относится к отзывам об Orange Pi PC. Для SuperTux отмечены тормоза, для Freedoom Phase 1 в 1920 × 1080 — около 3 FPS. Попробуйте 800×600 с прямым выводом в Freedoom · OPPC H3. На другие устройства результаты не переносились.

## Сборка

Из корня репозитория с LF, Python 3.11+ и xorriso. Исходные адреса Debian и точные SHA-256 в profiles.json. При смене зеркала сверяйте образ с опубликованными Debian контрольными суммами. При несовпадении сборка прекращается.

```sh
python3 platforms/build.py amd64 out --iso debian-13.8.0-amd64-netinst.iso
python3 platforms/build.py i386 out --iso debian-12.15.0-i386-netinst.iso
python3 platforms/build.py arm64 out --iso debian-13.8.0-arm64-netinst.iso
```

Без --iso создаётся только DEB. Для armhf скопируйте подписанный пакет OPPC-v0.3.2-Dev1-armhf.deb рядом с только что собранным amd64.deb и выполните в этом каталоге `bash ../platforms/armhf-update.sh`. Требуется dpkg-deb. Пакет сохраняет ARM-компоненты Dev 1. Для сборки с ускоренным запуском задайте OPPC_LAUNCH_ARMHF — путь к собранному из source/rust/launch.rs бинарному файлу для armv7-unknown-linux-gnueabihf с libsystemd.so.0. Иначе используется переносимый вариант. Для проверки интерфейса в изолированной тестовой Debian 13 amd64 с установленным пакетом используйте `xvfb-run -a -s '-screen 0 1280x720x24' dbus-run-session -- python3 platforms/test-store.py`. Профиль платы для проверки подписей имитируется в тесте.

## Лабораторное ядро H3

Подготовьте отдельную копию Linux 6.18.66. SHA-256 архива linux-6.18.66.tar.xz равен ec20b4abccab56c0656ae93aa869d650b3436edb6a88cf557b66fb44911811a9. Понадобятся инструменты сборки ядра, patch, kmod, gcc-arm-linux-gnueabihf, статическая libc для armhf, cpio и QEMU. Команды ниже меняют указанное дерево исходников и создают отдельный каталог результата.

```sh
OPPC_KERNEL=dev032 bash platforms/h3/build.sh /path/to/linux-6.18.66 /tmp/oppc-k3
OPPC_KERNEL=dev032 bash platforms/h3/probe-dev2.sh /tmp/oppc-k3/probe.gz
python3 platforms/h3/test-dev2.py /tmp/oppc-k3 --logs /tmp/oppc-k3/logs
```

Для dev032 подходят исходники Linux 6.18.66 в исходном виде либо с тремя патчами из lab/kernel, применёнными по порядку. Сборщик сверяет SHA-256 файла fair.c. Без OPPC_KERNEL выбирается старая сборка dev1. В загруженном ядре по умолчанию действует stock. Новая логика включается только через oppc_sched=responsive. Подробности в lab/kernel/README.md.

Все 13 запусков QEMU orangepi-pc дошли до тестового /init и завершились выключением. Тест проверяет процессор, таймеры, переключение задач и выбор профиля. Эмулятор не инициализировал Lima и HDMI, включая режим stock. Для реальной платы нужны отдельные испытания. Архив лаборатории не записывайте на microSD. В нём нет загрузчика и установленной системы.
