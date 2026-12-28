using System;
using System.IO;
using System.Reflection;
using System.Windows.Forms;
using System.Linq;
using System.Security.Cryptography;

class ExportTest {
    static string Hash(string path) {
        using (var stream = File.OpenRead(path))
        using (var sha = SHA256.Create()) return BitConverter.ToString(sha.ComputeHash(stream));
    }
    [STAThread] static void Main(string[] args) {
        var asm = Assembly.LoadFile(Path.GetFullPath(args[0]));
        using(var form=(Form)Activator.CreateInstance(asm.GetType("LadSD.Welcome"))) {
            var controls=form.Controls[0].Controls;
            var langs=controls.OfType<ComboBox>().Single();
            var actions=controls.OfType<Button>().ToArray();
            if(actions.Length!=2 || langs.Items.Count!=3)throw new Exception("welcome controls");
            for(int i=0;i<3;i++) {
                langs.SelectedIndex=i;
                if(!actions[0].Text.StartsWith(new[]{"Сохранить","Save","将更新"}[i])
                   || !actions[1].Text.StartsWith(new[]{"Чистая","Clean","全新"}[i]))
                    throw new Exception("translations");
                using(var writer=(Form)Activator.CreateInstance(asm.GetType("LadSD.Installer"))) {
                    if(!writer.Text.Contains("OPPC"))throw new Exception("writer");
                }
            }
        }
        var method=asm.GetType("LadSD.Update").GetMethod("Export");
        var folder=Directory.CreateDirectory(Path.Combine(Path.GetTempPath(),Guid.NewGuid().ToString("N"))).FullName;
        var dest=Path.Combine(folder,Path.GetFileName(args[1]));
        var manifest=Path.Combine(folder,"OPPC-armhf.json");
        try {
            File.WriteAllText(manifest,"other");
            try {method.Invoke(null,new object[]{dest});throw new Exception("accepted another manifest");}
            catch(TargetInvocationException ex){if(!(ex.InnerException is IOException))throw;}
            if(File.Exists(dest) || File.ReadAllText(manifest)!="other")throw new Exception("changed existing files");
            File.Delete(manifest);
            method.Invoke(null,new object[]{dest});
            if(Hash(manifest)!=Hash(args[2]))throw new Exception("manifest content");
            if(Hash(dest)!=Hash(args[1]))throw new Exception("export content");
            try {method.Invoke(null,new object[]{dest});throw new Exception("overwrote existing");}
            catch(TargetInvocationException ex){if(!(ex.InnerException is IOException))throw;}
            if(Hash(dest)!=Hash(args[1]))throw new Exception("overwritten");
        } finally {File.Delete(dest);File.Delete(manifest);Directory.Delete(folder);}
        Console.WriteLine("EXE_EXPORT_OK: three languages, package and manifest match, overwrite refused");
    }
}
