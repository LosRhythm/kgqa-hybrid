const EXAMPLES = [
  "which person wrote the films directed by [Yuriy Norshteyn]",
  "who appeared in the same movie with [Angie Everhart]",
  "what genres do the movies directed by [Jerry Lewis] fall under",
  "who directed the movies written by [Luigi Cozzi]",
  "which movies have the same actor of [Jack the Bear]"
];

const REL_CN = {
  directed_by: "导演",
  written_by: "编剧",
  starred_actors: "主演",
  has_genre: "类型",
  in_language: "语言",
  release_year: "年份",
  has_tags: "标签",
  has_imdb_rating: "IMDb评分",
  has_imdb_votes: "IMDb票数"
};

const $ = (sel) => document.querySelector(sel);

function esc(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function relLabel(relation) {
  return REL_CN[relation] || relation;
}

function prettyIntent(text) {
  return String(text)
    .replace(/\b(directed_by|written_by|starred_actors|has_genre|in_language|release_year|has_tags|has_imdb_rating|has_imdb_votes)\b/g,
      (m) => `${REL_CN[m] || m} ${m}`);
}

function fmt(n) {
  return Number(n).toLocaleString("en-US");
}

function renderExamples() {
  const box = $("#examples");
  box.innerHTML = "";
  EXAMPLES.forEach((question, idx) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "example";
    btn.textContent = question;
    btn.addEventListener("click", () => {
      $("#question").value = question;
      ask();
    });
    box.appendChild(btn);
  });
}

async function loadStats() {
  try {
    const res = await fetch("/api/stats");
    const data = await res.json();
    if (data.kb) {
      $("#stat-entities").textContent = fmt(data.kb.entities || 0);
      $("#stat-triples").textContent = fmt(data.kb.triples || 0);
      $("#stat-relations").textContent = fmt(data.kb.relations || 0);
    }
    $("#stat-intents").textContent = data.intents || "—";
  } catch (err) {
    console.warn("stats unavailable", err);
  }
}

function renderPath(path) {
  if (!path || !path.length) return "";
  let html = `<div class="path">`;
  html += `<span class="path-node">${esc(path[0].head)}</span>`;
  path.forEach((edge) => {
    const arrow = edge.direction === "forward" ? "→" : "←";
    html += `
      <span class="path-edge" title="${esc(edge.direction)}">
        <b>${esc(relLabel(edge.relation))}</b>
        <i>${arrow}</i>
      </span>
      <span class="path-node">${esc(edge.tail)}</span>`;
  });
  html += `</div>`;
  return html;
}

function renderResult(data) {
  const root = $("#result");
  if (!data.ok) {
    root.innerHTML = `<div class="result-card"><div class="error">${esc(data.error || "请求失败")}</div></div>`;
    return;
  }

  const answers = data.answers || [];
  const topScore = answers.length ? answers[0].score : 0;
  const mainAnswers = answers.filter((a) => a.score >= topScore - 1e-6);
  const otherAnswers = answers.filter((a) => a.score < topScore - 1e-6);
  const first = mainAnswers[0] || answers[0];
  const confidence = Number(data.confidence || 0);
  const pct = Math.round(confidence * 100);
  const mainText = mainAnswers.length
    ? mainAnswers.map((a) => a.answer).join("、")
    : "未在知识图谱中找到可验证路径";
  const intentText = first ? prettyIntent(first.intent) : "";
  const notice = data.abstained
    ? `<div class="notice">置信度低于阈值（${pct}% &lt; ${Math.round((data.confidence_threshold || 0) * 100)}%）。系统仍返回了图谱路径，但建议人工复核。</div>`
    : "";
  const otherHtml = otherAnswers.length
    ? `<div class="section-title">其他候选答案</div>
       <div class="chips">${otherAnswers.slice(0, 8).map((a) =>
         `<span class="chip" title="${esc(prettyIntent(a.intent))}">${esc(a.answer)}</span>`).join("")}</div>`
    : "";
  const intentHtml = (data.alternatives || []).map((alt) => {
    const p = Math.round((alt.probability || 0) * 1000) / 10;
    return `
      <div class="intent-row">
        <div>
          <span>${esc(prettyIntent(alt.intent))}</span>
          <div class="intent-bar"><i style="width:${Math.max(1, p)}%"></i></div>
        </div>
        <b>${p.toFixed(1)}%</b>
      </div>`;
  }).join("");
  const pathHtml = first ? renderPath(first.path) : "";
  const mainTags = mainAnswers.length > 1
    ? `<span class="tag">${mainAnswers.length} 个匹配答案</span>`
    : `<span class="tag">最终答案</span>`;

  root.innerHTML = `
    <div class="result-card">
      <div class="answer-head">
        ${mainTags}
        <span class="latency">${esc(data.latency_ms ?? 0)} ms · 主题实体：${esc(data.entity)}</span>
      </div>
      <div class="answer-main">${esc(mainText)}</div>
      <div class="answer-sub">${intentText ? "推理意图：" + esc(intentText) : ""}</div>
      <div class="confidence-row">
        <span>置信度</span>
        <div class="confidence-bar"><i style="width:${Math.min(100, pct)}%"></i></div>
        <b>${pct}%</b>
      </div>
      ${notice}
      ${pathHtml ? `<div class="section-title">知识图谱证据链</div>${pathHtml}` : ""}
      ${otherHtml}
      <div class="section-title">候选意图（Top ${(data.alternatives || []).length}）</div>
      <div class="intent-list">${intentHtml}</div>
    </div>`;
}

async function ask() {
  const question = $("#question").value.trim();
  if (!question) {
    $("#question").focus();
    return;
  }
  const btn = $("#ask-btn");
  btn.disabled = true;
  btn.textContent = "推理中…";
  $("#result").innerHTML = `<div class="result-card"><div class="empty">正在检索图谱路径并计算证据链…</div></div>`;
  try {
    const res = await fetch("/api/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, top_k: 3 })
    });
    const data = await res.json();
    renderResult(data);
  } catch (err) {
    $("#result").innerHTML = `<div class="result-card"><div class="error">请求失败：${esc(err.message)}</div></div>`;
  } finally {
    btn.disabled = false;
    btn.textContent = "开始推理";
  }
}

function boot() {
  renderExamples();
  loadStats();
  $("#qa-form").addEventListener("submit", (ev) => {
    ev.preventDefault();
    ask();
  });
  const params = new URLSearchParams(window.location.search);
  const q = params.get("q");
  if (q) {
    $("#question").value = q;
    ask();
  } else {
    $("#question").value = EXAMPLES[0];
  }
}

boot();
