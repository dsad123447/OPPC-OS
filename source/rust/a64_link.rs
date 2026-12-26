//! Bounded eager ELF linker. Dependencies must be supplied explicitly.
//! Never searches the host filesystem using paths from guest memory.
use super::*;
use std::collections::BTreeMap;

fn num(data: &[u8], i: usize) -> Result<u64> {
    Ok(u64::from_le_bytes(field(data, i)?))
}
fn addr(base: u64, off: u64) -> Result<u64> {
    base.checked_add(off).ok_or(BAD_ADDR)
}
#[derive(Default)]
struct Image {
    base: u64,
    entry: u64,
    tags: BTreeMap<u64, u64>,
    needed: Vec<u64>,
    tls: Option<(u64, u64, u64, u64)>,
}
impl Image {
    fn symbol_count(&self, m: &Memory) -> Result<u32> {
        if self.tags.contains_key(&4) {
            return Ok(u32::from_le_bytes(field(m.read(self.ptr(4)?, 8, 4)?, 4)?));
        }
        // GNU hash buckets are ordered groups of dynamic symbols. The last
        // group's low-bit terminator determines the dynamic symbol count.
        let g = self.ptr(0x6fff_fef5)?;
        let h = m.read(g, 16, 4)?;
        let buckets = u32::from_le_bytes(field(h, 0)?) as u64;
        let start = u32::from_le_bytes(field(h, 4)?) as u64;
        let bloom = u32::from_le_bytes(field(h, 8)?) as u64;
        if buckets > 65536 || start > 8192 {
            return Err("GNU hash limit");
        }
        let table = addr(g, 16 + bloom * 8)?;
        let mut n = 0;
        for b in m.read(table, buckets * 4, 4)?.chunks_exact(4) {
            n = n.max(u32::from_le_bytes(field(b, 0)?) as u64);
        }
        if n == 0 {
            return Ok(start as u32);
        }
        if n < start {
            return Err(BAD);
        }
        while n < 8192 {
            let off = addr(table, (buckets + n - start) * 4)?;
            n += 1;
            if m.read(off, 4, 4)?[0] & 1 != 0 {
                return Ok(n as u32);
            }
        }
        Err("GNU symbol limit")
    }
    fn tag(&self, key: u64) -> u64 {
        *self.tags.get(&key).unwrap_or(&0)
    }
    fn ptr(&self, key: u64) -> Result<u64> {
        addr(self.base, *self.tags.get(&key).ok_or(BAD)?)
    }
    fn name<'a>(&self, m: &'a Memory, index: u64) -> Result<&'a str> {
        let size = self.tag(10).checked_sub(index).ok_or(BAD)?.min(256);
        let b = m.read(addr(self.ptr(5)?, index)?, size, 4)?;
        let end = b.iter().position(|x| *x == 0).ok_or(BAD)?;
        std::str::from_utf8(&b[..end]).map_err(|_| BAD)
    }
    fn symbol<'a>(&self, m: &'a Memory, i: u64) -> Result<&'a [u8]> {
        if i >= 65536 || self.tag(11) != 24 {
            return Err("unsupported symbol table");
        }
        m.read(addr(self.ptr(6)?, i * 24)?, 24, 4)
    }
    fn relocate(&self, m: &mut Memory, exports: &BTreeMap<String, u64>) -> Result<()> {
        for (tag, size) in [(7, self.tag(8)), (23, self.tag(2))] {
            if size == 0 {
                continue;
            }
            if size % 24 != 0
                || size > 65536 * 24
                || (tag == 7 && self.tag(9) != 24)
                || (tag == 23 && self.tag(20) != 7)
            {
                return Err("invalid RELA");
            }
            let table = self.ptr(tag)?;
            for i in 0..size / 24 {
                let r = m.read(addr(table, 24 * i)?, 24, 4)?;
                let target = addr(self.base, num(r, 0)?)?;
                let info = num(r, 8)?;
                let addend = num(r, 16)?;
                let value = match info as u32 {
                    0 => continue,
                    1027 => self.base, // RELATIVE
                    257 | 1025 | 1026 => {
                        // ABS64, GLOB_DAT, JUMP_SLOT
                        let sym = self.symbol(m, info >> 32)?;
                        if u16::from_le_bytes(field(sym, 6)?) != 0 {
                            addr(self.base, num(sym, 8)?)?
                        } else {
                            let name = self.name(m, u32::from_le_bytes(field(sym, 0)?) as u64)?;
                            match exports.get(name) {
                                Some(v) => *v,
                                None if sym[4] >> 4 == 2 => 0,
                                None => return Err("unresolved symbol"),
                            }
                        }
                    }
                    _ => return Err("unsupported AArch64 relocation"),
                };
                let mut word = value.wrapping_add(addend);
                m.transfer(target, 8, &mut word, false)?;
            }
        }
        Ok(())
    }
}

