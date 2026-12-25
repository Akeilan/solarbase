/* Solar Terminal: a small native GTK3 + VTE terminal with the SolarBase look
 * and compositor blur (_KDE_NET_WM_BLUR_BEHIND_REGION). MIT License. */
#define _GNU_SOURCE
#include <gtk/gtk.h>
#include <vte/vte.h>
#include <gdk/gdkx.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define DEFAULT_FONT "DejaVu Sans Mono Bold 13"
#define BG_ALPHA 0.60
#define URL_REGEX "(https?|ftp|file)://[-A-Za-z0-9+&@#/%?=~_|!:,.;]*[-A-Za-z0-9+&@#/%=~_|]"

static const char *const PALETTE_HEX[16] = {
    "#000000", "#9F4E44", "#2EE63A", "#C9D487",
    "#9A92FF", "#A057A3", "#6ABFC6", "#ADADAD",
    "#626262", "#CB7E75", "#39FF14", "#E8F0A0",
    "#BDB7FF", "#C88ACC", "#A0E8EE", "#FFFFFF",
};

typedef struct {
    GtkWidget *win;
    GtkWidget *notebook;
    char *fixed_title;
    char *init_dir;
    char **cmd;
} TermApp;

static void update_tab_bar(TermApp *app)
{
    int n = gtk_notebook_get_n_pages(GTK_NOTEBOOK(app->notebook));
    gtk_notebook_set_show_tabs(GTK_NOTEBOOK(app->notebook), n > 1);
}

static void update_win_title(TermApp *app)
{
    if (app->fixed_title) {
        gtk_window_set_title(GTK_WINDOW(app->win), app->fixed_title);
        return;
    }
    int page = gtk_notebook_get_current_page(GTK_NOTEBOOK(app->notebook));
    if (page < 0) return;
    GtkWidget *w = gtk_notebook_get_nth_page(GTK_NOTEBOOK(app->notebook), page);
    if (!w) return;
    const char *t = vte_terminal_get_window_title(VTE_TERMINAL(w));
    gtk_window_set_title(GTK_WINDOW(app->win), (t && *t) ? t : "Solar Terminal");
}

static char *active_cwd(TermApp *app)
{
    int page = gtk_notebook_get_current_page(GTK_NOTEBOOK(app->notebook));
    if (page < 0) return NULL;
    GtkWidget *w = gtk_notebook_get_nth_page(GTK_NOTEBOOK(app->notebook), page);
    if (!w) return NULL;
    const char *uri = vte_terminal_get_current_directory_uri(VTE_TERMINAL(w));
    if (!uri) return NULL;
    return g_filename_from_uri(uri, NULL, NULL);
}

static void apply_solarbase_style(VteTerminal *term)
{
    GdkRGBA fg, bg, cur_bg, cur_fg, pal[16];
    gdk_rgba_parse(&fg, "#FFFFFF");
    gdk_rgba_parse(&bg, "#40318D");
    bg.alpha = BG_ALPHA;
    gdk_rgba_parse(&cur_bg, "#FFFFFF");
    gdk_rgba_parse(&cur_fg, "#40318D");
    for (int i = 0; i < 16; i++)
        gdk_rgba_parse(&pal[i], PALETTE_HEX[i]);

    vte_terminal_set_colors(term, &fg, &bg, pal, 16);
    vte_terminal_set_color_cursor(term, &cur_bg);
    vte_terminal_set_color_cursor_foreground(term, &cur_fg);
    vte_terminal_set_cursor_blink_mode(term, VTE_CURSOR_BLINK_ON);
    vte_terminal_set_cursor_shape(term, VTE_CURSOR_SHAPE_BLOCK);
    vte_terminal_set_scrollback_lines(term, 10000);
    vte_terminal_set_audible_bell(term, FALSE);
    vte_terminal_set_bold_is_bright(term, TRUE);
    vte_terminal_set_mouse_autohide(term, TRUE);
    vte_terminal_set_allow_hyperlink(term, TRUE);
    vte_terminal_set_clear_background(term, TRUE);

    PangoFontDescription *fd = pango_font_description_from_string(DEFAULT_FONT);
    vte_terminal_set_font(term, fd);
    pango_font_description_free(fd);

    GError *err = NULL;
    /* PCRE2_MULTILINE = 0x00000400u (matches without needing pcre2.h) */
    VteRegex *rx = vte_regex_new_for_match(URL_REGEX, -1, 0x00000400u, &err);
    if (rx) {
        int tag = vte_terminal_match_add_regex(term, rx, 0);
        vte_terminal_match_set_cursor_name(term, tag, "pointer");
        vte_regex_unref(rx);
    } else if (err) {
        g_error_free(err);
    }
}

