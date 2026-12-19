//! Minimal interpreter for static i386 console examples. No file, network,
//! shell or native syscall forwarding. Only plain text stdout and guest exit.
use std::{fs::File,io::{Read,Write},path::Path};
type Result<T> = std::result::Result<T,&'static str>;
const LIMIT:usize=1024*1024;
const INVALID:&str="expected a small static i386 ELF";
fn slice(b:&[u8],at:usize,n:usize)->Result<&[u8]>{
    b.get(at..at.checked_add(n).ok_or(INVALID)?).ok_or(INVALID)
}
fn word(b:&[u8],at:usize)->Result<u32>{
    Ok(u32::from_le_bytes(slice(b,at,4)?.try_into().unwrap()))
}
fn short(b:&[u8],at:usize)->Result<usize>{
    Ok(u16::from_le_bytes(slice(b,at,2)?.try_into().unwrap()) as usize)
}
struct Segment<'a>{base:u32,bytes:&'a[u8],exec:bool}
fn execute(b:&[u8],out:&mut impl Write)->Result<u8>{
    if b.len()>LIMIT || slice(b,0,7)?!=b"\x7fELF\x01\x01\x01" || short(b,16)?!=2 || short(b,18)?!=3 || short(b,42)?!=32{return Err(INVALID)}
    let mut pc=word(b,24)?;
    let start=word(b,28)? as usize;
    let count=short(b,44)?;
    if count>16{return Err(INVALID)}
    let mut segments=Vec::new();
    for ph in slice(b,start,count*32)?.chunks_exact(32){
        match word(ph,0)?{2|3=>return Err("dynamic binaries need Box86"),1=>(),_=>continue}
        let n=word(ph,16)?;
        if n>word(ph,20)?{return Err(INVALID)}
        segments.push(Segment{base:word(ph,8)?,bytes:slice(b,word(ph,4)? as usize,n as usize)?,exec:word(ph,24)?&1!=0});
    }
    let fetch=|addr:u32,n:usize,code:bool|segments.iter().filter(|s|!code||s.exec)
        .find_map(|s|slice(s.bytes,addr.checked_sub(s.base)? as usize,n).ok()).ok_or("unmapped guest address");
    let mut r=[0u32;8];let mut zero=false;let mut remaining=16384usize;
    for _ in 0..100000 {
        let op=fetch(pc,1,true)?[0];pc=pc.wrapping_add(1);
        match op{
            0xb8..=0xbf=>{r[(op&7)as usize]=word(fetch(pc,4,true)?,0)?;pc=pc.wrapping_add(4)}
            0x31|0x89=>{let m=fetch(pc,1,true)?[0];pc=pc.wrapping_add(1);
                if m<192{return Err("memory operands unsupported")}
                let i=(m&7)as usize;let v=r[((m>>3)&7)as usize];
                if op==0x31{r[i]^=v;zero=r[i]==0}else{r[i]=v}}
            0x40..=0x4f=>{let v=&mut r[(op&7)as usize];*v=if op<72{v.wrapping_add(1)}else{v.wrapping_sub(1)};zero=*v==0}
            0x74|0x75|0xeb=>{let delta=fetch(pc,1,true)?[0] as i8;pc=pc.wrapping_add(1);
                if op==0xeb || (op==0x74)==zero {pc=pc.wrapping_add(delta as u32)}}
            0x90=>(),
            0xcd if fetch(pc,1,true)?[0]==128=>{
                pc=pc.wrapping_add(1);
                match (r[0],r[3]){
                    (1|252,status)=>return Ok(status as u8),
                    (4,1)=>{let n=r[2] as usize;remaining=remaining.checked_sub(n).ok_or("output limit")?;
                        let data=fetch(r[1],n,false)?;
                        if !data.iter().all(|v|matches!(*v,9|10|32..=126)){return Err("only plain ASCII output supported")}
                        out.write_all(data).map_err(|_|"output error")?;r[0]=r[2]}
                    _=>return Err("unsupported guest service")
                }
            }
            _=>return Err("unsupported instruction")
        }
    }
    Err("instruction limit")
}
pub fn run(path:&Path)->Result<u8>{
    let meta=path.metadata().map_err(|_|INVALID)?;
    if !meta.is_file()||meta.len()>LIMIT as u64{return Err(INVALID)}
    let mut b=Vec::with_capacity(meta.len() as usize);
    File::open(path).map_err(|_|INVALID)?.take((LIMIT+1)as u64).read_to_end(&mut b).map_err(|_|INVALID)?;
    execute(&b,&mut std::io::stdout().lock())
}
