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
    res.status(200).json({ok: true});
  } catch (e) {
    console.error("rsvp save failed", e && e.message);
    res.status(500).json({ok: false});
  }
};
