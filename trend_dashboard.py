import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from pathlib import Path

# ── 페이지 설정 ───────────────────────────────────────────
st.set_page_config(
    page_title="분산투자는 시간이 해결해주지 않는다",
    page_icon="⏱️",
    layout="wide",
)

# ── CSS ──────────────────────────────────────────────────
st.markdown("""
<style>
    .main > div { padding-top: 2.25rem !important; }
    .block-container { padding: 2.25rem 2rem 2rem !important; }
    .section-title {
        font-size: 15px; font-weight: 600; color: #343a40;
        margin-bottom: 4px; margin-top: 0;
    }
    .section-sub { font-size: 12px; color: #868e96; margin-bottom: 10px; }
    .kpi-card {
        background: #f8f9fa; border-radius: 10px; padding: 10px 14px;
        border: 1px solid #e9ecef; min-height: 128px; box-sizing: border-box;
        display: flex; flex-direction: column; justify-content: flex-start;
    }
    .kpi-card-label { font-size: 14px; color: rgb(49,51,63); margin-bottom: 4px; line-height: 1.3; }
    .kpi-card-value { font-size: 24px; font-weight: 600; line-height: 1.2; color: #31333F; }
    .kpi-card-val-bad  { color: #e03131 !important; }
    .kpi-card-val-ok   { color: #2f9e44 !important; }
    .kpi-card-sub { font-size: 13px; font-weight: 400; margin-top: 4px;
                    line-height: 1.35; color: #868e96; }
    .kpi-card-sub-bad  { color: #e03131 !important; }
    .kpi-card-sub-muted { color: #868e96 !important; }
    .flow-box {
        background: #fff4e6; border: 2px solid #f59f00;
        border-radius: 10px; padding: 10px 16px;
        font-size: 13px; color: #1a1a2e; line-height: 1.8; margin-bottom: 8px;
    }
    .insight-box {
        background: #fff5f5; border-left: 4px solid #e03131;
        border-radius: 0 8px 8px 0; padding: 12px 16px;
        font-size: 13px; color: #1a1a2e; line-height: 1.7; margin-top: 8px;
    }
</style>
""", unsafe_allow_html=True)


# ── KPI 카드 헬퍼 ─────────────────────────────────────────
def kpi_card(label, value, sub="", *, value_tone="neutral", sub_tone="muted"):
    sub_html = sub if sub.strip() else "&#8203;"
    vv = "" if value_tone == "neutral" else f" kpi-card-val-{value_tone}"
    ss = f" kpi-card-sub-{sub_tone}"
    st.markdown(
        f'<div class="kpi-card">'
        f'<div class="kpi-card-label">{label}</div>'
        f'<div class="kpi-card-value{vv}">{value}</div>'
        f'<div class="kpi-card-sub{ss}">{sub_html}</div>'
        "</div>",
        unsafe_allow_html=True,
    )


# ── 색상 ─────────────────────────────────────────────────
PROD_COLORS = [
    "#74c0fc","#f59f00","#51cf66","#e03131","#cc5de8",
    "#20c997","#ff6b6b","#339af0","#ffd43b","#a9e34b",
    "#63e6be","#e599f7","#ffa94d","#4dabf7","#69db7c",
    "#f783ac","#66d9e8","#b197fc","#ffec99","#c0eb75",
]

# 52주 트렌드: 추세선(빨강) / 평균·Zero ROAS 기준선(노랑)
TREND52_LINE = dict(color="#e03131", width=1.9, dash="dash")
REF52_YELLOW = "#fab005"
REF52_YELLOW_FONT = dict(color="#a36100", size=9)


