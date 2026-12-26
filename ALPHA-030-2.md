# OPPC OS 0.3.0 Alpha 2 · Orange Pi PC v1.3 · armhf

**RU** Для 0.2.9 Dev 3 и 0.3.0 Alpha 1. Если в старом XTerm ничего не видно, скачайте **OPPC-v0.3.0-Alpha2-Offline.zip**. Войдите в локальный профиль администратора и распакуйте папку `OPPC` в домашнюю папку. Проверьте, что внутри неё лежат Install.py, DEB и OPPC-armhf.json. Нажмите **Win+R** и вставьте строку целиком.

```sh
sh -c 'python3 -I ~/OPPC/Install.py'
```

Подтвердите установку, при запросе введите пароль профиля и дождитесь завершения. Перезагрузите плату. Центр обновлений старой версии по-прежнему использует прежний способ входа до установки этого патча.

- Обновления OPPC теперь показывают графический запрос пароля и журнал. Кнопка «Только скачать» сохраняет пакет и подписанные данные в отдельную папку в «Загрузках».
- **Win+U** открывает Центр обновлений. **Ctrl+Alt+T** запускает терминал OPPC с масштабированием, копированием и вставкой. Если VTE отсутствует, при первом запуске подтвердите его установку из Debian через интернет. При отмене доступен XTerm с увеличенным шрифтом. Системные обновления Debian остаются интерактивными.
- На новом рабочем столе остаются «Этот компьютер», браузер, магазин и параметры. При обновлении удаляются только совпадающие со стандартными лишние ссылки. Программы доступны через «Пуск». В меню папки есть «Открыть в терминале».
- Диспетчер задач получает данные о процессоре, памяти, подкачке и температуре через Rust. При отсутствии датчика температура скрывается.

**EN** For Dev 3 and Alpha 1, extract the OPPC folder from Offline.zip into your home directory. Press Win+R and run the command above. Confirm, enter your local admin password if asked, then reboot. Win+U opens Update Center. Ctrl+Alt+T opens OPPC Terminal. Installing VTE on first launch requires internet. Desktop updates include a graphical password prompt, an installation log and a download-only option.

**中文** 适用于 Dev 3 和 Alpha 1。将 Offline.zip 中的 OPPC 文件夹解压到主目录，按 Win+R 并执行上面的命令。确认安装，按提示输入本地管理员密码，然后重启。Win+U 打开更新中心。Ctrl+Alt+T 打开 OPPC 终端。首次安装 VTE 需要联网。桌面更新支持图形密码输入、安装日志和仅下载模式。

[Чистая установка · Fresh card · 新卡安装](https://github.com/dsad123447/OPPC-OS/releases/tag/v0.2.9-dev3) — Dev 3, затем Alpha 2. Экспериментальное ядро в пакет не входит. Установка на Orange Pi PC ещё не проверена.

## Benchmarks

В Debian QEMU с Xvfb проверены запуск VTE и команд с кириллицей и китайскими символами, переключение видимости пароля с тестовыми данными, завершение окна установки на безвредной команде, миграция ярлыков с сохранением изменённого файла, проверка подписанного пакета на трёх языках. Это не сквозная установка на физическую плату.

## Build

Run `sh lab/build-030a2.sh` with Alpha 1 as old.deb in the working directory. Use Debian 13 with rustc 1.85.1, the armv7-unknown-linux-gnueabihf standard library, arm-linux-gnueabihf-gcc and dpkg-deb. Set RUST_SYSROOT if using a separate Rust sysroot. After signing, run `python3 lab/offline-030a2.py PATH_TO_SIGNED_RELEASE` to create the ZIP.
