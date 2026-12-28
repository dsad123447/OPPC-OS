"""Shared UI language for OPPC applications. No GTK or translation daemon required."""
import os
from pathlib import Path


def selected():
    # A new app can use the updated profile before the next login.
    config = Path(os.getenv("XDG_CONFIG_HOME") or Path.home()/".config")/"lad/language"
    try:
        if config.is_file():
            with config.open(encoding="utf-8") as f:
                preference = f.read(12).strip()
            if preference in ("ru", "en", "zh"):
                return preference
    except (OSError, UnicodeError):
        pass
    locales = os.getenv("LANGUAGE", "").split(":")
    locales.extend(os.getenv(key, "") for key in ("LC_ALL", "LC_MESSAGES", "LANG"))
    for locale in locales:
        code = locale[:2].lower()
        if code in ("ru", "en", "zh"):
            return code
    return "ru"


LANGUAGE = selected()


def t(ru, en, zh):
    if LANGUAGE == "zh":
        return zh
    return en if LANGUAGE == "en" else ru


def error_text(exc):
    """Translate app errors while preserving native system messages and filenames."""
    message = str(exc)
    if message.startswith("Invalid response (HTTP "):
        return t("Некорректный ответ сервера", "Invalid response", "服务器响应无效") + message[16:]
    return ERRORS.get(message, message)


ERRORS = {
    "Invalid manifest size": t("Недопустимый размер описания", "Invalid manifest size", "清单大小无效"),
    "Expected OPPC API 1": t("Нужен OPPC API 1", "Expected OPPC API 1", "需要 OPPC API 1"),
    "Expected text": t("Ожидается текст", "Expected text", "应为文本"),
    "Invalid ID": t("Неверный идентификатор", "Invalid ID", "标识符无效"),
    "Invalid application": t("Неверное имя приложения", "Invalid application", "应用名称无效"),
    "Invalid title": t("Неверное название", "Invalid title", "标题无效"),
    "Maximum 64 commands": t("Допустимо до 64 команд", "Maximum 64 commands", "最多支持 64 条命令"),
    "ID already exists": t("Идентификатор уже занят", "ID already exists", "标识符已存在"),
    "No closing quotation": t("Не закрыты кавычки", "Missing closing quote", "缺少右引号"),
    "No escaped character": t("Незавершённое экранирование", "Missing escaped character", "缺少转义字符"),
    "pidfd unavailable": t("Ядро не поддерживает pidfd", "pidfd unavailable", "内核不支持 pidfd"),
    "Защищённый или уже завершённый процесс / Protected or expired process":
        t("Процесс защищён или уже завершён", "Protected or expired process", "该进程受保护或已结束"),
    "Desktop directory is disabled": t("Папка рабочего стола отключена", "Desktop directory is disabled", "桌面文件夹已停用"),
    "TLS fingerprint mismatch": t("Отпечаток TLS не совпадает", "TLS fingerprint mismatch", "TLS 指纹不匹配"),
    "Incomplete download": t("Загрузка прервана", "Incomplete download", "下载不完整"),
    "Invalid envelope": t("Неверный формат данных", "Invalid envelope", "数据格式无效"),
    "Invalid signature size": t("Неверный размер подписи", "Invalid signature size", "签名长度无效"),
    "OPPC signature mismatch": t("Подпись OPPC не совпадает", "OPPC signature mismatch", "OPPC 签名不匹配"),
    "Unsupported release": t("Выпуск не поддерживается", "Unsupported release", "不支持此版本"),
    "Invalid version": t("Неверная версия", "Invalid version", "版本无效"),
    "Version mismatch": t("Версии не совпадают", "Version mismatch", "版本不匹配"),
    "OPPC SHA-256 mismatch": t("Сумма SHA-256 пакета OPPC не совпадает", "OPPC SHA-256 mismatch", "OPPC SHA-256 校验值不匹配"),
}