static void on_title_changed(VteTerminal *term, gpointer data)
{
    TermApp *app = data;
    const char *t = vte_terminal_get_window_title(term);
    gtk_notebook_set_tab_label_text(GTK_NOTEBOOK(app->notebook), GTK_WIDGET(term), (t && *t) ? t : "Terminal");
    update_win_title(app);
}

static void close_term_widget(TermApp *app, GtkWidget *w)
{
    int idx = gtk_notebook_page_num(GTK_NOTEBOOK(app->notebook), w);
    if (idx >= 0) gtk_notebook_remove_page(GTK_NOTEBOOK(app->notebook), idx);
    int left = gtk_notebook_get_n_pages(GTK_NOTEBOOK(app->notebook));
    if (left <= 0) gtk_widget_destroy(app->win);
    else {
        update_tab_bar(app);
        update_win_title(app);
    }
}

static void on_child_exited(VteTerminal *term, int status, gpointer data)
{
    (void)status;
    close_term_widget(data, GTK_WIDGET(term));
}

static void spawn_cb(VteTerminal *term, GPid pid, GError *err, gpointer data)
{
    (void)pid;
    if (err) {
        g_printerr("solar-terminal: spawn failed: %s\n", err->message);
        close_term_widget(data, GTK_WIDGET(term));
    }
}

static GtkWidget *add_tab(TermApp *app, const char *cwd, char **argv_override)
{
    GtkWidget *tw = vte_terminal_new();
    VteTerminal *term = VTE_TERMINAL(tw);
    apply_solarbase_style(term);

    int idx = gtk_notebook_append_page(GTK_NOTEBOOK(app->notebook), tw, gtk_label_new("Terminal"));
    gtk_notebook_set_tab_reorderable(GTK_NOTEBOOK(app->notebook), tw, TRUE);
    gtk_container_child_set(GTK_CONTAINER(app->notebook), tw, "tab-expand", TRUE, NULL);
    gtk_widget_show(tw);
    gtk_notebook_set_current_page(GTK_NOTEBOOK(app->notebook), idx);
    update_tab_bar(app);

    g_signal_connect(term, "window-title-changed", G_CALLBACK(on_title_changed), app);
    g_signal_connect(term, "child-exited", G_CALLBACK(on_child_exited), app);

    char *fallback_argv[2] = { NULL, NULL };
    char **argv = argv_override;
    if (!argv || !argv[0]) {
        const char *sh = g_getenv("SHELL");
        if (!sh || !*sh || access(sh, X_OK) != 0) sh = "/bin/bash";
        fallback_argv[0] = (char *)sh;
        argv = fallback_argv;
    }

    const char *dir = (cwd && *cwd) ? cwd : g_get_home_dir();
    vte_terminal_spawn_async(term, VTE_PTY_DEFAULT, dir, argv, NULL,
                             G_SPAWN_SEARCH_PATH, NULL, NULL, NULL, -1, NULL, spawn_cb, app);
    gtk_widget_grab_focus(tw);
    return tw;
}

static VteTerminal *current_term(TermApp *app)
{
    int p = gtk_notebook_get_current_page(GTK_NOTEBOOK(app->notebook));
    if (p < 0) return NULL;
    GtkWidget *w = gtk_notebook_get_nth_page(GTK_NOTEBOOK(app->notebook), p);
    return w ? VTE_TERMINAL(w) : NULL;
}

