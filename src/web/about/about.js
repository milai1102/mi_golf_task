DRAW.about = (sec, host) => {
  const d = sec.data || {}; if (!d.name && !d.intro) { MIBK.card(host); return; } const box = h("div", "ab-box", host);
  const unmail = s => { try { return new TextDecoder().decode(Uint8Array.from(atob(s), c => c.charCodeAt(0))).split("").reverse().join(""); } catch (e) { return ""; } };
  const top = h("div", "ab-top", box);
  if (d.photo) { const im = h("img", "ab-photo", top); im.src = d.photo; im.alt = d.name || ""; im.width = 132; im.height = 132; }
  const id = h("div", "ab-id", top), nm = h("div", "ab-name", id, d.name || "");
  if (d.nick) h("span", "ab-nick", nm, "(" + d.nick + ")");
  if (d.suffix) h("span", "ab-suf", nm, d.suffix);
  if (d.title) h("div", "ab-title", id, d.title);
  if (d.intro) h("p", "ab-intro", box, d.intro);
  if ((d.career || []).length) { h("h3", "ab-h", box, "資歷"); const ul = h("ul", "ab-list", box); d.career.forEach(x => h("li", "", ul, x)); }
  const ct = h("div", "ab-links", box);
  const row = (icon, label, text, href) => { const a = h("a", "ab-link", ct); a.href = href; if (/^https?:/.test(href)) { a.target = "_blank"; a.rel = "noopener"; } h("span", "ab-ic", a, icon); const t = h("span", "ab-lt", a); h("span", "ab-lk", t, label); h("span", "ab-lv", t, text); h("span", "ab-go", a, "›"); };
  const mail = d.m ? unmail(d.m) : "";
  if (mail) row("✉", "Email", mail, "mailto:" + mail);
  if (d.url) row("🔗", "個人網站", d.url.replace(/^https?:\/\//, "").replace(/\/$/, ""), d.url);
  if (d.site_why) { h("h3", "ab-h", box, "這個網站"); h("p", "ab-why", box, d.site_why); }
  if (d.source) { const p = h("p", "ab-src", box), a = h("a", "", p, "原始碼（GitHub）›"); a.href = d.source; a.target = "_blank"; a.rel = "noopener"; }
  MIBK.card(host);
};
