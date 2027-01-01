"""Verify final PC ISO contents via Rock Ridge. Usage: check.py ISO ..."""
from pathlib import Path
import pycdlib,hashlib,io,sys,gzip,re,tarfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from easy.build_ui import files

def check(path):
    cd=pycdlib.PyCdlib()
    cd.open(str(path))
    def read(name):
        buf=io.BytesIO()
        cd.get_file_from_iso_fp(buf,rr_path='/'+name)
        return buf.getvalue()
    arch='amd64' if 'amd64' in path.name or 'x64' in path.name else 'i386'
    vm='vm512' in path.name.lower()
    if vm:assert path.stat().st_size<=512000000 and arch=='amd64'
    assert cd.eltorito_boot_catalog is not None
    for name in ('isolinux/gtk.cfg','boot/grub/grub.cfg'):
        assert read(name).count(b'oppc.quick=1')==1
    assert b'lightdm' in read('oppc/60-oppc.conf')
    script=read('oppc/target.sh')
    assert b'install' in script
    if vm:assert 0<script.index(b'cdrom:/d')<script.index(b'Acquire::Retries=2 update')
    prefix='install.amd/' if arch=='amd64' else 'install.386/'
    parts={name:data for name,data in files(read(prefix+'gtk/initrd.gz')) if name.startswith('oppc/') or name=='preseed.cfg' or name.endswith('S66oppc')}
    assert bool('oppc/net' in parts)==vm
    assert parts['oppc/wizard'][:5]==b'\x7fELF'+(b'\x02' if arch=='amd64' else b'\x01')
    for p in (b'partman/',b'bootdev',b'user-password'):
        assert p not in parts['preseed.cfg']
    assert b'oppc/install.sh' in parts['preseed.cfg']
    assert b'oppc/answers' in next(v for k,v in parts.items() if k.endswith('S66oppc'))
    pkg=io.BytesIO(read('oppc/desktop.deb'))
    assert pkg.read(8)==b'!<arch>\n'
    while (hdr:=pkg.read(60)):
        size=int(hdr[48:58]);data=pkg.read(size);pkg.read(size%2)
        if b'control.tar' in hdr:
            with tarfile.open(fileobj=io.BytesIO(data)) as tf:
                meta=tf.extractfile('./control').read()
            assert b'Architecture: '+arch.encode()+b'\n' in meta and b'Version: 2.6-8~dev5\n' in meta
            break
    else:raise ValueError('missing package metadata')
    md={n.removeprefix('./'):h for h,n in (ln.split(maxsplit=1) for ln in read('md5sum.txt').decode().splitlines())}
    sha={}
    if not vm:
        for record in gzip.decompress(read('oppc/Packages.gz')).decode().strip().split('\n\n'):
            filename=re.search(r'^Filename: \./(.+)$',record,re.M)[1]
            sha['oppc/'+filename]=re.search(r'^SHA256: (\w+)$',record,re.M)[1]
        assert len(sha)>600 and sha.keys()<=md.keys()
    for f,h in md.items():
        data=read(f)
        assert hashlib.md5(data,usedforsecurity=False).hexdigest()==h,f
        if f in sha:assert hashlib.sha256(data).hexdigest()==sha[f],f
    cd.close()
    print(path.name,'ok:',len(md),'files,',len(sha),'offline packages',flush=True)

if __name__=='__main__':
    for file in sys.argv[1:]:check(Path(file))
