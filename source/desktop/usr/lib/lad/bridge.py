"""Shared file inspection. No target code runs during inspection."""
import os
from pathlib import Path
import re
import subprocess as sp
from oppc_i18n import t

NATIVE=Path(__file__).with_name("bridge-rs")
def python_target(path):
    with path.open('rb') as f:
        header=f.read(64)
        if header[:2]==b'MZ' and len(header)==64:
            offset=int.from_bytes(header[60:64],'little')
            if offset<64:raise ValueError()
            f.seek(offset)
            pe=f.read(24)
            if len(pe)!=24 or pe[:4]!=b'PE\0\0':raise ValueError()
            return {332:"windows-i386",34404:"windows-amd64",43620:"windows-arm64"}[int.from_bytes(pe[4:6],"little")]
    if header.startswith(b'!<arch>\n'):
        arch=sp.check_output(['dpkg-deb','-f',str(path.resolve()),'Architecture'],text=True,timeout=5,stderr=sp.DEVNULL).strip()
        if not re.fullmatch('[a-z0-9-]{1,39}',arch):raise ValueError()
        return arch
    if len(header)<52 or header[:4]!=b'\x7fELF' or header[5:7]!=b'\x01\x01' or int.from_bytes(header[16:18],'little') not in (2,3):raise ValueError()
    if header[4]==2 and len(header)<64:raise ValueError()
    machine=int.from_bytes(header[18:20],'little')
    if machine==40 and header[4]==1:return {4:'armhf',2:'armel'}.get(header[37]&6,'ARM32 · ABI ?')
    return {(2,62):'amd64',(1,3):'i386',(2,183):'arm64',(2,243):'riscv64'}[header[4],machine]

def target(path):
    if not path.is_file():raise ValueError()
    if NATIVE.is_file() and os.getenv("OPPC_BRIDGE_BACKEND")!="python":
        try:
            return sp.check_output([str(NATIVE),str(path.resolve())],text=True,stderr=sp.DEVNULL,timeout=6).strip()
        except (OSError,sp.SubprocessError):pass
    return python_target(path)

def explain(cpu,arch):
    if cpu in (arch,'all'):
        return t("Архитектура подходит. Зависимости проверит APT при установке DEB.","Architecture matches. APT checks dependencies when installing a DEB.","架构匹配。安装 DEB 时 APT 会检查依赖项。")
    if '?' in cpu:return t("Не удалось определить архитектуру.","Unknown architecture.","无法识别架构。")
    if cpu.startswith("windows-"):
        return t("Это программа Windows. Нужна совместимая среда Wine и подходящий процессор.","Windows application. Requires compatible Wine and CPU support.","Windows 程序需要兼容的 Wine 和处理器。")
    if cpu=='i386' and arch=='armhf':
        return t("32-битная программа x86. Для некоторых программ возможен запуск через Box86.","32-bit x86. Some programs may run via Box86.","部分 32 位 x86 程序可通过 Box86 运行。")
    return t("Напрямую не запустится. Нужна сборка для","Incompatible CPU. Look for a build for","无法直接运行。请选择适用于此架构的版本")+f" {arch}."
