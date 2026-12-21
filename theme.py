"""Visual layer: animated rainy-night background and glass surfaces."""

from __future__ import annotations

import base64
RAIN_TILES = {
    "far": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAPAAAAGkCAYAAAAPPajHAAAFj0lEQVR42u3c3U4USxSA0SnjQ1QEJ0ocjBPUwXBZj98PQGKiCRhjEE2/RXtjNBKEgf6tqrWuTw6HGj72rp45rFYAAAAwrabtNnN83SeOHvIlYACszyYwIGAQMDDkmr0WMAAMOFk3e/5zJjCL/kE+cQr/jzfFcCVgQMAwlBTDpYABcP9d6h3YBAYEDFNP37GeQAsYTGBAwFCgMddnGOKO5wm0CQwIGAQMAAAAAAAAAAAVatrulVPgsXwSCwQMCBjA/RcTGBAwIGBAwFXes187BQED4/yCXQsYYOLfvK8m+BrWZxMYGCvevn/4XcCQMQGDgHmoFMMXp4CAodL7L2X/gHgCvfCATWCwQgNTG2p9FjAAAAAAAAAAs2na7tgpwF8+yFHeL7m3TkHAgIAfPUV2t63PKYYLLxmYwCBglnf/TTF8dBICnnV9TjGce2nABIalDKY3AgbyC9gTaDCBQcDAw++/KYbPNXyjOy93r/PzMcqFBmwCs89vee8BW6EBAQN1BewTWGACV3n/Xa1WT52EgMmUB1iQ9wSmwtfGBAYrNCBgAHcsvD74AcEKDQgYAAAAAAAAAAAAAAAAAAAAAAAAAAB+a9ru1ClQM39Wlvt+Se6cgoABrM8mMCYwe8ebYjh3EgIGBAwIGJj1buYB1gT3X6dgAgMCBgAAAAAAAAAAALipabvDvv8OH6WEjAkYBFz1GrR1CggYKrv/phiuBQxgfWbqCWyFBndgQMCAgKGG++8QT6AFTM4RvHMKAu7zA7RNMXxyEggYYOoJ7BSszyZwpqzPCBgQMAgYEDAA3MoTaBMYBAwAc67jaxMYEDAAVLM+m8AgYEDAgIBBwACwRKU8gR5tAjdt996PCVihAQED1mcwgQEBAwIGAQMCBmbkCTSYwICAQcAAAAAAAAAAAADDaNrueanfm09igYABwPpsAoMVGhAwALj//vu9nZjAYIUGBAwDSzF8dwrAIu+/JjBYoQEBQxnr7VrAgIBBwICAoYb7b4rhyklApgFP8DVOTGCwQgMCBoAa7sAmMFihAcD6bAJn9kI/cwoIGBAwgPUZExgQMP22hJ1TEDBQSsBN2x04ajCBgRnuVQfOYPlPoN1/TWCgpICbtjtIMfxw1GACZyvF8NMpIGBAwCBgQMDAQnkPOJvXaecUTGCglIC9BwwmMP1+iR45BQEDAmapUgznTkHAN38o3H8B3H+xQoOAYfBN4cwpCBgEDAgYgJ53y6MM/hvdf01gEDCFTd8Uw1cnIWBAwICAAQGXzv0XGJW3kExgEDAgYAAAAACAejRt98Ep3M9TaBAwIGBg1nvLC6eA+68JDAgYBLz3+pxi+OZIwQQGBAwCBkoO2P0XMub9Xwb8WfIesBUaBLw36zOYwAAAwLg8/cYdGBAwIOChV+yXXmIEvND7r/efETDAHBPY+owJDAgYEDBQ+x3Y/RcTGBDwWNPXe8BQ4PoMJjAgYEDAAAAAAAAAAODjllTBBzlAwICAAdx/MYEBAQMCBgQMAgYEDHCDt5AwgQEB82crOHQKCBjABAbEixUaCv7lfSpgQMAA7sAsZn02gcEKzV3TN8Vw7SQQMCBgALjr6nQ61dcygcEKDQAAAAAAAAAAAAAA4/Dnfcrjf2YAAQNgfcYEBgEDAgYEDAgYIDOeQJvAgIABAQMAAAAAAAAAAAAAAAAAAAAAAMCEmrbbOAW4nT9qBwK+c4KeOWaocAI3bbdJMVx6mcAKDQIGKtH3/usJNJjAIGBAwA9anz2BBhMYBAwIeG/WZ5j3DusjlGCFBgQMAgagSk3bHTsFExgQMADWZxMYEDDMt2FsBQwIGIBhV8zjgr+37Vxf2wRmknhTDBdOQsCAgAFw/53x/msCMwn3XwEDAAAAAAAAAAAAAAAAAAAAAABQrl8oi7ozi6V+iQAAAABJRU5ErkJggg==",
    "mid": "data:image/png;base64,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",
    "near": "data:image/png;base64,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",
}

