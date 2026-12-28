using System;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;

namespace LadSD {
    internal static class Update {
        public const string Hash="22e0e8c03625e7a784636f6658f1a1733e1e59fd765ca4730264a7dbf76dc8e3";
        public const string FileName="OPPC-v0.3.2-Dev1-armhf.deb";
        public const string ManifestHash="9c6f3ccb610cc6dd7ffd4514a733babb09d10602bf88bfa6ac9741599d8d7409";
        public const string Manifest="OPPC-armhf.json";
        static string Digest(Stream data) {
            using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(data)).Replace("-","").ToLowerInvariant();
        }
        static void Save(string resource,string dest,string hash) {
            using(var package=Assembly.GetExecutingAssembly().GetManifestResourceStream(resource)) {
                if(package==null || Digest(package)!=hash)throw new InvalidDataException("OPPC SHA-256");
                package.Position=0;
                string tmp=dest+"."+Guid.NewGuid().ToString("N")+".part";
                try {
                    using(var output=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
                        package.CopyTo(output);
                        output.Flush(true);
                    }
                    using(var check=File.OpenRead(tmp))
                        if(Digest(check)!=hash)throw new InvalidDataException("OPPC SHA-256");
                    File.Move(tmp,dest);
                } finally {if(File.Exists(tmp))File.Delete(tmp);}
            }
        }
        public static void Export(string dest) {
            if(File.Exists(dest))throw new IOException(TextUI.T("Файл уже есть.","File already exists.","文件已存在。"));
            string manifest=Path.Combine(Path.GetDirectoryName(Path.GetFullPath(dest)),Manifest);
            if(File.Exists(manifest)) {
                using(var signed=File.OpenRead(manifest))
                    if(Digest(signed)!=ManifestHash)throw new IOException(TextUI.T("В папке другая подпись OPPC. Выберите пустую папку.","Another OPPC signature exists. Choose an empty folder.","此目录中有其他 OPPC 签名，请选择空目录。"));
            } else Save(Manifest,manifest,ManifestHash);
            Save("oppc.deb",dest,Hash);
        }
    }
}