static void on_menu_copy(GtkMenuItem *mi, gpointer data) { (void)mi; VteTerminal *t = current_term(data); if (t) vte_terminal_copy_clipboard_format(t, VTE_FORMAT_TEXT); }
static void on_menu_paste(GtkMenuItem *mi, gpointer data) { (void)mi; VteTerminal *t = current_term(data); if (t) vte_terminal_paste_clipboard(t); }
static void on_menu_select_all(GtkMenuItem *mi, gpointer data) { (void)mi; VteTerminal *t = current_term(data); if (t) vte_terminal_select_all(t); }
static void on_menu_new_tab(GtkMenuItem *mi, gpointer data) { (void)mi; TermApp *app = data; char *cwd = active_cwd(app); add_tab(app, cwd, NULL); g_free(cwd); }
static void on_menu_close_tab(GtkMenuItem *mi, gpointer data) { (void)mi; TermApp *app = data; VteTerminal *t = current_term(app); if (t) close_term_widget(app, GTK_WIDGET(t)); }
static void on_menu_reset_zoom(GtkMenuItem *mi, gpointer data) { (void)mi; VteTerminal *t = current_term(data); if (t) vte_terminal_set_font_scale(t, 1.0); }

static void popup_menu(TermApp *app, GdkEventButton *ev)
{
    GtkWidget *m = gtk_menu_new();
    struct { const char *label; GCallback cb; } items[] = {
        { "Copy", G_CALLBACK(on_menu_copy) },
        { "Paste", G_CALLBACK(on_menu_paste) },
        { "Select All", G_CALLBACK(on_menu_select_all) },
        { NULL, NULL },
        { "New Tab", G_CALLBACK(on_menu_new_tab) },
        { "Close Tab", G_CALLBACK(on_menu_close_tab) },
        { NULL, NULL },
        { "Reset Zoom", G_CALLBACK(on_menu_reset_zoom) },
    };
    for (size_t i = 0; i < G_N_ELEMENTS(items); i++) {
        if (!items[i].label) { gtk_menu_shell_append(GTK_MENU_SHELL(m), gtk_separator_menu_item_new()); continue; }
        GtkWidget *mi = gtk_menu_item_new_with_label(items[i].label);
        g_signal_connect(mi, "activate", items[i].cb, app);
        gtk_menu_shell_append(GTK_MENU_SHELL(m), mi);
    }
    gtk_widget_show_all(m);
    gtk_menu_popup_at_pointer(GTK_MENU(m), (GdkEvent *)ev);
}

static gboolean on_button_press(GtkWidget *w, GdkEventButton *ev, gpointer data)
{
    (void)w;
    TermApp *app = data;
    if (ev->type == GDK_BUTTON_PRESS && ev->button == 3) {
        popup_menu(app, ev);
        return TRUE;
    }
    if (ev->type == GDK_BUTTON_PRESS && ev->button == 1 && (ev->state & GDK_CONTROL_MASK)) {
        VteTerminal *t = current_term(app);
        if (t) {
            char *url = vte_terminal_match_check_event(t, (GdkEvent *)ev, NULL);
            if (url) {
                gtk_show_uri_on_window(GTK_WINDOW(app->win), url, ev->time, NULL);
                g_free(url);
                return TRUE;
            }
        }
    }
    return FALSE;
}

