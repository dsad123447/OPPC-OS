using System;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;

namespace LadSD {
    internal static class Update {
        public const string Hash="710484e7d2c7bee6b4cf3b8b0a77e20fe8dd967c5d232a12e617e39c2e617958";
        public const string FileName="OPPC-OS-v0.2.7-Alpha-Update.deb";
        static string Digest(Stream data) {
            using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(data)).Replace("-","").ToLowerInvariant();
        }
        public static void Export(string dest) {
            using(var package=Assembly.GetExecutingAssembly().GetManifestResourceStream("oppc.deb")) {
                if(package==null || Digest(package)!=Hash)throw new InvalidDataException("OPPC SHA-256");
                package.Position=0;
                string tmp=dest+"."+Guid.NewGuid().ToString("N")+".part";
                using(var output=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
                    package.CopyTo(output);
                    output.Flush(true);
                }
                try {
                    using(var check=File.OpenRead(tmp))
                        if(Digest(check)!=Hash)throw new InvalidDataException("OPPC SHA-256");
                    File.Move(tmp,dest);
                } finally {if(File.Exists(tmp))File.Delete(tmp);}
            }
        }
    }
}

