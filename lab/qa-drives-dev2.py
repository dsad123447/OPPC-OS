"""Refresh a mocked lsblk tree with a shared RAID volume, without GTK or disks."""
import json,sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"source/desktop/usr/lib/lad"))
import storage

root=dict(name="vda1",path="/dev/vda1",fstype="ext4",mountpoint="/")
raid=dict(name="md0",path="/dev/md0",fstype="ext4",label="Data",mountpoint="/mnt/data")
members=[dict(name=name,fstype="linux_raid_member",children=[raid]) for name in ("sda","sdb")]
usb=dict(name="sdc1",path="/dev/sdc1",fstype="exfat",label="Data",tran="usb")
def snapshot():
    return json.dumps(dict(blockdevices=[*members,usb,root]))

first=snapshot()
raid["mountpoint"]=None
with patch.object(storage.subprocess,"check_output",side_effect=[first,snapshot()]), \
     patch.object(storage.shutil,"disk_usage",side_effect=AssertionError):
    for mount in ("/mnt/data",None):
        cards=storage.volumes()
        paths=[d["path"] for d in cards]
        assert paths==["/dev/vda1","/dev/sdc1","/dev/md0"],paths
        assert cards[-1]["mountpoint"]==mount
print("PASS drives refresh: shared RAID appears once, same-label USB retained")
