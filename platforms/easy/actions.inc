static int px(double n){return (int)(n*scale+.5);}
static void place(Obj o,int x,int y,int w,int h){
 gtk_widget_set_size_request(o,px(w),px(h));
 gtk_fixed_put(fixed,o,(int)ox+px(x),(int)oy+px(y));
}
static void refresh(void){gtk_widget_queue_draw(area);}
static void display(void){
 for(int i=0;i<3;i++){
  if(page)gtk_widget_show(entries[i]);else gtk_widget_hide(entries[i]);
  if(!page&&i==lang)gtk_widget_show(zoneboxes[i]);else gtk_widget_hide(zoneboxes[i]);
 }
 focus=0;hover=-1;error=NULL;
 gtk_widget_grab_focus(page?entries[0]:zones[lang]);refresh();
}
static int reserved(const char *s){
 const char *names[]={"root","daemon","nobody","user","admin","lad","oppc-init","lp","mail","sync","backup","news","man","www-data","sys","bin","games","proxy","irc","systemd-network","systemd-timesync","messagebus","sshd","lightdm","avahi","pulse","polkitd","ntp","uuidd","tss","postgres","_apt"};
 for(int i=0;i<COUNT(names);i++)if(!strcmp(s,names[i]))return 1;
 return 0;
}
static const char *save(void){
 const char *name=gtk_entry_get_text(entries[0]);
 const char *a=gtk_entry_get_text(entries[1]),*b=gtk_entry_get_text(entries[2]);
 size_t length=strlen(name);
 if(!length||length>31)return T("Логин должен содержать от 1 до 31 знака.","Use 1 to 31 characters for the username.","用户名须为 1 到 31 位。");
 for(size_t i=0;i<length;i++){
  unsigned c=(unsigned char)name[i];
  if(c>='A'&&c<='Z')c+='a'-'A';
  if(!(c>='a'&&c<='z')&&!(i&&c>='0'&&c<='9'))
   return T("Начни с латинской буквы. Затем можно добавить цифры.","Start with a Latin letter, then use letters or digits.","以英文字母开头，只使用字母和数字。");
  login[i]=c;
 }
 login[length]=0;
 if(reserved(login))return T("Это системное имя. Выбери другое.","This name is reserved. Choose another.","此名称已保留，请更换。");
 if(strlen(a)<8)return T("Введи не менее 8 символов.","Enter at least 8 characters.","密码至少需要 8 位。");
 for(const unsigned char *p=(const unsigned char *)a;*p;p++)if(*p<32||*p>126)
  return T("Используй английскую раскладку для первого входа.","Use the English keyboard for the initial password.","初始密码请使用英文键盘。");
 if(strcmp(a,b))return T("Пароли не совпадают. Повтори ввод.","Passwords differ. Please try again.","两次输入的密码不同。");
 const char *fail=T("Не удалось сохранить профиль. Повтори попытку.","Cannot save profile. Please retry.","无法保存账户，请重试。");
 char random[16],salt[192];
 if(getrandom(random,sizeof random,0)!=sizeof random||
    !crypt_gensalt_rn("$y$",0,random,sizeof random,salt,sizeof salt))return fail;
 char *hash=crypt(a,salt);
 if(!hash||strncmp(hash,"$y$",3))return fail;
 const char *locales[]={"ru_RU.UTF-8","en_US.UTF-8","zh_CN.UTF-8"};
 int fd=open("/run/oppc-setup",O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);
 if(fd<0)return fail;
 int ok=dprintf(fd,"%s\n%s\n%s\n%s\n%s\n%d\n",locales[lang],cities[zone()].id,name,login,hash,automatic)>0;
 explicit_bzero(hash,strlen(hash));
 if(close(fd)||!ok){unlink("/run/oppc-setup");return fail;}
 gtk_entry_set_text(entries[1],"");gtk_entry_set_text(entries[2],"");
 return NULL;
}
static void act(int id){
 if(id>=RU&&id<=ZH&&!page){
  int city=zone();
  if(lang==id-RU){gtk_widget_grab_focus(zones[lang]);focus=0;refresh();return;}
  if(city==0||city==16||city==19)city=id==RU?0:id==EN?16:19;
  lang=id-RU;gtk_combo_box_set_active(zones[lang],city);display();
 }else if(id==NEXT){
  if(page){
   error=save();
   if(error){refresh();return;}
   done=1;gtk_main_quit();
  }else{page=1;display();}
 }else if(id==BACK&&page){page=0;display();}
 else if(id==MANUAL&&!page){done=2;gtk_main_quit();}
 else if(id==SHOW&&page){
  reveal=!reveal;for(int i=1;i<3;i++)gtk_entry_set_visibility(entries[i],reveal);
 }else if(id==AUTO&&page)automatic=!automatic;
 refresh();
}
static int find_hit(Obj ev){
 double x,y;
 if(!gdk_event_get_coords(ev,&x,&y))return -1;
 x=(x-ox)/scale;y=(y-oy)/scale;
 for(int i=0;i<nbuttons;i++){
  Hit b=buttons[i];
  if(x>=b.x&&x<b.x+b.w&&y>=b.y&&y<b.y+b.h)return b.id;
 }
 return -1;
}
static int click(Obj w,Obj ev,Obj unused){
 (void)w;(void)unused;
 int id=find_hit(ev);if(id>0){focus=0;act(id);}return 1;
}
static int motion(Obj w,Obj ev,Obj unused){
 (void)w;(void)unused;int id=find_hit(ev);
 if(id!=hover){hover=id;refresh();}return 0;
}
static int focused(Obj w,Obj ev,Obj unused){
 (void)ev;(void)unused;
 if(w==gtk_window_get_focus(win))focus=0;
 refresh();return 0;
}
static void changed(Obj w,Obj unused){(void)w;(void)unused;error=0;refresh();}
/* GdkEventKey prefix, GTK 2 ABI. */
typedef struct {int type;Obj window; signed char send_event;unsigned time,state,keyval;} Key;
static int keyboard(Obj w,Key *ev,Obj unused){
 (void)w;(void)unused;
 unsigned k=ev->keyval;
 if(k==0xff1b&&page){act(BACK);return 1;}
 Obj active=gtk_window_get_focus(win);
 if(k==0xff09||k==0xfe20){
  int forward=(ev->state&1)?-1:1;
  int row[]={-1,-2,-3,SHOW,AUTO,NEXT,BACK};
  int home[]={0,NEXT,MANUAL,RU,EN,ZH};
  int *list=page?row:home,len=page?COUNT(row):COUNT(home);
  int selected=focus;
  if(!focus&&page)for(int j=0;j<3;j++)if(entries[j]==active)selected=-1-j;
  int i=0;while(i<len&&list[i]!=selected)i++;
  int next=list[(i+len+forward)%len];
  focus=next>0?next:0;
  if(focus)gtk_widget_grab_focus(area);
  else gtk_widget_grab_focus(page?entries[-next-1]:zones[lang]);
  refresh();return 1;
 }
 if(k==0xff0d||k==0xff8d||(k==32&&focus)){
  if(focus)act(focus);
  else if(page&&active==entries[0])gtk_widget_grab_focus(entries[1]);
  else if(page&&active==entries[1])gtk_widget_grab_focus(entries[2]);
  else act(NEXT);
  refresh();return 1;
 }
 return 0;
}
extern void gtk_widget_set_can_focus(Obj,int);
int main(int argc,char **argv){
 setlocale(LC_ALL,"");
 online=access("/oppc/net",F_OK)==0;
 if(!gtk_init_check(&argc,&argv))return 1;
 width=gdk_screen_width();height=gdk_screen_height();
 scale=width/1050.;
 if(scale>height/660.)scale=height/660.;
 if(scale>1.45)scale=1.45;
 if(scale<.7)return 1;
 ox=(width-scale*1050)/2;oy=(height-scale*660)/2;
 sky=gdk_pixbuf_new_from_file("/oppc/sky.png",0);
 orbi=gdk_pixbuf_new_from_file("/oppc/orbi-open.png",0);
 char style[768];
 snprintf(style,sizeof style,"style \"op\" { font_name=\"DejaVu Sans %d\" bg[NORMAL]=\"#16263d\" fg[NORMAL]=\"#ecf6ff\" base[NORMAL]=\"#16263d\" text[NORMAL]=\"#ecf6ff\" base[SELECTED]=\"#297478\" text[SELECTED]=\"#ffffff\" bg[PRELIGHT]=\"#286461\" fg[PRELIGHT]=\"#ffffff\" GtkWidget::focus-line-width=0 GtkWidget::focus-padding=0 GtkEntry::cursor-color=\"#7aeedb\" } class \"*\" style \"op\"",px(12));
 gtk_rc_parse_string(style);
 win=gtk_window_new(0);gtk_window_set_decorated(win,0);
 gtk_window_move(win,0,0);gtk_widget_set_size_request(win,width,height);
 fixed=gtk_fixed_new();gtk_container_add(win,fixed);
 area=gtk_drawing_area_new();gtk_widget_set_size_request(area,width,height);
 gtk_fixed_put(fixed,area,0,0);gtk_widget_set_can_focus(area,1);
 gtk_widget_add_events(area,(1<<8)|(1<<2));
 signal(area,"expose-event",draw);
 signal(area,"button-press-event",click);signal(area,"motion-notify-event",motion);
 signal(win,"key-press-event",keyboard);
 for(int i=0;i<3;i++){
  entries[i]=gtk_entry_new();gtk_entry_set_has_frame(entries[i],0);
  gtk_entry_set_max_length(entries[i],i?64:31);gtk_entry_set_visibility(entries[i],!i);
  place(entries[i],522,249+80*i,448,35);
  signal(entries[i],"focus-in-event",focused);
  signal(entries[i],"changed",changed);
  zones[i]=gtk_combo_box_new_text();
  for(int j=0;j<COUNT(cities);j++)gtk_combo_box_append_text(zones[i],cities[j].label[i]);
  gtk_combo_box_set_active(zones[i],0);
  zoneboxes[i]=gtk_event_box_new();
  gtk_container_add(zoneboxes[i],zones[i]);gtk_widget_show(zones[i]);
  place(zoneboxes[i],510,396,474,52);
  signal(zones[i],"focus-in-event",focused);
 }
 gtk_widget_show(area);gtk_widget_show(fixed);gtk_widget_show(win);
 display();gtk_main();
 return done==1?0:done==2?2:1;
}
