"""Run on the source tree or installed system. Does not require GTK."""
import ast,os,re,runpy,sys,tempfile
from pathlib import Path
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path("/usr")
counter=0
for app in ("lad-start","lad-settings","oppc-run","oppc-updates","oppc-tasks",
            "oppc-home","oppc-display","oppc-backgrounds","oppc-link","oppc-notify","oppc-clock"):
    program=root/"bin"/app
    tree=ast.parse(program.read_text(encoding="utf-8"))
    labels=[n for n in ast.walk(tree) if isinstance(n,ast.Call)
            and isinstance(n.func,ast.Name) and n.func.id in ("tr","t")]
    assert labels,app
    for node in labels:
        assert len(node.args)==3,(app,node.lineno)
        if all(isinstance(a,ast.Constant) for a in node.args):
            ru,en,zh=[a.value for a in node.args]
            assert ru and en and zh,(app,node.lineno)
            assert not re.search("[а-яА-Я]",en),(app,node.lineno)
            assert re.search("[\u3400-\u9FFF]",zh),(app,node.lineno)
    counter+=len(labels)
with tempfile.TemporaryDirectory() as loc:
    os.environ["XDG_CONFIG_HOME"]=loc
    language=Path(loc)/"lad"/"language"
    language.parent.mkdir()
    for code in ("ru","en","zh"):
        language.write_text(code,encoding="ascii")
        ui=runpy.run_path(str(root/"lib/lad/oppc_i18n.py"))
        assert ui["t"]("ru","en","zh")==code
        assert ui["error_text"](ValueError("Invalid response (HTTP 404)")).endswith(" (HTTP 404)")
print("LANGUAGE_OK",counter)
