"""Short local test for an OPPC user session. No installation or root access."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
agent = root / "lab/perf-agent.py"
clip = root / "OPPC-480p30.mp4"

def measure(name, *args):
    target = directory / (name + ".json")
    subprocess.run([sys.executable, str(agent), *args, "--out", str(target)],
                   check=True, stdout=subprocess.DEVNULL)
    return json.loads(target.read_text())

def summarize(data):
    lines = []
    for label, key, unit in [
        ("Загрузка CPU", "cpu_pct", "%"), ("Ожидание ввода-вывода", "iowait_pct", "%"),
        ("Доступно памяти", "available_mib", " МиБ"), ("Занято подкачки", "swap_mib", " МиБ"),
        ("Частота CPU0", "cpu0_mhz", " МГц")]:
        if key in data["median"]:
            lines.append(f'{label}  {data["median"][key]:g}{unit}')
    return lines

def thermal(data):
    readings = [row["temp_c"] for row in data["samples"] if row["temp_c"] is not None]
    return f"Максимальная температура  {max(readings):g} °C" if readings else "Данные о температуре недоступны"

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--x11-software",action="store_true")
    options=parser.parse_args()
    if os.geteuid() == 0:
        sys.exit("Запустите проверку от обычного пользователя без sudo.")
    directory = Path(tempfile.mkdtemp(prefix="OPPC-test-", dir=Path.home()))
    print("Отчёт будет в", directory, flush=True)
    print("30 секунд покоя. Пока не открывайте приложения.", flush=True)
    result = ["OPPC OS · измерения на устройстве", ""]
    try:
        idle = measure("idle", "--observe", "30")
        result.extend([idle["machine"]+" · "+idle["kernel"], "Покой · медианы", *summarize(idle), thermal(idle)])
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            result.append("Видео пропущено. Запустите тест с рабочего стола для проверки видео.")
        else:
            print("Воспроизведение тестового видео. Дождитесь закрытия окна.",flush=True)
            data = measure("video", "--video", str(clip), *(["--x11-software"] if options.x11_software else []))
            fields = data["mpv"]
            result.extend(["", "Тестовое видео · 480p, 30 кадров/с",
                           "Режим  "+data["profile"],
                           f'Загрузка CPU, медиана  {data["median_cpu_pct"]:.1f}%',
                           thermal(data),
                           "Декодирование  "+str(fields.get("hwdec-current","?")),
                           "Пропуски при выводе  "+str(fields["frame-drop-count"]),
                           "Пропуски декодера  "+str(fields["decoder-frame-drop-count"]
                               if fields["decoder-frame-drop-count"] is not None else "нет данных")])
            if data["elapsed_s"] < 11:
                result.append("Воспроизведение завершилось раньше времени. Повторите тест.")
    except subprocess.CalledProcessError:
        result.append("Проверка прервана. Смотрите сообщения терминала и JSON в папке отчёта.")
        sys.exit(1)
    finally:
        summary = "\n".join(result)+"\n"
        (directory/"Итог.txt").write_text(summary,encoding="utf-8")
        print(summary)
        print(directory/"Итог.txt")