# ── 데이터 로드 ───────────────────────────────────────────
@st.cache_data
def load_data(path):
    df = pd.read_excel(path, sheet_name=0)
    pct_cols = ["자연매출액 비중","ROAS","ZERO ROAS","ROAS차이","클릭율","전환율"]
    for c in pct_cols:
        df[c] = df[c].astype(str).str.replace("%","").str.strip()
        df[c] = pd.to_numeric(df[c], errors="coerce")
    for c in ["총매출액","광고비","광고비(VAT)","광고매출액","자연매출액",
              "클릭수","노출수","주문수","판매량","마진","순수익","총 순이익"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    # 총순이익 = 순수익 - 광고비(VAT)
    df["총 순이익"] = df["순수익"] - df["광고비(VAT)"]
    df["날짜"] = pd.to_datetime(df["날짜"])
    df["월"]   = df["날짜"].dt.month
    df["주차"] = df.groupby("상품코드").cumcount() + 1
    return df


# ── 사이드바 ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⏱️ 52주 트렌드 분석")
    uploaded = st.file_uploader("엑셀 파일 업로드", type=["xlsx"])
    if uploaded:
        data_src = uploaded
    else:
        default = Path("분산투자상품_20개.xlsx")
        if default.exists():
            data_src = str(default)
        else:
            cands = sorted(Path(".").glob("*.xlsx"))
            data_src = str(cands[0]) if cands else None
    st.markdown("---")
    st.caption("농수축산물 20개 상품\n분산투자 가상데이터 2026년 52주")

if data_src is None:
    st.error("엑셀 파일을 찾을 수 없습니다. 사이드바에서 파일을 업로드해 주세요.")
    st.stop()

df = load_data(data_src)

# ── 주차별 집계 ───────────────────────────────────────────
weekly = df.groupby("주차").agg(
    순이익합=("총 순이익","sum"),
    광고비vat합=("광고비(VAT)","sum"),
    순수익합=("순수익","sum"),
    자연매출합=("자연매출액","sum"),
    총매출합=("총매출액","sum"),
    광고매출합=("광고매출액","sum"),
).reset_index()
weekly["누적순이익"]  = weekly["순이익합"].cumsum()  / 10000
weekly["누적광고비"]  = weekly["광고비vat합"].cumsum() / 10000
weekly["누적순수익"]  = weekly["순수익합"].cumsum()   / 10000
# 가중평균
weekly["자연비중"]    = weekly["자연매출합"] / weekly["총매출합"] * 100
weekly["ROAS가중"]    = weekly["광고매출합"] / weekly["광고비vat합"] * 100
# 이동평균
weekly["자연비중_MA4"] = weekly["자연비중"].rolling(4, min_periods=1).mean()
weekly["ROAS_MA4"]     = weekly["ROAS가중"].rolling(4, min_periods=1).mean()

# 순위 주차별
r30 = df[df["최근 30일 순위"]!="-"].copy()
r30["_r"] = r30["최근 30일 순위"].astype(int)
rank_wk = r30.groupby("주차")["_r"].mean().reset_index()
rank_wk.columns = ["주차","평균순위"]
weekly = weekly.merge(rank_wk, on="주차", how="left")
weekly["순위_MA4"] = weekly["평균순위"].rolling(4, min_periods=1).mean()

# ── KPI ──────────────────────────────────────────────────
fin_rev  = weekly["누적순수익"].iloc[-1]
fin_ad   = weekly["누적광고비"].iloc[-1]
fin_pro  = weekly["누적순이익"].iloc[-1]
zero_roas_avg = df["ZERO ROAS"].mean()

# 선형 추세 기울기
def slope(x, y):
    mask = ~np.isnan(y.values)
    if mask.sum() < 2: return 0
    return np.polyfit(x.values[mask], y.values[mask], 1)[0]

sl_nat  = slope(weekly["주차"], weekly["자연비중"])
sl_roas = slope(weekly["주차"], weekly["ROAS가중"])
sl_rank = slope(weekly["주차"], weekly["평균순위"])

wk = weekly["주차"].values

# ── 헤더 ─────────────────────────────────────────────────
st.markdown("## ⏱️ 분산투자는 시간이 해결해주지 않는다")
st.caption("52주 동안 자연비중·ROAS·순위·순이익 — 아무것도 개선되지 않았다")
st.markdown("---")

st.markdown("""
<div class="flow-box">
⏱️ <b>핵심 메시지</b><br>
6개월이 지나도, 1년이 지나도 구조는 바뀌지 않는다<br>
자연비중 <b>20.9% → 20.5%</b> &nbsp;|&nbsp;
평균 순위 <b>87위 → 87위</b> &nbsp;|&nbsp;
누적 순이익 <b>+199만원</b> (광고비 1억 3천만원 대비)
</div>
""", unsafe_allow_html=True)
st.markdown("---")

# ── KPI 4개 ──────────────────────────────────────────────
c1, c2, c3, c4 = st.columns(4)
with c1:
    kpi_card("자연비중 추세 (기울기)",
             f"{sl_nat:+.4f}/주",
             f"52주 누적변화 {sl_nat*52:+.2f}%p — 거의 0",
             value_tone="bad", sub_tone="bad")
with c2:
    kpi_card("ROAS 추세 (기울기)",
             f"{sl_roas:+.3f}/주",
             f"Zero ROAS {zero_roas_avg:.0f}% 진입 0회",
             value_tone="bad", sub_tone="bad")
with c3:
    kpi_card("순위 추세 (기울기)",
             f"{sl_rank:+.4f}/주",
             f"1분기 87위 → 4분기 87위",
             value_tone="bad", sub_tone="bad")
with c4:
    kpi_card("연간 누적 총순이익",
             f"+{fin_pro:,.0f}만원",
             f"광고비(VAT) {fin_ad:,.0f}만원 대비",
             value_tone="bad" if fin_pro < 500 else "ok",
             sub_tone="bad")

st.markdown("---")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 차트 1 — 4개 지표 서브플롯
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
st.markdown('<p class="section-title">📊 4개 핵심 지표 52주 트렌드 — 기울기가 전부 0에 수렴</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="section-sub">자연비중 / ROAS / 평균순위 / 주간순이익 — '
    "<b>노란 점선</b>: 평균·Zero ROAS 기준, <b>빨간 점선</b>: 추세선 (기울기가 모두 수평에 가깝다)<br>"
    "<small>각 그래프 범례에서 <b>추세선</b>을 클릭하면 켜고 끌 수 있어요. 처음에는 꺼져 있어요.</small></p>",
    unsafe_allow_html=True,
)

Q_LINE_STYLE = dict(color="rgba(100,100,100,0.5)", width=1, dash="dot")
Q_LABEL_FONT = dict(color="#888888", size=10)


def add_q_lines_single(fig, y_top):
    """분기 구분선 + 1Q~4Q 라벨 (단일 축 Figure용)."""
    for xq in [13.5, 26.5, 39.5]:
        fig.add_vline(x=xq, line=Q_LINE_STYLE)
    for label, xpos in [("1Q", 7), ("2Q", 20), ("3Q", 33), ("4Q", 46)]:
        fig.add_annotation(
            x=xpos, y=y_top, text=label,
            showarrow=False, font=Q_LABEL_FONT,
            yref="y", xref="x",
        )


def _layout_52w(*, title: str, yaxis_title: str, height: int, show_legend: bool):
    lo = dict(
        title=dict(text=title, font=dict(size=13, color="#343a40"), x=0.01, xanchor="left"),
        height=height,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=80, b=48),
        hovermode="x unified",
        xaxis=dict(showgrid=True, gridcolor="#f1f3f5", title="주차"),
        yaxis=dict(showgrid=True, gridcolor="#f1f3f5", title=yaxis_title),
        showlegend=show_legend,
    )
    if show_legend:
        lo["legend"] = dict(orientation="h", y=1.14, x=0, font=dict(size=9))
    return lo


