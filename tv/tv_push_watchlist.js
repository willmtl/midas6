/**
 * Push the Sortino 4-bar watchlist to the authenticated TradingView account.
 * Idempotent by name: if a custom list with the same name exists, delete it, then create fresh.
 *
 *   docker compose run --rm --entrypoint node tv tv_push_watchlist.js \
 *       /data/served/sortino_watchlist.txt "Sortino 4-bar (auto)"
 *
 * Needs TV_SESSION (+ TV_SIGNATURE) in the env (the logged-in sessionid cookie).
 */
const https = require("https");
const fs = require("fs");

const FILE = process.argv[2] || "/data/served/sortino_watchlist.txt";
const NAME = process.argv[3] || "Sortino 4-bar (auto)";
const SESSION = process.env.TV_SESSION;
const SIGN = process.env.TV_SIGNATURE;
if (!SESSION) { console.error("no TV_SESSION"); process.exit(2); }
const cookie = `sessionid=${SESSION}` + (SIGN ? `; sessionid_sign=${SIGN}` : "");

function req(path, method = "GET", body = null) {
  return new Promise((resolve, reject) => {
    const data = body ? JSON.stringify(body) : null;
    const r = https.request({
      host: "www.tradingview.com", path, method,
      headers: {
        Cookie: cookie, "Content-Type": "application/json", Accept: "application/json",
        Origin: "https://www.tradingview.com", Referer: "https://www.tradingview.com/",
        "User-Agent": "Mozilla/5.0",
        ...(data ? { "Content-Length": Buffer.byteLength(data) } : {}),
      },
    }, (res) => {
      let buf = ""; res.on("data", (c) => (buf += c));
      res.on("end", () => resolve({ status: res.statusCode, body: buf }));
    });
    r.on("error", reject);
    if (data) r.write(data);
    r.end();
  });
}

(async () => {
  const raw = fs.readFileSync(FILE, "utf8").trim();
  // The file is comma-separated EXCHANGE:SYMBOL with ###SECTION dividers — TradingView's
  // symbols array accepts both, so push verbatim (dividers become section headers).
  const symbols = raw.split(",").map((s) => s.trim()).filter(Boolean);
  const nSyms = symbols.filter((s) => !s.startsWith("###")).length;

  const all = JSON.parse((await req("/api/v1/symbols_list/all/")).body);
  const res = await req("/api/v1/symbols_list/custom/", "POST", { name: NAME, symbols });
  console.log("create status:", res.status);
  if (res.status >= 200 && res.status < 300) {
    const j = JSON.parse(res.body);
    // only now delete the old lists with the same name (idempotent re-push), so a failed create keeps them
    for (const l of all.filter((x) => x.name === NAME && x.id !== j.id)) {
      const d = await req(`/api/v1/symbols_list/custom/${l.id}/`, "DELETE");
      console.log(`deleted old "${NAME}" id=${l.id} -> ${d.status}`);
    }
    console.log(`PUSHED "${j.name}"  id=${j.id}  ${nSyms} symbols (+section headers)`);
  } else {
    console.log("body:", res.body.slice(0, 500));
    process.exit(1);
  }
})();
