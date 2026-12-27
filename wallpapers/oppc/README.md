# Orbi · OPPC OS

[Галерея · Gallery · 图库](https://github.com/dsad123447/OPPC-OS/tree/main/wallpapers)

## Русский

1. Распакуйте весь архив, например в «Изображения/Orbi». Оставьте папку `oppc` рядом с `Orbi.png`.
2. В папке с `Orbi.png` откройте терминал и выполните `python3 oppc/orbi.py` от обычного пользователя.
3. Скрипт выберет `Orbi.png` фоном вместо прежних обоев. Сверните терминал. Орби двигается и моргает, вокруг него мерцают звёзды. Анимация приостанавливается, когда активное окно занимает весь экран или развёрнуто.
4. Нажмите Ctrl+C в терминале, чтобы оставить статичный фон. При выборе других обоев скрипт завершается. Чтобы вернуть прежний фон, выберите его в параметрах OPPC. Автозапуска нет.

Один монитор 16:9 или 16:10, глубина 24 бита. Требуются X11, PCManFM 1.4 с профилем `lad`, Python 3, libX11 и Cairo. При другой конфигурации используйте PNG или MP4. Прототип проверен в QEMU на 1280 × 720 и 1920 × 1080. На самой Orange Pi PC пока не проверен.

## English

1. Extract the complete archive to a permanent location such as Pictures/Orbi. Keep `oppc` next to `Orbi.png`.
2. Open a terminal in the folder containing `Orbi.png` and run `python3 oppc/orbi.py` as your desktop user.
3. The script replaces your current wallpaper with `Orbi.png`. Minimize the terminal. Orbi drifts and blinks, and nearby stars twinkle. Animation pauses for a maximized or fullscreen active window.
4. Ctrl+C stops animation and leaves the still image. Selecting a different background also stops the script. Select your previous picture in Settings to restore it. No autostart.

Single 16:9 or 16:10 display, 24-bit depth, X11, PCManFM 1.4 with the `lad` profile, Python 3, libX11 and Cairo. For other desktops, use PNG or MP4. Prototype tested at 1280 × 720 and 1920 × 1080 in QEMU only. Physical Orange Pi PC verification is pending.

## 简体中文

1. 将整个压缩包解压到固定目录，例如“图片/Orbi”。请将 `oppc` 文件夹与 `Orbi.png` 放在同一目录。
2. 在 `Orbi.png` 所在目录打开终端，以普通用户身份运行 `python3 oppc/orbi.py`。
3. 脚本会将当前壁纸更换为 `Orbi.png`。将终端最小化后即可看到 Orbi 漂浮和眨眼，周围的星星也会闪烁。当前窗口最大化或全屏时，动画会暂停。
4. 按 Ctrl+C 停止动画并保留静态背景。更换壁纸也会结束脚本。若要恢复原来的背景，请在系统设置中重新选择原图。脚本不会设置开机自启。

适用于单台 16:9 或 16:10 显示器，24 位色深，X11，使用 `lad` 配置的 PCManFM 1.4，Python 3、libX11 和 Cairo。其他桌面环境可使用 PNG 或 MP4。此原型仅在 QEMU 中以 1280 × 720 和 1920 × 1080 测试过，尚未在 Orange Pi PC 真机上验证。
