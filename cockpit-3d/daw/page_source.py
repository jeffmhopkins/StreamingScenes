"""Where a DAW screen's page comes from, and how big its browser source is.

    page(view, width, height) -> {"html" or "url", "width", "height"}

The page is pages/daw.html, given to JStream inline (`html`, with its view and size set by a
script ahead of the page's own) or, with PAGES=http://..., loaded from a server of pages/
(serve_pages.py). Either way the dict is a browser source's settings to spread into it:
its `width` and `height` are the page's W x H times its sharpness.

DAW_S sets the sharpness: `1` (the default) draws each page at W x H; a whole number n draws
it n times sharper, W·n x H·n (the page draws in W x H units, scaled; pages/daw.html's
`window.DAW_S`, or `?s=` on a URL); `auto` makes each page as sharp as fits a 1920 x 1080
frame, n = max(1, min(1920 // W, 1080 // H)), so a 640 x 360 screen is drawn at 3x. The
atlas cells stay as they are: a source is stretched into its cell whatever its size.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = os.environ.get("PAGES", "")
DAW_S = os.environ.get("DAW_S", "1").strip().lower()
DAW_HTML = open(os.path.join(HERE, "pages", "daw.html"), encoding="utf-8").read()


def sharpness(width, height, setting=None):
    """The factor a width x height page is drawn at, from DAW_S (or `setting`)."""
    setting = DAW_S if setting is None else setting
    if setting == "auto":
        return max(1, min(1920 // width, 1080 // height))
    try:
        n = int(setting)
    except ValueError:
        raise SystemExit(f"DAW_S={setting!r}: give auto or a whole number of 1 or more")
    if n < 1:
        raise SystemExit(f"DAW_S={setting!r}: give auto or a whole number of 1 or more")
    return n


def page(view, width=640, height=360):
    """A browser source's page and size for one view of pages/daw.html."""
    s = sharpness(width, height)
    size = {"width": width * s, "height": height * s}
    if PAGES:
        return {"url": f"{PAGES}/daw.html?view={view}&w={width}&h={height}" + (f"&s={s}" if s > 1 else ""),
                **size}
    head = (f'<head><script>window.DAW_VIEW="{view}";window.DAW_W={width};window.DAW_H={height}'
            + (f";window.DAW_S={s}" if s > 1 else "") + "</script>")
    return {"html": DAW_HTML.replace("<head>", head, 1), **size}