CH52_H = 360

# ── ① 자연비중 ────────────────────────────────────────────
fig_nat = go.Figure()
fig_nat.add_trace(go.Scatter(
    x=wk, y=weekly["자연비중"],
    mode="lines", line=dict(color="rgba(80,200,120,0.3)", width=1),
    showlegend=False, hovertemplate="%{x}주차: %{y:.2f}%<extra>자연비중</extra>",
))
fig_nat.add_trace(go.Scatter(
    x=wk, y=weekly["자연비중_MA4"],
    mode="lines", name="4주 이동평균",
    line=dict(color="#51cf66", width=2.5),
    hovertemplate="%{x}주차 MA4: %{y:.2f}%<extra>자연비중 MA4</extra>",
))
mask1 = ~np.isnan(weekly["자연비중"].values)
trend1 = np.polyval(np.polyfit(wk[mask1], weekly["자연비중"].values[mask1], 1), wk)
fig_nat.add_trace(go.Scatter(
    x=wk, y=trend1, mode="lines", name="추세선",
    line=TREND52_LINE,
    hoverinfo="skip",
    visible="legendonly",
))
avg_nat = weekly["자연매출합"].sum() / weekly["총매출합"].sum() * 100
fig_nat.add_hline(
    y=avg_nat, line=dict(color=REF52_YELLOW, width=1.2, dash="dot"),
    annotation_text=f"평균 {avg_nat:.1f}%",
    annotation_font=REF52_YELLOW_FONT,
)
fig_nat.add_annotation(
    x=2, y=avg_nat + 0.8,
    text=f"1주차 {weekly['자연비중'].iloc[0]:.1f}% → 52주차 {weekly['자연비중'].iloc[-1]:.1f}%  변화: {weekly['자연비중'].iloc[-1]-weekly['자연비중'].iloc[0]:+.1f}%p",
    showarrow=False, xref="x", yref="y",
    font=dict(color="#f59f00", size=9),
    bgcolor="rgba(255,244,230,0.9)", bordercolor="#f59f00", borderpad=4,
    xanchor="left",
)
add_q_lines_single(fig_nat, 27)
fig_nat.update_layout(
    **_layout_52w(
        title=f"① 자연매출 비중 — 20~21% 수평  (기울기 {sl_nat:+.4f}/주)",
        yaxis_title="자연비중 (%)",
        height=CH52_H,
        show_legend=True,
    )
)
st.plotly_chart(fig_nat, use_container_width=True)