static gboolean on_key_press(GtkWidget *w, GdkEventKey *ev, gpointer data)
{
    (void)w;
    TermApp *app = data;
    guint mods = ev->state & gtk_accelerator_get_default_mod_mask();
    VteTerminal *t = current_term(app);
    if (!t) return FALSE;

    if (mods == (GDK_CONTROL_MASK | GDK_SHIFT_MASK)) {
        switch (ev->keyval) {
        case GDK_KEY_C: vte_terminal_copy_clipboard_format(t, VTE_FORMAT_TEXT); return TRUE;
        case GDK_KEY_V: vte_terminal_paste_clipboard(t); return TRUE;
        case GDK_KEY_A: vte_terminal_select_all(t); return TRUE;
        case GDK_KEY_T: {
            char *cwd = active_cwd(app);
            add_tab(app, cwd, NULL);
            g_free(cwd);
            return TRUE;
        }
        case GDK_KEY_W: close_term_widget(app, GTK_WIDGET(t)); return TRUE;
        case GDK_KEY_plus:
        case GDK_KEY_underscore:
            vte_terminal_set_font_scale(t, vte_terminal_get_font_scale(t) * 1.1);
            return TRUE;
        default: break;
        }
    }
    if (mods == GDK_CONTROL_MASK) {
        switch (ev->keyval) {
        case GDK_KEY_equal:
        case GDK_KEY_plus:
        case GDK_KEY_KP_Add:
            vte_terminal_set_font_scale(t, vte_terminal_get_font_scale(t) * 1.1);
            return TRUE;
        case GDK_KEY_minus:
        case GDK_KEY_KP_Subtract:
            vte_terminal_set_font_scale(t, vte_terminal_get_font_scale(t) / 1.1);
            return TRUE;
        case GDK_KEY_0:
        case GDK_KEY_KP_0:
            vte_terminal_set_font_scale(t, 1.0);
            return TRUE;
        case GDK_KEY_Page_Up: {
            int n = gtk_notebook_get_n_pages(GTK_NOTEBOOK(app->notebook));
            int p = gtk_notebook_get_current_page(GTK_NOTEBOOK(app->notebook));
            if (n > 1) gtk_notebook_set_current_page(GTK_NOTEBOOK(app->notebook), (p + n - 1) % n);
            return TRUE;
        }
        case GDK_KEY_Page_Down: {
            int n = gtk_notebook_get_n_pages(GTK_NOTEBOOK(app->notebook));
            int p = gtk_notebook_get_current_page(GTK_NOTEBOOK(app->notebook));
            if (n > 1) gtk_notebook_set_current_page(GTK_NOTEBOOK(app->notebook), (p + 1) % n);
            return TRUE;
        }
        default: break;
        }
    }
    return FALSE;
}

static void on_realize(GtkWidget *w, gpointer data)
{
    (void)data;
    GdkWindow *gw = gtk_widget_get_window(w);
    if (!gw || !GDK_IS_X11_WINDOW(gw)) return;
    /* Ask Orrery (and KWin / picom) to blur behind the translucent background. */
    gdk_property_change(gw,
                        gdk_atom_intern_static_string("_KDE_NET_WM_BLUR_BEHIND_REGION"),
                        gdk_atom_intern_static_string("CARDINAL"),
                        32, GDK_PROP_MODE_REPLACE, NULL, 0);
}

static void on_switch_page(GtkNotebook *nb, GtkWidget *page, guint num, gpointer data)
{
    (void)nb; (void)page; (void)num;
    update_win_title(data);
}

static void apply_css(void)
{
    const char *css =
        "window.solar-terminal, window.solar-terminal notebook, window.solar-terminal notebook stack {"
        "  background-color: transparent;"
        "}"
        "window.solar-terminal header.top {"
        "  background-color: rgba(18, 14, 44, 0.85);"
        "  border-bottom: 1px solid rgba(0, 229, 255, 0.35);"
        "}";
    GtkCssProvider *p = gtk_css_provider_new();
    gtk_css_provider_load_from_data(p, css, -1, NULL);
    gtk_style_context_add_provider_for_screen(gdk_screen_get_default(), GTK_STYLE_PROVIDER(p),
                                              GTK_STYLE_PROVIDER_PRIORITY_APPLICATION);
    g_object_unref(p);
}

