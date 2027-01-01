/* Minimal ABI declarations for GTK 2, using the exact libraries in the
 * selected Debian installer. All GTK objects stay opaque. */
#pragma once
typedef void *Obj;
extern int gtk_init_check(int *,char ***);
extern void gtk_main(void),gtk_main_quit(void),gtk_rc_parse_string(const char *);
extern Obj gtk_window_new(int),gtk_fixed_new(void),gtk_drawing_area_new(void),gtk_entry_new(void);
extern void gtk_window_move(Obj,int,int),gtk_window_set_decorated(Obj,int);
extern int gdk_screen_width(void),gdk_screen_height(void);
extern void gtk_fixed_put(Obj,Obj,int,int),gtk_container_add(Obj,Obj);
extern void gtk_widget_show(Obj),gtk_widget_hide(Obj),gtk_widget_grab_focus(Obj),gtk_widget_queue_draw(Obj);
extern void gtk_widget_set_size_request(Obj,int,int),gtk_widget_add_events(Obj,int);
extern Obj gtk_widget_get_window(Obj),gtk_window_get_focus(Obj);
extern void gtk_entry_set_max_length(Obj,int),gtk_entry_set_visibility(Obj,int),gtk_entry_set_has_frame(Obj,int);
extern void gtk_entry_set_text(Obj,const char *);
extern const char *gtk_entry_get_text(Obj);
extern Obj gtk_combo_box_new_text(void);
extern void gtk_combo_box_append_text(Obj,const char *),gtk_combo_box_set_active(Obj,int);
extern int gtk_combo_box_get_active(Obj);
extern unsigned long g_signal_connect_data(Obj,const char*,void(*)(void),Obj,Obj,int);
#define signal(o,k,f) g_signal_connect_data(o,k,(void(*)(void))f,0,0,0)
extern int gdk_event_get_coords(const void *,double *,double *);
extern int gdk_event_get_state(const void *,unsigned *);
extern int gdk_event_get_keyval(const void *,unsigned *);
extern Obj gdk_cairo_create(Obj),gdk_pixbuf_new_from_file(const char*,Obj);
extern void gdk_cairo_set_source_pixbuf(Obj,Obj,double,double),g_object_unref(Obj);
extern void cairo_new_path(Obj);
extern Obj gtk_event_box_new(void);
extern void cairo_identity_matrix(Obj),cairo_pattern_set_filter(Obj,int);
extern Obj cairo_get_source(Obj);
extern void cairo_scale(Obj,double,double),cairo_translate(Obj,double,double),cairo_save(Obj),cairo_restore(Obj),cairo_destroy(Obj);
extern void cairo_set_source_rgba(Obj,double,double,double,double),cairo_set_line_width(Obj,double);
extern void cairo_move_to(Obj,double,double),cairo_line_to(Obj,double,double),cairo_close_path(Obj),cairo_fill(Obj),cairo_stroke(Obj),cairo_paint(Obj),cairo_clip(Obj);
extern void cairo_arc(Obj,double,double,double,double,double),cairo_rotate(Obj,double);
extern Obj pango_cairo_create_layout(Obj),pango_font_description_new(void);
extern void pango_font_description_set_family(Obj,const char*),pango_font_description_set_weight(Obj,int);
extern void pango_font_description_set_absolute_size(Obj,double),pango_font_description_free(Obj);
extern void pango_layout_set_font_description(Obj,Obj),pango_layout_set_text(Obj,const char*,int),pango_layout_get_pixel_size(Obj,int*,int*);
extern void pango_cairo_show_layout(Obj,Obj);
extern char *crypt_gensalt_rn(const char *, unsigned long,const char *,int,char *,int);
extern char *crypt(const char *,const char *);
