//! Cooperative guest tasks. All task state, time and memory are virtual.
use super::*;
use std::collections::VecDeque;

#[derive(Clone)]
pub(super) struct Task {
    pub pc: u64,
    pub sp: u64,
    pub flags: [bool; 4],
    pub x: [u64; 32],
    pub tid: u64,
    pub tp: u64,
}
#[derive(Default)]
pub(super) struct Scheduler {
    pub ready: VecDeque<Task>,
    waiting: VecDeque<(u64, Task)>,
    next_id: u64,
}

impl Scheduler {
    pub fn spawn(&mut self, child: Task, mem: &Memory) -> Result<u64> {
        if child.sp < 16 || child.sp & 15 != 0 {
            return Err("invalid child stack");
        }
        mem.region(child.sp - 16, 16, 2)?;
        if self.ready.len() + self.waiting.len() >= 7 || self.next_id >= 64 {
            return Err("thread limit");
        }
        self.next_id += 1;
        let tid = 100 + self.next_id;
        self.ready.push_back(Task { tid, ..child });
        Ok(tid)
    }
    pub fn wait(&mut self, addr: u64, task: Task) {
        self.waiting.push_back((addr, task));
    }
    pub fn wake(&mut self, addr: u64, n: u64) -> u64 {
        let mut woken = 0;
        for _ in 0..self.waiting.len() {
            if let Some((a, t)) = self.waiting.pop_front() {
                if a == addr && woken < n {
                    self.ready.push_back(t);
                    woken += 1;
                } else {
                    self.waiting.push_back((a, t));
                }
            }
        }
        woken
    }
    pub fn blocked(&self) -> bool {
        !self.waiting.is_empty()
    }
}

pub(super) fn mmap(mem: &mut Memory, x: &[u64; 32]) -> Result<u64> {
    // Anonymous private mappings only. No executable memory.
    if x[0] != 0 || x[1] == 0 || x[2] & !3 != 0 || x[3] != 0x22 || x[5] != 0 {
        return Err("unsupported mmap");
    }
    let size = x[1].checked_add(4095).ok_or(BAD_ADDR)? & !4095;
    if mem.0.len() >= 128
        || size > 16 * 1024 * 1024
        || mem.0.iter().map(|s| s.data.len() as u64).sum::<u64>() + size > 48 * 1024 * 1024
    {
        return Err("memory limit");
    }
    let mut base = 0x4000_0000_0000u64;
    while mem
        .0
        .iter()
        .any(|s| s.base < base + size && base < s.base + s.data.len() as u64)
    {
        base += 0x200_0000;
    }
    mem.0.push(Segment {
        base,
        flags: (((x[2] & 1) << 2) | (x[2] & 2)) as u32,
        data: vec![0; size as usize],
    });
    Ok(base)
}