# ── ② ROAS ──────────────────────────────────────────────
fig_roas = go.Figure()
fig_roas.add_trace(go.Scatter(
    x=wk, y=weekly["ROAS가중"],
    mode="lines", line=dict(color="rgba(116,192,252,0.3)", width=1),
    showlegend=False, hovertemplate="%{x}주차: %{y:.1f}%<extra>ROAS</extra>",
))
fig_roas.add_trace(go.Scatter(
    x=wk, y=weekly["ROAS_MA4"],
    mode="lines", name="ROAS MA4",
    line=dict(color="#74c0fc", width=2.5),
    hovertemplate="%{x}주차 MA4: %{y:.1f}%<extra>ROAS MA4</extra>",
))
mask2 = ~np.isnan(weekly["ROAS가중"].values)
trend2 = np.polyval(np.polyfit(wk[mask2], weekly["ROAS가중"].values[mask2], 1), wk)
fig_roas.add_trace(go.Scatter(
    x=wk, y=trend2, mode="lines", name="추세선",
    line=TREND52_LINE,
    hoverinfo="skip",
    visible="legendonly",
))
fig_roas.add_hline(
    y=zero_roas_avg,
    line=dict(color=REF52_YELLOW, width=2, dash="dashdot"),
    annotation_text=f"Zero ROAS {zero_roas_avg:.0f}%",
    annotation_font=REF52_YELLOW_FONT,
)
fig_roas.add_hrect(y0=0, y1=zero_roas_avg,
                   fillcolor="rgba(224,49,49,0.06)", line_width=0)
