using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.IO;
using System.Linq;
using System.Management;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

namespace LadSD {
    internal sealed class Card {
        public int Number;
        public long Bytes;
        public string Path, Identity, Model;
        public string[] Volumes, Letters;
        public override string ToString() {
            return String.Format(TextUI.T("Диск {0}   ·   {1}   ·   {2:0.0} ГБ   {3}","Disk {0}   ·   {1}   ·   {2:0.0} GB   {3}","磁盘 {0}   ·   {1}   ·   {2:0.0} GB   {3}"), Number, Model, Bytes / 1e9, String.Join(" ",Letters));
        }
        public bool Matches(Card c) {
            return c != null && Number == c.Number && Bytes == c.Bytes && Path == c.Path && Identity == c.Identity && Volumes.SequenceEqual(c.Volumes);
        }
    }
    internal static class Media {
        const string Storage = @"root\Microsoft\Windows\Storage";
        internal static List<Card> List() {
            var cards = new List<Card>();
            var removable = new HashSet<int>();
            using (var q = new ManagementObjectSearcher("SELECT Index,Capabilities FROM Win32_DiskDrive"))
            using (var rows = q.Get()) foreach (ManagementObject w in rows) {
                var caps = w["Capabilities"] as ushort[];
                if (caps != null && caps.Contains((ushort)7)) removable.Add(Convert.ToInt32(w["Index"]));
            }
            using (var q = new ManagementObjectSearcher(Storage,"SELECT * FROM MSFT_Disk"))
            using (var rows = q.Get()) foreach (ManagementObject w in rows) {
                int bus = Convert.ToInt32(w["BusType"]), num = Convert.ToInt32(w["Number"]);
                if (!(bus == 12 || (bus == 7 && removable.Contains(num)))) continue;
                if (!Object.Equals(w["IsBoot"],false) || !Object.Equals(w["IsSystem"],false) ||
                    !Object.Equals(w["IsOffline"],false) || !Object.Equals(w["IsReadOnly"],false)) continue;
                long size = Convert.ToInt64(w["Size"]);
                if (size < Image.Size || Convert.ToInt32(w["LogicalSectorSize"]) != 512) continue;
                var paths = new List<string>();
                using (var pq = new ManagementObjectSearcher(Storage,"SELECT AccessPaths FROM MSFT_Partition WHERE DiskNumber="+num))
                using (var parts = pq.Get()) foreach (ManagementObject part in parts)
                    paths.AddRange((part["AccessPaths"] as string[]) ?? new string[0]);
                string exe = System.Reflection.Assembly.GetExecutingAssembly().Location;
                if (paths.Any(p => p.Length > 0 && exe.StartsWith(p,StringComparison.OrdinalIgnoreCase))) continue;
                string path = Convert.ToString(w["Path"]), id = Convert.ToString(w["UniqueId"]);
                if (String.IsNullOrEmpty(path) || String.IsNullOrEmpty(id)) continue;
                cards.Add(new Card {Number=num,Path=path,Identity=id,Model=Convert.ToString(w["FriendlyName"]),Bytes=size,
                    Volumes=paths.Where(p=>p.StartsWith(@"\\?\Volume{",StringComparison.OrdinalIgnoreCase)).Distinct().OrderBy(p=>p).ToArray(),
                    Letters=paths.Where(p=>p.Length==3 && p[1]==':').ToArray()});
            }
            return cards;
        }
        [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)]
        static extern SafeFileHandle CreateFile(string name,uint access,uint share,IntPtr sa,uint creation,uint flags,IntPtr template);
        [DllImport("kernel32.dll",SetLastError=true)]
        static extern bool DeviceIoControl(SafeFileHandle h,uint code,IntPtr input,uint insize,[Out] byte[] output,uint outsize,out uint returned,IntPtr overlap);
        internal static SafeFileHandle Open(string path,bool direct=false) {
            var handle=CreateFile(path,0xc0000000,3,IntPtr.Zero,3,direct?0xA0000000u:0u,IntPtr.Zero);
            if (handle.IsInvalid) {int err=Marshal.GetLastWin32Error(); handle.Dispose(); throw new Win32Exception(err,TextUI.T("Не удалось открыть ","Cannot open ","无法打开 ")+path+": "+new Win32Exception(err).Message);}
            return handle;
        }
        static byte[] Control(SafeFileHandle h,uint code,int length) {
            var data=new byte[length]; uint n;
            if (!DeviceIoControl(h,code,IntPtr.Zero,0,data,(uint)length,out n,IntPtr.Zero))
                throw new Win32Exception(Marshal.GetLastWin32Error());
            if (n < length) throw new IOException(TextUI.T("Устройство не вернуло параметры носителя.","Cannot read drive parameters.","无法读取存储设备参数。"));
            return data;
        }
        static void CheckDiskNumber(SafeFileHandle h,int number) {
            if (BitConverter.ToInt32(Control(h,0x2d1080,12),4)!=number)
                throw new IOException(TextUI.T("Состав дисков изменился. Обновите список.","Drives have changed. Refresh the list.","磁盘已更改，请刷新列表。"));
        }
        internal static void Install(Card card,Stream source,Action<long> write,Action<long> verify,Action writing) {
            WithCard(card,disk=>{
                disk.Position=0; writing(); Image.Write(source,disk,write);
                disk.Flush(); Image.Verify(disk,verify);
            });
        }
        internal static void Backup(Stream disk,string path,Action<long> progress) {
            var block=new byte[1024*1024];
            byte[] expected;
            disk.Position=0;
            using(var output=new FileStream(path+".partial",FileMode.CreateNew,FileAccess.ReadWrite,FileShare.None))
            using(var sha=System.Security.Cryptography.SHA256.Create()) {
                while(disk.Position<disk.Length) {
                    int n=(int)Math.Min(block.Length,disk.Length-disk.Position);
                    if(disk.Read(block,0,n)!=n) throw new EndOfStreamException();
                    output.Write(block,0,n);
                    sha.TransformBlock(block,0,n,block,0);
                    progress(disk.Position);
                }
                sha.TransformFinalBlock(block,0,0);
                expected=sha.Hash;
                output.Flush(true); output.Position=0;
                using(var verify=System.Security.Cryptography.SHA256.Create())
                if(!verify.ComputeHash(output).SequenceEqual(expected)) throw new IOException(TextUI.T("Ошибка проверки копии.","Backup verification failed.","备份验证失败。"));
            }
            File.Move(path+".partial",path);
        }
        internal static void WithCard(Card card,Action<RawStream> use) {
            var current=List().SingleOrDefault(c=>card.Matches(c));
            if(current==null) throw new IOException(TextUI.T("Карта изменилась или была извлечена.","The card was changed or removed.","存储卡已更换或移除。"));
            var volumes=new List<SafeFileHandle>();
            using(var physical=Open(current.Path,true)) {
                CheckDiskNumber(physical,current.Number);
                if(BitConverter.ToInt64(Control(physical,0x7405c,8),0)!=current.Bytes) throw new IOException(TextUI.T("Размер носителя изменился.","The drive size changed.","存储设备容量已更改。"));
                try {
                    foreach(string name in current.Volumes) {
                        var h=Open(name.TrimEnd('\\')); volumes.Add(h);
                        CheckDiskNumber(h,current.Number);
                        Control(h,0x90018,0); // FSCTL_LOCK_VOLUME
                        Control(h,0x90020,0); // FSCTL_DISMOUNT_VOLUME
                    }
                    using(var disk=new RawStream(physical,current.Bytes)) {
                        use(disk);
                    }
                } finally { foreach(var h in volumes) h.Dispose(); }
            }
        }
    }
}
