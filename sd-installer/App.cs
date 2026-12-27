using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Security.Principal;
using System.Threading.Tasks;
using System.Windows.Forms;

[assembly: AssemblyTitle("OPPC OS v0.3.0 Alpha 3")]
[assembly: AssemblyProduct("OPPC OS")]
[assembly: AssemblyVersion("0.3.0.3")]
[assembly: AssemblyFileVersion("0.3.0.3")]
[assembly: AssemblyInformationalVersion("0.3.0-alpha3")]
namespace LadSD {
    internal static class App {
        internal static string Exe { get { return Assembly.GetExecutingAssembly().Location; } }
        internal static bool Embedded { get { return new FileInfo(Exe).Length>=Image.PackedSize; } }
        public static string Language {get{return TextUI.Language;}set{TextUI.Language=value;}}
        internal static string T(string r,string e,string z){return TextUI.T(r,e,z);}
        [STAThread]
        static void Main(string[] args) {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            if(args.Length==0){Application.Run(new Welcome());return;}
            if(args[0]!="--write" || !Embedded)return;
            Language=args.Length>1?args[1]:"ru";
            var admin = new WindowsPrincipal(WindowsIdentity.GetCurrent()).IsInRole(WindowsBuiltInRole.Administrator);
            if (!admin) {
                try { Process.Start(new ProcessStartInfo(Exe,"--write "+(Language=="en"?"en":Language=="zh"?"zh":"ru")) { Verb="runas",UseShellExecute=true }); }
                catch (System.ComponentModel.Win32Exception ex) {
                    if(ex.NativeErrorCode!=1223) MessageBox.Show(ex.Message,"OPPC OS");
                }
                return;
            }
            Application.Run(new Installer());
        }
    }
    internal sealed class Welcome : Form {
        public Welcome(){
            Text="OPPC OS v0.3.0 Alpha 3   /   Orange Pi PC";
            Font=new Font("Segoe UI",10);
            BackColor=Color.FromArgb(17,29,48);
            ForeColor=Color.White;
            StartPosition=FormStartPosition.CenterScreen;
            FormBorderStyle=FormBorderStyle.FixedDialog;
            MaximizeBox=false;
            AutoScaleMode=AutoScaleMode.Dpi;
            AutoSize=true; AutoSizeMode=AutoSizeMode.GrowAndShrink;
            var grid=new FlowLayoutPanel{FlowDirection=FlowDirection.TopDown,AutoSize=true,WrapContents=false,Padding=new Padding(28)};
            Controls.Add(grid);
            var choice=new ComboBox{Width=154,DropDownStyle=ComboBoxStyle.DropDownList};
            choice.Items.AddRange(new object[]{"Русский","English","简体中文"});
            grid.Controls.Add(choice);
            grid.Controls.Add(new Label{Text="OPPC OS   v0.3.0 Alpha 3",Font=new Font("Segoe UI",22,FontStyle.Bold),Margin=new Padding(0,14,0,2),AutoSize=true});
            grid.Controls.Add(new Label{Text="Orange Pi PC v1.3    /    Allwinner H3",AutoSize=true,ForeColor=Color.LightSteelBlue});
            var save=new Button{Width=480,Height=46,BackColor=Color.FromArgb(115,223,209),ForeColor=BackColor,FlatStyle=FlatStyle.Flat,Margin=new Padding(3,22,3,7)};
            var note=new Label{AutoSize=true,MaximumSize=new Size(480,0)};
            var flash=new Button{Width=480,Height=46,FlatStyle=FlatStyle.Flat,Margin=new Padding(3,22,3,7)};
            var warning=new Label{AutoSize=true,MaximumSize=new Size(480,0),ForeColor=Color.PeachPuff};
            grid.Controls.Add(save);grid.Controls.Add(note);grid.Controls.Add(flash);grid.Controls.Add(warning);
            const string channel="https://t.me/oppc_os";
            var telegram=new LinkLabel{AutoSize=true,Text="Telegram   ·   "+channel,LinkColor=Color.FromArgb(115,223,209),ActiveLinkColor=Color.White,Margin=new Padding(3,14,3,0)};
            telegram.LinkClicked+=(o,e)=>{
                try { Process.Start(new ProcessStartInfo(channel){UseShellExecute=true}); }
                catch(System.ComponentModel.Win32Exception) { MessageBox.Show(this,channel,"OPPC OS · Telegram"); }
            };
            grid.Controls.Add(telegram);
            choice.SelectedIndexChanged+=(o,e)=>{
                App.Language=new string[]{"ru","en","zh"}[choice.SelectedIndex];
                save.Text=App.T("Сохранить обновление на флешку…","Save desktop update to USB…","将更新保存至 U 盘…");
                note.Text=App.T("Для OPPC 0.2.9 Dev 3 / 0.3.0 Alpha 1–2 (armhf). Сохраните .deb на флешку и откройте его на плате в Центре обновлений. Заранее сделайте резервную копию. Для зависимостей нужен интернет.","For OPPC 0.2.9 Dev 3 / 0.3.0 Alpha 1–2 (armhf). Save the .deb to a USB drive, then select it in Update Center on the board. Back up your files first. Dependencies require internet.","适用于 OPPC 0.2.9 Dev 3 / 0.3.0 Alpha 1–2 (armhf)。将 .deb 保存到 U 盘，然后在开发板的更新中心选择该文件。请先备份文件。安装依赖需要网络。");
                flash.Text=App.T("Чистая установка на microSD…","Clean installation on microSD…","全新安装到 microSD…");
                warning.Text=App.T("Запись образа удалит все данные с выбранной карты. Потребуются права администратора Windows.","Flashing erases the selected card. Windows administrator approval is required.","写入镜像将清除所选卡上的全部数据。需要 Windows 管理员权限。");
            };
            if(!App.Embedded){
                flash.Visible=false;
                warning.Visible=false;
                Text+="   /   USB Update";
            }
            choice.SelectedIndex=0;
            save.Click+=(o,e)=>{
                using(var dialog=new SaveFileDialog{FileName=LadSD.Update.FileName,Filter="OPPC (*.deb)|*.deb",OverwritePrompt=false}){
                    if(dialog.ShowDialog(this)!=DialogResult.OK)return;
                    try{
                        if(File.Exists(dialog.FileName))throw new IOException(App.T("Файл уже есть. Укажите другое имя.","File exists. Choose a new name.","文件已存在，请另选文件名。"));
                        LadSD.Update.Export(dialog.FileName);
                        MessageBox.Show(this,App.T("Проверено. На плате откройте Win+I → Обновления → Центр обновлений и выберите этот файл.","Verified. On the board open Win+I → Updates → Update Center and select this file.","已验证。请在开发板上打开 Win+I → 更新 → 更新中心，选择此文件。")+"\n\n"+dialog.FileName+"\nSHA-256\n"+LadSD.Update.Hash,"OPPC");
                    }catch(Exception ex){MessageBox.Show(this,ex.Message,"OPPC");}
                }
            };
            flash.Click+=(o,e)=>{
                try{Process.Start(new ProcessStartInfo(App.Exe,"--write "+App.Language){UseShellExecute=true,Verb="runas"});}
                catch(System.ComponentModel.Win32Exception ex){if(ex.NativeErrorCode!=1223)MessageBox.Show(this,ex.Message);}
            };
        }
    }
    internal sealed class Installer : Form {
        readonly ComboBox devices = new ComboBox {Dock=DockStyle.Fill,DropDownStyle=ComboBoxStyle.DropDownList};
        readonly Button backup = new Button {Text=App.T("Сохранить полную копию карты (.img)","Back up entire card (.img)","备份整张卡 (.img)"),AutoSize=true};
        readonly Button refresh = new Button {Text=App.T("Обновить","Refresh","刷新"),AutoSize=true};
        readonly Button start = new Button {Text=App.T("Записать на microSD","Flash microSD","写入 microSD"),AutoSize=true,Padding=new Padding(12,3,12,3)};
        readonly Label status = new Label {AutoSize=true,MaximumSize=new Size(560,0)};
        readonly ProgressBar progress = new ProgressBar {Dock=DockStyle.Fill,Height=12};
        bool busy,writing;
        public Installer() {
            Text=App.T("OPPC OS v0.3.0 Alpha 3 · Запись microSD","OPPC OS v0.3.0 Alpha 3 · Flash microSD","OPPC OS v0.3.0 Alpha 3 · 写入 microSD"); Font=new Font("Segoe UI",10);
            StartPosition=FormStartPosition.CenterScreen; FormBorderStyle=FormBorderStyle.FixedDialog; MaximizeBox=false;
            AutoScaleMode=AutoScaleMode.Dpi; AutoSize=true; AutoSizeMode=AutoSizeMode.GrowAndShrink;
            var grid=new TableLayoutPanel {AutoSize=true,ColumnCount=1,Padding=new Padding(24),BackColor=Color.White};
            grid.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,550));
            Controls.Add(grid);
            grid.Controls.Add(new Label {Text="Orange Pi PC v1.3",Font=new Font(Font.FontFamily,20,FontStyle.Bold),AutoSize=true});
            grid.Controls.Add(new Label {Text=App.T("OPPC OS v0.3.0 Alpha 3  ·  Allwinner H3  ·  образ встроен","OPPC OS v0.3.0 Alpha 3  ·  Allwinner H3  ·  image included","OPPC OS v0.3.0 Alpha 3  ·  Allwinner H3  ·  内含镜像"),AutoSize=true,Margin=new Padding(3,0,3,18)});
            grid.Controls.Add(new Label {Text=App.T("Первая установка с созданием профиля   •   Карта памяти в кардридере","Clean install with profile setup  •  Insert a card into your reader","全新安装并设置用户  •  请将存储卡插入读卡器"),AutoSize=true});
            var line=new TableLayoutPanel {ColumnCount=2,Dock=DockStyle.Fill,AutoSize=true};
            line.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100)); line.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            line.Controls.Add(devices,0,0); line.Controls.Add(refresh,1,0); grid.Controls.Add(line);
            grid.Controls.Add(new Label {Text=App.T("Запись удалит все разделы и файлы выбранной карты.","Flashing will erase all partitions and files on the selected card.","写入将删除所选存储卡中的所有分区和文件。"),AutoSize=true,Margin=new Padding(3,8,0,14)});
            grid.Controls.Add(backup); grid.Controls.Add(start); grid.Controls.Add(progress);
            status.Margin=new Padding(3,8,3,3);grid.Controls.Add(status);
            devices.SelectedIndexChanged+=(s,e)=>backup.Enabled=start.Enabled=!busy && devices.SelectedItem is Card;
            backup.Click+=async(s,e)=>await Backup();
            refresh.Click+=async(s,e)=>await LoadCards();
            start.Click+=async(s,e)=>await Flash();
            Shown+=async(s,e)=>await LoadCards();
            FormClosing+=(s,e)=>{if(busy)e.Cancel=true;};
        }
        void Busy(bool value) {
            busy=value;devices.Enabled=refresh.Enabled=!value;
            backup.Enabled=start.Enabled=!value && devices.SelectedItem is Card;
        }
        async Task LoadCards() {
            Busy(true);devices.Items.Clear();progress.Value=0;status.Text=App.T("Поиск карт…","Looking for cards…","正在查找存储卡…");
            try {
                foreach(var c in await Task.Run(()=>Media.List())) devices.Items.Add(c);
                status.Text=devices.Items.Count==0?App.T("Вставьте карту в съёмный USB- или SD-кардридер и нажмите «Обновить».","Insert a card in a removable USB or SD reader and click Refresh.","插入存储卡并点击刷新。"):App.T("Выберите карту по номеру, размеру и букве диска.","Select your card by number, size and drive letter.","请根据编号、大小和盘符选择存储卡。");
            } catch(Exception ex) { status.Text=ex.Message; }
            finally { Busy(false); }
        }
        void Report(string label,long done,long total) {
            int pct=(int)(done*100/total);
            if(pct==last && label==phase) return;
            last=pct;phase=label;
            Invoke(new Action(()=>{ progress.Value=pct;status.Text=label+"  "+pct+" %"; }));
        }
        int last=-1; string phase="";
        async Task Backup() {
            var card=devices.SelectedItem as Card;
            if(busy || card==null) return;
            using(var picker=new SaveFileDialog {Filter="microSD (*.img)|*.img",FileName="OPPC-backup.img"}) {
                if(picker.ShowDialog(this)!=DialogResult.OK) return;
                string path=picker.FileName;
                Busy(true);last=-1;
                try {
                    var drive=new DriveInfo(Path.GetPathRoot(path));
                    if(drive.DriveType!=DriveType.Fixed || Array.Exists(card.Letters,l=>path.StartsWith(l,StringComparison.OrdinalIgnoreCase))
                        || drive.AvailableFreeSpace<card.Bytes || File.Exists(path))
                        throw new IOException(App.T("Выберите новое имя на внутреннем диске со свободным местом для всей карты.","Choose an unused filename on an internal drive with space for the whole card.","请在空间充足的内置磁盘上选择新文件名。"));
                    await Task.Run(()=>Media.WithCard(card,d=>Media.Backup(d,path,n=>Report(n==card.Bytes?App.T("Проверка копии","Checking backup","验证备份"):App.T("Чтение карты","Reading card","读取存储卡"),n,card.Bytes))));
                    status.Text=App.T("Копия сохранена и проверена по SHA-256. Храните её в защищённом месте.","Backup verified with SHA-256. Store it securely.","备份已通过 SHA-256 验证，请妥善保管。");
                } catch(Exception ex) {status.Text=App.T("Копия не создана. ","Backup failed. ","备份失败。")+ex.Message;}
                finally {Busy(false);}
            }
        }
        async Task Flash() {
            var card=devices.SelectedItem as Card;
            if(busy || card==null) return;
            if(MessageBox.Show(this,App.T("Стереть все данные и записать OPPC OS на этот носитель?\n\n","Erase all data and flash OPPC OS onto this drive?\n\n","要清除所有数据并将 OPPC OS 写入此存储卡吗？\n\n")+card,
                App.T("Подтверждение записи","Confirm erasure","确认清除数据"),MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.Yes) return;
            Busy(true);writing=false;last=-1;
            try {
                await Task.Run(()=>{
                    using(var src=new FileStream(App.Exe,FileMode.Open,FileAccess.Read,FileShare.Read)) {
                        Image.CheckPayload(src,n=>Report(App.T("Проверка встроенного образа","Checking embedded image","正在检查镜像"),n,Image.PackedSize));
                        Media.Install(card,src,n=>Report(App.T("Запись","Writing","正在写入"),n,Image.Size),n=>Report(App.T("Чтение карты и сверка SHA-256","Reading back and verifying SHA-256","正在读回并验证 SHA-256"),n,Image.Size),()=>writing=true);
                    }
                });
                status.Text=App.T("Карта проверена. Извлеките её, вставьте в обесточенную Orange Pi и подключите питание через разъём DC.","Card verified. Eject it, insert it into the powered-off Orange Pi and connect DC power.","验证成功。请弹出存储卡，将其插入已关机的 Orange Pi，再连接直流电源。");
            } catch(Exception ex) {
                status.Text=(writing?App.T("Запись или проверка прервана. Повторите запись перед загрузкой. ","Write or verification interrupted. Reflash before booting. ","写入或验证中断，请重新写入后再启动。"):App.T("Запись не началась. ","Write did not start. ","写入未开始。"))+ex.Message;
            } finally { devices.SelectedIndex=-1;Busy(false); }
        }
    }
}