add_q_lines_single(fig_roas, 430)
fig_roas.update_layout(
    **_layout_52w(
        title=f"② ROAS — Zero ROAS {zero_roas_avg:.0f}% 미달  (기울기 {sl_roas:+.3f}/주)",
        yaxis_title="ROAS (%)",
        height=CH52_H,
        show_legend=True,
    )
)
st.plotly_chart(fig_roas, use_container_width=True)

# ── ③ 순위 ───────────────────────────────────────────────
rank_valid = weekly.dropna(subset=["평균순위"])
fig_rank = go.Figure()
fig_rank.add_trace(go.Scatter(
    x=rank_valid["주차"], y=rank_valid["평균순위"],
    mode="lines", line=dict(color="rgba(245,159,0,0.3)", width=1),
    showlegend=False, hovertemplate="%{x}주차: %{y:.1f}위<extra>평균순위</extra>",
))
fig_rank.add_trace(go.Scatter(
    x=rank_valid["주차"], y=rank_valid["순위_MA4"],
    mode="lines", name="순위 MA4",
    line=dict(color="#f59f00", width=2.5),
    hovertemplate="%{x}주차 MA4: %{y:.1f}위<extra>순위 MA4</extra>",
))
mask3 = ~np.isnan(rank_valid["평균순위"].values)
trend3 = np.polyval(np.polyfit(rank_valid["주차"].values[mask3],
                                rank_valid["평균순위"].values[mask3], 1),
                    rank_valid["주차"].values)
fig_rank.add_trace(go.Scatter(
    x=rank_valid["주차"], y=trend3, mode="lines",
    name="추세선",
    line=TREND52_LINE,
    hoverinfo="skip",
    visible="legendonly",
))
avg_rank = rank_valid["평균순위"].mean()
fig_rank.add_hline(
    y=avg_rank,
    line=dict(color=REF52_YELLOW, width=1.2, dash="dot"),
    annotation_text=f"평균 {avg_rank:.1f}위",
    annotation_font=REF52_YELLOW_FONT,
)
q1_rank = rank_valid[rank_valid["주차"] <= 13]["평균순위"].mean()
q4_rank = rank_valid[rank_valid["주차"] > 39]["평균순위"].mean()
fig_rank.add_annotation(
    x=2, y=avg_rank - 10,
    text=f"1분기 평균 {q1_rank:.1f}위 → 4분기 평균 {q4_rank:.1f}위  변화: {q4_rank-q1_rank:+.1f}위",
    showarrow=False, xref="x", yref="y",
    font=dict(color="#f59f00", size=9),
    bgcolor="rgba(255,244,230,0.9)", bordercolor="#f59f00", borderpad=4,
    xanchor="left",
)
add_q_lines_single(fig_rank, 135)
fig_rank.update_layout(
    **_layout_52w(
        title=f"③ 평균 순위 — 85~90위 박스권  (기울기 {sl_rank:+.4f}/주)",
        yaxis_title="순위",
        height=CH52_H,
        show_legend=True,
    )
)
fig_rank.update_yaxes(autorange="reversed")

