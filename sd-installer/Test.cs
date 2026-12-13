using System;
using System.IO;
namespace LadSD {
    internal static class Test {
        static void Main(string[] args) {
            using(var sample=new MemoryStream(new byte[1049088])) {
                string backup=args[1]+".backup";
                Media.Backup(sample,backup,n=>{});
                if(new FileInfo(backup).Length!=sample.Length) throw new Exception("backup length");
            }
            foreach(var card in Media.List()) Console.WriteLine("Candidate: {0}; volumes={1}",card,card.Volumes.Length);
            using(var temp=new FileStream(args[1],FileMode.CreateNew,FileAccess.Write,FileShare.None)) temp.SetLength(Image.Size);
            using(var exe=File.OpenRead(args[0]))
            using(var handle=Media.Open(args[1],true))
            using(var disk=new RawStream(handle,Image.Size)) {
                Image.CheckPayload(exe,n=>{});
                Image.Write(exe,disk,n=>{});
                disk.Flush();
                Image.Verify(disk,n=>{});
                if(disk.Length!=Image.Size)throw new Exception("size");
                disk.Position=0;byte[] sector=new byte[512];disk.Read(sector,0,sector.Length);sector[0]^=1;
                disk.Position=0;disk.Write(sector,0,sector.Length);disk.Flush();
                try {Image.Verify(disk,n=>{}); throw new Exception("corruption undetected");}
                catch(InvalidDataException) {}
            }
            Console.WriteLine("Full write, independent readback, corruption detection passed");
        }
    }
}
