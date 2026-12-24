// Saves each RSVP privately (Vercel Blob, private store) so the guest never has to leave the page.
const { put } = require("@vercel/blob");

module.exports = async (req, res) => {
  if (req.method !== "POST") { res.status(405).json({ok: false}); return; }
  let b = req.body;
  if (typeof b === "string") { try { b = JSON.parse(b); } catch (e) { b = {}; } }
  b = b || {};
  const clean = (v, n) => String(v || "").replace(/[\u0000-\u0008\u000b-\u001f]/g, "").trim().slice(0, n);
  const entry = { t: new Date().toISOString(), name: clean(b.name, 60), att: b.att === "no" ? "no" : "yes", msg: clean(b.msg, 500) };
  try {
    await put(`rsvp/${Date.now()}.json`, JSON.stringify(entry), { access: "private", contentType: "application/json", addRandomSuffix: true });
    await notify(entry);
    res.status(200).json({ok: true});
  } catch (e) {
    console.error("rsvp save failed", e && e.message);
    res.status(500).json({ok: false});
  }
};

// Forwards each RSVP to the couple's WhatsApp through CallMeBot, once its key is set (CALLMEBOT_KEY). Never blocks or fails the RSVP.
async function notify(e){
  const key = process.env.CALLMEBOT_KEY, phone = process.env.CALLMEBOT_PHONE || "201070001065";
  if (!key) return;
  const text = [
    e.att === "yes" ? "✅ تأكيد حضور جديد" : "💌 اعتذار جديد",
    "الاسم: " + (e.name || "ضيف لم يكتب اسمه"),
    e.msg ? "الرسالة: " + e.msg : "",
    "كل التأكيدات: https://khotoba-mahmoud-fatma.vercel.app/guests?k=" + (process.env.RSVP_ADMIN_KEY || "")
  ].filter(Boolean).join("\n");
  const url = "https://api.callmebot.com/whatsapp.php?phone=" + phone + "&text=" + encodeURIComponent(text) + "&apikey=" + encodeURIComponent(key);
  const ctl = new AbortController(), t = setTimeout(() => ctl.abort(), 6000);
  try { const r = await fetch(url, { signal: ctl.signal }); if (!r.ok) console.error("whatsapp notify", r.status); }
  catch (err) { console.error("whatsapp notify failed", err && err.message); }
  finally { clearTimeout(t); }
}
