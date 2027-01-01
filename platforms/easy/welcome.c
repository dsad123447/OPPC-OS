/* OPPC Dev 5. Runs after Xorg is ready, before the Debian installer menu.
 * No disk access. The only output is a private, one-use settings file in RAM. */
#include "ui.h"
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include <stdlib.h>
#include <ctype.h>
#include <locale.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/random.h>
#define T(ru,en,zh) (lang==0?(ru):lang==1?(en):(zh))
#define INK 0x091323
#define PAPER 0xf2f7ff
#define MUTED 0xa2b5ce
#define TEAL 0x72ecda
#define ORANGE 0xffae72
#define LINE 0x30445e
#define BG 0x0d182a
#define FIELD 0x16263d
#define TAU 6.28318530718
#define COUNT(a) (int)(sizeof(a)/sizeof((a)[0]))
static Obj win,area,fixed,entries[3],zones[3],zoneboxes[3],sky,orbi,cr;
static int lang,page,reveal,automatic,focus,done,hover=-1;
static int width,height,online;
static double scale,ox,oy;
static char login[33];
static const char *error;
static const struct {const char *id,*label[3];} cities[]={
 {"Europe/Moscow",{"Москва, Санкт-Петербург","Moscow, St Petersburg","莫斯科"}},
 {"Europe/Kaliningrad",{"Калининград","Kaliningrad","加里宁格勒"}},
 {"Europe/Samara",{"Самара","Samara","萨马拉"}},
 {"Asia/Yekaterinburg",{"Екатеринбург","Yekaterinburg","叶卡捷琳堡"}},
 {"Asia/Omsk",{"Омск","Omsk","鄂木斯克"}},
 {"Asia/Novosibirsk",{"Новосибирск","Novosibirsk","新西伯利亚"}},
 {"Asia/Krasnoyarsk",{"Красноярск","Krasnoyarsk","克拉斯诺亚尔斯克"}},
 {"Asia/Irkutsk",{"Иркутск","Irkutsk","伊尔库茨克"}},
 {"Asia/Yakutsk",{"Якутск","Yakutsk","雅库茨克"}},
 {"Asia/Vladivostok",{"Владивосток","Vladivostok","符拉迪沃斯托克"}},
 {"Asia/Magadan",{"Магадан","Magadan","马加丹"}},
 {"Asia/Kamchatka",{"Камчатка","Kamchatka","堪察加"}},
 {"Europe/Minsk",{"Минск","Minsk","明斯克"}},
 {"Asia/Almaty",{"Алматы","Almaty","阿拉木图"}},
 {"Asia/Tashkent",{"Ташкент","Tashkent","塔什干"}},
 {"Europe/Kyiv",{"Киев","Kyiv","基辅"}},
 {"Europe/London",{"Лондон","London","伦敦"}},
 {"Europe/Berlin",{"Берлин","Berlin","柏林"}},
 {"Europe/Paris",{"Париж","Paris","巴黎"}},
 {"Asia/Shanghai",{"Пекин, Шанхай","Beijing, Shanghai","北京，上海"}},
 {"Asia/Tokyo",{"Токио","Tokyo","东京"}},
 {"Asia/Kolkata",{"Нью-Дели","New Delhi","新德里"}},
 {"America/New_York",{"Нью-Йорк","New York","纽约"}},
 {"America/Chicago",{"Чикаго","Chicago","芝加哥"}},
 {"America/Denver",{"Денвер","Denver","丹佛"}},
 {"America/Los_Angeles",{"Лос-Анджелес","Los Angeles","洛杉矶"}},
 {"Australia/Sydney",{"Сидней","Sydney","悉尼"}},
 {"Etc/UTC",{"UTC","UTC","UTC"}},
 {"ask",{"Другой пояс…","Other time zone…","其他时区…"}}
};
enum {RU=1,EN,ZH,SHOW,AUTO,NEXT,BACK,MANUAL};
typedef struct {int id,x,y,w,h;} Hit;
static Hit buttons[10];
static int nbuttons;
static int zone(void){
 int n=gtk_combo_box_get_active(zones[lang]);
 return n>=0&&n<COUNT(cities)?n:COUNT(cities)-1;
}
static void color(unsigned rgb,double a){
 cairo_set_source_rgba(cr,(rgb>>16)/255.,((rgb>>8)&255)/255.,(rgb&255)/255.,a);
}
static void roundbox(double x,double y,double w,double h,double r){
 cairo_new_path(cr);
 cairo_arc(cr,x+w-r,y+r,r,-TAU/4,0);cairo_arc(cr,x+w-r,y+h-r,r,0,TAU/4);
 cairo_arc(cr,x+r,y+h-r,r,TAU/4,TAU/2);cairo_arc(cr,x+r,y+r,r,TAU/2,TAU*.75);
 cairo_close_path(cr);
}
static void fill(int x,int y,int w,int h,int r,unsigned rgb){
 color(rgb,1);roundbox(x,y,w,h,r);cairo_fill(cr);
}
static void outline(int x,int y,int w,int h,int r,unsigned rgb){
 color(rgb,1);roundbox(x,y,w,h,r);cairo_set_line_width(cr,1.5);cairo_stroke(cr);
}
static void type(int x,int y,int w,int size,int weight,int rgb,int center,const char *s){
 Obj layout=pango_cairo_create_layout(cr),font=pango_font_description_new();
 pango_font_description_set_family(font,"DejaVu Sans");
 pango_font_description_set_weight(font,weight);
 pango_layout_set_text(layout,s,-1);
 int width=0,h;
 do{
  pango_font_description_set_absolute_size(font,1024.*size--);
  pango_layout_set_font_description(layout,font);
  pango_layout_get_pixel_size(layout,&width,&h);
 }while(width>w&&size>=10);
 color(rgb,1);cairo_move_to(cr,center?x+(w-width)/2:x,y-h/2);pango_cairo_show_layout(cr,layout);
 pango_font_description_free(font);g_object_unref(layout);
}
static void label(int x,int y,int w,int size,int rgb,const char *s){type(x,y,w,size,400,rgb,0,s);}
static void hit(int id,int x,int y,int w,int h){buttons[nbuttons++]=(Hit){id,x,y,w,h};}
static void btn(int id,int x,int y,int w,int h,const char *s,int selected){
 hit(id,x,y,w,h);
 int hot=hover==id;
 fill(x,y,w,h,12,selected?(hot?0x9bfff1:TEAL):(hot?0x223751:FIELD));
 if(!selected||focus==id)outline(x,y,w,h,12,focus==id?ORANGE:selected?TEAL:LINE);
 type(x,y+h/2,w,16,700,selected?INK:PAPER,1,s);
}
static void toggle(int id,int y,int active,const char *s){
 hit(id,510,y-18,470,36);
 fill(510,y-11,40,22,11,active?TEAL:0x394961);
 fill(active?531:513,y-8,16,16,8,active?INK:PAPER);
 if(focus==id)outline(506,y-15,48,30,14,ORANGE);
 label(564,y,415,15,hover==id?TEAL:PAPER,s);
}
static void picture(Obj img,int x,int y,double k){
 if(!img)return;
 cairo_save(cr);
 if(img==orbi){
  // Keep the original pixel grid near native size, also at fractional desktop scales.
  double target=k*scale,zoom=(target>=.91&&target<=1.09)?1:target;
  cairo_identity_matrix(cr);
  cairo_translate(cr,(int)(ox+x*scale+210*(target-zoom)+.5),(int)(oy+y*scale+232*(target-zoom)+.5));
  cairo_scale(cr,zoom,zoom);
 }else{cairo_translate(cr,x,y);cairo_scale(cr,k,k);}
 gdk_cairo_set_source_pixbuf(cr,img,0,0);
 if(img==orbi)cairo_pattern_set_filter(cairo_get_source(cr),3); // NEAREST
 cairo_paint(cr);cairo_restore(cr);
}
static void artwork(void){
 cairo_save(cr);roundbox(20,20,423,620,23);cairo_clip(cr);
 fill(20,20,423,620,0,0x0c2442);
 picture(sky,-96,12,1.4);
 color(0x05101f,.26);cairo_paint(cr);
 for(int i=0;i<3;i++){
  cairo_save(cr);cairo_translate(cr,231,300);cairo_rotate(cr,-.37);
  cairo_scale(cr,1,.48+i*.13);cairo_arc(cr,0,0,175+i*33,0,TAU);
  color(TEAL,.22);cairo_set_line_width(cr,1.6);cairo_stroke(cr);cairo_restore(cr);
 }
 fill(47,320,11,11,5,TEAL);fill(352,163,13,13,6,ORANGE);
 picture(orbi,70,113,.765);
 cairo_save(cr);cairo_translate(cr,73,71);cairo_rotate(cr,-.54);
 cairo_set_line_width(cr,8);
 color(TEAL,1);cairo_arc(cr,0,0,16,3.26,6.17);cairo_stroke(cr);
 color(PAPER,1);cairo_arc(cr,0,0,16,.12,3.02);cairo_stroke(cr);
 fill(-5,-5,10,10,4,ORANGE);cairo_restore(cr);
 type(109,71,217,23,700,PAPER,0,"OPPC OS");
 type(320,71,89,13,700,TEAL,1,"DEV 5");
 type(51,504,374,24,700,PAPER,0,T("Орби на связи","Orbi is here","奥比已就绪"));
 label(52,549,362,15,0xc0d3eb,page?T("Запомни логин и пароль для входа.","Remember your login and password.","请记住用户名和密码。"):online?T("Для этой версии нужен интернет.","This edition needs internet access.","此版本需要互联网。"):T("Всё нужное уже в образе.","Everything is on the install media.","安装文件已在本地。"));
 label(52,578,366,15,0xc0d3eb,page?T("Пароль нужен и для настроек.","Settings can ask for your password too.","更改设置也可能需要密码。"):online?T("Включи сеть NAT в виртуалке.","Enable NAT on the virtual machine.","请启用虚拟机的 NAT 网络。"):T("Установить можно без интернета.","No internet connection required.","无需连接互联网。"));
 cairo_restore(cr);
}
static int draw(Obj a,Obj event,Obj data){
 (void)event;(void)data;
 cr=gdk_cairo_create(gtk_widget_get_window(a));color(BG,1);cairo_paint(cr);
 cairo_translate(cr,ox,oy);cairo_scale(cr,scale,scale);nbuttons=0;
 artwork();
 const char *steps[]={T("Регион","Region","区域"),T("Профиль","Profile","账户"),T("Диск","Disk","磁盘"),T("Установка","Install","安装"),T("Готово","Done","完成")};
 for(int i=0;i<5;i++){
  int x=510+i*98;
  fill(x,56,86,4,2,i<=page?TEAL:LINE);
  type(x,79,92,13,700,i<=page?TEAL:MUTED,0,steps[i]);
 }
 type(510,145,490,34,700,PAPER,0,page?T("Твой профиль","Your profile","本地账户"):T("Добро пожаловать","Welcome","欢迎使用"));
 label(510,187,488,16,MUTED,page?T("Создай локальную учётную запись.","Create a local account.","创建一个本地账户。"):T("Выбери язык системы и часовой пояс.","Choose a language and time zone.","选择系统语言和时区。"));
 if(!page){
  label(510,248,450,15,PAPER,T("Язык системы","Language","语言"));
  const char *choices[]={"Русский","English","中文"};
  for(int j=0;j<3;j++)btn(j+RU,510+j*162,272,151,53,choices[j],lang==j);
  label(510,371,450,15,PAPER,T("Город или часовой пояс","City or time zone","城市或时区"));
  label(510,480,480,14,MUTED,T("Нет своего города? Выбери «Другой пояс…».","City missing? Select Other time zone.","如果找不到所在城市，请选择其他时区。"));
  hit(MANUAL,503,556,239,58);
  type(510,585,228,15,500,focus==MANUAL?ORANGE:hover==MANUAL?TEAL:MUTED,0,T("Расширенный режим","Advanced setup","高级安装"));
 }else{
  const char *names[]={T("Логин","Username","用户名"),T("Пароль","Password","密码"),T("Повтори пароль","Confirm password","确认密码")};
  for(int i=0;i<3;i++){
   int y=241+i*80;
   label(510,y-14,450,14,PAPER,names[i]);
   fill(510,y+4,474,43,10,FIELD);
   outline(510,y+4,474,43,10,gtk_window_get_focus(win)==entries[i]?TEAL:LINE);
  }
  toggle(SHOW,477,reveal,T("Показать оба пароля","Show both passwords","显示密码"));
  toggle(AUTO,512,automatic,T("Входить автоматически на этом ПК","Sign in automatically on this PC","在此电脑上自动登录"));
  btn(BACK,510,559,130,52,T("Назад","Back","上一步"),0);
  label(510,634,490,13,MUTED,automatic?T("Любой человек за этим ПК сможет войти.","Anyone at this computer can sign in.","使用此电脑的任何人都可以登录。"):T("Логин латиницей. Пароль от 8 символов.","Latin username. At least 8 characters for the password.","用户名使用英文字母，密码至少 8 位。"));
 }
 if(error)type(510,544,500,14,700,ORANGE,0,error);
 btn(NEXT,773,559,211,52,page?T("К выбору диска  →","Choose disk  →","选择磁盘  →"):T("Далее  →","Continue  →","继续  →"),1);
 cairo_destroy(cr);return 1;
}
#include "actions.inc"
