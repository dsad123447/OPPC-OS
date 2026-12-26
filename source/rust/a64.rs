//! OPPC A64 lab: a bounded interpreter for small static AArch64 Linux demos.
//! Guest addresses remain u64 even when the host is armhf. No syscall forwarding.
use std::{
    fs::File,
    io::{Read, Write},
    process::ExitCode,
};

type Result<T> = std::result::Result<T, &'static str>;
const MAX_FILE: usize = 16 * 1024 * 1024;
const BAD: &str = "expected little-endian AArch64 ELF64";
const BAD_ADDR: &str = "invalid guest address or permissions";

fn bytes(data: &[u8], offset: u64, size: u64) -> Result<&[u8]> {
    let end = offset.checked_add(size).ok_or(BAD_ADDR)?;
    if end > data.len() as u64 {
        return Err(BAD_ADDR);
    }
    Ok(&data[offset as usize..end as usize])
}

fn field<const N: usize>(data: &[u8], offset: usize) -> Result<[u8; N]> {
    data.get(offset..offset + N)
        .ok_or(BAD)?
        .try_into()
        .map_err(|_| BAD)
}

const STACK_TOP: u64 = 0x0000_7fff_ffff_f000;
const STACK_SIZE: usize = 256 * 1024;
struct Segment {
    base: u64,
    flags: u32,
    data: Vec<u8>,
}

struct Memory(Vec<Segment>);
impl Memory {
    fn region(&self, addr: u64, len: u64, flag: u32) -> Result<(usize, usize)> {
        for (i, s) in self.0.iter().enumerate() {
            if let Some(off) = addr.checked_sub(s.base) {
                if s.flags & flag != 0
                    && off
                        .checked_add(len)
                        .is_some_and(|n| n <= s.data.len() as u64)
                {
                    return Ok((i, off as usize));
                }
            }
        }
        Err(BAD_ADDR)
    }
    fn read(&self, addr: u64, len: u64, flag: u32) -> Result<&[u8]> {
        let (i, off) = self.region(addr, len, flag)?;
        Ok(&self.0[i].data[off..off + len as usize])
    }
    fn transfer(&mut self, addr: u64, size: usize, reg: &mut u64, load: bool) -> Result<()> {
        if load {
            let mut raw = [0u8; 8];
            raw[..size].copy_from_slice(self.read(addr, size as u64, 4)?);
            *reg = u64::from_le_bytes(raw);
        } else {
            let (i, off) = self.region(addr, size as u64, 2)?;
            self.0[i].data[off..off + size].copy_from_slice(&reg.to_le_bytes()[..size]);
        }
        Ok(())
    }
}

mod a64_link;
mod a64_os;

fn read_file(path: &std::path::Path) -> Result<Vec<u8>> {
    let mut data = Vec::new();
    let file = File::open(path).map_err(|_| "cannot open file")?;
    if !file.metadata().map_err(|_| "cannot stat file")?.is_file() {
        return Err("expected regular file");
    }
    file.take(MAX_FILE as u64 + 1)
        .read_to_end(&mut data)
        .map_err(|_| "cannot read file")?;
    if data.len() > MAX_FILE {
        return Err("ELF file exceeds 16 MiB");
    }
    Ok(data)
}

// Sign extend an immediate relative to the current instruction, not PC+4.
fn relative(pc: u64, imm: u32, bits: u32, scale: u32) -> u64 {
    let signed = ((imm << (32 - bits)) as i32) >> (32 - bits);
    pc.wrapping_add(((signed as i64) << scale) as u64)
}

fn shift(v: u64, op: u32, mask: u64) -> Result<u64> {
    let amount = (op >> 10) & 63;
    if amount >= mask.count_ones() {
        return Err("invalid shift");
    }
    match (op >> 22) & 3 {
        0 => Ok((v << amount) & mask),
        1 => Ok((v & mask) >> amount),
        2 => Ok(if mask == u64::MAX {
            ((v as i64) >> amount) as u64
        } else {
            ((v as i32) >> amount) as u32 as u64
        }),
        _ => Err("unsupported shift"),
    }
}

