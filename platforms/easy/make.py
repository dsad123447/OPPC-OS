"""Build the Dev 5 PC offline images. Original netinst build remains available."""
from pathlib import Path
import sys,os,subprocess,tempfile,gzip,hashlib,re,shutil
TAR=os.environ.get("BSDTAR",shutil.which("bsdtar") or "tar")
HERE=Path(__file__).parent.resolve()
sys.path.insert(0,str(HERE.parent))
import build
from easy.build_ui import compile_ui
from easy.brand import banner

def archive(files):
    out=bytearray()
    for ino,(name,data,mode) in enumerate(files+[("TRAILER!!!",b"",0)],1):
        raw=name.encode()+b"\0"
        fields=[ino,mode,0,0,1,0,len(data),0,0,0,0,len(raw),0]
        out.extend(b"070701"+b"".join(b"%08x"%n for n in fields)+raw)
        out.extend(bytes(-len(out)%4));out.extend(data);out.extend(bytes(-len(out)%4))
    return gzip.compress(out,mtime=0)

def source(name):return (HERE/name).read_bytes().replace(b'\r\n',b'\n')
def compact_graphics(path):
    # Keep stock manual text initrd and its memory limits. Reduce the graphical initrd
    # for the three OPPC languages and the emulated display adapters.
    s=gzip.decompress(path.read_bytes())
    buf=bytearray()
    i=0
    limits=0
    while i<len(s):
        if not s[i]:i+=1;continue
        if s[i:i+6]!=b'070701':raise ValueError('not newc')
        k=int(s[i+94:i+102],16)
        n=int(s[i+54:i+62],16)
        name=s[i+110:i+109+k].decode().removeprefix('./')
        start=i
        offset=(i+110+k+3)&~3
        i=(offset+n+3)&~3
        if '/espeak-ng-data/' in name and name.endswith('_dict') and Path(name).name not in ('en_dict','ru_dict','cmn_dict'):continue
        if name.startswith('usr/share/locale/') and not name.split('/')[3].startswith(('en','ru','zh')):continue
        if '/drivers/gpu/drm/' in name and any(t in name for t in ['/i915/','/nouveau/','/radeon/','/amd/']):continue
        part=s[start:i]
        for suffix,old,new in [('S15lowmem',b'level1=737',b'level1=435'),('S60frontend',b'MEMLIMIT=766',b'MEMLIMIT=435')]:
            if name.endswith('/'+suffix):
                assert part.count(old)==1
                part=part.replace(old,new)
                limits+=1
        buf.extend(part)
    if limits!=2:raise ValueError('unexpected installer layout')
    print('VM initrd unpacked',len(s),'->',len(buf),flush=True)
    path.write_bytes(gzip.compress(buf,compresslevel=6,mtime=0))

def init(arch,base,tmp,vm=False):
    prof=build.PROFILES[arch]
    if build.sha256(base)!=prof['sha256']:raise ValueError('unexpected Debian image')
    tmp.mkdir(exist_ok=True,parents=True)
    idir=prof['dir']
    for name in ('vmlinuz','gtk/initrd.gz','initrd.gz'):
        dst=tmp/name.replace('/','-')
        with dst.open('wb') as out:
            subprocess.run([TAR,'-xOf',str(base),idir+'/'+name],stdout=out,check=True)
    seed=source('offline.cfg')
    if vm:
        seed=seed.replace(b'apt-setup/use_mirror boolean false',b'apt-setup/use_mirror boolean true').replace(b'd-i apt-setup/services-select multiselect\n',b'')
    if any(t in seed for t in (b'partman/',b'bootdev',b'user-password')):raise ValueError('unsafe defaults')
    files=[('preseed.cfg',seed,0o100644)]
    with (tmp/'initrd.gz').open('ab') as out:out.write(archive(files))
    graphical=tmp/'gtk-initrd.gz'
    if vm:compact_graphics(graphical)
    binary=compile_ui(arch,graphical.read_bytes(),tmp)
    lib='usr/lib' if arch=='amd64' else 'lib'
    files.extend([('oppc',b'',0o40755),('oppc/wizard',binary,0o100755),
                  (lib+'/debian-installer.d/S66oppc',source('S66oppc'),0o100644),
                  ('oppc/answers',source('answers'),0o100755),('oppc/theme.rc',source('theme.rc'),0o100644)])
    for name in ('sky.png','orbi-open.png'):
        files.append(('oppc/'+name,(build.REPO/'wallpapers/oppc'/name).read_bytes(),0o100644))
    files.append(('usr/share/graphics/logo_debian.png',banner(prof['debian']),0o100644))
    if vm:files.append(('oppc/net',b'1',0o100644))
    with graphical.open('ab') as out:out.write(archive(files))
    print(arch,'GUI',len(binary),'bytes',flush=True)

def index_media(arch,cache,folder):
    raw=(cache/(arch+'-Packages')).read_bytes().replace(b'\r\n',b'\n')
    seen=set()
    pool=folder/'pool'
    pool.mkdir()
    for entry in raw.strip().split(b'\n\n'):
        fields=dict(line.split(b': ',1) for line in entry.splitlines() if not line.startswith(b' ') and b': ' in line)
        path=fields[b'Filename'].decode()
        if not re.fullmatch(r'\./pool/[a-zA-Z0-9.+_~%-]+\.deb',path) or path in seen:raise ValueError(path)
        seen.add(path)
        src=cache/path
        if fields[b'Architecture'].decode() not in ('all',arch) or src.stat().st_size!=int(fields[b'Size']) or build.sha256(src)!=fields[b'SHA256'].decode():
            raise ValueError(path)
        try:os.link(src,folder/path)
        except OSError:shutil.copyfile(src,folder/path)
    (folder/'Packages.gz').write_bytes(gzip.compress(raw,mtime=0))
    print(len(seen),'packages verified',flush=True)