ACCENT = "#4fd6ff"
ACCENT_SOFT = "#8ad9ff"
WARM = "#ffd166"
DANGER = "#ff6b8a"
TEXT = "#e9f2ff"
MUTED = "#9db3d1"

PLOTLY_FONT = dict(color=MUTED, family="Inter, Segoe UI, system-ui, sans-serif", size=12)
PLOTLY_GRID = "rgba(140,180,230,0.12)"

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=PLOTLY_FONT,
    margin=dict(l=10, r=10, t=40, b=10),
    hoverlabel=dict(bgcolor="#0d1b33", bordercolor="rgba(120,200,255,0.35)", font=dict(color=TEXT)),
)
PLOTLY_AXES = dict(
    xaxis=dict(gridcolor=PLOTLY_GRID, zerolinecolor=PLOTLY_GRID, linecolor=PLOTLY_GRID),
    yaxis=dict(gridcolor=PLOTLY_GRID, zerolinecolor=PLOTLY_GRID, linecolor=PLOTLY_GRID),
)


def _tile(name: str) -> str:
    return f"url('{RAIN_TILES[name]}')"


def _css() -> str:
    far, mid, near = _tile("far"), _tile("mid"), _tile("near")
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"] {{ font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif; }}

/* ---------- animated rainy night ---------- */
#rain-stage {{
  position: fixed; inset: 0; overflow: hidden; pointer-events: none; z-index: 0;
  background:
    radial-gradient(120% 90% at 15% -10%, #16294d 0%, rgba(9,17,34,0) 55%),
    radial-gradient(100% 80% at 85% 0%, #103054 0%, rgba(9,17,34,0) 60%),
    linear-gradient(180deg, #070d1c 0%, #0a1428 45%, #050a14 100%);
}}
#rain-stage .glow {{
  position: absolute; inset: auto 0 -30% 0; height: 70%;
  background: radial-gradient(60% 100% at 50% 100%, rgba(79,214,255,0.14) 0%, rgba(79,214,255,0) 70%);
}}
#rain-stage .clouds, #rain-stage .clouds2 {{
  position: absolute; inset: -25% -30%; opacity: 0.5;
  background:
    radial-gradient(closest-side, rgba(120,170,230,0.16), rgba(120,170,230,0) 70%) 18% 22% / 46% 40% no-repeat,
    radial-gradient(closest-side, rgba(90,140,210,0.15), rgba(90,140,210,0) 70%) 62% 12% / 54% 46% no-repeat,
    radial-gradient(closest-side, rgba(70,110,180,0.13), rgba(70,110,180,0) 70%) 85% 34% / 40% 36% no-repeat;
  animation: drift 90s ease-in-out infinite alternate; will-change: transform;
}}
#rain-stage .clouds2 {{ animation-duration: 140s; animation-direction: alternate-reverse; opacity: 0.34; }}
#rain-stage .rain-far, #rain-stage .rain-mid, #rain-stage .rain-near {{
  position: absolute; inset: -30% -10% 0 -10%; background-repeat: repeat;
  will-change: background-position;
}}
#rain-stage .rain-far  {{ background-image: {far};  background-size: 240px 420px; opacity: .55; animation: fall-far 2.6s linear infinite; }}
#rain-stage .rain-mid  {{ background-image: {mid};  background-size: 260px 460px; opacity: .6;  animation: fall-mid 1.7s linear infinite; }}
#rain-stage .rain-near {{ background-image: {near}; background-size: 280px 500px; opacity: .5;  animation: fall-near 1.1s linear infinite; }}
#rain-stage .vignette {{
  position: absolute; inset: 0;
  background: radial-gradient(120% 100% at 50% 0%, rgba(0,0,0,0) 45%, rgba(3,7,15,0.5) 100%);
}}
@keyframes fall-far  {{ from {{ background-position: 0 -420px; }} to {{ background-position: 0 0; }} }}
@keyframes fall-mid  {{ from {{ background-position: 0 -460px; }} to {{ background-position: 0 0; }} }}
@keyframes fall-near {{ from {{ background-position: 0 -500px; }} to {{ background-position: 0 0; }} }}
@keyframes drift {{
  from {{ transform: translate3d(-3%, 0, 0) scale(1); }}
  to   {{ transform: translate3d(4%, 1.5%, 0) scale(1.06); }}
}}
@media (prefers-reduced-motion: reduce) {{
  #rain-stage .rain-far, #rain-stage .rain-mid, #rain-stage .rain-near,
  #rain-stage .clouds, #rain-stage .clouds2 {{ animation: none; }}
}}