fn run(file: &[u8], libs: &[Vec<u8>], frame: bool, out: &mut impl Write) -> Result<u8> {
    let (mut pc, mut mem, mut tp) = a64_link::load(file, libs)?;
    let mut sp = STACK_TOP - 64; // zero argc, argv, envp, AT_NULL
    let mut flags = [false; 4]; // N Z C V
    let mut x = [0u64; 32];
    use a64_os::{Scheduler, Task};
    let mut sched = Scheduler::default();
    let mut tid = 100;
    let mut budget = if frame { 30720u64 * 8 } else { 65536 };
    let mut switch = false;
    let mut save = true;
    for step in 0..if frame { 2_000_000u64 } else { 100_000u64 } {
        if switch || (step % 256 == 0 && !sched.ready.is_empty()) {
            if save {
                sched.ready.push_back(Task {
                    pc,
                    sp,
                    flags,
                    x,
                    tid,
                    tp,
                });
            }
            Task {
                pc,
                sp,
                flags,
                x,
                tid,
                tp,
            } = sched.ready.pop_front().ok_or("guest thread deadlock")?;
            switch = false;
            save = true;
        }
        if pc & 3 != 0 {
            return Err("unaligned PC");
        }
        let op = u32::from_le_bytes(field(mem.read(pc, 4, 1)?, 0)?);
        let mut next = pc.wrapping_add(4);
        let rd = (op & 31) as usize;
        let rn = ((op >> 5) & 31) as usize;
        let rm = ((op >> 16) & 31) as usize;
        let mask = if op >> 31 == 1 {
            u64::MAX
        } else {
            u32::MAX as u64
        };
        if op & 0xffff_ffe0 == 0xd53b_d040 {
            // MRS TPIDR_EL0
            x[rd] = tp;
        } else if op & 0xffff_ffe0 == 0xd51b_d040 {
            // MSR TPIDR_EL0
            tp = x[rd];
        } else if op == 0xd503201f || op == 0xd5033bbf { // NOP, DMB ISH
        } else if op & 0x7fe0_8000 == 0x1b00_0000 {
            // MADD/MUL
            x[rd] = x[rn]
                .wrapping_mul(x[rm])
                .wrapping_add(x[((op >> 10) & 31) as usize])
                & mask;
        } else if op & 0x7fe0_fc00 == 0x1ac0_0800 {
            // UDIV
            x[rd] = (x[rn] & mask).checked_div(x[rm] & mask).unwrap_or(0);
        } else if op & 0x7f80_0000 == 0x5280_0000 {
            // MOVZ
            let shift = ((op >> 21) & 3) * 16;
            if shift >= 32 && mask != u64::MAX {
                return Err("invalid MOVZ");
            }
            x[rd] = u64::from((op >> 5) & 0xffff) << shift;
        } else if op & 0x7f80_0000 == 0x7280_0000 {
            // MOVK
            let shift = ((op >> 21) & 3) * 16;
            if shift >= 32 && mask != u64::MAX {
                return Err("invalid MOVK");
            }
            x[rd] =
                ((x[rd] & !(0xffffu64 << shift)) | (u64::from((op >> 5) & 0xffff) << shift)) & mask;
        } else if op & 0x1f00_0000 == 0x1000_0000 {
            // ADR/ADRP
            let imm = ((op >> 3) & 0x1f_fffc) | ((op >> 29) & 3);
            x[rd] = if op >> 31 == 0 {
                relative(pc, imm, 21, 0)
            } else {
                relative(pc & !4095, imm, 21, 12)
            };
        } else if op & 0x3a00_0000 == 0x2800_0000 && op & 0x4400_0000 == 0 {
            // Integer STP/LDP, offset and pre/post indexing.
            let mode = (op >> 23) & 3;
            let second = ((op >> 10) & 31) as usize;
            let load = op & (1 << 22) != 0;
            if mode == 0
                || (load && rd == second)
                || (mode != 2 && rn != 31 && (rn == rd || rn == second))
            {
                return Err("unsupported pair");
            }
            let scale = 2 + (op >> 31);
            let width = 1usize << scale;
            let base = if rn == 31 { sp } else { x[rn] };
            if rn == 31 && base & 15 != 0 {
                return Err("unaligned stack");
            }
            let updated = relative(base, (op >> 15) & 127, 7, scale);
            let addr = if mode == 1 { base } else { updated };
            mem.transfer(addr, width, &mut x[rd], load)?;
            mem.transfer(
                addr.checked_add(width as u64).ok_or(BAD_ADDR)?,
                width,
                &mut x[second],
                load,
            )?;
            if mode != 2 {
                if rn == 31 {
                    sp = updated;
                } else {
                    x[rn] = updated;
                }
            }
        } else if op & 0x3e80_0000 == 0x3800_0000 && (op & (1 << 24) != 0 || op & (1 << 21) == 0) {
            // Integer LDR/STR, including byte/halfword and unscaled forms.
            let scale = op >> 30;
            let base = if rn == 31 { sp } else { x[rn] };
            if rn == 31 && base & 15 != 0 {
                return Err("unaligned stack");
            }
            let (updated, mode) = if op & (1 << 24) != 0 {
                (base.wrapping_add(u64::from((op >> 10) & 4095) << scale), 0)
            } else {
                (relative(base, (op >> 12) & 511, 9, 0), (op >> 10) & 3)
            };
            if mode == 2 || (mode != 0 && rn == rd && rn != 31) {
                return Err("unsupported indexing");
            }
            mem.transfer(
                if mode == 1 { base } else { updated },
                1 << scale,
                &mut x[rd],
                op & (1 << 22) != 0,
            )?;
            if mode != 0 {
                if rn == 31 {
                    sp = updated;
                } else {
                    x[rn] = updated;
                }
            }
        } else if op & 0x1f80_0000 == 0x1100_0000 || op & 0x1f20_0000 == 0x0b00_0000 {
            // ADD(S), SUB(S), CMP. Only immediate encoding accepts SP.
            let immediate = op & (1 << 28) != 0;
            let set = op & (1 << 29) != 0;
            let sub = op & (1 << 30) != 0;
            let a = (if immediate && rn == 31 { sp } else { x[rn] }) & mask;
            let b = if immediate {
                u64::from((op >> 10) & 4095) << (12 * ((op >> 22) & 1))
            } else {
                shift(x[rm], op, mask)?
            };
            let value = (if sub {
                a.wrapping_sub(b)
            } else {
                a.wrapping_add(b)
            }) & mask;
            if set {
                let sign = mask ^ (mask >> 1);
                let overflow = (a ^ value) & (if sub { a ^ b } else { !(a ^ b) }) & sign != 0;
                flags = [
                    value & sign != 0,
                    value == 0,
                    if sub { a >= b } else { value < a },
                    overflow,
                ];
            }
            if immediate && !set && rd == 31 {
                sp = value;
            } else {
                x[rd] = value;
            }
        } else if op & 0x1f20_0000 == 0x0a00_0000 {
            let b = shift(x[rm], op, mask)?;
            x[rd] = match (op >> 29) & 3 {
                0 => x[rn] & b,
                1 => x[rn] | b,
                2 => x[rn] ^ b,
                _ => return Err("unsupported logical flags"),
            } & mask;
        } else if op & 0xffe0_fc00 == 0x9ba0_7c00 {
            // UMULL
            x[rd] = (x[rn] as u32 as u64) * (x[rm] as u32 as u64);
        } else if op & 0xffc0_fc00 == 0xd340_fc00 || op & 0xffe0_fc00 == 0x5300_7c00 {
            x[rd] = (x[rn] & mask) >> ((op >> 16) & 63);
        } else if op & 0xff00_0010 == 0x5400_0000 {
            let [n, z, c, v] = flags;
            let cond = op & 15;
            let test = [z, c, n, v, c && !z, n == v, !z && n == v, true][(cond >> 1) as usize];
            if cond == 15 || test != (cond & 1 != 0) {
                next = relative(pc, (op >> 5) & 0x7ffff, 19, 2);
            }
        } else if op & 0x7c00_0000 == 0x1400_0000 {
            // B, BL
            if op >> 31 != 0 {
                x[30] = next;
            }
            next = relative(pc, op & 0x03ff_ffff, 26, 2);
        } else if matches!(op & 0xffff_fc1f, 0xd65f_0000 | 0xd61f_0000 | 0xd63f_0000) {
            let target = x[rn];
            if op & 0xffff_fc1f == 0xd63f_0000 {
                x[30] = next;
            }
            next = target;
        } else if op & 0x7e00_0000 == 0x3400_0000 {
            // CBZ/CBNZ
            if (x[rd] & mask != 0) == (op & (1 << 24) != 0) {
                next = relative(pc, (op >> 5) & 0x7ffff, 19, 2);
            }
        } else if op == 0xd400_0001 {
            // SVC #0
            match x[8] {
                94 => return Ok(x[0] as u8),
                93 => {
                    if sched.ready.is_empty() && !sched.blocked() {
                        return Ok(x[0] as u8);
                    }
                    save = false;
                    switch = true;
                }
                172 => x[0] = 100, // getpid
                178 => x[0] = tid,
                124 => {
                    x[0] = 0;
                    switch = true;
                } // sched_yield
                113 if x[0] == 1 => {
                    // CLOCK_MONOTONIC, simulated
                    let mut ns = step * 100;
                    mem.transfer(x[1], 8, &mut 0, false)?;
                    mem.transfer(x[1].checked_add(8).ok_or(BAD_ADDR)?, 8, &mut ns, false)?;
                    x[0] = 0;
                }
                222 => x[0] = a64_os::mmap(&mut mem, &x)?,
                220 if matches!(x[0] & !0x80000, 0x10f00 | 0x50f00) => {
                    // VM|FS|FILES|SIGHAND|THREAD
                    let mut child = Task {
                        pc: next,
                        sp: x[1],
                        flags,
                        x,
                        tid,
                        tp,
                    };
                    if x[0] & 0x80000 != 0 {
                        child.tp = x[3];
                    }
                    child.x[0] = 0;
                    x[0] = sched.spawn(child, &mem)?;
                }
                98 if x[0] % 4 == 0 => {
                    // FUTEX_WAIT/WAKE, optional PRIVATE_FLAG
                    let addr = x[0];
                    let value = u32::from_le_bytes(field(mem.read(addr, 4, 4)?, 0)?) as u64;
                    match x[1] {
                        0 | 128 if x[3] == 0 => {
                            if value != x[2] {
                                x[0] = (-11i64) as u64;
                            } else {
                                x[0] = 0;
                                sched.wait(
                                    addr,
                                    Task {
                                        pc: next,
                                        sp,
                                        flags,
                                        x,
                                        tid,
                                        tp,
                                    },
                                );
                                save = false;
                                switch = true;
                            }
                        }
                        1 | 129 => x[0] = sched.wake(addr, x[2]),
                        _ => return Err("unsupported futex"),
                    }
                }
                64 if x[0] == 1 && x[2] <= budget => {
                    if x[2] > 0 {
                        let msg = mem.read(x[1], x[2], 4)?;
                        if !frame
                            && !msg
                                .iter()
                                .all(|b| b.is_ascii_graphic() || b" \n\t".contains(b))
                        {
                            return Err("only plain ASCII output supported");
                        }
                        out.write_all(msg).map_err(|_| "output failed")?;
                        budget -= x[2];
                    }
                    x[0] = x[2];
                }
                _ => return Err("unsupported syscall or output limit"),
            }
        } else {
            eprintln!("pc={pc:#x} op={op:08x}");
            return Err("unsupported A64 instruction");
        }
        x[31] = 0; // XZR
        pc = next;
    }
    Err("instruction limit")
}

fn main() -> ExitCode {
    let result = (|| {
        let mut args = std::env::args_os().skip(1);
        let mut libs = Vec::new();
        let mut frame = false;
        while let Some(arg) = args.next() {
            if arg == "--lib" && libs.len() < 12 {
                let path = args.next().ok_or("expected library path")?;
                let lib = read_file(path.as_ref())?;
                if libs.iter().map(Vec::len).sum::<usize>() + lib.len() > 32 * 1024 * 1024 {
                    return Err("library size limit");
                }
                libs.push(lib);
            } else if arg == "--rgb" {
                frame = true;
            } else if args.next().is_none() {
                let data = read_file(arg.as_ref())?;
                if frame && std::io::IsTerminal::is_terminal(&std::io::stdout()) {
                    return Err("redirect RGB output to a file or viewer");
                }
                return run(&data, &libs, frame, &mut std::io::stdout().lock());
            } else {
                break;
            }
        }
        Err("usage: oppc-a64 [--lib FILE.so] [--rgb] FILE.elf")
    })();
    match result {
        Ok(code) => ExitCode::from(code),
        Err(msg) => {
            eprintln!("OPPC A64: {msg}");
            ExitCode::from(125)
        }
    }
}
