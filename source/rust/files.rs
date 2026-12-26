//! OPPC Files directory reader. One handle per worker, no shared directory cache.
//! The caller can stop between batches and drop the handle immediately.
use std::ffi::CStr;
use std::fs::{self, ReadDir};
use std::io::Write;
use std::os::raw::c_char;
use std::os::unix::ffi::OsStrExt;
use std::os::unix::fs::MetadataExt;
use std::path::Path;
use std::ptr;

const BATCH: usize = 96;

pub struct Directory {
    entries: ReadDir,
    hidden: bool,
    buffer: Vec<u8>,
}

impl Directory {
    fn open(path: &Path, hidden: bool) -> std::io::Result<Self> {
        Ok(Self {
            entries: fs::read_dir(path)?,
            hidden,
            buffer: Vec::with_capacity(8192),
        })
    }

    fn next_batch(&mut self) -> std::io::Result<bool> {
        self.buffer.clear();
        // Count attempted reads too. A directory containing only hidden files
        // must not delay cancellation until the last entry.
        for _ in 0..BATCH {
            let Some(entry) = self.entries.next() else {
                return Ok(false);
            };
            let entry = entry?;
            let name = entry.file_name();
            let Some(name) = name.to_str() else { continue };
            if !self.hidden && name.starts_with('.') {
                continue;
            }
            // Do not stat a symlink target for its size or timestamp. Display
            // the link itself even if its destination has disappeared.
            let Ok(meta) = entry.metadata() else { continue };
            let folder = meta.is_dir() || (meta.is_symlink() && entry.path().is_dir());
            let mut modified = meta.mtime();
            if modified < 0 && meta.mtime_nsec() != 0 {
                modified += 1; // match int(st_mtime) for pre-epoch files
            }
            // NUL is forbidden in a filename. Whitespace, including newline,
            // is valid. Only the first three spaces delimit numeric fields.
            write!(self.buffer, "{} {} {} {}\0", folder as u8, meta.len(), modified, name)?;
        }
        Ok(true)
    }
}

/// # Safety
/// path must point to a live NUL-terminated Unix pathname during this call.
/// Null on error. Release non-null results with oppc_dir_close_v1.
#[no_mangle]
pub unsafe extern "C" fn oppc_dir_open_v1(path: *const c_char, hidden: bool) -> *mut Directory {
    if path.is_null() {
        return ptr::null_mut();
    }
    let bytes = CStr::from_ptr(path).to_bytes();
    let path = Path::new(std::ffi::OsStr::from_bytes(bytes));
    match Directory::open(path, hidden) {
        Ok(dir) => Box::into_raw(Box::new(dir)),
        Err(_) => ptr::null_mut(),
    }
}

/// # Safety
/// dir must be owned exclusively by the caller. data and size are writable
/// output slots. Copy the bytes before advancing or closing the handle.
/// 1 = continue, 0 = final batch (may contain data), -1 = retry in Python.
#[no_mangle]
pub unsafe extern "C" fn oppc_dir_next_v1(
    dir: *mut Directory,
    data: *mut *const u8,
    size: *mut usize,
) -> i32 {
    if dir.is_null() || data.is_null() || size.is_null() {
        return -1;
    }
    let dir = &mut *dir;
    match dir.next_batch() {
        Ok(more) => {
            *data = dir.buffer.as_ptr();
            *size = dir.buffer.len();
            more as i32
        }
        Err(_) => -1,
    }
}

/// # Safety
/// Pass each handle returned by oppc_dir_open_v1 exactly once.
#[no_mangle]
pub unsafe extern "C" fn oppc_dir_close_v1(dir: *mut Directory) {
    if !dir.is_null() {
        drop(Box::from_raw(dir));
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::fs::symlink;
    #[test]
    fn directory_batch_boundaries() {
        let path = std::env::temp_dir().join(format!("oppc-files-{}", std::process::id()));
        fs::create_dir(&path).unwrap();
        for n in 0..BATCH*2 {
            fs::write(path.join(format!(".hidden{n}")), b"x").unwrap();
        }
        fs::write(path.join("a b\n中文"), b"xy").unwrap();
        symlink("missing", path.join("link")).unwrap();
        symlink(".", path.join("dir")).unwrap();
        for hidden in [false, true] {
            let mut dir = Directory::open(&path, hidden).unwrap();
            let mut rows = Vec::new();
            let mut rounds = 0;
            loop {
                let more = dir.next_batch().unwrap();
                rounds += 1;
                rows.extend_from_slice(&dir.buffer);
                if !more { break; }
            }
            assert_eq!(rounds, 3);
            let text = String::from_utf8(rows).unwrap();
            let entries: Vec<_> = text.split_terminator('\0').collect();
            assert_eq!(entries.len(), if hidden { BATCH*2+3 } else { 3 });
            assert!(entries.iter().any(|e|e.starts_with("1 ") && e.ends_with(" dir")));
            assert!(entries.iter().any(|e|e.starts_with("0 2 ") && e.ends_with(" a b\n中文")));
        }
        fs::remove_dir_all(path).unwrap();
    }
}
