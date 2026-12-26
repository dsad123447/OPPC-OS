# OPPC OS 0.3.0 Alpha 6 · Shortcut icons · armhf

**RU** Кнопки внизу Пуска получили разные значки. С Alpha 4 можно обновиться напрямую. Исправлены одинаковые и пустые иконки ярлыков OPPC. Установите обновление в Параметрах и перезагрузите плату. При входе система преобразует зарегистрированные ярлыки .oppc в .desktop с явным значком приложения. Копии исходных ярлыков сохраняются в ~/.config/lad/shortcuts-backup-a5. Файлы с конфликтующими именами пропускаются. Если ярлык неизвестен системе, создайте его заново из Пуска.

**EN** Start controls now have distinct icons. You can upgrade directly from Alpha 4. This update fixes blank or identical OPPC shortcut icons. Restart after installation. Registered shortcuts are migrated on login and backed up in ~/.config/lad/shortcuts-backup-a5. Existing destination files are preserved.

**中文** 开始菜单底部按钮现在有不同的图标。可从 Alpha 4 直接升级。 修复 OPPC 快捷方式图标空白或相同的问题。安装后请重启。登录时自动转换已注册的快捷方式，原文件备份到 ~/.config/lad/shortcuts-backup-a5。已有同名文件不会被覆盖。

Tested in a Debian QEMU desktop session using PCManFM and OPPC Files. Physical H3 verification pending.
