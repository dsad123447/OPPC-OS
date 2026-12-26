"""User-defined command palettes. A manifest is data, never Python code."""
import json,re
from pathlib import Path
from desktop_tools import STATE,save
ROOT=STATE/"plugins"
def parse(path):
    if not path.is_file() or path.stat().st_size>8192:raise ValueError("Invalid manifest size")
    obj=json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(obj,dict) or set(obj)!={"api","id","title","application"} or type(obj["api"]) is not int or obj["api"]!=1:raise ValueError("Expected OPPC API 1")
    if not all(isinstance(obj[k],str) for k in ("id","title","application")):raise ValueError("Expected text")
    if not re.fullmatch("[a-z][a-z0-9-]{0,29}",obj["id"]):raise ValueError("Invalid ID")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,95}\.desktop",obj["application"]):raise ValueError("Invalid application")
    title=obj["title"]
    if not title.isprintable() or not 1<=len(title.strip())<=60:raise ValueError("Invalid title")
    return obj
def installed():
    result={}
    for path in sorted(ROOT.glob("*.json")):
        if len(result)>=64:break
        try:
            obj=parse(path)
            if path.stem==obj["id"]:result[obj["id"]]=obj
        except (ValueError,OSError,RecursionError):continue
    return result
def register(obj):
    if len(installed())>=64:raise ValueError("Maximum 64 commands")
    target=ROOT/(obj["id"]+".json")
    if target.exists():raise ValueError("ID already exists")
    save(target,json.dumps(obj,ensure_ascii=False))
def remove(key):
    if key in installed():(ROOT/(key+".json")).unlink()