# ── ④ 주간 순이익 막대 ───────────────────────────────────
순이익_만 = weekly["순이익합"] / 10000
colors_bar = ["#51cf66" if v >= 0 else "#e03131" for v in 순이익_만]
fig_bar = go.Figure()
fig_bar.add_trace(go.Bar(
    x=wk, y=순이익_만,
    marker_color=colors_bar, opacity=0.7,
    name="주간 순이익",
    hovertemplate="%{x}주차: %{y:+.1f}만원<extra>주간순이익</extra>",
))
mask4 = ~np.isnan(순이익_만.values)
trend4 = np.polyval(np.polyfit(wk[mask4], 순이익_만.values[mask4], 1), wk)
fig_bar.add_trace(go.Scatter(
    x=wk, y=trend4, mode="lines",
    line=TREND52_LINE,
    name="추세선",
    hoverinfo="skip",
    visible="legendonly",
))
fig_bar.add_hline(
    y=순이익_만.mean(),
    line=dict(color=REF52_YELLOW, width=2, dash="dashdot"),
    annotation_text=f"평균 {순이익_만.mean():.1f}만원",
    annotation_font=REF52_YELLOW_FONT,
)
흑자주 = (순이익_만 > 0).sum()
fig_bar.add_annotation(
    x=2, y=순이익_만.max() * 0.85,
    text=f"흑자주 {흑자주}주 / 적자주 {52-흑자주}주 | 연간 누적 +{fin_pro:.0f}만원",
    showarrow=False, xref="x", yref="y",
    font=dict(color="#74c0fc", size=9),
    bgcolor="rgba(240,248,255,0.9)", bordercolor="#74c0fc", borderpad=4,
    xanchor="left",
)
add_q_lines_single(fig_bar, 순이익_만.max() + 2)
fig_bar.update_layout(
    **_layout_52w(
        title="④ 주간 순이익 — 흑자·적자 반복, 누적 199만원",
        yaxis_title="순이익 (만원)",
        height=CH52_H,
        show_legend=True,
    )
)
st.plotly_chart(fig_bar, use_container_width=True)
st.markdown("---")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 차트 2 — 분기별 비교 (4개 지표 × 4분기)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
st.markdown('<p class="section-title">📅 분기별 4개 지표 비교 — 1분기나 4분기나 똑같다</p>', unsafe_allow_html=True)
st.markdown('<p class="section-sub">1Q→2Q→3Q→4Q 막대 높이가 거의 변하지 않는다</p>', unsafe_allow_html=True)

Q_COLORS = ["#74c0fc","#51cf66","#f59f00","#e03131"]
Q_NAMES  = ["1Q\n(1~13주)","2Q\n(14~26주)","3Q\n(27~39주)","4Q\n(40~52주)"]
quarters = [(1,13),(14,26),(27,39),(40,52)]

q_data = []
for lo, hi in quarters:
    seg  = weekly[(weekly["주차"]>=lo) & (weekly["주차"]<=hi)]
    rseg = r30[(r30["주차"]>=lo) & (r30["주차"]<=hi)]
    q_data.append({
        "자연비중": seg["자연매출합"].sum() / seg["총매출합"].sum() * 100,
        "ROAS":     seg["광고매출합"].sum() / seg["광고비vat합"].sum() * 100,
        "순위":     rseg["_r"].mean() if len(rseg) > 0 else 0,
        "순이익":   seg["순이익합"].sum() / 10000,
    })

fig2 = make_subplots(rows=1, cols=4,
                     subplot_titles=["자연매출비중 (%)","ROAS (%)","평균 순위 (위)","분기 순이익 (만원)"])

for ann in fig2.layout.annotations:
    ann.font = dict(size=11, color="#343a40")

metrics = [
    ("자연비중", 1, 0, 30,  "{:.1f}%",  None),
    ("ROAS",     2, 0, 450, "{:.0f}%",  zero_roas_avg),
    ("순위",     3, 0, 150, "{:.0f}위", None),
    ("순이익",   4, 0, 100, "+{:.0f}만", None),
]

for key, col, ymin, ymax, fmt, ref_line in metrics:
    vals = [q[key] for q in q_data]
    fig2.add_trace(go.Bar(
        x=Q_NAMES, y=vals,
        marker_color=Q_COLORS, opacity=0.82,
        text=[fmt.format(v) for v in vals],
        textposition="outside",
        textfont=dict(size=11, color="#343a40"),
        showlegend=False,
        hovertemplate="%{x}: %{text}<extra></extra>",
        name=key,
    ), row=1, col=col)
    # 기준선
    if ref_line:
        fig2.add_hline(y=ref_line,
                       line=dict(color=REF52_YELLOW, width=1.5, dash="dashdot"),
                       row=1, col=col)
    fig2.update_yaxes(range=[ymin, ymax*1.12], row=1, col=col)
    if key == "순위":
        fig2.update_yaxes(autorange="reversed", row=1, col=col)

