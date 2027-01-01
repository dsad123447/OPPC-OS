"""Link against the libraries shipped inside the chosen graphical installer."""
from pathlib import Path
import struct,gzip,sys,subprocess,os
here=Path(__file__).parent.resolve()
libs=('libgtk-x11-2.0','libgdk-x11-2.0','libglib-2.0','libgobject-2.0',
      'libgdk_pixbuf-2.0','libcairo','libpango-1.0','libpangocairo-1.0','libcrypt')
def files(blob):
    s=gzip.decompress(blob)
    i=0
    while i<len(s):
        if not s[i]:i+=1;continue
        if s[i:i+6]!=b'070701':raise ValueError('bad newc')
        mode=int(s[i+14:i+22],16)
        n=int(s[i+54:i+62],16);k=int(s[i+94:i+102],16)
        name=s[i+110:i+109+k].decode().removeprefix('./')
        i=(i+110+k+3)&~3
        if mode&0xf000==0x8000:yield name,s[i:i+n]
        i=(i+n+3)&~3
def compile_ui(arch,initrd,tmp):
    tmp=Path(tmp).resolve()
    found={}
    for name,payload in files(initrd):
        key=Path(name).name.split('.so.')[0]
        if key in libs and payload.startswith(b'\x7fELF'):
            lib=tmp/(key+'.so')
            lib.write_bytes(payload)
            found[key]=lib.name
    if set(libs)!=found.keys():raise ValueError(set(libs)-found.keys())
    target='x86_64-linux-gnu.2.31' if arch=='amd64' else 'x86-linux-gnu.2.31'
    subprocess.run([os.environ.get('ZIG','zig'),'cc','-target',target,'-mcpu='+('baseline' if arch=='amd64' else 'pentium3'),
            '-std=gnu11','-O2','-Wall','-Wextra','-Werror','-s','-fno-sanitize=all',
            '-Wl,--allow-shlib-undefined','-o','wizard',str(here/'welcome.c'),*[found[k] for k in libs]],cwd=tmp,check=True)
    return (tmp/'wizard').read_bytes()
