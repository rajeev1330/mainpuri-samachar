// देश खंड: हिंदी समाचार RSS फ़ीड से शीर्षक, छोटा अंश और मूल ख़बर का लिंक।
const FEEDS = [
  { s: "अमर उजाला", u: "https://www.amarujala.com/rss/india-news.xml" },
  { s: "बीबीसी हिंदी", u: "https://feeds.bbci.co.uk/hindi/rss.xml" },
  { s: "एनडीटीवी इंडिया", u: "https://feeds.feedburner.com/ndtvkhabar-latest" },
  { s: "आज तक", u: "https://www.aajtak.in/rssfeeds/?id=home" }
];

const clean = (x = "") =>
  x.replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, "$1")
   .replace(/<[^>]*>/g, " ")
   .replace(/&nbsp;/g, " ").replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&#39;|&apos;/g, "'")
   .replace(/&lt;/g, "<").replace(/&gt;/g, ">")
   .replace(/\s+/g, " ").trim();
const tag = (item, name) => { const m = item.match(new RegExp(`<${name}[^>]*>([\\s\\S]*?)</${name}>`, "i")); return m ? clean(m[1]) : ""; };

async function readFeed(f) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), 6000);
  try {
    const r = await fetch(f.u, { signal: ctl.signal, headers: { "User-Agent": "Mozilla/5.0 (compatible; MainpuriSamachar/1.0)" } });
    if (!r.ok) return [];
    const xml = await r.text();
    return (xml.match(/<item[\s>][\s\S]*?<\/item>/gi) || []).slice(0, 15).map(it => {
      const date = new Date(tag(it, "pubDate"));
      return { s: f.s, t: tag(it, "title"), d: tag(it, "description"), l: tag(it, "link") || tag(it, "guid"), ts: isNaN(date) ? 0 : date.getTime() };
    }).filter(x => x.t && /^https?:\/\//.test(x.l));
  } catch { return []; } finally { clearTimeout(t); }
}

module.exports = async (req, res) => {
  const lists = await Promise.all(FEEDS.map(readFeed));
  const seen = new Set();
  const items = lists.flat().sort((a, b) => b.ts - a.ts).filter(x => !seen.has(x.t) && seen.add(x.t)).slice(0, 48).map(x => ({
    ...x,
    time: x.ts ? new Date(x.ts).toLocaleString("hi-IN", { timeZone: "Asia/Kolkata", day: "numeric", month: "long", hour: "numeric", minute: "2-digit" }) : ""
  }));
  res.setHeader("Cache-Control", "s-maxage=600, stale-while-revalidate=1800");
  res.status(200).json({ items });
};
