using System;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;

namespace LadSD {
    internal static class Update {
        public const string Hash="b37025330bdb6c777eb9dc662a21c727ce2487d2a49b95e6ceeb5f38633f9843";
        public const string FileName="OPPC-v0.3.0-Alpha3-armhf.deb";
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

