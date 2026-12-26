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

fn system_sample() -> Option<[i64; 7]> {
    let stat = fs::read_to_string("/proc/stat").ok()?;
    let mut fields = stat.lines().next()?.split_ascii_whitespace();
    if fields.next()? != "cpu" {return None}
    let mut out = [0i64; 7];
    for i in 0..8 {
        let value = fields.next()?.parse::<i64>().ok()?;
        out[0] += value;
        if i == 3 || i == 4 {out[1] += value}
    }
    let mem = fs::read_to_string("/proc/meminfo").ok()?;
    for line in mem.lines() {
        let mut words = line.split_ascii_whitespace();
        let idx = match words.next() {
            Some("MemTotal:") => 2, Some("MemAvailable:") => 3,
            Some("SwapTotal:") => 4, Some("SwapFree:") => 5, _ => continue
        };
        out[idx] = words.next()?.parse::<i64>().ok()?.checked_mul(1024)?;
    }
    if out[2]<=0 || out[3]>out[2] {return None}
    out[6] = i64::MIN;
    if let Ok(entries) = fs::read_dir("/sys/class/thermal") {
        let mut zones: Vec<_> = entries.flatten().filter(|z|
            z.file_name().to_string_lossy().starts_with("thermal_zone")).map(|z|z.path()).collect();
        zones.sort();
        for zone in zones {
            if let Some(value) = fs::read_to_string(zone.join("temp")).ok()
                .and_then(|s|s.trim().parse::<i64>().ok()).filter(|v|(-50000..=150000).contains(v)) {
                out[6]=value;
                break
            }
        }
    }
    Some(out)
}

/// Caller supplies seven writable i64 slots. Temperature is in millidegrees.
#[no_mangle]
pub unsafe extern "C" fn oppc_system_v1(dst:*mut i64,len:usize)->bool {
    if dst.is_null() || len<7 {return false}
    let Some(values)=system_sample() else {return false};
    std::ptr::copy_nonoverlapping(values.as_ptr(),dst,7);
    true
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
