/* Firefox Glass (Commodore Solar): built-in blur request.
 *
 * Loaded into Firefox Glass at start (LD_PRELOAD, set by the launcher only).
 * Every time Firefox maps one of its own top-level windows, this marks it
 * with _KDE_NET_WM_BLUR_BEHIND_REGION, the standard blur request that the
 * Cinnamon UI branch (glassBlur.js) honours. The request is part of the
 * window from its first frame: no outside watcher, nothing to go stale.
 * Firefox itself is unchanged, so Mint's Firefox updates keep working.
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <X11/Xlib.h>
#include <X11/Xatom.h>

static void request_blur(Display *dpy, Window w)
{
    Window root, parent, *kids = NULL;
    unsigned int n;
    XWindowAttributes attr;

    if (!XQueryTree(dpy, w, &root, &parent, &kids, &n))
        return;
    if (kids)
        XFree(kids);
    if (parent != root)                       /* only top-level windows */
        return;
    if (!XGetWindowAttributes(dpy, w, &attr) || attr.override_redirect)
        return;                               /* menus and tooltips: no */
    Atom a = XInternAtom(dpy, "_KDE_NET_WM_BLUR_BEHIND_REGION", False);
    /* an empty region means "the whole window" */
    XChangeProperty(dpy, w, a, XA_CARDINAL, 32, PropModeReplace, NULL, 0);
}

int XMapWindow(Display *dpy, Window w)
{
    static int (*real)(Display *, Window);
    if (!real)
        real = (int (*)(Display *, Window))dlsym(RTLD_NEXT, "XMapWindow");
    request_blur(dpy, w);
    return real(dpy, w);
}

int XMapRaised(Display *dpy, Window w)
{
    static int (*real)(Display *, Window);
    if (!real)
        real = (int (*)(Display *, Window))dlsym(RTLD_NEXT, "XMapRaised");
    request_blur(dpy, w);
    return real(dpy, w);
}