def assemble(arch,base,pkg,cache,out,vm=False):
    if vm and arch!='amd64':raise ValueError('VM 512 is x86-64')
    if not pkg.is_file():raise FileNotFoundError(pkg)
    out.mkdir(parents=True,exist_ok=True)
    name=build.PREFIX+'-'+arch+('-vm512' if vm else '-offline')+'.iso'
    target=out/name
    if target.exists():raise FileExistsError(target)
    with tempfile.TemporaryDirectory(dir=out) as d:
        tmp=Path(d)
        init(arch,base,tmp,vm)
        media=tmp/'oppc'
        media.mkdir()
        shutil.copyfile(pkg,media/'desktop.deb')
        for f in ('install.sh','target.sh','../60-oppc.conf'):
            (media/Path(f).name).write_bytes(source(f))
        (media/'README.txt').write_text('OPPC OS Dev 5 / Debian remix / '+arch+'\n'+
            ('VM. Enable NAT. Internet required.' if vm else 'Offline desktop installation.')+
            '\nSelect the correct disk. Back up files first. Experimental, unofficial image.\n','ascii')
        if not vm:index_media(arch,cache,media)
        prof=build.PROFILES[arch]
        idir=prof['dir']
        paths={idir+'/gtk/initrd.gz':tmp/'gtk-initrd.gz',idir+'/initrd.gz':tmp/'initrd.gz'}
        def resource(f):
            return subprocess.check_output([TAR,'-xOf',str(base),f]).decode('utf8')
        def change(f,old,new):
            t=resource(f)
            if old not in t:raise ValueError((f,old))
            write(f,t.replace(old,new,1))
        def write(f,t):
            paths[f]=tmp/f.replace('/','-')
            paths[f].write_bytes(t.encode() if isinstance(t,str) else t)
        label=build.LABEL+(' VM 512' if vm else '')
        change('isolinux/menu.cfg','Debian GNU/Linux installer menu',label)
        change('isolinux/stdmenu.cfg','splash.png','oppc.png')
        write('isolinux/oppc.png',banner(prof['debian'],True))
        change('isolinux/txt.cfg','^Install','^Install - manual (text)')
        g=resource('isolinux/gtk.cfg')
        assert 'vga=788 ' in g and '^Graphical install' in g
        write('isolinux/gtk.cfg',g.replace('^Graphical install','^OPPC OS - Easy setup',1).replace('vga=788 ','vga=788 oppc.quick=1 ',1))
        spk=resource('isolinux/spkgtk.cfg').split('# timeout to speech-enabled install')[0]
        write('isolinux/spkgtk.cfg',spk+'\ntimeout 0\n')
        g=resource('boot/grub/grub.cfg')
        before,sep,after=g.partition("'Graphical install'")
        assert sep and 'vga=788 ' in after.split('}',1)[0]
        write('boot/grub/grub.cfg',before+"'"+label+" - Easy setup'"+after.replace('vga=788 ','vga=788 oppc.quick=1 ',1).replace("'Install'","'Install - manual (text)'",1))
        sums={}
        for line in resource('md5sum.txt').splitlines():
            h,n=line.split(maxsplit=1)
            sums[n.removeprefix('./')]=h
        exclude=[]
        if vm:
            # Standard virtual NIC / disk, no Xen PV or hardware firmware. Development headers come from the mirror.
            exclude=['firmware','pool/non-free-firmware',idir+'/xen']
            exclude += [n for n in sums if re.match(r'^pool/main/l/linux[^/]*/linux-headers-',n)]
            exclude += [n for n in sums if re.match(r'^(gcc-14-x86-64-linux-gnu_|libgcc-14-dev_|linux-libc-dev_|linux-kbuild-|libc6-dev_)',Path(n).name)]
            sums={n:h for n,h in sums.items() if not any(n==x or n.startswith(x+'/') for x in exclude)}
        for n,p in [*paths.items(),*((p.relative_to(tmp).as_posix(),p) for p in media.rglob('*') if p.is_file())]:
            sums[n]=hashlib.md5(p.read_bytes(),usedforsecurity=False).hexdigest()
        write('md5sum.txt',''.join(f'{v}  ./{k}\n' for k,v in sums.items()))
        paths['oppc']=media
        assets=[v for f,p in paths.items() for v in ('-map',p,'/'+f)]
        remove=['-rm_r',*['/'+f for f in exclude],'--'] if vm else []
        args=['-abort_on','FAILURE','-indev',base,'-outdev',tmp/name,'-boot_image','any','replay',*remove,*assets,'-commit']
        subprocess.run([os.environ.get('XORRISO','xorriso'),*[Path(os.path.relpath(a)).as_posix() if isinstance(a,Path) else a for a in args]],check=True)
        if vm and (tmp/name).stat().st_size>512000000:raise ValueError('VM size limit')
        (tmp/name).rename(target)
        print(target,target.stat().st_size,build.sha256(target),flush=True)

if __name__=='__main__':
    mode,arch,base,*args=sys.argv[1:]
    if mode=='init':init(arch,Path(base),Path(args[0]))
    elif mode in ('build','vm'):assemble(arch,Path(base),*map(Path,args),vm=mode=='vm')
    else:raise SystemExit('make.py {vm|build} ARCH BASE.iso DESKTOP.deb CACHE OUT')