fig2.update_layout(
    height=420,
    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=10, r=10, t=50, b=30),
)
for col in range(1, 5):
    fig2.update_xaxes(showgrid=False, row=1, col=col)
    fig2.update_yaxes(showgrid=True, gridcolor="#f1f3f5", row=1, col=col)

st.plotly_chart(fig2, use_container_width=True)
st.markdown("---")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 차트 3 — 누적순수익 vs 누적광고비 (같은 축) + 바닥에 누적순이익
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
st.markdown('<p class="section-title">💸 누적 순수익 − 누적 광고비(VAT) = 누적 총순이익</p>', unsafe_allow_html=True)
st.markdown('<p class="section-sub">두 선이 나란히 올라가는 동안 바닥의 주황 면(순이익)은 거의 안 쌓인다</p>', unsafe_allow_html=True)

fig3 = go.Figure()

# 누적 순수익
fig3.add_trace(go.Scatter(
    x=wk, y=weekly["누적순수익"],
    mode="lines", name=f"누적 순수익  {fin_rev:,.0f}만원",
    line=dict(color="#74c0fc", width=3),
    fill="tozeroy", fillcolor="rgba(116,192,252,0.10)",
    hovertemplate="%{x}주차 누적 순수익: %{y:,.0f}만원<extra></extra>",
))

# 누적 광고비(VAT)
fig3.add_trace(go.Scatter(
    x=wk, y=weekly["누적광고비"],
    mode="lines", name=f"누적 광고비(VAT)  {fin_ad:,.0f}만원",
    line=dict(color="#e03131", width=3),
    fill="tozeroy", fillcolor="rgba(224,49,49,0.12)",
    hovertemplate="%{x}주차 누적 광고비: %{y:,.0f}만원<extra></extra>",
))

# 누적 총순이익 — 같은 축, 바닥에 납작하게
fig3.add_trace(go.Scatter(
    x=wk, y=weekly["누적순이익"],
    mode="lines", name=f"누적 총순이익  +{fin_pro:,.0f}만원",
    line=dict(color="#f59f00", width=2.5),
    fill="tozeroy", fillcolor="rgba(245,159,0,0.35)",
    hovertemplate="%{x}주차 누적 순이익: +%{y:,.0f}만원<extra></extra>",
))

# 분기별 수직선
for xq in [13.5, 26.5, 39.5]:
    fig3.add_vline(x=xq, line=dict(color="rgba(100,100,100,0.5)", width=1, dash="dot"))

# 분기별 누적순이익 포인트 & 주석
for wk_pt, q_label in [(13,"1Q\n+29만"),(26,"2Q\n+79만"),(39,"3Q\n+149만"),(52,"연말\n+199만")]:
    row = weekly[weekly["주차"]==wk_pt].iloc[0]
    fig3.add_trace(go.Scatter(
        x=[wk_pt], y=[row["누적순이익"]],
        mode="markers", marker=dict(size=10, color="#f59f00",
                                    line=dict(color="white",width=2)),
        showlegend=False,
        hovertemplate=f"{wk_pt}주차 누적 순이익: +{row['누적순이익']:.0f}만원<extra></extra>",
    ))
    fig3.add_annotation(
        x=wk_pt, y=row["누적순이익"],
        text=q_label,
        showarrow=True, arrowhead=2, arrowcolor="#f59f00",
        ay=-45, ax=0,
        font=dict(color="#e67700", size=10, family="Arial Black"),
        bgcolor="rgba(255,255,255,0.92)",
        bordercolor="#f59f00", borderwidth=1,
    )

# 최종값 우측 라벨 — 순수익·광고비 누적이 비슷해 y가 거의 같으면 글자가 겹침 → 2줄 블록으로 묶음
_mid_rev_ad = (fin_rev + fin_ad) / 2
fig3.add_annotation(
    x=52.5,
    y=_mid_rev_ad,
    xanchor="left",
    yanchor="middle",
    text=(
        '<span style="color:#74c0fc;font-family:Arial Black;font-size:11px">순수익</span><br>'
        '<span style="color:#e03131;font-family:Arial Black;font-size:11px">광고비(VAT)</span>'
    ),
    showarrow=False,
)
fig3.add_annotation(
    x=52.5,
    y=fin_pro,
    text="총순이익",
    showarrow=False,
    xanchor="left",
    yshift=-6,
    font=dict(color="#f59f00", size=9, family="Arial Black"),
)

