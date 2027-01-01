"""Fetch the pinned Debian dependency closure or check an existing local cache."""
from pathlib import Path
import argparse,concurrent.futures,gzip,hashlib,os,re,tempfile,time,urllib.request

def digest(data):return hashlib.sha256(data).hexdigest()

def cache(arch,directory,check=False):
    catalog=Path(__file__).parent/'catalogs'/(arch+'.gz')
    records=gzip.decompress(catalog.read_bytes()).strip().split(b'\n\n')
    folder=directory/'pool'
    folder.mkdir(exist_ok=True,parents=True)
    def get(entry):
        fields=dict(row.split(b': ',1) for row in entry.splitlines() if not row.startswith(b' ') and b': ' in row)
        orig=fields[b'Filename'].decode()
        if not re.fullmatch(r'pool/main/[a-zA-Z0-9._+~-]+/[a-zA-Z0-9._+~-]+/[a-zA-Z0-9._+~-]+\.deb',orig) or '..' in orig.split('/'):
            raise ValueError(orig)
        dest=folder/Path(orig).name
        expected=fields[b'SHA256'].decode()
        if not dest.is_file() or digest(dest.read_bytes())!=expected:
            if check:raise ValueError(orig)
            for attempt in range(3):
                try:
                    with urllib.request.urlopen('https://deb.debian.org/debian/'+orig,timeout=50) as r:
                        data=r.read(int(fields[b'Size'])+1)
                    if len(data)!=int(fields[b'Size']) or digest(data)!=expected:
                        raise ValueError('Package integrity check failed for '+orig)
                    with tempfile.NamedTemporaryFile(dir=folder,delete=False) as t:t.write(data)
                    os.replace(t.name,dest)
                    break
                except OSError:
                    if attempt==2:raise
                    time.sleep(attempt+1)
        return entry.replace(b'\nFilename: '+fields[b'Filename']+b'\n',b'\nFilename: ./pool/'+dest.name.encode()+b'\n')
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        result=b'\n\n'.join(pool.map(get,records))+b'\n\n'
    index=directory/(arch+'-Packages')
    if check and index.read_bytes()!=result:raise ValueError('Different index')
    if not check:index.write_bytes(result)
    print(arch,len(records),'verified')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('arch',choices=('amd64','i386'))
    p.add_argument('directory',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    cache(a.arch,a.directory,a.check)
