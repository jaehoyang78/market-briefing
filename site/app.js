const $ = (s, el = document) => el.querySelector(s);
const feedUrl = new URL("feed.xml", location.href).href;
$("#feedUrl").textContent = feedUrl;
$("#copyFeed").onclick = async () => {
  try { await navigator.clipboard.writeText(feedUrl); $("#copyFeed").textContent = "복사됨"; }
  catch { prompt("이 주소를 복사하세요", feedUrl); }
};

const fmt = (n, d = 2) => n == null ? "–" : Number(n).toLocaleString("ko-KR", { maximumFractionDigits: d });
const pct = (p) => p == null ? "–" : `<span class="${p >= 0 ? "up" : "down"}">${p >= 0 ? "+" : ""}${p.toFixed(2)}%</span>`;
const capFmt = (c, cur) => c == null ? "–" : cur === "KRW" ? `${fmt(c / 1e12, 0)}조` : `$${fmt(c / 1e12, 2)}T`;
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function quoteTable(caption, rows) {
  if (!rows?.length) return "";
  return `<table><caption>${caption}</caption><tr><th>항목</th><th>값</th><th>등락</th></tr>${rows.map((q) =>
    `<tr><td>${esc(q.name)}</td><td>${q.error ? "확인 필요" : fmt(q.price)}</td><td>${pct(q.change_pct)}</td></tr>`).join("")}</table>`;
}
function stockTable(caption, rows, cur) {
  if (!rows?.length) return "";
  return `<table><caption>${caption}</caption><tr><th>종목</th><th>가격</th><th>등락</th><th>시총</th></tr>${rows.map((r) =>
    `<tr><td>${esc(r.name)}</td><td>${fmt(r.price)}</td><td>${pct(r.change_pct)}</td><td>${capFmt(r.market_cap, cur)}</td></tr>`).join("")}</table>`;
}

async function renderEpisode(ep) {
  // importNode: 템플릿(비활성 문서) 소속이 아닌 현재 문서 소속으로 만들어야 <audio>가 음원을 불러온다
  const node = document.importNode($("#epTpl").content, true);
  $(".label", node).textContent = `${ep.label}${ep.fallback ? " · 요약 모드" : ""}`;
  $(".title", node).textContent = ep.title;
  const audio = $("audio", node);
  audio.src = `episodes/${ep.audio}`;
  let retried = false;  // 첫 로딩이 막히면(일부 웹뷰) 한 번 다시 불러온다
  audio.addEventListener("error", () => { if (!retried) { retried = true; audio.load(); } });
  audio.addEventListener("play", () => {
    if ("mediaSession" in navigator) {
      navigator.mediaSession.metadata = new MediaMetadata({
        title: ep.title, artist: "장전 마켓 브리핑",
        artwork: [{ src: "icon-512.png", sizes: "512x512", type: "image/png" }],
      });
    }
  });
  node.querySelectorAll(".speed button").forEach((b) => (b.onclick = () => (audio.playbackRate = +b.dataset.r)));
  $(".summary", node).innerHTML = (ep.summary || []).map((s) => `<li>${esc(s)}</li>`).join("");
  if (ep.checkpoints?.length) $(".checkpoints", node).innerHTML = ep.checkpoints.map((s) => `<li>${esc(s)}</li>`).join("");
  else $(".cp-wrap", node).remove();
  $(".edu", node).innerHTML = ep.edu_topic ? `📘 <b>오늘의 경제공부</b> · ${esc(ep.edu_topic)}` : "";
  $(".gen", node).textContent = `데이터 기준 ${ep.generated_at} · 출처 Yahoo Finance, TradingView, Google News 헤드라인`;

  try {
    const detail = await (await fetch(`episodes/${ep.id}.json`)).json();
    const d = detail.data;
    $(".script", node).textContent = detail.script.script;
    $(".tables", node).innerHTML =
      quoteTable("주요 지수", d.indices) + quoteTable("금리·환율·원자재·선물", d.macro) +
      stockTable("미국 시총 상위 10", d.top_us, "USD") + stockTable("국내 시총 상위 10", d.top_kr, "KRW") +
      stockTable("미국 대형주 상승 상위", d.movers_us, "USD") + stockTable("미국 대형주 하락 상위", d.losers_us, "USD") +
      stockTable("국내 대형주 상승 상위", d.movers_kr, "KRW") + stockTable("국내 대형주 하락 상위", d.losers_kr, "KRW") +
      quoteTable("미국 ETF", d.etf_us) + quoteTable("국내 ETF", d.etf_kr);
    $(".news", node).innerHTML = (d.news || []).map((n) =>
      `<li><a href="${esc(n.link)}" target="_blank" rel="noopener">${esc(n.title)}</a> <span class="muted small">${esc(n.published)}</span></li>`).join("");
  } catch { $(".script", node).textContent = "원고를 불러오지 못했습니다."; }
  return node;
}

async function main() {
  let eps = [];
  try { eps = await (await fetch("episodes.json", { cache: "no-store" })).json(); } catch {}
  const now = $("#now");
  if (!eps.length) { now.innerHTML = "<p class='muted'>아직 회차가 없습니다.</p>"; return; }
  const want = location.hash.slice(1);
  const ep = eps.find((e) => e.id === want) || eps[0];
  now.replaceChildren(await renderEpisode(ep));
  $("#list").innerHTML = eps.map((e) =>
    `<li><a href="#${e.id}">${esc(e.title)}</a> <span class="muted small">${Math.round((e.duration_sec || 0) / 60)}분 · ${esc(e.edu_topic || "")}</span></li>`).join("");
}
window.addEventListener("hashchange", main);
main();
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");
