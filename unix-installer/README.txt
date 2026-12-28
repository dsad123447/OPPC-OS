OPPC OS • Orange Pi PC v1.3 • Allwinner H3 • 32-bit ARM
Telegram · https://t.me/oppc_os

Русский

Установщик запускается на компьютере и записывает OPPC на microSD для Orange Pi PC. Загрузить эту ARM-систему на самом Mac или обычном ПК с этого носителя нельзя.

1. Полностью распакуйте ZIP на внутренний диск компьютера. Подключите только нужную microSD от 8 ГБ через USB-кардридер. Закройте программы, работающие с картой.
2. Откройте терминал в распакованной папке и выполните одну команду из списка ниже. В macOS можно открыть Install.command через Finder, если это разрешено настройками системы.
3. Выберите 1, проверьте модель и размер карты, затем введите строку ERASE с указанным именем устройства. Все данные на выбранной карте будут потеряны. Введите пароль администратора по запросу. В терминале символы пароля могут не отображаться.
4. Дождитесь проверки чтением. При ошибке не загружайте плату с этой карты. Не форматируйте разделы по предложению ОС. После безопасного извлечения вставьте карту в обесточенную Orange Pi PC и подайте питание.

Для обновления существующей OPPC выберите 2 и перенесите .deb и OPPC-armhf.json вместе, затем выберите .deb в Центре обновлений на плате. Пункт 3 сверяет SHA-256 файлов без записи. Если карта не показана, проверьте защиту записи и подключение. Не обходите проверку типа диска.

Linux • Bash, util-linux, coreutils, gzip, awk, sudo
    bash ./Install.sh

macOS 12+ • Intel / Apple Silicon • экспериментальная версия / experimental / 实验版
    /bin/bash ./Install.command

English

Extract the whole ZIP to your computer's internal disk. This writes an Orange Pi PC card, it does not install OPPC on the host. Connect only the intended 8 GB or larger microSD reader. Close files on it and run the matching command above in the extracted directory. Choose 1, check the device and its capacity, then type the exact ERASE line shown. All data on that device will be lost. Enter your administrator password when prompted. Wait for read-back verification, eject safely and insert into an unpowered Orange Pi PC. Decline format prompts. Option 2 checks the DEB and OPPC-armhf.json. Copy both files together and select the DEB in Update Center. Option 3 verifies files without writing. Never boot from a failed write.

简体中文

将整个 ZIP 解压到电脑内置磁盘。本工具为 Orange Pi PC 制作启动卡，不会在电脑上安装 OPPC。只连接目标 microSD 卡（至少 8 GB），关闭使用该卡的文件。在解压目录下打开终端并运行上面的对应命令。选择 1，核对设备名称和容量，然后准确输入所显示的 ERASE 确认行。目标卡的所有数据都将丢失。按提示输入管理员密码，等待读回校验完成后安全弹出。请勿接受系统的格式化提示。将卡插入已断电的 Orange Pi PC 后再通电。选项 2 校验 DEB 和 OPPC-armhf.json，请将两者复制到同一目录，在更新中心选择 DEB，选项 3 仅校验文件。写入失败时请勿使用该卡启动。
