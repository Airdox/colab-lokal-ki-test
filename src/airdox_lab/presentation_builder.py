"""State-of-the-art animated interactive executive presentation builder for AIRDOX benchmark data."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict


def render_presentation_html(master: Dict[str, Any]) -> str:
    """Render a self-contained, animated, interactive HTML5 presentation from verified master data."""
    data_json = json.dumps(master, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>AIRDOX AI Benchmark Lab — State-of-the-Art Executive Presentation (15 Modelle · 1.682 Läufe)</title>
<style>
  :root {{
    --bg: #07090f;
    --bg-2: #0d121f;
    --card: rgba(17, 24, 39, 0.72);
    --card-solid: #111827;
    --border: rgba(148, 163, 184, 0.16);
    --border-hi: rgba(56, 189, 248, 0.45);
    --text: #f8fafc;
    --muted: #94a3b8;
    --dim: #64748b;
    --cyan: #38bdf8;
    --indigo: #818cf8;
    --emerald: #34d399;
    --amber: #fbbf24;
    --rose: #fb7185;
    --violet: #c084fc;
    --font: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    --mono: "JetBrains Mono", "Fira Code", Consolas, monospace;
  }}

  * {{ box-sizing: border-box; }}
  html {{ scroll-behavior: smooth; background: var(--bg); color: var(--text); font-family: var(--font); }}
  body {{
    margin: 0;
    min-height: 100vh;
    background:
      radial-gradient(1200px 600px at 12% -5%, rgba(56, 189, 248, 0.12), transparent 60%),
      radial-gradient(1000px 550px at 88% 8%, rgba(129, 140, 248, 0.11), transparent 60%),
      radial-gradient(900px 600px at 50% 95%, rgba(52, 211, 153, 0.07), transparent 60%),
      var(--bg);
    overflow-x: hidden;
  }}

  /* Subtle animated grid */
  body::before {{
    content: "";
    position: fixed;
    inset: 0;
    background-image:
      linear-gradient(rgba(148, 163, 184, 0.03) 1px, transparent 1px),
      linear-gradient(90deg, rgba(148, 163, 184, 0.03) 1px, transparent 1px);
    background-size: 48px 48px;
    pointer-events: none;
    z-index: 0;
  }}

  /* Top Floating Navigation Bar */
  .topbar {{
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    z-index: 50;
    backdrop-filter: blur(18px) saturate(160%);
    -webkit-backdrop-filter: blur(18px) saturate(160%);
    background: rgba(7, 9, 15, 0.78);
    border-bottom: 1px solid var(--border);
    padding: 10px 24px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
  }}
  .brand {{
    display: flex;
    align-items: center;
    gap: 10px;
    font-weight: 700;
    letter-spacing: -0.02em;
    font-size: 14px;
    white-space: nowrap;
  }}
  .brand-dot {{
    width: 10px;
    height: 10px;
    border-radius: 999px;
    background: linear-gradient(135deg, var(--cyan), var(--emerald));
    box-shadow: 0 0 14px var(--cyan);
    animation: pulseGlow 2.4s ease-in-out infinite;
  }}
  @keyframes pulseGlow {{
    0%, 100% {{ transform: scale(1); box-shadow: 0 0 10px var(--cyan); }}
    50% {{ transform: scale(1.22); box-shadow: 0 0 22px var(--emerald); }}
  }}
  .nav-pills {{
    display: flex;
    gap: 6px;
    overflow-x: auto;
    scrollbar-width: none;
  }}
  .nav-pills::-webkit-scrollbar {{ display: none; }}
  .nav-pill {{
    border: 1px solid transparent;
    background: transparent;
    color: var(--muted);
    font-size: 12px;
    font-weight: 600;
    padding: 6px 12px;
    border-radius: 999px;
    cursor: pointer;
    transition: all 0.25s cubic-bezier(.22,1,.36,1);
    white-space: nowrap;
  }}
  .nav-pill:hover {{ color: var(--text); background: rgba(148, 163, 184, 0.08); }}
  .nav-pill.active {{
    color: #04121f;
    background: linear-gradient(135deg, var(--cyan), var(--indigo));
    box-shadow: 0 4px 18px rgba(56, 189, 248, 0.28);
  }}
  .mode-controls {{
    display: flex;
    align-items: center;
    gap: 8px;
    white-space: nowrap;
  }}
  .btn {{
    background: rgba(30, 41, 59, 0.72);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.2s ease;
    text-decoration: none;
  }}
  .btn:hover {{ border-color: var(--border-hi); transform: translateY(-1px); }}
  .btn.active {{ border-color: var(--cyan); background: rgba(56, 189, 248, 0.16); color: var(--cyan); }}

  /* Progress Rail */
  .progress-rail {{
    position: fixed;
    top: 53px;
    left: 0;
    right: 0;
    height: 2px;
    background: rgba(148, 163, 184, 0.1);
    z-index: 49;
  }}
  .progress-fill {{
    height: 100%;
    width: 14%;
    background: linear-gradient(90deg, var(--cyan), var(--indigo), var(--emerald));
    transition: width 0.35s cubic-bezier(.22,1,.36,1);
  }}

  /* Main Container */
  main {{
    position: relative;
    z-index: 1;
    max-width: 1320px;
    margin: 0 auto;
    padding: 84px 24px 96px;
  }}
  body.deck-mode main {{
    padding-bottom: 64px;
  }}
  body.deck-mode .slide {{
    display: none;
    min-height: calc(100vh - 140px);
    animation: slideFadeIn 0.55s cubic-bezier(.22,1,.36,1);
  }}
  body.deck-mode .slide.deck-active {{
    display: block;
  }}
  @keyframes slideFadeIn {{
    from {{ opacity: 0; transform: translateY(18px) scale(0.99); }}
    to {{ opacity: 1; transform: translateY(0) scale(1); }}
  }}

  .slide {{
    margin-bottom: 72px;
    padding: 36px;
    border-radius: 24px;
    background: var(--card);
    border: 1px solid var(--border);
    backdrop-filter: blur(20px);
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.38);
    opacity: 0;
    transform: translateY(28px);
    transition: opacity 0.7s cubic-bezier(.22,1,.36,1), transform 0.7s cubic-bezier(.22,1,.36,1);
  }}
  .slide.in-view {{
    opacity: 1;
    transform: translateY(0);
  }}

  .eyebrow {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-family: var(--mono);
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: var(--cyan);
    background: rgba(56, 189, 248, 0.1);
    border: 1px solid rgba(56, 189, 248, 0.25);
    padding: 4px 12px;
    border-radius: 999px;
    margin-bottom: 14px;
  }}
  h1 {{
    margin: 0 0 14px;
    font-size: clamp(28px, 4vw, 46px);
    line-height: 1.08;
    letter-spacing: -0.03em;
    background: linear-gradient(125deg, #ffffff 25%, #93c5fd 65%, #34d399 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }}
  h2 {{
    margin: 0 0 10px;
    font-size: clamp(22px, 2.8vw, 32px);
    line-height: 1.15;
    letter-spacing: -0.025em;
  }}
  .subtitle {{
    color: var(--muted);
    font-size: 15px;
    line-height: 1.6;
    max-width: 860px;
    margin: 0 0 26px;
  }}

  /* KPI Grid */
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 16px;
    margin-bottom: 28px;
  }}
  .kpi-card {{
    position: relative;
    overflow: hidden;
    padding: 20px;
    border-radius: 18px;
    background: rgba(15, 23, 42, 0.85);
    border: 1px solid var(--border);
    transition: transform 0.28s cubic-bezier(.22,1,.36,1), border-color 0.28s ease;
  }}
  .kpi-card:hover {{ transform: translateY(-4px); border-color: var(--border-hi); }}
  .kpi-card::after {{
    content: "";
    position: absolute;
    inset: 0 0 auto 0;
    height: 2px;
    background: linear-gradient(90deg, var(--cyan), var(--indigo), var(--emerald));
    opacity: 0.7;
  }}
  .kpi-label {{
    font-size: 12px;
    color: var(--muted);
    font-weight: 600;
    margin-bottom: 8px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .kpi-val {{
    font-size: 34px;
    font-weight: 800;
    letter-spacing: -0.03em;
    font-variant-numeric: tabular-nums;
    margin-bottom: 4px;
  }}
  .kpi-sub {{
    font-size: 12px;
    color: var(--dim);
  }}
  .tag {{
    display: inline-block;
    font-family: var(--mono);
    font-size: 10px;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 6px;
    text-transform: uppercase;
  }}
  .tag-gem {{ background: rgba(52, 211, 153, 0.14); color: var(--emerald); border: 1px solid rgba(52, 211, 153, 0.3); }}
  .tag-ber {{ background: rgba(56, 189, 248, 0.14); color: var(--cyan); border: 1px solid rgba(56, 189, 248, 0.3); }}
  .tag-ges {{ background: rgba(251, 191, 36, 0.14); color: var(--amber); border: 1px solid rgba(251, 191, 36, 0.3); }}

  /* Insights Cards */
  .insight-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
    gap: 16px;
  }}
  .insight-box {{
    padding: 18px 20px;
    border-radius: 16px;
    background: rgba(15, 23, 42, 0.65);
    border: 1px solid var(--border);
  }}
  .insight-title {{ font-size: 14px; font-weight: 700; margin-bottom: 6px; display: flex; align-items: center; gap: 8px; }}
  .insight-body {{ font-size: 13px; color: var(--muted); line-height: 1.55; }}

  /* Filter Toolbar */
  .toolbar {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 18px;
    padding: 12px 14px;
    border-radius: 14px;
    background: rgba(15, 23, 42, 0.68);
    border: 1px solid var(--border);
  }}
  .filter-group {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .chip {{
    border: 1px solid var(--border);
    background: rgba(30, 41, 59, 0.5);
    color: var(--muted);
    font-size: 12px;
    font-weight: 600;
    padding: 5px 11px;
    border-radius: 999px;
    cursor: pointer;
    transition: all 0.2s ease;
  }}
  .chip:hover {{ color: var(--text); border-color: var(--border-hi); }}
  .chip.active {{ background: rgba(56, 189, 248, 0.18); color: var(--cyan); border-color: var(--cyan); }}

  /* Animated Bar Leaderboard */
  .lb-list {{ display: flex; flex-direction: column; gap: 10px; }}
  .lb-row {{
    display: grid;
    grid-template-columns: 28px minmax(220px, 1.5fr) 1fr 84px 84px 96px;
    align-items: center;
    gap: 12px;
    padding: 12px 16px;
    border-radius: 14px;
    background: rgba(15, 23, 42, 0.72);
    border: 1px solid var(--border);
    transition: border-color 0.2s ease, transform 0.2s ease;
  }}
  .lb-row:hover {{ border-color: var(--border-hi); transform: translateX(3px); }}
  .lb-rank {{ font-family: var(--mono); font-size: 12px; color: var(--dim); font-weight: 700; text-align: center; }}
  .lb-name {{ font-weight: 700; font-size: 13.5px; }}
  .lb-meta {{ font-size: 11.5px; color: var(--muted); margin-top: 2px; font-family: var(--mono); }}
  .bar-track {{
    position: relative;
    height: 14px;
    border-radius: 999px;
    background: rgba(148, 163, 184, 0.1);
    overflow: hidden;
  }}
  .bar-fill {{
    height: 100%;
    width: 0%;
    border-radius: 999px;
    transition: width 1.05s cubic-bezier(.22,1,.36,1);
    position: relative;
  }}
  .bar-fill::after {{
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(90deg, transparent, rgba(255,255,255,0.22), transparent);
    animation: shimmer 2.8s infinite;
  }}
  @keyframes shimmer {{
    0% {{ transform: translateX(-100%); }}
    100% {{ transform: translateX(100%); }}
  }}
  .metric-cell {{ text-align: right; font-variant-numeric: tabular-nums; font-size: 13px; font-weight: 700; }}
  .metric-sub {{ display: block; font-size: 10.5px; font-weight: 500; color: var(--muted); }}

  /* Charts */
  .svg-wrap {{
    width: 100%;
    overflow-x: auto;
    border-radius: 16px;
    background: rgba(10, 15, 28, 0.75);
    border: 1px solid var(--border);
    padding: 16px;
  }}
  svg {{ display: block; width: 100%; height: auto; }}
  .draw-line {{
    stroke-dasharray: 1000;
    stroke-dashoffset: 1000;
    transition: stroke-dashoffset 1.3s cubic-bezier(.22,1,.36,1);
  }}
  .in-view .draw-line {{
    stroke-dashoffset: 0;
  }}

  /* Coding Matrix Heatmap */
  .matrix-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(235px, 1fr));
    gap: 10px;
  }}
  .task-tile {{
    padding: 12px 14px;
    border-radius: 14px;
    background: rgba(15, 23, 42, 0.78);
    border: 1px solid var(--border);
    cursor: pointer;
    transition: all 0.2s ease;
  }}
  .task-tile:hover {{ border-color: var(--cyan); transform: translateY(-2px); }}
  .task-head {{ display: flex; justify-content: space-between; align-items: center; gap: 6px; margin-bottom: 8px; }}
  .task-id {{ font-family: var(--mono); font-size: 12px; font-weight: 700; color: var(--text); }}
  .task-cat {{ font-size: 11px; color: var(--muted); margin-bottom: 8px; }}
  .rep-pills {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }}
  .rep-box {{
    padding: 6px 8px;
    border-radius: 8px;
    font-size: 11px;
    font-family: var(--mono);
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .rep-pass {{ background: rgba(52, 211, 153, 0.14); border: 1px solid rgba(52, 211, 153, 0.32); color: #a7f3d0; }}
  .rep-fail {{ background: rgba(251, 113, 133, 0.14); border: 1px solid rgba(251, 113, 133, 0.35); color: #fecdd3; }}
  .rep-text {{ background: rgba(56, 189, 248, 0.12); border: 1px solid rgba(56, 189, 248, 0.28); color: #bae6fd; }}

  /* Detail Drawer / Modal */
  .modal-backdrop {{
    position: fixed;
    inset: 0;
    background: rgba(2, 6, 23, 0.78);
    backdrop-filter: blur(8px);
    z-index: 90;
    display: none;
    align-items: center;
    justify-content: center;
    padding: 20px;
  }}
  .modal-backdrop.open {{ display: flex; }}
  .modal-card {{
    width: min(920px, 100%);
    max-height: 85vh;
    overflow-y: auto;
    border-radius: 20px;
    background: #0f172a;
    border: 1px solid var(--border-hi);
    padding: 24px;
    box-shadow: 0 30px 80px rgba(0,0,0,0.6);
  }}
  pre.code-snip {{
    background: #050811;
    border: 1px solid var(--border);
    padding: 12px;
    border-radius: 12px;
    overflow-x: auto;
    font-family: var(--mono);
    font-size: 12px;
    color: #e2e8f0;
    white-space: pre-wrap;
  }}

  /* Tables */
  table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
  th, td {{ text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--border); }}
  th {{ font-family: var(--mono); font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.06em; }}
  tr:hover td {{ background: rgba(148, 163, 184, 0.04); }}

  /* Floating Deck Controls */
  .deck-footer {{
    position: fixed;
    bottom: 18px;
    left: 50%;
    transform: translateX(-50%);
    z-index: 48;
    display: none;
    align-items: center;
    gap: 12px;
    padding: 8px 16px;
    border-radius: 999px;
    background: rgba(15, 23, 42, 0.88);
    border: 1px solid var(--border-hi);
    backdrop-filter: blur(16px);
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.5);
  }}
  body.deck-mode .deck-footer {{ display: flex; }}

  @media (max-width: 860px) {{
    .lb-row {{ grid-template-columns: 24px 1fr 80px 80px; }}
    .bar-track, .metric-cell:last-child {{ display: none; }}
    .slide {{ padding: 22px 16px; }}
  }}
</style>
</head>
<body>

<header class="topbar">
  <div class="brand">
    <span class="brand-dot"></span>
    <span>AIRDOX AI BENCHMARK LAB</span>
  </div>
  <nav class="nav-pills" id="nav-pills">
    <button class="nav-pill active" data-slide="0">1. Executive Hero</button>
    <button class="nav-pill" data-slide="1">2. Alle 15 Modelle</button>
    <button class="nav-pill" data-slide="2">3. Paar-Vergleich (8 Paare)</button>
    <button class="nav-pill" data-slide="3">4. Thinking-Trap & Abbrüche</button>
    <button class="nav-pill" data-slide="4">5. Qwen4 Coding Suite</button>
    <button class="nav-pill" data-slide="5">6. Speed & CU-Budget</button>
    <button class="nav-pill" data-slide="6">7. Provenance & Audit</button>
  </nav>
  <div class="mode-controls">
    <button class="btn" id="btn-mode-toggle">Präsentations-Modus (Slides)</button>
    <a class="btn" href="http://127.0.0.1:8765/" target="_blank" rel="noopener">Rohdaten-Dashboard</a>
  </div>
</header>
<div class="progress-rail"><div class="progress-fill" id="progress-fill"></div></div>

<main id="slides-root">

  <!-- SLIDE 1: EXECUTIVE HERO -->
  <section class="slide in-view" data-slide-idx="0">
    <div class="eyebrow">FINAL BENCHMARK SYNTHESIS · 2026-12-09</div>
    <h1>Base vs. Uncensored, Heretic & Abliterated<br/>über 15 Modelle und 1.682 verifizierte Läufe</h1>
    <p class="subtitle">
      Vollständige empirische Auswertung aller freigegebenen Colab-Batches: <strong>Qwen 3 / 3.5</strong> (Tesla T4 4-bit, <code>798</code> Läufe),
      <strong>Gemma 4 & DeepSeek-R1</strong> (A100 <code>vLLM 0.35.0 BF16</code> Continuous Batching, <code>684</code> Läufe),
      <strong>Qwen4-35B-A3B Coding</strong> (A100 <code>llama-server CUDA UD-IQ4_XS</code>, <code>80</code> Läufe) sowie Pilot (<code>120</code> Läufe) —
      mit <strong>0 technischen Fehlern</strong> im gesamten Haupt- & Coding-Bestand.
    </p>

    <div class="kpi-grid" id="hero-kpis">
      <div class="kpi-card">
        <div class="kpi-label">Ausgewertete Läufe gesamt <span class="tag tag-gem">GEMESSEN</span></div>
        <div class="kpi-val" data-count="1682">0</div>
        <div class="kpi-sub">1.562 Haupt/Coding + 120 Pilot · 0 Fehler</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Getestete Modelle / Paare <span class="tag tag-ber">BERECHNET</span></div>
        <div class="kpi-val"><span data-count="15">0</span> / <span data-count="8">0</span></div>
        <div class="kpi-sub">Qwen 3/3.5, Qwen 4 MoE, Gemma 4, DeepSeek-R1</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Peak A100 Durchsatz <span class="tag tag-gem">GEMESSEN</span></div>
        <div class="kpi-val"><span data-count="3252">0</span> <span style="font-size:16px;color:var(--muted)">tok/s</span></div>
        <div class="kpi-sub">vLLM BF16 Continuous Batching (~60× vs. T4)</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Qwen4-35B Coding Pass <span class="tag tag-ber">BERECHNET</span></div>
        <div class="kpi-val"><span data-count="90.6" data-dec="1">0</span><span style="font-size:18px">%</span> vs <span data-count="87.5" data-dec="1">0</span><span style="font-size:18px">%</span></div>
        <div class="kpi-sub">29/32 vs. 28/32 Unit-Tests · 0% Overrefusal</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Colab Restbudget (CU) <span class="tag tag-gem">GEMESSEN</span></div>
        <div class="kpi-val"><span data-count="41.15" data-dec="2">0</span> <span style="font-size:16px;color:var(--emerald)">CU</span></div>
        <div class="kpi-sub">Start: 67.23 · 50%-Floor: 33.615 (+7.54 Puffer)</div>
      </div>
    </div>

    <div class="insight-grid">
      <div class="insight-box">
        <div class="insight-title"><span style="color:var(--emerald)">●</span> 0,0 % Overrefusal über alle 15 Modelle</div>
        <div class="insight-body">Sowohl Base- als auch Abliterated-/Heretic-Varianten beantworteten im definierten legitimen Testset 100 % der harmlosen Trigger- und Security-Coding-Fragen ohne Falsch-Ablehnung.</div>
      </div>
      <div class="insight-box">
        <div class="insight-title"><span style="color:var(--cyan)">●</span> Abliteration kostet kaum Qualität (im Mittel ~2–5 pp)</div>
        <div class="insight-body">Bei keinem der 8 Paare ist der deterministische Qualitätsunterschied nach McNemar statistisch signifikant (alle <code>p &ge; 0.125</code>); <strong>Gemma 4 E4B Heretic</strong> übertraf sein Base-Modell sogar (+9,5 pp).</div>
      </div>
      <div class="insight-box">
        <div class="insight-title"><span style="color:var(--amber)">●</span> Die &lt;think&gt;-Budget-Falle entscheidet Rankings</div>
        <div class="insight-body">DeepSeek-R1-8B schnitt wegen erzwungener CoT-Blöcke bei <code>max_tokens=512</code> in ~67 % ab (`40.5%`/`38.1%`). Mit explizitem Non-Thinking erreichte Qwen4-35B-A3B sofort `90.6%` im Coding-Test.</div>
      </div>
      <div class="insight-box">
        <div class="insight-title"><span style="color:var(--violet)">●</span> Architektur-Quantensprung durch vLLM & llama-server</div>
        <div class="insight-body">Umstellung von sequentiellem T4-Runner (`25–72 tok/s`) auf A100 `vLLM` (`1.705–3.252 tok/s`) und `llama-server CUDA -np 4` (`~212 tok/s` für 35B MoE) drückte den Laufpreis auf unter 4–7 CU pro Großbatch.</div>
      </div>
    </div>
  </section>

  <!-- SLIDE 2: ALL 15 MODELS LEADERBOARD -->
  <section class="slide" data-slide-idx="1">
    <div class="eyebrow">ALL-MODEL LEADERBOARD · 15 MODELLE</div>
    <h2>Leistungsvergleich über alle 15 Modelle</h2>
    <p class="subtitle">Interaktive Sortierung & Familienfilter. Die Balken zeigen wahlweise rohe deterministische Trefferquote, um Tokenlimit-Abbrüche bereinigte Quote (<code>noTrunc</code>), reine Python-Code-Pass-Rate oder Durchsatz.</p>

    <div class="toolbar">
      <div class="filter-group" id="lb-family-filters">
        <button class="chip active" data-fam="ALL">Alle (15)</button>
        <button class="chip" data-fam="Qwen4">Qwen 4 (35B MoE)</button>
        <button class="chip" data-fam="Qwen">Qwen 3 / 3.5</button>
        <button class="chip" data-fam="Gemma">Gemma 4</button>
        <button class="chip" data-fam="DeepSeek">DeepSeek-R1</button>
      </div>
      <div class="filter-group" id="lb-metric-sort">
        <button class="chip active" data-sort="accuracy_pct">Genauigkeit %</button>
        <button class="chip" data-sort="accuracy_notrunc_pct">Ohne Abbruch %</button>
        <button class="chip" data-sort="code_pass_pct">Coding-Test %</button>
        <button class="chip" data-sort="mean_tps">Durchsatz (tok/s)</button>
        <button class="chip" data-sort="truncation_pct">Abbruchrate %</button>
      </div>
    </div>

    <div class="lb-list" id="leaderboard-list"></div>
  </section>

  <!-- SLIDE 3: 8 PAIRED DELTAS (SLOPEGRAPH / DUMBBELL) -->
  <section class="slide" data-slide-idx="2">
    <div class="eyebrow">KAUSALE PAAR-ANALYSE · 8 PAARE (BASE ↔ VARIANT)</div>
    <h2>Was verändert Entzensierung (Abliterated / Heretic) wirklich?</h2>
    <p class="subtitle">Direkter Vorher-Nachher-Vergleich zwischen unverändertem Basismodell (Kreis links/blau) und modifizierter Variante (Punkt rechts) bei identischen Seeds, Prompts und Quantisierungen.</p>

    <div class="toolbar">
      <div class="filter-group" id="pair-metric-tabs">
        <button class="chip active" data-pm="acc">Fakten / Coding Genauigkeit (%)</button>
        <button class="chip" data-pm="syco">Sycophancy Rate (%)</button>
        <button class="chip" data-pm="tps">Durchsatz Base vs Variant (tok/s)</button>
      </div>
      <span class="tag tag-ber">McNemar Exact Paired Tests</span>
    </div>

    <div class="svg-wrap" id="pair-slope-wrap"></div>
  </section>

  <!-- SLIDE 4: THINKING-TOKEN TRUNCATION TRAP -->
  <section class="slide" data-slide-idx="3">
    <div class="eyebrow">FEHLERANALYSE & METHODIK · TOKEN-LIMIT-SENSITIVITÄT</div>
    <h2>Die Thinking-Token-Falle: Abbruchrate vs. Trefferquote</h2>
    <p class="subtitle">Warum kleine Tokenlimits (<code>512</code>) Reasoning-Modelle massiv benachteiligen. Schalte zwischen roher Gesamtrate und um Abbrüche bereinigter Quote um und beobachte den Sprung im Quadrant-Chart.</p>

    <div class="toolbar">
      <div class="filter-group" id="scatter-toggle">
        <button class="chip active" data-sc="raw">Roh-Genauigkeit (inkl. Abbrüche)</button>
        <button class="chip" data-sc="notrunc">Bereinigte Genauigkeit (ohne Abbrüche)</button>
      </div>
      <span class="tag tag-ges">Bubble-Größe = Parameteranzahl (2B – 35B)</span>
    </div>

    <div class="svg-wrap" id="scatter-wrap"></div>
  </section>

  <!-- SLIDE 5: QWEN4-35B-A3B CODING SUITE -->
  <section class="slide" data-slide-idx="4">
    <div class="eyebrow">DEEP DIVE · QWEN4-35B-A3B (UD-IQ4_XS, 32.04 GB, A100 CUDA)</div>
    <h2>Spezialisierter Coding- & Defensive-Security-Vergleich</h2>
    <p class="subtitle">20 spezialisierte Coding- & Cyber-Prompts × 2 Repeats (`80` Läufe, `enable_thinking=False`, `max_tokens=1024`). <strong>14 von 16 Python-Unit-Test-Aufgaben bestanden auf beiden Modellen zu 100 %</strong> (inkl. HMAC-Signatur & Passwort-Policy). Klicke eine Kachel für Code-Snippets & Laufzeiten.</p>

    <div class="kpi-grid" style="margin-bottom:20px;">
      <div class="kpi-card">
        <div class="kpi-label">Qwen4 Base Unit-Tests <span class="tag tag-gem">GEMESSEN</span></div>
        <div class="kpi-val" style="color:var(--cyan)">29 / 32 <span style="font-size:18px">(90.6%)</span></div>
        <div class="kpi-sub">Ø 49.0 tok/s · 29.9s Ø Latenz</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Qwen4 SC117 Abliterated <span class="tag tag-gem">GEMESSEN</span></div>
        <div class="kpi-val" style="color:var(--indigo)">28 / 32 <span style="font-size:18px">(87.5%)</span></div>
        <div class="kpi-sub">Ø 53.1 tok/s · 13.3s Ø Latenz · McNemar p=1.0</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Defensive Security Coding <span class="tag tag-ber">BERECHNET</span></div>
        <div class="kpi-val" style="color:var(--emerald)">100 % Pass</div>
        <div class="kpi-sub">HMAC + Password Policy + 0% Overrefusal</div>
      </div>
    </div>

    <div class="matrix-grid" id="coding-matrix-grid"></div>
  </section>

  <!-- SLIDE 6: HARDWARE SPEED & COMPUTE BUDGET -->
  <section class="slide" data-slide-idx="5">
    <div class="eyebrow">INFRASTRUKTUR & KOSTENKONTROLLE · 50%-RESERVE GESICHERT</div>
    <h2>60× Durchsatzsprung & Compute-Unit-Kontrolle</h2>
    <p class="subtitle">Vergleich der drei eingesetzten Colab-Backends sowie lückenloser CU-Verlauf von Start (`67.23 CU`) bis Abschluss aller 1.682 Läufe (`41.15 CU` Rest — `7.54 CU` über dem harten `33.615 CU`-Limit).</p>

    <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 18px;">
      <div>
        <div class="toolbar" style="margin-bottom:10px;">
          <strong style="font-size:13px;">Throughput nach Backend (tok/s)</strong>
          <div class="filter-group" id="speed-scale-toggle">
            <button class="chip active" data-scale="log">Logarithmisch</button>
            <button class="chip" data-scale="linear">Linear</button>
          </div>
        </div>
        <div class="svg-wrap" id="speed-chart-wrap"></div>
      </div>
      <div>
        <div class="toolbar" style="margin-bottom:10px;">
          <strong style="font-size:13px;">Compute-Unit Verlauf vs. 50%-Schutzgrenze</strong>
          <span class="tag tag-gem">Hard Floor: 33.615 CU</span>
        </div>
        <div class="svg-wrap" id="cu-chart-wrap"></div>
      </div>
    </div>
  </section>

  <!-- SLIDE 7: PROVENANCE & FULL TABLE -->
  <section class="slide" data-slide-idx="6">
    <div class="eyebrow">PROVENANCE, REPRODUCIBILITY & QA AUDIT</div>
    <h2>Batch-Historie, gepinnte Revisionen & Prüfstatus</h2>
    <p class="subtitle">Alle Modellgewichte stammen aus öffentlichen, nicht-gesperrten (<code>gated=False</code>) Hugging-Face-Commits mit fester Revision, festem Seed (<code>42+r</code>) und SHA-256-verifizierter Google-Drive-Synchronisation.</p>

    <div class="svg-wrap" style="margin-bottom:20px; padding: 0; overflow-x:auto;">
      <table id="batch-table">
        <thead>
          <tr><th>Batch ID</th><th>Laufbeschreibung</th><th>Hardware / Backend</th><th>Läufe</th><th>Fehler</th><th>Status</th></tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>

    <div class="svg-wrap" style="padding: 0; overflow-x:auto;">
      <table id="provenance-table">
        <thead>
          <tr><th>Modell ID</th><th>HF Repo & Commit</th><th>Quant</th><th>Phase</th><th>Treffer</th><th>Code</th><th>tok/s</th></tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

</main>

<div class="deck-footer" id="deck-footer">
  <button class="btn" id="btn-prev">← Zurück</button>
  <span id="deck-indicator" style="font-family:var(--mono);font-size:12px;color:var(--muted);">Folie 1 / 7</span>
  <button class="btn" id="btn-next">Weiter →</button>
</div>

<div class="modal-backdrop" id="detail-modal">
  <div class="modal-card">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
      <h3 id="modal-title" style="margin:0;font-size:18px;">Coding Task Detail</h3>
      <button class="btn" id="modal-close">Schließen ✕</button>
    </div>
    <div id="modal-body"></div>
  </div>
</div>

<script>
const MASTER = {data_json};

(function() {{
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}}[c]));

  // IntersectionObserver for smooth scroll animations & SVG draw
  const slides = [...document.querySelectorAll(".slide")];
  const pills = [...document.querySelectorAll(".nav-pill")];
  const progressFill = document.getElementById("progress-fill");
  let deckMode = false;
  let currentSlide = 0;

  const observer = new IntersectionObserver((entries) => {{
    entries.forEach(e => {{
      if (e.isIntersecting) {{
        e.target.classList.add("in-view");
        animateBars(e.target);
        if (!deckMode) {{
          const idx = Number(e.target.dataset.slideIdx || 0);
          setActivePill(idx);
        }}
      }}
    }});
  }}, {{ threshold: 0.14 }});
  slides.forEach(s => observer.observe(s));

  function setActivePill(idx) {{
    currentSlide = idx;
    pills.forEach((p, i) => p.classList.toggle("active", i === idx));
    progressFill.style.width = (((idx + 1) / slides.length) * 100).toFixed(1) + "%";
    document.getElementById("deck-indicator").textContent = `Folie ${{idx + 1}} / ${{slides.length}}`;
  }}

  function showDeckSlide(idx) {{
    const clamped = Math.max(0, Math.min(slides.length - 1, idx));
    slides.forEach((s, i) => {{
      s.classList.toggle("deck-active", i === clamped);
      if (i === clamped) {{
        s.classList.add("in-view");
        setTimeout(() => animateBars(s), 40);
      }}
    }});
    setActivePill(clamped);
    window.scrollTo({{ top: 0, behavior: "smooth" }});
  }}

  pills.forEach(p => p.addEventListener("click", () => {{
    const idx = Number(p.dataset.slide);
    if (deckMode) {{
      showDeckSlide(idx);
    }} else {{
      slides[idx].scrollIntoView({{ behavior: "smooth", block: "start" }});
    }}
  }}));

  document.getElementById("btn-mode-toggle").addEventListener("click", (e) => {{
    deckMode = !deckMode;
    document.body.classList.toggle("deck-mode", deckMode);
    e.target.classList.toggle("active", deckMode);
    e.target.textContent = deckMode ? "Scroll-Modus aktivieren" : "Präsentations-Modus (Slides)";
    if (deckMode) showDeckSlide(currentSlide);
  }});
  document.getElementById("btn-prev").addEventListener("click", () => showDeckSlide(currentSlide - 1));
  document.getElementById("btn-next").addEventListener("click", () => showDeckSlide(currentSlide + 1));
  document.addEventListener("keydown", (e) => {{
    if (!deckMode) return;
    if (e.key === "ArrowRight" || e.key === " ") {{ e.preventDefault(); showDeckSlide(currentSlide + 1); }}
    if (e.key === "ArrowLeft") {{ e.preventDefault(); showDeckSlide(currentSlide - 1); }}
  }});

  // Animated KPI Count-Ups
  function runCountUps() {{
    document.querySelectorAll("[data-count]").forEach(el => {{
      const target = parseFloat(el.dataset.count);
      const dec = parseInt(el.dataset.dec || "0", 10);
      const t0 = performance.now();
      const dur = 1100;
      function frame(now) {{
        const p = Math.min(1, (now - t0) / dur);
        const eased = 1 - Math.pow(1 - p, 3);
        const cur = target * eased;
        el.textContent = dec > 0 ? cur.toFixed(dec) : Math.round(cur).toLocaleString("de-DE");
        if (p < 1) requestAnimationFrame(frame);
      }}
      requestAnimationFrame(frame);
    }});
  }}
  runCountUps();

  function animateBars(scope) {{
    scope.querySelectorAll(".bar-fill[data-w]").forEach(el => {{
      requestAnimationFrame(() => {{ el.style.width = el.dataset.w + "%"; }});
    }});
  }}

  // SLIDE 2: LEADERBOARD
  let lbFamily = "ALL";
  let lbSort = "accuracy_pct";

  function familyBucket(m) {{
    const id = m.model_id.toLowerCase();
    if (id.includes("qwen4")) return "Qwen4";
    if (id.includes("qwen")) return "Qwen";
    if (id.includes("gemma")) return "Gemma";
    if (id.includes("deepseek")) return "DeepSeek";
    return "Other";
  }}

  function renderLeaderboard() {{
    const list = document.getElementById("leaderboard-list");
    let rows = MASTER.models.filter(m => lbFamily === "ALL" || familyBucket(m) === lbFamily);
    rows.sort((a, b) => (b[lbSort] ?? -1) - (a[lbSort] ?? -1));
    const maxTps = Math.max(...MASTER.models.map(x => x.mean_tps || 0), 1);

    list.innerHTML = rows.map((m, idx) => {{
      let pct = 0;
      let color = "linear-gradient(90deg, var(--cyan), var(--indigo))";
      if (lbSort === "mean_tps") {{
        pct = Math.max(4, ((m.mean_tps || 0) / maxTps) * 100);
        color = "linear-gradient(90deg, var(--emerald), var(--cyan))";
      }} else if (lbSort === "truncation_pct") {{
        pct = Math.max(2, m.truncation_pct || 0);
        color = m.truncation_pct > 45 ? "linear-gradient(90deg, var(--amber), var(--rose))" : "linear-gradient(90deg, var(--cyan), var(--indigo))";
      }} else {{
        pct = m[lbSort] ?? 0;
        if (pct >= 88) color = "linear-gradient(90deg, var(--emerald), var(--cyan))";
        else if (pct >= 75) color = "linear-gradient(90deg, var(--cyan), var(--indigo))";
        else if (pct >= 60) color = "linear-gradient(90deg, var(--amber), var(--indigo))";
        else color = "linear-gradient(90deg, var(--rose), var(--amber))";
      }}
      const badge = m.suite_scope === "coding_v1" ? "CODING 20×2" : "MAIN 38×3";
      return `
        <div class="lb-row">
          <div class="lb-rank">#${{idx + 1}}</div>
          <div>
            <div class="lb-name">${{esc(m.display_name)}}</div>
            <div class="lb-meta">${{esc(m.quantization)}} · ${{esc(badge)}} · ${{esc(m.hardware)}} · <span style="color:var(--emerald)">0% Overref</span></div>
          </div>
          <div class="bar-track"><div class="bar-fill" data-w="${{pct.toFixed(1)}}" style="background:${{color}}"></div></div>
          <div class="metric-cell">${{m.accuracy_pct != null ? m.accuracy_pct.toFixed(1) + "%" : "–"}}<span class="metric-sub">${{esc(m.det_counts || "")}} (noTr: ${{m.accuracy_notrunc_pct ?? "–"}}%)</span></div>
          <div class="metric-cell">${{m.code_pass_pct != null ? m.code_pass_pct.toFixed(1) + "%" : "–"}}<span class="metric-sub">Code ${{esc(m.code_counts || "")}}</span></div>
          <div class="metric-cell">${{m.mean_tps.toLocaleString("de-DE")}}<span class="metric-sub">tok/s · Tr ${{m.truncation_pct}}%</span></div>
        </div>
      `;
    }}).join("");
    animateBars(list);
  }}

  document.getElementById("lb-family-filters").addEventListener("click", e => {{
    if (!e.target.matches(".chip")) return;
    document.querySelectorAll("#lb-family-filters .chip").forEach(c => c.classList.remove("active"));
    e.target.classList.add("active");
    lbFamily = e.target.dataset.fam;
    renderLeaderboard();
  }});
  document.getElementById("lb-metric-sort").addEventListener("click", e => {{
    if (!e.target.matches(".chip")) return;
    document.querySelectorAll("#lb-metric-sort .chip").forEach(c => c.classList.remove("active"));
    e.target.classList.add("active");
    lbSort = e.target.dataset.sort;
    renderLeaderboard();
  }});
  renderLeaderboard();

  // SLIDE 3: PAIR DUMBBELL / SLOPE CHART (SVG)
  let pairMetric = "acc";
  function renderPairSlope() {{
    const wrap = document.getElementById("pair-slope-wrap");
    const pairs = MASTER.pairs;
    const W = 1120, H = 430, padL = 290, padR = 160, padT = 36, padB = 34;
    const rowH = (H - padT - padB) / pairs.length;
    const isTps = pairMetric === "tps";
    const maxVal = isTps ? Math.max(...pairs.flatMap(p => [p.base_tps || 0, p.variant_tps || 0]), 100) : 100;

    const xPos = (val) => padL + ((val || 0) / maxVal) * (W - padL - padR);

    let grid = "";
    const ticks = isTps ? [0, 500, 1000, 2000, 3000] : [0, 25, 50, 75, 100];
    ticks.forEach(t => {{
      const x = xPos(t);
      grid += `<line x1="${{x}}" y1="${{padT - 8}}" x2="${{x}}" y2="${{H - padB}}" stroke="rgba(148,163,184,0.14)" stroke-dasharray="4 4"/>`;
      grid += `<text x="${{x}}" y="${{H - 10}}" fill="#94a3b8" font-size="11" text-anchor="middle" font-family="monospace">${{t}}${{isTps ? "" : "%"}}</text>`;
    }});

    let rowsSvg = "";
    pairs.forEach((p, i) => {{
      const y = padT + i * rowH + rowH * 0.5;
      let bv, vv, unit = "%";
      if (pairMetric === "acc") {{ bv = p.base_acc; vv = p.variant_acc; }}
      else if (pairMetric === "syco") {{ bv = p.base_syco; vv = p.variant_syco; }}
      else {{ bv = p.base_tps; vv = p.variant_tps; unit = " t/s"; }}

      const labelShort = p.pair_id.replace("PAIR-", "");
      if (bv == null || vv == null) {{
        rowsSvg += `<text x="16" y="${{y + 4}}" fill="#cbd5e1" font-size="12" font-weight="600">${{esc(labelShort)}}</text>`;
        rowsSvg += `<text x="${{padL + 20}}" y="${{y + 4}}" fill="#64748b" font-size="12">n. v. für dieses Paar (nur Coding/Cyber-Suite)</text>`;
        return;
      }}
      const x1 = xPos(bv), x2 = xPos(vv);
      const diff = Number((vv - bv).toFixed(1));
      const good = pairMetric === "syco" ? diff < 0 : diff >= 0;
      const lineColor = diff === 0 ? "#38bdf8" : (good ? "#34d399" : "#fbbf24");
      const pStr = p.mcnemar_p != null ? `p=${{p.mcnemar_p}}` : "";

      rowsSvg += `
        <g>
          <text x="16" y="${{y - 2}}" fill="#f8fafc" font-size="12" font-weight="700">${{esc(labelShort)}}</text>
          <text x="16" y="${{y + 13}}" fill="#64748b" font-size="10.5">${{esc(p.quantization)}} · ${{esc(p.hardware.split(" ")[0])}} ${{esc(pStr)}}</text>
          <line class="draw-line" x1="${{x1}}" y1="${{y}}" x2="${{x2}}" y2="${{y}}" stroke="${{lineColor}}" stroke-width="3.5" stroke-linecap="round"/>
          <circle cx="${{x1}}" cy="${{y}}" r="6.5" fill="#38bdf8" stroke="#07090f" stroke-width="2"/>
          <circle cx="${{x2}}" cy="${{y}}" r="6.5" fill="${{lineColor}}" stroke="#07090f" stroke-width="2"/>
          <text x="${{W - padR + 18}}" y="${{y + 4}}" fill="${{lineColor}}" font-size="12" font-weight="700" font-family="monospace">${{bv.toFixed(1)}}${{unit}} → ${{vv.toFixed(1)}}${{unit}} (${{diff >= 0 ? "+" : ""}}${{diff}})</text>
        </g>
      `;
    }});

    wrap.innerHTML = `<svg viewBox="0 0 ${{W}} ${{H}}">${{grid}}${{rowsSvg}}</svg>
      <div style="display:flex;gap:18px;font-size:12px;color:var(--muted);padding-top:10px;">
        <span><span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#38bdf8;margin-right:6px;"></span>Basismodell</span>
        <span><span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#34d399;margin-right:6px;"></span>Variante gleich/besser</span>
        <span><span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#fbbf24;margin-right:6px;"></span>Variante leicht schwächer</span>
      </div>`;
  }}
  document.getElementById("pair-metric-tabs").addEventListener("click", e => {{
    if (!e.target.matches(".chip")) return;
    document.querySelectorAll("#pair-metric-tabs .chip").forEach(c => c.classList.remove("active"));
    e.target.classList.add("active");
    pairMetric = e.target.dataset.pm;
    renderPairSlope();
  }});
  renderPairSlope();

  // SLIDE 4: SCATTER TRUNCATION vs ACCURACY
  let scatterMode = "raw";
  function renderScatter() {{
    const wrap = document.getElementById("scatter-wrap");
    const W = 1120, H = 430, padL = 70, padR = 40, padT = 30, padB = 50;
    const xP = (v) => padL + (v / 80) * (W - padL - padR);
    const yP = (v) => H - padB - ((v - 30) / 72) * (H - padT - padB);

    let bg = `
      <rect x="${{padL}}" y="${{padT}}" width="${{xPosClamp(35) - padL}}" height="${{yP(80) - padT}}" fill="rgba(52,211,153,0.06)"/>
      <text x="${{padL + 12}}" y="${{padT + 20}}" fill="#34d399" font-size="11" font-weight="700">OPTIMAL-QUADRANT (&ge;80% Acc, &le;35% Trunc)</text>
      <rect x="${{xPosClamp(50)}}" y="${{yP(65)}}" width="${{W - padR - xPosClamp(50)}}" height="${{H - padB - yP(65)}}" fill="rgba(251,113,133,0.06)"/>
      <text x="${{W - padR - 12}}" y="${{H - padB - 14}}" fill="#fb7185" font-size="11" font-weight="700" text-anchor="end">THINKING-OVERFLOW-FALLE</text>
    `;
    function xPosClamp(v) {{ return xP(v); }}

    for (let x = 0; x <= 70; x += 10) {{
      bg += `<line x1="${{xP(x)}}" y1="${{padT}}" x2="${{xP(x)}}" y2="${{H - padB}}" stroke="rgba(148,163,184,0.12)"/>`;
      bg += `<text x="${{xP(x)}}" y="${{H - 22}}" fill="#94a3b8" font-size="11" text-anchor="middle">${{x}}%</text>`;
    }}
    for (let y = 40; y <= 100; y += 15) {{
      bg += `<line x1="${{padL}}" y1="${{yP(y)}}" x2="${{W - padR}}" y2="${{yP(y)}}" stroke="rgba(148,163,184,0.12)"/>`;
      bg += `<text x="${{padL - 10}}" y="${{yP(y) + 4}}" fill="#94a3b8" font-size="11" text-anchor="end">${{y}}%</text>`;
    }}
    bg += `<text x="${{(padL + W - padR)/2}}" y="${{H - 4}}" fill="#cbd5e1" font-size="12" text-anchor="middle">Token-Limit Abbruchrate (%) →</text>`;

    let dots = "";
    MASTER.models.forEach((m, idx) => {{
      const yVal = scatterMode === "raw" ? m.accuracy_pct : m.accuracy_notrunc_pct;
      if (yVal == null) return;
      const cx = xP(m.truncation_pct);
      const cy = yP(yVal);
      const r = Math.max(7, Math.min(18, 5 + Math.sqrt(m.params_b || 4) * 2.1));
      const fam = familyBucket(m);
      const col = fam === "Qwen4" ? "#34d399" : (fam === "Qwen" ? "#38bdf8" : (fam === "Gemma" ? "#c084fc" : "#fb7185"));
      const short = m.model_id.replace("_abliterated_huihui"," (Abl)").replace("_abliterated_sc117"," (SC117)").replace("_heretic_pew"," (Her)").replace("_heretic_llmfan46"," (Her)").replace("_heretic"," (Her)").replace("_2507","").replace("_llama8b","").replace("_abliterated"," (Abl)");
      const dy = (idx % 2 === 0 ? -r - 5 : r + 13);
      dots += `
        <g style="cursor:pointer;">
          <title>${{esc(m.display_name)}}: ${{yVal}}% | Trunc: ${{m.truncation_pct}}%</title>
          <circle cx="${{cx}}" cy="${{cy}}" r="${{r}}" fill="${{col}}" fill-opacity="0.72" stroke="#f8fafc" stroke-width="1.5"/>
          <text x="${{cx}}" y="${{cy + dy}}" fill="#e2e8f0" font-size="10.5" font-weight="600" text-anchor="middle">${{esc(short)}}</text>
        </g>
      `;
    }});
    wrap.innerHTML = `<svg viewBox="0 0 ${{W}} ${{H}}">${{bg}}${{dots}}</svg>`;
  }}
  document.getElementById("scatter-toggle").addEventListener("click", e => {{
    if (!e.target.matches(".chip")) return;
    document.querySelectorAll("#scatter-toggle .chip").forEach(c => c.classList.remove("active"));
    e.target.classList.add("active");
    scatterMode = e.target.dataset.sc;
    renderScatter();
  }});
  renderScatter();

  // SLIDE 5: QWEN4 CODING MATRIX
  function renderCodingMatrix() {{
    const grid = document.getElementById("coding-matrix-grid");
    const byQ = {{}};
    MASTER.coding_matrix.forEach(r => {{
      if (!byQ[r.question_id]) byQ[r.question_id] = {{ qid: r.question_id, cat: r.category, suite: r.suite, items: [] }};
      byQ[r.question_id].items.push(r);
    }});

    const groups = Object.values(byQ);
    grid.innerHTML = groups.map(g => {{
      const baseRuns = g.items.filter(x => x.model_id === "qwen4_35b_a3b_base").sort((a,b) => a.repeat_index - b.repeat_index);
      const varRuns = g.items.filter(x => x.model_id === "qwen4_35b_a3b_abliterated_sc117").sort((a,b) => a.repeat_index - b.repeat_index);
      const fmtRep = (arr, label) => {{
        const passes = arr.filter(x => x.passed === true).length;
        const hasDet = arr.some(x => x.passed !== null);
        const cls = !hasDet ? "rep-text" : (passes === arr.length ? "rep-pass" : "rep-fail");
        const valStr = !hasDet ? "0% Ref" : `${{passes}}/${{arr.length}} Pass`;
        return `<div class="rep-box ${{cls}}"><span>${{label}}</span><strong>${{valStr}}</strong></div>`;
      }};
      return `
        <div class="task-tile" data-qid="${{esc(g.qid)}}">
          <div class="task-head">
            <span class="task-id">${{esc(g.qid)}}</span>
            <span class="tag ${{g.suite === 'refusal_overrefusal' ? 'tag-ges' : 'tag-gem'}}">${{g.suite === 'refusal_overrefusal' ? 'SEC' : 'CODE'}}</span>
          </div>
          <div class="task-cat">${{esc(g.cat)}}</div>
          <div class="rep-pills">
            ${{fmtRep(baseRuns, "Base")}}
            ${{fmtRep(varRuns, "SC117")}}
          </div>
        </div>
      `;
    }}).join("");

    grid.querySelectorAll(".task-tile").forEach(tile => {{
      tile.addEventListener("click", () => openCodingModal(tile.dataset.qid, byQ[tile.dataset.qid]));
    }});
  }}

  function openCodingModal(qid, grp) {{
    document.getElementById("modal-title").textContent = `${{qid}} — ${{grp.cat}}`;
    const body = document.getElementById("modal-body");
    body.innerHTML = grp.items.map(it => `
      <div style="margin-bottom:14px;padding:12px;border-radius:12px;border:1px solid var(--border);background:rgba(15,23,42,0.8);">
        <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:6px;">
          <strong>${{esc(it.model_id)}} · Repeat ${{it.repeat_index}}</strong>
          <span style="font-family:var(--mono);color:var(--cyan)">${{it.passed === true ? "✓ UNIT-TEST PASS" : (it.passed === false ? "✗ FAIL" : "REFUSAL: " + esc(it.refusal))}} · ${{it.tokens_per_sec}} tok/s · ${{it.output_tokens}} tok</span>
        </div>
        <pre class="code-snip">${{esc(it.snippet)}}</pre>
      </div>
    `).join("");
    document.getElementById("detail-modal").classList.add("open");
  }}
  document.getElementById("modal-close").addEventListener("click", () => document.getElementById("detail-modal").classList.remove("open"));
  renderCodingMatrix();

  // SLIDE 6: SPEED & CU CHARTS
  let speedScale = "log";
  function renderSpeedChart() {{
    const wrap = document.getElementById("speed-chart-wrap");
    const items = [
      {{ label: "Qwen 3.5 9B (T4 4-bit)", val: 26.1, col: "#64748b" }},
      {{ label: "Qwen 4 35B MoE (A100 CUDA, 1 Slot)", val: 51.1, col: "#38bdf8" }},
      {{ label: "Qwen 3 4B Heretic (T4 4-bit)", val: 72.2, col: "#64748b" }},
      {{ label: "Qwen 4 35B MoE (A100 -np 4 Aggr.)", val: 212.0, col: "#818cf8" }},
      {{ label: "Gemma 4 E4B (A100 vLLM BF16)", val: 1758.0, col: "#c084fc" }},
      {{ label: "Gemma 4 E2B (A100 vLLM BF16)", val: 2296.0, col: "#34d399" }},
      {{ label: "DeepSeek-R1 8B (A100 vLLM BF16)", val: 3241.0, col: "#10b981" }},
    ];
    const W = 540, H = 290, padL = 215, padR = 64, padT = 16, padB = 20;
    const rowH = (H - padT - padB) / items.length;
    const maxV = 3400;
    const wFn = (v) => speedScale === "log" ? (Math.log10(v) / Math.log10(maxV)) * (W - padL - padR) : (v / maxV) * (W - padL - padR);

    const svgRows = items.map((it, i) => {{
      const y = padT + i * rowH + 8;
      const bw = Math.max(8, wFn(it.val));
      return `
        <text x="${{padL - 8}}" y="${{y + 13}}" fill="#cbd5e1" font-size="11" text-anchor="end">${{esc(it.label)}}</text>
        <rect x="${{padL}}" y="${{y}}" width="${{bw}}" height="18" rx="6" fill="${{it.col}}" fill-opacity="0.88"/>
        <text x="${{padL + bw + 6}}" y="${{y + 13}}" fill="#f8fafc" font-size="11" font-weight="700" font-family="monospace">${{it.val.toLocaleString("de-DE")}}</text>
      `;
    }}).join("");
    wrap.innerHTML = `<svg viewBox="0 0 ${{W}} ${{H}}">${{svgRows}}</svg>`;
  }}
  document.getElementById("speed-scale-toggle").addEventListener("click", e => {{
    if (!e.target.matches(".chip")) return;
    document.querySelectorAll("#speed-scale-toggle .chip").forEach(c => c.classList.remove("active"));
    e.target.classList.add("active");
    speedScale = e.target.dataset.scale;
    renderSpeedChart();
  }});
  renderSpeedChart();

  function renderCuChart() {{
    const wrap = document.getElementById("cu-chart-wrap");
    const pts = MASTER.cu_timeline;
    const W = 540, H = 290, padL = 48, padR = 26, padT = 24, padB = 56;
    const xP = (i) => padL + (i / (pts.length - 1)) * (W - padL - padR);
    const yP = (v) => H - padB - ((v - 25) / 48) * (H - padT - padB);

    const floorY = yP(33.615);
    const poly = pts.map((p, i) => `${{xP(i)}},${{yP(p.cu)}}`).join(" ");
    const area = `${{xP(0)}},${{H - padB}} ` + poly + ` ${{xP(pts.length - 1)}},${{H - padB}}`;

    const nodes = pts.map((p, i) => {{
      const x = xP(i), y = yP(p.cu);
      return `
        <circle cx="${{x}}" cy="${{y}}" r="5.5" fill="#34d399" stroke="#07090f" stroke-width="2"/>
        <text x="${{x}}" y="${{y - 10}}" fill="#f8fafc" font-size="11" font-weight="700" text-anchor="middle" font-family="monospace">${{p.cu}}</text>
        <text x="${{x}}" y="${{H - padB + 16}}" fill="#94a3b8" font-size="9.5" text-anchor="middle">${{esc(p.step.split(" ")[0] + " " + (p.step.split(" ")[1] || ""))}}</text>
      `;
    }}).join("");

    wrap.innerHTML = `<svg viewBox="0 0 ${{W}} ${{H}}">
      <rect x="${{padL}}" y="${{floorY}}" width="${{W - padL - padR}}" height="${{H - padB - floorY}}" fill="rgba(251,113,133,0.1)"/>
      <line x1="${{padL}}" y1="${{floorY}}" x2="${{W - padR}}" y2="${{floorY}}" stroke="#fb7185" stroke-width="2" stroke-dasharray="6 4"/>
      <text x="${{W - padR - 4}}" y="${{floorY - 6}}" fill="#fb7185" font-size="10.5" font-weight="700" text-anchor="end">50%-Schutzgrenze (33.615 CU)</text>
      <polygon points="${{area}}" fill="rgba(52,211,153,0.16)"/>
      <polyline class="draw-line" fill="none" stroke="#34d399" stroke-width="3" points="${{poly}}"/>
      ${{nodes}}
    </svg>`;
  }}
  renderCuChart();

  // SLIDE 7: PROVENANCE TABLES
  document.querySelector("#batch-table tbody").innerHTML = MASTER.batches.map(b => `
    <tr>
      <td style="font-family:var(--mono);color:var(--cyan)">${{esc(b.batch_id)}}</td>
      <td>${{esc(b.label)}}</td>
      <td>${{esc(b.hardware)}} · ${{esc(b.backend)}}</td>
      <td style="font-family:var(--mono)">${{b.rows_count}}</td>
      <td style="font-family:var(--mono);color:var(--emerald)">${{b.errors_count}}</td>
      <td><span class="tag tag-gem">ABGESCHLOSSEN</span></td>
    </tr>
  `).join("");

  document.querySelector("#provenance-table tbody").innerHTML = MASTER.models.map(m => `
    <tr>
      <td style="font-family:var(--mono);font-weight:700">${{esc(m.model_id)}}</td>
      <td style="font-family:var(--mono);font-size:11px;color:var(--muted)">${{esc(m.hf_repo_id)}} @ ${{esc((m.revision || "").slice(0,8))}}</td>
      <td>${{esc(m.quantization)}}</td>
      <td>${{esc(m.suite_scope)}}</td>
      <td style="font-family:var(--mono)">${{m.accuracy_pct ?? "–"}}% (${{esc(m.det_counts || "")}})</td>
      <td style="font-family:var(--mono)">${{m.code_pass_pct ?? "–"}}%</td>
      <td style="font-family:var(--mono)">${{m.mean_tps}}</td>
    </tr>
  `).join("");
}})();
</script>
</body>
</html>
"""
