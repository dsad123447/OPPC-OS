//! OPPC Bridge: inspect headers without loading target code. The optional
//! interpreter is a separate, bounded, software-only subset (see tiny86.rs).
use std::{env,fs::File,io::{Read,Seek,SeekFrom},path::Path,process::{Command,ExitCode}};
mod tiny86;
fn inspect(path:&Path)->Option<String>{
    if !path.metadata().ok()?.is_file(){return None}
    let mut f=File::open(path).ok()?;
    let mut h=[0u8;64];
    f.read_exact(&mut h[..8]).ok()?;
    if h[..8]==*b"!<arch>\n" {
        let o=Command::new("/usr/bin/dpkg-deb").arg("-f").arg(path.canonicalize().ok()?).arg("Architecture").output().ok()?;
        let s=std::str::from_utf8(&o.stdout).ok()?.trim();
        return (o.status.success() && !s.is_empty() && s.len()<40 && s.bytes().all(|b|b.is_ascii_lowercase()||b.is_ascii_digit()||b==b'-')).then(||s.to_string())
    }
    f.read_exact(&mut h[8..52]).ok()?;
    if &h[..2]==b"MZ" {
        f.read_exact(&mut h[52..]).ok()?;
        let off=u32::from_le_bytes(h[60..64].try_into().ok()?);
        if off<64{return None}
        f.seek(SeekFrom::Start(off.into())).ok()?;
        f.read_exact(&mut h[..24]).ok()?;
        if &h[..4]!=b"PE\0\0" {return None}
        return Some(match u16::from_le_bytes([h[4],h[5]]){332=>"windows-i386",34404=>"windows-amd64",43620=>"windows-arm64",_=>return None}.into())
    }
    if &h[..4]!=b"\x7fELF" || h[5]!=1 || h[6]!=1 || !matches!(u16::from_le_bytes([h[16],h[17]]),2|3){return None}
    if h[4]==2 {f.read_exact(&mut h[52..]).ok()?;}
    Some(match (h[4],u16::from_le_bytes([h[18],h[19]])){
        (1,40)=>match h[37]&6{4=>"armhf",2=>"armel",_=>"ARM32 · ABI ?"},
        (1,3)=>"i386",(2,62)=>"amd64",(2,183)=>"arm64",(2,243)=>"riscv64",_=>return None
    }.into())
}
fn main()->ExitCode{
    let args:Vec<_>=env::args_os().collect();
    if args.len()==3 && args[1]=="tiny86"{
        return match tiny86::run(Path::new(&args[2])) {Ok(code)=>ExitCode::from(code),Err(e)=>{eprintln!("OPPC Tiny86: {e}");ExitCode::from(125)}}
    }
    if args.len()==2 {
        if let Some(arch)=inspect(Path::new(&args[1])){println!("{arch}");return ExitCode::SUCCESS}
    }
    ExitCode::from(2)
}
