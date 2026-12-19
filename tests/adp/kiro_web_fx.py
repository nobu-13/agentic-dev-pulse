"""WP9: synthetic kiro.dev responses (Markdown indexes, RSS, Atom) for the KiroWebAdapter tests. No network: the routes are served by a fake client."""
import datetime

from adp import adapters as A
from adp import kiro_web as KW

HOST = "https://kiro.dev"
# (title, url key under /changelog/, label, day): the same shapes as the live index (a version, no version, a patch release, a Crew entry, a Models entry)
ENTRIES = [
    ("Approve for Me Limits", "cli/3-13", "CLI 3.13.0", "2026-12-18"),
    ("Give Each Bot a Soul", "crew/0-16", "Crew 0.16.0", "2026-12-17"),
    ("Tab Autocomplete Retired", "ide/1-7-54", "IDE 1.7.54", "2026-12-17"),
    ("Claude Fable 5.2 Moves to Active", "models/fable-5-2-active", "Models", "2026-12-14"),
    ("Memories in Kiro Web", "web/memories-in-kiro-web", "Web", "2026-11-30"),
    ("Power Search in the IDE", "ide/power-search", "IDE 1.2.56", "2026-10-01"),
    ("Enterprise Management Is Now Generally Available", "general/enterprise-management-ga", "General", "2026-11-30"),
]
BLOG = [("Finding hidden defects in benchmarks", "hidden-defect-benchmarks", "2026-12-18T18:30:00.000Z")]
INDEX_EP = HOST + "/changelog.md"
PRODUCT_EPS = {"ide": HOST + "/changelog/ide.md", "cli": HOST + "/changelog/cli.md", "web": HOST + "/changelog/web.md",
               "models": HOST + "/changelog/models.md", "crew": HOST + "/changelog/crew.md", "govcloud": HOST + "/changelog/govcloud.md"}
CL_RSS, CL_ATOM = HOST + "/changelog/feed.rss", HOST + "/changelog/feed.atom"
BLOG_RSS, BLOG_ATOM = HOST + "/blog/feed.rss", HOST + "/blog/feed.atom"


def index_md(entries, title="Changelog"):
    lines = ["> ## Documentation Index", "", "# %s" % title, "", "Entries: %d, newest first.  " % len(entries), "Canonical URL: %s/changelog/" % HOST, ""]
    lines += ["- [%s](%s/changelog/%s.md): %s, released %s (UTC)." % (t, HOST, k, label, day) for t, k, label, day in entries]
    return "\n".join(lines) + "\n"


def rss(entries, category=True):
    def pub(day):
        d = datetime.date.fromisoformat(day)
        return "%s, %02d %s %d 00:00:00 GMT" % (("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")[d.weekday()], d.day, d.strftime("%b"), d.year)
    items = "".join("<item><title>%s%s</title><link>%s/changelog/%s</link><pubDate>%s</pubDate>%s</item>" % (
        (label.split()[0] + ": ") if category else "", t, HOST, k, pub(day), "<category>%s</category>" % label.split()[0] if category else "") for t, k, label, day in entries)
    return ('<?xml version="1.0"?><rss version="2.0"><channel><title>Kiro Changelog</title>%s</channel></rss>' % items).encode()


def atom_blog(posts):
    es = "".join("<entry><title>%s</title><link href=\"%s/blog/%s\" /><id>%s/blog/%s</id><published>%s</published></entry>" % (t, HOST, k, HOST, k, d) for t, k, d in posts)
    return ('<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><title>Kiro Blog</title>%s</feed>' % es).encode()


def md_resp(text):
    return A.Response(200, text.encode("utf-8"), {"content-type": "text/markdown"})


def only(entries, prefix):
    return [e for e in entries if e[1].startswith(prefix + "/")]


def routes(entries=ENTRIES, blog=BLOG):
    r = {INDEX_EP: md_resp(index_md(entries)), CL_RSS: A.Response(200, rss(entries)), CL_ATOM: A.Response(200, rss(entries)),
         BLOG_RSS: A.Response(200, atom_blog(blog)), BLOG_ATOM: A.Response(200, atom_blog(blog))}
    for k, ep in PRODUCT_EPS.items():
        r[ep] = md_resp(index_md(only(entries, k), k.upper() + " changelog"))
    return r


def source(sid, endpoints, method="PERMITTED_WEB"):
    return {"source_id": sid, "package_id": "kiro", "method": method, "endpoints": endpoints,
            "rate_limit": {"self_imposed": {"max_requests_per_run": len(endpoints), "min_interval_s": 0}}}


def adapter(client):
    return KW.KiroWebAdapter(client)
