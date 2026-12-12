<p align="center"><img src="oppc.svg" width="72" alt="OPPC"></p>

# OPPC OS 2.4 Preview

Lightweight Linux desktop for **Orange Pi PC v1.3 · Allwinner H3 · armhf**. Built on Debian 13 / Armbian with Openbox, GTK 3 and LightDM. The desktop update requires an existing OPPC installation. Hardware validation is in progress.

[Download desktop update](https://github.com/dsad123447/OPPC-OS/releases/download/v2.4-preview/OPPC-Update-2.4.deb) · [Desktop and installer sources](https://github.com/dsad123447/OPPC-OS/releases/download/v2.4-preview/OPPC-2.4-source.zip) · [SHA-256](https://github.com/dsad123447/OPPC-OS/releases/download/v2.4-preview/SHA256SUMS.txt) · [Startup sound](./orbit.wav)

| Lock screen preview | Local sign-in |
| --- | --- |
| ![OPPC clock](./oppc24-clock.png) | ![OPPC login](./oppc24-login.png) |

## Что нового

OPPC — лёгкий рабочий стол для Orange Pi PC. Версия 2.4 добавляет заставку с логотипом и коротким звуком, часы, выбор локального профиля и показ пароля. Проведите вверх, щёлкните мышью или нажмите Enter. Переключение раскладки — Alt + Shift. В логине можно использовать заглавные латинские буквы. Регистр важен.

При первой настройке доступны три режима.

- **Вход с паролем** — рекомендуемый режим для основного пользователя.
- **Быстрый вход** — любой с физическим доступом может открыть профиль. Административные действия требуют пароля.
- **Без пароля** — ограниченный пользователь. Блокировка недоступна. При чистой установке администратора не будет, для системных обновлений может потребоваться переустановка.

## Обновление OPPC 2.1–2.3

Сделайте резервную копию. Пакет меняет экран входа LightDM. Скачайте файл .deb и SHA256SUMS.txt в одну папку. Для зависимости gir1.2-lightdm-1 может потребоваться интернет. В терминале из этой папки выполните

~~~sh
grep '  OPPC-Update-2.4.deb$' SHA256SUMS.txt | sha256sum -c - &&
sudo apt --no-remove install https://github.com/dsad123447/OPPC-OS/releases/download/v2.4-preview/OPPC-Update-2.4.deb
~~~

Перезагрузите плату после успешной установки. Существующий пароль не сбрасывается. Мастер нового профиля запускается только при первой настройке. Пакет .deb нельзя записывать на microSD в качестве загрузочного образа. Публичный выпуск содержит обновление рабочего стола и исходный код OPPC. Полный образ платы проходит отдельные испытания.

Восстановление при сбое графического входа для администратора с паролем — откройте Ctrl + Alt + F3, войдите и выполните

~~~sh
printf '[Seat:*]\ngreeter-session=lightdm-gtk-greeter\n' | sudo tee /etc/lightdm/lightdm.conf.d/99-recovery.conf
sudo reboot
~~~

## Build / Сборка

Unpack OPPC-2.4-source.zip. With Python 3.11 run the following in the extracted directory.

~~~sh
python3 build/package.py OPPC-Update-2.4.deb
~~~

The original chime is included. Recreate it with python3 build/chime.py. The Windows writer source needs a separately prepared matching image and .NET Framework. The archive excludes third-party system binaries, account data, pairing keys and the SD image. Tests in tests/ are for a disposable QA environment only. The account test creates a real local user.

## Privacy / Конфиденциальность

No public analytics service is configured. LAN checks require separately provisioned server keys. Activity reporting is off by default. When explicitly enabled, a successful LAN check sends a daily random profile code to that server. The server sees the source IP. Disable reporting in Update Center. The public package includes no home server address or trust keys.

Сетевые проверки и отправка статистики выключены по умолчанию. При обновлении ранее настроенная привязка сервера сохраняется. В сообщениях об ошибках укажите модель платы, версию и шаги для повторения. Не прикладывайте пароли, ключи и личные данные.
