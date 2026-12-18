use std::{fs,fmt::Write,os::unix::fs::MetadataExt,ffi::CString,os::raw::c_char};

fn parse(stat:&str)->Option<(&str,u64,u64,u64,char)> {
    let (prefix,tail)=stat.rsplit_once(')')?;
    let name=prefix.split_once('(')?.1;
    let mut fields=tail.split_ascii_whitespace();
    let state=fields.next()?.chars().next()?;
    let user:u64=fields.nth(10)?.parse().ok()?;
    let system:u64=fields.next()?.parse().ok()?;
    let start=fields.nth(6)?.parse().ok()?;
    let rss:i64=fields.nth(1)?.parse().ok()?;
    Some((name,start,user.checked_add(system)?,rss.max(0) as u64,state))
}

// Transfer a single allocation per snapshot. Only the name may contain whitespace.
#[no_mangle]
pub extern "C" fn oppc_snapshot_v1()->*mut c_char {
    let mut rows=String::with_capacity(16384);
    let Ok(dirs)=fs::read_dir("/proc") else {return std::ptr::null_mut()};
    for dir in dirs.flatten() {
        let Ok(pid)=dir.file_name().to_string_lossy().parse::<u32>() else {continue};
        let Ok(meta)=dir.metadata() else {continue};
        let Ok(bytes)=fs::read(dir.path().join("stat")) else {continue};
        let text=String::from_utf8_lossy(&bytes);
        let Some((name,start,ticks,rss,state))=parse(&text) else {continue};
        let _=write!(rows,"{pid} {start} {ticks} {rss} {state} {} ",meta.uid());
        for b in name.bytes(){let _=write!(rows,"{b:02x}");}
        rows.push('\n');
    }
    CString::new(rows).map_or(std::ptr::null_mut(),CString::into_raw)
}

// Only pass a live pointer returned by oppc_snapshot_v1, exactly once.
#[no_mangle]
pub unsafe extern "C" fn oppc_free_v1(p:*mut c_char) {
    if !p.is_null(){drop(CString::from_raw(p));}
}
#[test]
fn stat_fields(){
    assert_eq!(parse("7 (a ) b) S 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 -21"),
               Some(("a ) b",19,23,0,'S')));
    assert!(parse("7 (gone)").is_none());
}
