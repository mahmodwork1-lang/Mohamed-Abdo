// The couple's private guest list: every RSVP saved from the invitation. Open with /guests?k=<RSVP_ADMIN_KEY>.
const { list, get } = require("@vercel/blob");

const esc = s => String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));

async function readAll(){
  const blobs = []; let cursor;
  do { const r = await list({prefix: "rsvp/", cursor, limit: 1000}); blobs.push(...r.blobs); cursor = r.hasMore ? r.cursor : undefined; } while (cursor);
  const out = [];
  for (let i = 0; i < blobs.length; i += 20){
    const part = await Promise.all(blobs.slice(i, i + 20).map(async bl => {
      try { const r = await get(bl.pathname, {access: "private"}); return JSON.parse(await new Response(r.stream).text()); } catch (e) { return null; }
    }));
    out.push(...part.filter(Boolean));
  }
  return out.sort((a, b) => b.t.localeCompare(a.t));
}

module.exports = async (req, res) => {
  const key = process.env.RSVP_ADMIN_KEY;
  const given = (req.query && req.query.k) || "";
  res.setHeader("Cache-Control", "no-store");
  res.setHeader("X-Robots-Tag", "noindex, nofollow");
  if (!key || given !== key){ res.status(404).send("Not found"); return; }
  let rows = [];
  try { rows = await readAll(); } catch (e) { res.status(500).send("تعذر تحميل التأكيدات، جرّب تاني بعد شوية"); return; }
  const yes = rows.filter(r => r.att === "yes").length, no = rows.length - yes;
  const fmt = t => new Date(t).toLocaleString("en-GB", {timeZone: "Africa/Cairo", day: "numeric", month: "numeric", hour: "2-digit", minute: "2-digit", hour12: true});
  const cards = rows.map(r => `
    <article class="${r.att === "yes" ? "y" : "n"}">
      <header><b>${esc(r.name || "ضيف لم يكتب اسمه")}</b><span class="tag">${r.att === "yes" ? "هيحضر" : "معتذر"}</span></header>
      ${r.msg ? `<p>${esc(r.msg)}</p>` : ""}
      <time>${fmt(r.t)}</time>
    </article>`).join("");
  res.setHeader("Content-Type", "text/html; charset=utf-8");
  res.status(200).send(`<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>تأكيدات الحضور | خطوبة محمود وفاطمة</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Reem+Kufi:wght@400;600&display=swap">
<style>
body{margin:0;background:#f6efe2;color:#4a3b2a;font-family:"Reem Kufi",sans-serif}
.wrap{max-width:640px;margin:0 auto;padding:22px 16px 40px}
h1{font-family:Amiri,serif;font-size:1.9rem;text-align:center;margin:6px 0 2px;color:#8a6326}
.sub{text-align:center;margin:0 0 18px;color:#8b7356;font-size:.9rem}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:18px}
.stats div{background:#fffaf0;border:1px solid #e2cfa2;border-radius:14px;padding:12px 6px;text-align:center}
.stats b{display:block;font-size:1.8rem;color:#8a6326}
.stats span{font-size:.8rem;color:#8b7356}
article{background:#fffdf8;border:1px solid #e8d9b8;border-inline-start:5px solid #b8924f;border-radius:12px;padding:12px 14px;margin-bottom:10px}
article.n{border-inline-start-color:#b9a99a}
header{display:flex;justify-content:space-between;align-items:center;gap:8px}
header b{font-family:Amiri,serif;font-size:1.25rem}
.tag{font-size:.75rem;padding:3px 10px;border-radius:999px;background:#f3e4c2;color:#7a5626;white-space:nowrap}
.n .tag{background:#eee6dc;color:#7c6c5c}
article p{font-family:Amiri,serif;font-size:1.08rem;margin:6px 0 4px;line-height:1.7}
time{font-size:.72rem;color:#a08b70;direction:ltr;display:inline-block}
.empty{text-align:center;color:#8b7356;padding:30px 0}
.refresh{display:block;margin:0 auto 16px;font:inherit;font-size:.85rem;color:#7a5626;background:#fffaf0;border:1px solid #d9c08a;border-radius:999px;padding:7px 16px;cursor:pointer}
</style></head><body><main class="wrap">
<h1>تأكيدات الحضور</h1><p class="sub">خطوبة محمود وفاطمة، الأحدث فوق</p>
<div class="stats"><div><b>${yes}</b><span>هيحضروا</span></div><div><b>${no}</b><span>معتذرين</span></div><div><b>${rows.length}</b><span>الإجمالي</span></div></div>
<button class="refresh" onclick="location.reload()">تحديث</button>
${cards || '<p class="empty">لسه مفيش تأكيدات</p>'}
</main></body></html>`);
};
