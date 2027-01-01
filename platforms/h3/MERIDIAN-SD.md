# OPPC Meridian SD · лаборатория Linux 6.18.66 для Orange Pi PC

Профиль рассчитан на локальный корень ext4 на microSD. По умолчанию остаётся прежняя сборка. Сравнение идёт с лабораторным dev032. Рабочая OPPC 0.3.2 Dev 1 использует другое ядро Armbian 6.18.64.

Клиент NFSv3 и NFSv4 и его зависимости собраны в семь модулей. Для сетевых каталогов после загрузки нужен соответствующий каталог модулей. Прямой запуск ядра с корневым разделом NFS исключён. Драйверы Ethernet, карты, USB, ввода, звука, экрана и термодатчика остались в конфигурации. Планировщик dev032 с исходным режимом stock сохранён. Параметры NO_HZ_IDLE и zram с LZ4 уже были доступны в dev032.

Архив предназначен для QEMU. В нём нет загрузчика платы, корневой системы OPPC и полноценного initramfs для microSD. Файлы probe.gz и memory.gz загружают только проверку и выключают виртуальную машину. Не записывать архив на карту и не подменять им файлы установленной системы.

## Как повторить

Для сборки нужны две чистые копии исходников Linux 6.18.66, GNU make, gcc-arm-linux-gnueabihf, статическая libc для armhf, patch, bc, bison, flex, libssl-dev, kmod, cpio и gzip. Использован GCC 14.2.0. SHA-256 исходного linux-6.18.66.tar.xz равен `ec20b4abccab56c0656ae93aa869d650b3436edb6a88cf557b66fb44911811a9`. Выходные каталоги должны быть новыми. Запускать из каталога, содержащего platforms и lab.

```sh
export KBUILD_BUILD_TIMESTAMP='2026-12-04 00:00:00 UTC'
OPPC_KERNEL=dev032 bash platforms/h3/build.sh /path/to/clean-linux-a baseline
OPPC_KERNEL=meridian-sd bash platforms/h3/build.sh /path/to/clean-linux-b candidate
OPPC_KERNEL=meridian-sd bash platforms/h3/probe-dev2.sh candidate/probe.gz
bash platforms/h3/memory-probe.sh candidate comparison.gz
python3 platforms/h3/test-dev2.py candidate --logs scheduler
python3 platforms/h3/test-memory.py baseline candidate comparison.gz --logs memory
```

Для повтора только тестов с готовыми файлами достаточно Python и qemu-system-arm с машиной orangepi-pc. Добавьте `--qemu /path/to/qemu-system-arm`, если эмулятора нет в PATH. Память сравнивается при совпадающем DTB, одной тестовой файловой системе, 4 процессорах, 1024 МиБ и режиме stock. Тестовый init запускается только как PID 1 в эмуляторе. Он считывает /proc/meminfo, проверяет список файловых систем и в кандидате загружает модули в порядке зависимостей. Доступ к внешним дискам и NFS-серверу не требуется.

## Границы проверки

Эмулятор не инициализировал Lima и HDMI у обоих ядер. Проверки загрузки не подтверждают работу рабочего стола и реальных периферийных устройств. Для полного образа требуется проверить набор функций пользовательского окружения, в том числе System V IPC и USB Bluetooth, которые в этих двух лабораторных конфигурациях отключены. Нужна проверка на отдельной карте с возможностью возврата на рабочее ядро.
