//! Activation for the three frequent desktop shortcuts. Same CLI as oppc-quick.
//! Uses the existing session bus. No service is started and no path crosses it.
use std::env;
use std::ffi::{c_char, c_int, c_void, CStr, OsStr};
use std::os::unix::process::CommandExt;
use std::process::{Command, ExitCode, Stdio};
use std::ptr;

#[link(name = "libsystemd.so.0", kind = "dylib", modifiers = "+verbatim")]
extern "C" {
    fn sd_bus_open_user(bus: *mut *mut c_void) -> c_int;
    fn sd_bus_unref(bus: *mut c_void) -> *mut c_void;
    fn sd_bus_call_method(
        bus: *mut c_void, dest: *const c_char, path: *const c_char,
        interface: *const c_char, member: *const c_char,
        error: *mut c_void, reply: *mut *mut c_void, signature: *const c_char, ...
    ) -> c_int;
}

fn action(name: &OsStr) -> Option<(&'static CStr, &'static str)> {
    match name.to_str()? {
        "start" => Some((c"Start", "/usr/bin/lad-start")),
        "files" => Some((c"Files", "/usr/bin/oppc-home")),
        "settings" => Some((c"Settings", "/usr/bin/lad-settings")),
        _ => None,
    }
}

fn activate(method: &CStr) -> bool {
    let mut bus = ptr::null_mut();
    // SAFETY: libsystemd writes one owned bus on success. All method names
    // are static C strings. The method has no parameters or output values.
    unsafe {
        if sd_bus_open_user(&mut bus) < 0 {
            return false;
        }
        let status = sd_bus_call_method(
            bus, c"org.oppc.Widgets".as_ptr(), c"/org/oppc/Shell1".as_ptr(),
            c"org.oppc.Shell1".as_ptr(), method.as_ptr(),
            ptr::null_mut(), ptr::null_mut(), c"".as_ptr(),
        );
        sd_bus_unref(bus);
        status >= 0
    }
}

fn main() -> ExitCode {
    let mut args = env::args_os().skip(1);
    let Some((method, path)) = args.next().as_deref().and_then(action) else {
        return ExitCode::from(2);
    };
    if args.len() == 0 && env::var_os("DBUS_SESSION_BUS_ADDRESS").is_some_and(|v| !v.is_empty()) {
        if activate(method) {
            return ExitCode::SUCCESS;
        }
        // A standalone menu can still be warm with all desktop cards disabled.
        if method == c"Start" && Command::new("/usr/bin/gdbus")
            .args(["call","--session","--dest","org.lad.Start","--object-path","/org/lad/Start",
                   "--method","org.freedesktop.Application.Activate","{}"])
            .stdout(Stdio::null()).stderr(Stdio::null())
            .status().is_ok_and(|s| s.success()) {
            return ExitCode::SUCCESS;
        }
    }
    // Preserve the original argument bytes, including spaces and non-UTF8 paths.
    let error = Command::new(path).args(args).exec();
    eprintln!("{}: {}", path, error);
    ExitCode::from(127)
}

#[test]
fn shortcuts_only() {
    assert_eq!(action(OsStr::new("files")), Some((c"Files", "/usr/bin/oppc-home")));
    assert_eq!(action(OsStr::new("settings")).unwrap().0, c"Settings");
    assert_eq!(action(OsStr::new("start")).unwrap().0, c"Start");
    assert!(action(OsStr::new("/usr/bin/sh")).is_none());
    assert!(action(OsStr::new("files --home")).is_none());
}