/* ---------- page shell ---------- */
[data-testid="stAppViewContainer"] {{ background: transparent; }}
[data-testid="stHeader"] {{ background: transparent; }}
#MainMenu, footer, [data-testid="stToolbar"] {{ visibility: hidden; }}
[data-testid="stAppViewContainer"] > .main .block-container {{
  position: relative; z-index: 2; padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1180px;
}}
[data-testid="stSidebar"] {{ display: none; }}
h1, h2, h3, h4, h5, p, span, label, div {{ color: #e9f2ff; }}
a {{ color: #4fd6ff; }}

/* ---------- hero ---------- */
.hero {{ padding: 6px 2px 18px 2px; }}
.hero .eyebrow {{
  display: inline-flex; align-items: center; gap: 8px; font-size: 11.5px;
  letter-spacing: 0.16em; text-transform: uppercase; color: #8ad9ff;
  background: rgba(79,214,255,0.09); border: 1px solid rgba(79,214,255,0.28);
  border-radius: 999px; padding: 6px 12px; margin-bottom: 14px;
}}
.hero h1 {{
  font-size: 2.25rem; line-height: 1.12; font-weight: 700; margin: 0 0 8px 0; letter-spacing: -0.02em;
  background: linear-gradient(96deg, #ffffff 12%, #9adcff 58%, #4fd6ff 100%);
  -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent;
}}
.hero p {{ color: #a9bcd8; font-size: 0.98rem; max-width: 720px; margin: 0; }}

/* ---------- chips ---------- */
.chips {{ display: flex; gap: 10px; flex-wrap: wrap; margin: 18px 0 6px 0; }}
.chip {{
  flex: 1 1 150px; min-width: 140px; background: rgba(13,25,46,0.62);
  border: 1px solid rgba(120,190,255,0.16); border-radius: 14px; padding: 12px 14px;
  backdrop-filter: blur(14px) saturate(140%); -webkit-backdrop-filter: blur(14px) saturate(140%);
  box-shadow: 0 10px 30px rgba(0,0,0,0.25);
}}
.chip .k {{ font-size: 10.5px; letter-spacing: 0.12em; text-transform: uppercase; color: #7f96b8; }}
.chip .v {{ font-size: 1.32rem; font-weight: 650; color: #eaf5ff; margin-top: 3px; }}
.chip .v small {{ font-size: 0.72rem; color: #8ad9ff; font-weight: 500; margin-left: 4px; }}

/* ---------- glass surfaces ---------- */
.glass {{
  background: rgba(13,25,46,0.60); border: 1px solid rgba(120,190,255,0.16); border-radius: 18px;
  padding: 18px 20px; backdrop-filter: blur(18px) saturate(145%);
  -webkit-backdrop-filter: blur(18px) saturate(145%);
  box-shadow: 0 18px 44px rgba(2,8,20,0.45), inset 0 1px 0 rgba(255,255,255,0.05);
}}
.glass h4 {{ margin: 0 0 4px 0; font-size: 0.95rem; font-weight: 600; color: #eaf5ff; }}
.glass .hint {{ font-size: 0.82rem; color: #a3b7d3; margin: 0; line-height: 1.6; }}

[data-testid="stForm"], [data-testid="stExpander"], [data-testid="stDataFrame"],
[data-testid="stPlotlyChart"], [data-testid="stVerticalBlockBorderWrapper"] {{
  background: rgba(13,25,46,0.55) !important;
  border: 1px solid rgba(120,190,255,0.14) !important; border-radius: 16px !important;
  backdrop-filter: blur(16px) saturate(140%); -webkit-backdrop-filter: blur(16px) saturate(140%);
}}
[data-testid="stExpander"] {{ padding: 2px 6px; margin-bottom: 10px; }}
[data-testid="stExpander"] details {{ background: transparent !important; border: none !important; }}
[data-testid="stExpander"] summary {{ font-weight: 550; color: #dbe9fb; padding: 10px 4px; }}
[data-testid="stExpander"] summary:hover {{ color: #4fd6ff; }}
[data-testid="stPlotlyChart"] {{ padding: 6px; }}
[data-testid="stDataFrame"] {{ padding: 4px; }}

/* ---------- tabs ---------- */
[data-testid="stTabs"] [data-baseweb="tab-list"] {{
  gap: 6px; background: rgba(10,20,38,0.55); padding: 6px; border-radius: 14px;
  border: 1px solid rgba(120,190,255,0.14); backdrop-filter: blur(14px);
}}
[data-testid="stTabs"] [data-baseweb="tab"] {{
  height: 38px; border-radius: 10px; color: #a9bcd8; font-weight: 550; font-size: 0.9rem;
  padding: 0 16px; background: transparent;
}}
[data-testid="stTabs"] [aria-selected="true"] {{
  background: linear-gradient(120deg, rgba(79,214,255,0.20), rgba(79,214,255,0.07));
  color: #eaf7ff; box-shadow: inset 0 0 0 1px rgba(79,214,255,0.35);
}}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {{ display: none; }}

/* ---------- inputs ---------- */
[data-baseweb="select"] > div, [data-baseweb="input"], .stNumberInput input, .stTextInput input {{
  background: rgba(9,18,34,0.78) !important; border-color: rgba(120,190,255,0.22) !important;
  color: #eaf5ff !important; border-radius: 10px !important;
}}
[data-baseweb="select"] svg {{ color: #8ad9ff; }}
label[data-testid="stWidgetLabel"] p, label[data-testid="stWidgetLabel"] {{ 
  font-size: 0.8rem; color: #9db3d1; }}
.stRadio [role="radiogroup"] {{ gap: 14px; }}
[data-testid="stCaptionContainer"] p {{ color: #93a8c6; font-size: 0.78rem; }}

/* ---------- buttons ---------- */
.stButton > button, [data-testid="stFormSubmitButton"] > button {{
  width: 100%; background: linear-gradient(120deg, #4fd6ff, #2b8cff); color: #04101f;
  border: none; border-radius: 12px; font-weight: 650; padding: 0.62rem 1rem;
  box-shadow: 0 10px 26px rgba(43,140,255,0.35);
  transition: transform 0.12s ease, box-shadow 0.12s ease;
}}
.stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {{
  transform: translateY(-1px); box-shadow: 0 14px 32px rgba(79,214,255,0.42);
}}

/* ---------- result card ---------- */
.result {{ text-align: center; padding: 22px 18px 18px 18px; }}
.result .label {{ font-size: 10.5px; letter-spacing: 0.16em; text-transform: uppercase; color: #7f96b8; }}
.result .value {{ font-size: 3.5rem; font-weight: 700; line-height: 1; margin: 10px 0 2px 0; letter-spacing: -0.03em; }}
.result .value.low {{ color: #5ce1a5; }}
.result .value.medium {{ color: #ffd166; }}
.result .value.high {{ color: #ff6b8a; }}
.result .band {{ font-size: 0.92rem; font-weight: 600; margin-bottom: 12px; }}
.result .band.low {{ color: #5ce1a5; }}
.result .band.medium {{ color: #ffd166; }}
.result .band.high {{ color: #ff6b8a; }}
.result .meta {{ font-size: 0.78rem; color: #93a8c6; line-height: 1.6; }}
.track {{ height: 8px; border-radius: 999px; background: rgba(255,255,255,0.10); overflow: hidden; margin: 6px 0 14px 0; }}
.track > span {{ display: block; height: 100%; border-radius: 999px; }}
.track > span.low {{ background: linear-gradient(90deg, #2fbf8f, #5ce1a5); }}
.track > span.medium {{ background: linear-gradient(90deg, #e0a83a, #ffd166); }}
.track > span.high {{ background: linear-gradient(90deg, #d8466a, #ff6b8a); }}
.divider {{ height: 1px; background: rgba(140,180,230,0.14); margin: 16px 0; }}

/* ---------- misc ---------- */
[data-testid="stMetric"] {{
  background: rgba(13,25,46,0.55); border: 1px solid rgba(120,190,255,0.14); border-radius: 14px;
  padding: 12px 14px; backdrop-filter: blur(14px);
}}
[data-testid="stMetricLabel"] p {{ font-size: 0.78rem; color: #9db3d1; }}
[data-testid="stMetricValue"] {{ color: #eaf5ff; font-size: 1.5rem; }}
.section-title {{ font-size: 1.02rem; font-weight: 600; margin: 6px 0 12px 0; color: #eaf5ff; }}
.section-title span {{ color: #4fd6ff; }}
</style>
"""


STAGE_HTML = """
<div id="rain-stage" aria-hidden="true">
  <div class="glow"></div>
  <div class="clouds"></div>
  <div class="clouds2"></div>
  <div class="rain-far"></div>
  <div class="rain-mid"></div>
  <div class="rain-near"></div>
  <div class="vignette"></div>
</div>
"""


def inject(streamlit_module) -> None:
    streamlit_module.markdown(STAGE_HTML + _css(), unsafe_allow_html=True)
