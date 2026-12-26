//! OPPC download queue for Linux. A blocking inotify fd holds pending work.
//! Only completed writes and renames are interesting. No directory polling.
use std::collections::BTreeSet;
use std::ffi::{CString, OsStr};
use std::fs::{File, OpenOptions};
use std::io::{self, Read};
use std::os::unix::ffi::OsStrExt;
use std::os::unix::fs::{MetadataExt, OpenOptionsExt};
use std::os::unix::io::FromRawFd;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

extern "C" {
    fn inotify_init1(flags: i32) -> i32;
    fn inotify_add_watch(fd: i32, path: *const i8, mask: u32) -> i32;
}
const CLOSE_WRITE: u32 = 8;
const MOVED_TO: u32 = 128;
const IGNORED: u32 = 0x8000;
const MOVE_SELF: u32 = 0x800;
const OVERFLOW: u32 = 0x4000;

fn queue(mut data: &[u8], root: &Path) -> Option<BTreeSet<PathBuf>> {
    let mut pending = BTreeSet::new();
    while data.len() >= 16 {
        let mask = u32::from_ne_bytes(data[4..8].try_into().ok()?);
        let len = u32::from_ne_bytes(data[12..16].try_into().ok()?) as usize;
        if mask & (IGNORED | MOVE_SELF) != 0 || len > data.len()-16 { return None }
        if mask & OVERFLOW != 0 { eprintln!("OPPC download queue full. Recheck on open.") }
        let name = data[16..16+len].split(|b| *b == 0).next()?;
        data = &data[16+len..];
        if mask & (CLOSE_WRITE | MOVED_TO) == 0 || name.starts_with(b".") || name.contains(&b'/') { continue }
        let path = root.join(OsStr::from_bytes(name));
        if path.extension().is_some_and(|s| s.as_bytes().eq_ignore_ascii_case(b"deb")) {
            pending.insert(path);
        }
    }
    Some(pending)
}

fn stamp(m: &std::fs::Metadata) -> String {
    format!("{}:{}:{}:{}:{}:{}:{}",m.dev(),m.ino(),m.len(),m.mtime(),m.mtime_nsec(),m.ctime(),m.ctime_nsec())
}

fn review(path: &Path) -> io::Result<()> {
    // Linux armhf uses a different O_NOFOLLOW value from amd64.
    let nofollow = if cfg!(target_arch="arm") { 0o100000 } else { 0o400000 };
    if !path.symlink_metadata()?.is_file() { return Ok(()) }
    let file = OpenOptions::new().read(true).custom_flags(nofollow | 0o4000).open(path)?;
    let meta = file.metadata()?;
    if !meta.is_file() || meta.len()==0 || meta.len()>2*1024*1024*1024 { return Ok(()) }
    let before = stamp(&meta);
    // Stream from the open descriptor using the system OpenSSL implementation.
    let out = Command::new("/usr/bin/openssl").args(["dgst","-sha256","-binary"])
        .stdin(Stdio::from(file)).output()?;
    if !out.status.success() || out.stdout.len()!=32 || stamp(&path.symlink_metadata()?)!=before { return Ok(()) }
    let hex: String = out.stdout.iter().map(|b| format!("{b:02x}")).collect();
    Command::new("/usr/bin/python3").args(["-I","/usr/lib/lad/package_check.py"])
        .arg(path).arg(hex).arg(before).status()?;
    Ok(())
}

fn main() -> io::Result<()> {
    let root = PathBuf::from(std::env::args_os().nth(1).expect("Downloads directory"));
    let name = CString::new(root.as_os_str().as_bytes())?;
    // SAFETY: fd is uniquely owned by the File. name stays alive across the syscall.
    let fd = unsafe { inotify_init1(0x80000) };
    if fd<0 { return Err(io::Error::last_os_error()) }
    let mut input = unsafe { File::from_raw_fd(fd) };
    if unsafe { inotify_add_watch(fd,name.as_ptr().cast(),CLOSE_WRITE|MOVED_TO|MOVE_SELF) } < 0 {
        return Err(io::Error::last_os_error())
    }
    let mut buf = [0;16384];
    loop {
        let n = input.read(&mut buf)?;
        let Some(paths) = queue(&buf[..n],&root) else { break };
        for path in paths {
            if let Err(e) = review(&path) { eprintln!("OPPC download: {e}") }
        }
    }
    Ok(())
}

#[test]
fn filters_and_coalesces() {
    let mut bytes=Vec::new();
    for name in ["file.DEB","file.DEB","bad.deb.part",".tmp.deb","../file.deb","中文.deb"] {
        bytes.extend_from_slice(&0u32.to_ne_bytes());
        bytes.extend_from_slice(&MOVED_TO.to_ne_bytes());
        bytes.extend_from_slice(&0u32.to_ne_bytes());
        bytes.extend_from_slice(&(name.len() as u32).to_ne_bytes());
        bytes.extend_from_slice(name.as_bytes());
    }
    let paths=queue(&bytes,Path::new("/tmp")).unwrap();
    assert_eq!(paths.len(),2);
    assert!(paths.contains(Path::new("/tmp/中文.deb")));
    assert!(queue(&bytes[..18],Path::new("/tmp")).is_none());
}