# 수식 강조 박스
fig3.add_annotation(
    xref="paper", yref="paper", x=0.5, y=0.97,
    text=f"순수익 {fin_rev:,.0f}만원  −  광고비(VAT) {fin_ad:,.0f}만원  =  총순이익 +{fin_pro:,.0f}만원",
    showarrow=False,
    font=dict(color="#1a1a2e", size=11, family="Arial Black"),
    bgcolor="#fff3cd", bordercolor="#f59f00", borderwidth=2, borderpad=8,
)

# 인사이트
fig3.add_annotation(
    xref="paper", yref="paper", x=0.02, y=0.18,
    text="두 선이 거의 붙어서 올라가고<br>그 차이(주황)는 바닥에 납작하게 깔린다<br>→ 1억 3천 써도 남는 게 199만원",
    showarrow=False, xanchor="left",
    font=dict(color="#e67700", size=10),
    bgcolor="rgba(255,244,230,0.95)",
    bordercolor="#f59f00", borderwidth=1, borderpad=6,
)

fig3.add_hline(y=0, line=dict(color="rgba(200,200,200,0.4)", width=1, dash="dash"))

fig3.update_layout(
    height=480,
    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=10, r=120, t=15, b=40),
    legend=dict(orientation="h", y=1.06, x=0, font=dict(size=10)),
    hovermode="x unified",
    xaxis=dict(showgrid=True, gridcolor="#f1f3f5", title="주차"),
    yaxis=dict(showgrid=True, gridcolor="#f1f3f5",
               title="누적 금액 (만원)",
               tickformat=",",
               range=[0, fin_rev * 1.10]),
)
st.plotly_chart(fig3, use_container_width=True)
st.markdown("---")


# ── 인사이트 박스 ─────────────────────────────────────────
st.markdown(
    f"""<div class="insight-box">
    ⏱️ <b>핵심 결론 — 분산투자는 시간이 해결해주지 않는다</b><br>
    52주 동안 자연매출비중은 <b>{weekly['자연비중'].iloc[0]:.1f}% → {weekly['자연비중'].iloc[-1]:.1f}%</b> (변화 {weekly['자연비중'].iloc[-1]-weekly['자연비중'].iloc[0]:+.1f}%p),
    평균 순위는 <b>1분기 {q_data[0]['순위']:.0f}위 → 4분기 {q_data[3]['순위']:.0f}위</b>로 사실상 제자리입니다.<br>
    ROAS는 {zero_roas_avg:.0f}%의 Zero ROAS 기준에 단 한 주도 도달하지 못했고 ({weekly['ROAS가중'].mean():.0f}% 횡보),
    광고비 <b>{fin_ad:,.0f}만원</b>을 투입해 남은 순이익은 <b>+{fin_pro:,.0f}만원</b>에 불과합니다.<br>
    <b>분산투자 구조 하에서는 시간이 지날수록 광고비만 쌓일 뿐, 자연매출과 이익 구조는 개선되지 않습니다.</b>
    </div>""",
    unsafe_allow_html=True,
)

with st.expander("📂 주차별 원본 데이터 보기"):
    show = weekly[["주차","자연비중","ROAS가중","평균순위",
                   "순이익합","누적순수익","누적광고비","누적순이익"]].copy()
    show.columns = ["주차","자연비중(%)","ROAS(%)","평균순위","주간순이익(만원)",
                    "누적순수익(만)","누적광고비(만)","누적순이익(만)"]
    show["주간순이익(만원)"] = show["주간순이익(만원)"] / 10000
    st.dataframe(show.round(2), use_container_width=True, hide_index=True)