int main(int argc, char **argv)
{
    TermApp app = {0};
    int split = -1;
    char *cmd_str = NULL;

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--") == 0) {
            split = i + 1;
            break;
        } else if (strcmp(argv[i], "-e") == 0 && i + 1 < argc) {
            if (i + 2 < argc) {
                split = i + 1;
            } else {
                cmd_str = argv[i + 1];
            }
            break;
        } else if (g_str_has_prefix(argv[i], "--title=")) {
            app.fixed_title = argv[i] + 8;
        } else if (strcmp(argv[i], "--title") == 0 && i + 1 < argc) {
            app.fixed_title = argv[++i];
        } else if (g_str_has_prefix(argv[i], "--working-directory=")) {
            app.init_dir = argv[i] + 20;
        } else if ((strcmp(argv[i], "--working-directory") == 0 || strcmp(argv[i], "--wd") == 0) && i + 1 < argc) {
            app.init_dir = argv[++i];
        } else if (strcmp(argv[i], "--help") == 0 || strcmp(argv[i], "-h") == 0) {
            g_print("Usage: solar-terminal [--title TITLE] [--working-directory DIR] [-- CMD [ARGS...]]\n");
            return 0;
        }
    }

    char *parsed_argv = NULL;
    char **exec_argv = NULL;
    if (split > 0 && split < argc) {
        exec_argv = &argv[split];
    } else if (cmd_str) {
        int pargc = 0;
        GError *err = NULL;
        if (g_shell_parse_argv(cmd_str, &pargc, &exec_argv, &err)) {
            parsed_argv = (char *)1;
        } else if (err) {
            g_printerr("solar-terminal: %s\n", err->message);
            g_error_free(err);
            return 1;
        }
    }

    int gtk_argc = 1;
    char *gtk_argv[] = { argv[0], NULL };
    char **gtk_argv_p = gtk_argv;
    gtk_init(&gtk_argc, &gtk_argv_p);
    g_set_prgname("solar-terminal");
    g_set_application_name("Solar Terminal");
    apply_css();

    app.win = gtk_window_new(GTK_WINDOW_TOPLEVEL);
    gtk_window_set_wmclass(GTK_WINDOW(app.win), "solar-terminal", "solar-terminal");
    gtk_window_set_role(GTK_WINDOW(app.win), "solar-terminal");
    gtk_window_set_default_size(GTK_WINDOW(app.win), 820, 500);
    gtk_window_set_title(GTK_WINDOW(app.win), app.fixed_title ? app.fixed_title : "Solar Terminal");
    gtk_window_set_icon_name(GTK_WINDOW(app.win), "utilities-terminal");
    gtk_style_context_add_class(gtk_widget_get_style_context(app.win), "solar-terminal");
    gtk_widget_set_app_paintable(app.win, TRUE);

    GdkScreen *scr = gtk_widget_get_screen(app.win);
    GdkVisual *vis = gdk_screen_get_rgba_visual(scr);
    if (vis) gtk_widget_set_visual(app.win, vis);

    app.notebook = gtk_notebook_new();
    gtk_notebook_set_scrollable(GTK_NOTEBOOK(app.notebook), TRUE);
    gtk_notebook_set_show_border(GTK_NOTEBOOK(app.notebook), FALSE);
    gtk_container_add(GTK_CONTAINER(app.win), app.notebook);

    g_signal_connect(app.win, "realize", G_CALLBACK(on_realize), &app);
    g_signal_connect(app.win, "destroy", G_CALLBACK(gtk_main_quit), NULL);
    g_signal_connect(app.win, "key-press-event", G_CALLBACK(on_key_press), &app);
    g_signal_connect(app.notebook, "button-press-event", G_CALLBACK(on_button_press), &app);
    g_signal_connect(app.notebook, "switch-page", G_CALLBACK(on_switch_page), &app);

    add_tab(&app, app.init_dir, exec_argv);
    gtk_widget_show_all(app.win);
    update_tab_bar(&app);

    gtk_main();
    if (parsed_argv) g_strfreev(exec_argv);
    return 0;
}
