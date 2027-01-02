"""Pinned OPPC transport and independent signed release verification."""
import base64,hashlib,hmac,http.client,ipaddress,json,os,re,socket,ssl,subprocess as sp,tempfile
from pathlib import Path
TRUST=Path("/etc/oppc/updates")
try:DEFAULT=(TRUST/"address").read_text().strip()
except OSError:DEFAULT=""
PORT=18443
MAX=64*1024*1024
def release_name(version):
    if version=="2.6-9~preview1":return "v0.3.3 Preview 1"
    # The upgrade sequence must sort above legacy 2.6-1 on Debian.
    return {"2.6-8~dev5":"v0.3.2 Dev 5","2.6-8~dev4":"v0.3.2 Dev 4","2.6-8~dev3":"v0.3.2 Dev 3","2.6-8~dev2":"v0.3.2 Dev 2","2.6-8~dev1":"v0.3.2 Dev 1","2.6-7~dev2":"v0.3.1 Dev 2","2.6-7~dev1":"v0.3.1 Dev 1","2.6-6~alpha6":"v0.3.0 Alpha 6","2.6-6~alpha5":"v0.3.0 Alpha 5","2.6-6~alpha4":"v0.3.0 Alpha 4","2.6-6~alpha3":"v0.3.0 Alpha 3","2.6-6~alpha2":"v0.3.0 Alpha 2","2.6-6~alpha1":"v0.3.0 Alpha 1","2.6-5~dev3":"v0.2.9 Alpha Dev 3","2.6-5~dev2":"v0.2.9 Alpha Dev 2","2.6-4~preview1":"v0.2.8 Alpha Preview","2.6-2":"v0.2.6 Alpha","2.6-3":"v0.2.7 Alpha"}.get(version,version)
def address(value):
    ip=ipaddress.IPv4Address(value)
    if ip not in ipaddress.IPv4Network("192.168.1.0/24") or int(ip)%256 in (0,255):
        raise ValueError("192.168.1.1 – 192.168.1.254")
    return str(ip)
def local_ip(host):
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.connect((address(host),PORT))
            return address(s.getsockname()[0])
    except (OSError,ValueError):return "—"
def get(host,resource,limit,token=None):
    context=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version=ssl.TLSVersion.TLSv1_2
    # The factory image may not yet have a clock. Authenticate this exact certificate instead of using public CAs.
    context.check_hostname=False
    context.verify_mode=ssl.CERT_NONE
    connection=http.client.HTTPSConnection(address(host),PORT,timeout=10,context=context)
    try:
        connection.connect()
        pin=(TRUST/"tls.sha256").read_text().strip()
        actual=hashlib.sha256(connection.sock.getpeercert(binary_form=True)).hexdigest()
        if not hmac.compare_digest(actual,pin):raise ValueError("TLS fingerprint mismatch")
        headers={"Connection":"close"}
        if token:headers["X-OPPC-Day"]=token
        connection.request("POST" if token else "GET","/v1/"+resource,headers=headers)
        response=connection.getresponse()
        if response.status!=200 or response.length is None or response.chunked or not 1<=response.length<=limit:
            raise ValueError("Invalid response (HTTP %s)"%response.status)
        n=response.length
        body=response.read(n+1)
        if len(body)!=n:raise ValueError("Incomplete download")
        return body
    finally:connection.close()
def signed_payload(envelope,public_key):
    if not 1<=len(envelope)<=8192:raise ValueError("Invalid manifest size")
    wrapper=json.loads(envelope)
    if type(wrapper)!=dict or set(wrapper)!={"data","signature"}:raise ValueError("Invalid envelope")
    msg=base64.b64decode(wrapper["data"],validate=True)
    sig=base64.b64decode(wrapper["signature"],validate=True)
    if len(sig)!=384:raise ValueError("Invalid signature size")
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"signature"
        path.write_bytes(sig)
        result=sp.run(["/usr/bin/openssl","dgst","-sha256","-verify",str(public_key),"-signature",str(path)],
                      input=msg,stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=15)
        if result.returncode:raise ValueError("OPPC signature mismatch")
    return json.loads(msg)
def verify(envelope):
    m=signed_payload(envelope,TRUST/"release.pem")
    if (m.get("format")!=1 or m.get("package")!="lad-desktop" or m.get("architecture")!="all"
        or not re.fullmatch(r"\d+\.\d+(\.\d+)?-\d+",m["version"])
        or not re.fullmatch("[a-f0-9]{64}",m["sha256"])
        or type(m["size"])!=int or not 0<m["size"]<=MAX or len(m["notes"])>480):
        raise ValueError("Unsupported release")
    return m
def check(host,current):
    raw=get(host,"release",8192)
    m=verify(raw)
    rc=sp.run(["/usr/bin/dpkg","--compare-versions",m["version"],"gt",current],timeout=10).returncode
    if rc not in (0,1):raise ValueError("Invalid version")
    return (m if rc==0 else None),raw
def match(data,m):
    if len(data)!=m["size"] or not hmac.compare_digest(hashlib.sha256(data).hexdigest(),m["sha256"]):
        raise ValueError("OPPC SHA-256 mismatch")
def download(host,raw,target):
    m=verify(raw)
    data=get(host,"desktop",m["size"])
    match(data,m)
    with target.open("xb") as f:f.write(data)
    return m

def report(host,state):
    """Only on a successful check and explicit opt-in. Never block updates on errors."""
    import secrets,time,fcntl
    from desktop_tools import save
    try:
        consent=state/"share-activity"
        if not consent.is_file():return
        with consent.open("r") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if not consent.exists():return
            path=state/"daily-token"
            day=time.strftime("%Y%m%d",time.gmtime())
            old=path.read_text().split() if path.exists() else []
            if len(old)==2 and old[0]==day and re.fullmatch("[a-f0-9]{32}",old[1]):token=old[1]
            else:
                token=secrets.token_hex(16)
                save(path,day+" "+token)
        if consent.exists():get(host,"activity",2,token)
    except Exception:pass