fn map(file: &[u8], index: usize, m: &mut Memory, remaining: &mut u64) -> Result<Image> {
    if file.starts_with(b"\x7fELF\x01\x01") && file.get(18..20) == Some(&[3, 0]) {
        return Err("i386 executable: A64 cannot execute x86 code");
    }
    let kind = u16::from_le_bytes(field(file, 16)?);
    if file.get(..7) != Some(b"\x7fELF\x02\x01\x01")
        || !(kind == 3 || (index == 0 && kind == 2))
        || u16::from_le_bytes(field(file, 18)?) != 183
        || u32::from_le_bytes(field(file, 20)?) != 1
        || u16::from_le_bytes(field(file, 52)?) != 64
        || u16::from_le_bytes(field(file, 54)?) != 56
    {
        return Err(BAD);
    }
    let base = if kind == 3 {
        (index as u64 + 1) << 32
    } else {
        0
    };
    let mut img = Image {
        base,
        entry: addr(base, num(file, 24)?)?,
        ..Default::default()
    };
    let count = u16::from_le_bytes(field(file, 56)?);
    if !(1..=64).contains(&count) {
        return Err(BAD);
    }
    for p in bytes(file, num(file, 32)?, 56 * count as u64)?.chunks_exact(56) {
        let start = num(p, 8)?;
        let size = num(p, 32)?;
        match u32::from_le_bytes(field(p, 0)?) {
            1 => (),
            2 => {
                if size > 65536 || size % 16 != 0 {
                    return Err(BAD);
                }
                for d in bytes(file, start, size)?.chunks_exact(16) {
                    let tag = num(d, 0)?;
                    let val = num(d, 8)?;
                    match tag {
                        0 => break,
                        1 if img.needed.len() < 64 => img.needed.push(val),
                        1 => return Err("dependency limit"),
                        _ => {
                            img.tags.insert(tag, val);
                        }
                    }
                }
                continue;
            }
            3 => {
                if bytes(file, start, size)? != b"/lib/ld-linux-aarch64.so.1\0" {
                    return Err("unsupported interpreter");
                }
                continue;
            }
            7 => {
                let align = num(p, 48)?.max(1);
                let total = num(p, 40)?;
                if img.tls.is_some()
                    || size > total
                    || total > 1048576
                    || align > 4096
                    || !align.is_power_of_two()
                    || num(p, 16)? % align != 0
                {
                    return Err("unsupported TLS layout");
                }
                img.tls = Some((addr(base, num(p, 16)?)?, size, total, align));
                continue;
            }
            _ => continue,
        }
        let flags = u32::from_le_bytes(field(p, 4)?);
        let vaddr = addr(base, num(p, 16)?)?;
        let memsz = num(p, 40)?;
        if size > memsz || flags & 3 == 3 {
            return Err(BAD);
        }
        *remaining = remaining.checked_sub(memsz).ok_or("memory limit")?;
        let end = addr(vaddr, memsz)?;
        if m.0
            .iter()
            .any(|s| vaddr < s.base + s.data.len() as u64 && s.base < end)
        {
            return Err("overlapping segments");
        }
        let mut data = vec![0; memsz as usize];
        data[..size as usize].copy_from_slice(bytes(file, start, size)?);
        m.0.push(Segment {
            base: vaddr,
            flags,
            data,
        });
    }
    if kind == 3 && img.tags.is_empty() {
        return Err("ET_DYN without dynamic metadata");
    }
    Ok(img)
}

pub(super) fn load(file: &[u8], libs: &[Vec<u8>]) -> Result<(u64, Memory, u64)> {
    let mut m = Memory(vec![Segment {
        base: STACK_TOP - STACK_SIZE as u64,
        flags: 6,
        data: vec![0; STACK_SIZE],
    }]);
    let mut remaining = 32 * 1024 * 1024;
    let mut images = vec![map(file, 0, &mut m, &mut remaining)?];
    let mut exports = BTreeMap::new();
    let mut names = Vec::new();
    for (i, data) in libs.iter().enumerate() {
        let img = map(data, i + 1, &mut m, &mut remaining)?;
        let soname = img.name(&m, img.tag(14))?;
        if soname.is_empty() || names.contains(&soname.to_owned()) {
            return Err("missing or duplicate SONAME");
        }
        names.push(soname.to_owned());
        let count = img.symbol_count(&m)?;
        if count > 8192 {
            return Err("symbol limit");
        }
        for n in 1..count {
            let sym = img.symbol(&m, n as u64)?;
            if sym[4] >> 4 == 1
                && matches!(sym[4] & 15, 1 | 2)
                && u16::from_le_bytes(field(sym, 6)?) != 0
            {
                let name = img.name(&m, u32::from_le_bytes(field(sym, 0)?) as u64)?;
                exports
                    .entry(name.to_owned())
                    .or_insert(addr(img.base, num(sym, 8)?)?);
            }
        }
        images.push(img);
    }
    let mut missing = false;
    for img in &images {
        for &id in &img.needed {
            let name = img.name(&m, id)?;
            if !names.iter().any(|s| s == name) {
                eprintln!("missing DT_NEEDED: {name:?}");
                missing = true;
            }
        }
    }
    if missing {
        return Err("missing ARM64 libraries");
    }
    for (index, img) in images.iter().enumerate() {
        if index != 0 && img.tls.is_some() {
            return Err("shared-library TLS unsupported");
        }
        if img.tag(0x6fff_fffe) != 0 {
            return Err("DT_VERNEED: versioned library symbols unsupported");
        }
        if [12, 13, 17, 25, 26, 32, 36, 0x6fff_fffe]
            .iter()
            .any(|k| img.tag(*k) != 0)
        {
            return Err("unsupported TLS, initialization, symbol versions or relocation format");
        }
        img.relocate(&mut m, &exports)?;
    }
    // AArch64 variant I: the executable local-exec block follows the
    // 16-byte TCB. Copy initialized bytes after relocations, zero .tbss.
    let mut tp = 0;
    if let Some((src, size, total, alignment)) = images[0].tls {
        let off = 16u64.max(alignment) as usize;
        let mut data = vec![0; off + total as usize];
        if size > 0 {
            data[off..off + size as usize].copy_from_slice(m.read(src, size, 4)?);
        }
        tp = 0x7000_0000_0000;
        if m.0
            .iter()
            .any(|s| tp < s.base + s.data.len() as u64 && s.base < tp + data.len() as u64)
        {
            return Err("TLS address conflict");
        }
        m.0.push(Segment {
            base: tp,
            flags: 6,
            data,
        });
    }
    Ok((images[0].entry, m, tp))
}
