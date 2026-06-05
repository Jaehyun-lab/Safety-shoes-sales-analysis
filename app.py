import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
import warnings
warnings.filterwarnings('ignore')

st.set_page_config(
    page_title="안전화 판매량 대시보드",
    page_icon="👟",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&display=swap');
html, body, [class*="css"] { font-family: 'Noto Sans KR', sans-serif; }
.main { background: #f0f4f8; }
.block-container { padding: 1.5rem 2rem; }
.kpi-box {
    background: white; border-radius: 14px; padding: 20px 22px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.07); height: 100%;
}
.kpi-label { font-size: 12px; color: #6b7280; font-weight: 600; letter-spacing: .4px; text-transform: uppercase; }
.kpi-val { font-size: 26px; font-weight: 800; color: #111827; margin: 4px 0 2px; }
.kpi-sub { font-size: 12px; color: #9ca3af; }
.pos { color: #059669; font-weight: 700; }
.neg { color: #dc2626; font-weight: 700; }
.sec { font-size: 17px; font-weight: 700; color: #1e3a5f;
       border-left: 4px solid #3b82f6; padding-left: 11px; margin: 22px 0 14px; }
h1 { color: #1e3a5f !important; }
</style>
""", unsafe_allow_html=True)

MONTHS = ['3월','4월','5월','6월','7월','8월','9월','10월','11월','12월','1월','2월']
CAT_COLORS = {'안전화 (SC)':'#3b82f6','스포츠/전술화 (SG)':'#10b981','기타 (SO)':'#f59e0b'}

@st.cache_data
def load_data():
    def parse(path, yr):
        df = pd.read_excel(path, header=[0,1])
        new_cols = []
        for top, sub in df.columns:
            t, s = str(top), str(sub)
            if t == '상품코드': new_cols.append('상품코드')
            elif t == '상품명': new_cols.append('상품명')
            elif t == '합계' and s == '수량': new_cols.append('합계_수량')
            elif t == '합계' and s == '금액': new_cols.append('합계_금액')
            elif '월' in t and s == '수량': new_cols.append(f'{t}_수량')
            elif '월' in t and s == '금액': new_cols.append(f'{t}_금액')
            else: new_cols.append(f'{t}_{s}')
        df.columns = new_cols
        df = df[df['상품코드'].notna() & (df['상품코드'].astype(str) != '합계')].copy()
        for c in df.columns:
            if c not in ('상품코드','상품명'):
                df[c] = pd.to_numeric(df[c], errors='coerce')
        def cat(code):
            c = str(code)
            if c.startswith('SC'): return '안전화 (SC)'
            if c.startswith('SG'): return '스포츠/전술화 (SG)'
            return '기타 (SO)'
        df['카테고리'] = df['상품코드'].apply(cat)
        df['연도'] = yr
        return df

    d24 = parse('/home/claude/dashboard/2024년_안전화_판매량.xlsx', '2024')
    d25 = parse('/home/claude/dashboard/2025년_안전화_판매량.xlsx', '2025')
    return d24, d25

@st.cache_data
def build_monthly(df24, df25):
    records = []
    for df, yr in [(df24,'2024'),(df25,'2025')]:
        for _, row in df.iterrows():
            for m in MONTHS:
                q = row.get(f'{m}_수량', np.nan)
                a = row.get(f'{m}_금액', np.nan)
                if pd.notna(q):
                    records.append({'연도':yr,'월':m,'상품코드':row['상품코드'],
                                    '상품명':row['상품명'],'카테고리':row['카테고리'],
                                    '수량':float(q),'금액':float(a) if pd.notna(a) else 0})
    df = pd.DataFrame(records)
    df['월_순서'] = df['월'].map({m:i for i,m in enumerate(MONTHS)})
    return df

df24, df25 = load_data()
monthly = build_monthly(df24, df25)

# Merged product view
prod24 = df24[['상품코드','상품명','카테고리','합계_수량','합계_금액']].rename(columns={'합계_수량':'수량_2024','합계_금액':'금액_2024'})
prod25 = df25[['상품코드','상품명','카테고리','합계_수량','합계_금액']].rename(columns={'합계_수량':'수량_2025','합계_금액':'금액_2025'})
merged = pd.merge(prod24, prod25, on=['상품코드','상품명','카테고리'], how='outer').fillna(0)
merged['수량_성장률'] = merged.apply(lambda r: (r['수량_2025']-r['수량_2024'])/r['수량_2024']*100 if r['수량_2024']>0 else np.nan, axis=1)
merged['금액_성장률'] = merged.apply(lambda r: (r['금액_2025']-r['금액_2024'])/r['금액_2024']*100 if r['금액_2024']>0 else np.nan, axis=1)

# ── SIDEBAR ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 👟 안전화 대시보드")
    st.divider()
    year_f = st.multiselect("연도", ['2024','2025'], default=['2024','2025'])
    cat_f = st.multiselect("카테고리", list(CAT_COLORS.keys()), default=list(CAT_COLORS.keys()))
    st.divider()
    st.markdown("**📊 데이터 현황**")
    st.caption(f"2024 제품 수: {len(df24)}개")
    st.caption(f"2025 제품 수: {len(df25)}개")
    st.caption(f"분석 기간: 3월 ~ 익년 2월")

# ── HEADER ───────────────────────────────────────────────────────────────────
st.title("👟 안전화 판매량 분석 대시보드")
st.markdown("**2024 vs 2025** 판매 현황 비교 · 제품별 / 월별 / 카테고리별 인터랙티브 분석")

# ── KPIs ─────────────────────────────────────────────────────────────────────
tot24q = df24['합계_수량'].sum(); tot25q = df25['합계_수량'].sum()
tot24a = df24['합계_금액'].sum(); tot25a = df25['합계_금액'].sum()
q_gr = (tot25q-tot24q)/tot24q*100; a_gr = (tot25a-tot24a)/tot24a*100
avg24 = tot24a/tot24q; avg25 = tot25a/tot25q; avg_gr = (avg25-avg24)/avg24*100

def kpi_html(label, val25, val24, gr, fmt='num'):
    v = f"{int(val25):,}" if fmt=='num' else f"₩{val25/1e8:.1f}억"
    v24 = f"{int(val24):,}" if fmt=='num' else f"₩{val24/1e8:.1f}억"
    sym = '▲' if gr>=0 else '▼'; cls = 'pos' if gr>=0 else 'neg'
    return f"""<div class="kpi-box">
        <div class="kpi-label">{label}</div>
        <div class="kpi-val">{v}</div>
        <div class="kpi-sub">2024: {v24} &nbsp;<span class="{cls}">{sym}{abs(gr):.1f}%</span></div>
    </div>"""

c1,c2,c3,c4 = st.columns(4)
with c1: st.markdown(kpi_html("총 판매수량 (2025)", tot25q, tot24q, q_gr), unsafe_allow_html=True)
with c2: st.markdown(kpi_html("총 판매금액 (2025)", tot25a, tot24a, a_gr, 'amt'), unsafe_allow_html=True)
with c3: st.markdown(kpi_html("평균 단가 (2025)", avg25, avg24, avg_gr, 'amt'), unsafe_allow_html=True)
with c4:
    n24,n25 = len(df24),len(df25); pg=(n25-n24)/n24*100
    st.markdown(f"""<div class="kpi-box"><div class="kpi-label">취급 제품 수</div>
    <div class="kpi-val">{n25}개</div>
    <div class="kpi-sub">2024: {n24}개 &nbsp;<span class="{'pos' if pg>=0 else 'neg'}">{'▲' if pg>=0 else '▼'}{abs(pg):.1f}%</span></div></div>""", unsafe_allow_html=True)

st.markdown("")

# ── TABS ─────────────────────────────────────────────────────────────────────
tab1,tab2,tab3,tab4,tab5,tab6 = st.tabs(
    ["📈 월별 판매량","🏆 제품별 분석","📊 TOP/하위 20","📉 전년대비 성장률","🗂 카테고리","🔍 제품 검색"])

# ─── TAB 1 월별 ───────────────────────────────────────────────────────────────
with tab1:
    st.markdown('<div class="sec">월별 판매 추이</div>', unsafe_allow_html=True)
    mf = monthly[monthly['연도'].isin(year_f) & monthly['카테고리'].isin(cat_f)]
    agg = mf.groupby(['연도','월','월_순서']).agg(수량=('수량','sum'),금액=('금액','sum')).reset_index().sort_values('월_순서')

    rc1,rc2 = st.columns([1,1])
    with rc1: met = st.radio("지표",["수량","금액"],horizontal=True,key='m1')
    with rc2: ct = st.radio("차트",["라인","바"],horizontal=True,key='m2')

    if ct=="라인":
        fig = px.line(agg,x='월',y=met,color='연도',markers=True,
                      color_discrete_map={'2024':'#94a3b8','2025':'#3b82f6'},
                      category_orders={'월':MONTHS},title=f"월별 {met}")
        fig.update_traces(line_width=2.5,marker_size=8)
    else:
        fig = px.bar(agg,x='월',y=met,color='연도',barmode='group',
                     color_discrete_map={'2024':'#94a3b8','2025':'#3b82f6'},
                     category_orders={'월':MONTHS},title=f"월별 {met}")
    fig.update_layout(height=420,plot_bgcolor='white',paper_bgcolor='white',font_family='Arial')
    fig.update_xaxes(showgrid=False); fig.update_yaxes(gridcolor='#f0f0f0')
    st.plotly_chart(fig,use_container_width=True)

    st.markdown('<div class="sec">연도×월 수량 히트맵</div>', unsafe_allow_html=True)
    pivot = agg[agg['연도'].isin(year_f)].pivot_table(index='연도',columns='월',values='수량',aggfunc='sum').reindex(columns=MONTHS)
    fig2 = px.imshow(pivot,color_continuous_scale='Blues',aspect='auto',text_auto=',')
    fig2.update_layout(height=210,paper_bgcolor='white',coloraxis_colorbar_title='수량')
    st.plotly_chart(fig2,use_container_width=True)

# ─── TAB 2 제품별 ─────────────────────────────────────────────────────────────
with tab2:
    st.markdown('<div class="sec">제품별 판매량 분석</div>', unsafe_allow_html=True)
    yr2 = st.radio("연도",['2024','2025'],horizontal=True,key='p1')
    pdf = (df24 if yr2=='2024' else df25).copy()
    pdf = pdf[pdf['카테고리'].isin(cat_f)].sort_values('합계_수량',ascending=False)
    n = st.slider("표시 제품 수",10,min(50,len(pdf)),25)
    ps = pdf.head(n)

    fig3 = px.bar(ps,x='상품명',y='합계_수량',color='카테고리',
                  title=f"{yr2}년 제품별 판매수량 (상위 {n})",
                  color_discrete_map=CAT_COLORS)
    fig3.update_layout(height=480,xaxis_tickangle=-45,plot_bgcolor='white',paper_bgcolor='white')
    fig3.update_xaxes(showgrid=False); fig3.update_yaxes(gridcolor='#f0f0f0')
    st.plotly_chart(fig3,use_container_width=True)

    st.markdown('<div class="sec">수량 vs 금액 산점도</div>', unsafe_allow_html=True)
    fig4 = px.scatter(pdf,x='합계_수량',y='합계_금액',color='카테고리',
                      hover_data=['상품코드','상품명'],size='합계_수량',size_max=40,
                      title=f"{yr2}년 수량 vs 금액",color_discrete_map=CAT_COLORS)
    fig4.update_layout(height=430,plot_bgcolor='white',paper_bgcolor='white')
    st.plotly_chart(fig4,use_container_width=True)

# ─── TAB 3 TOP/하위 ───────────────────────────────────────────────────────────
with tab3:
    st.markdown('<div class="sec">TOP 20 / 하위 20 제품</div>', unsafe_allow_html=True)
    yr3 = st.radio("연도",['2024','2025'],horizontal=True,key='r1')
    mr = st.radio("기준",['수량','금액'],horizontal=True,key='r2')
    pdr = (df24 if yr3=='2024' else df25).copy()
    col_r = '합계_수량' if mr=='수량' else '합계_금액'
    pdr = pdr[pdr[col_r]>0].sort_values(col_r,ascending=False)
    top20 = pdr.head(20); bot20 = pdr.tail(20).sort_values(col_r)

    c1,c2 = st.columns(2)
    with c1:
        fig5 = go.Figure(go.Bar(y=top20['상품명'],x=top20[col_r],orientation='h',
            marker_color='#3b82f6',text=top20[col_r].apply(lambda v:f"{int(v):,}"),textposition='outside'))
        fig5.update_layout(title='🏆 TOP 20',height=580,plot_bgcolor='white',paper_bgcolor='white',
                           yaxis=dict(autorange='reversed'),margin=dict(r=90))
        st.plotly_chart(fig5,use_container_width=True)
    with c2:
        fig6 = go.Figure(go.Bar(y=bot20['상품명'],x=bot20[col_r],orientation='h',
            marker_color='#ef4444',text=bot20[col_r].apply(lambda v:f"{int(v):,}"),textposition='outside'))
        fig6.update_layout(title='📉 하위 20',height=580,plot_bgcolor='white',paper_bgcolor='white',
                           margin=dict(r=90))
        st.plotly_chart(fig6,use_container_width=True)

    tc1,tc2 = st.columns(2)
    def fmt_df(d,col):
        d2 = d[['상품코드','상품명','카테고리',col]].copy().reset_index(drop=True)
        d2.index += 1
        d2[col] = d2[col].apply(lambda x: f"{int(x):,}개" if mr=='수량' else f"₩{int(x):,}")
        return d2
    with tc1:
        st.markdown("**🏆 TOP 20**"); st.dataframe(fmt_df(top20,col_r),use_container_width=True)
    with tc2:
        st.markdown("**📉 하위 20**"); st.dataframe(fmt_df(bot20,col_r),use_container_width=True)

# ─── TAB 4 성장률 ─────────────────────────────────────────────────────────────
with tab4:
    st.markdown('<div class="sec">전년대비 성장률 (2024 → 2025)</div>', unsafe_allow_html=True)
    mg = merged[merged['카테고리'].isin(cat_f) & merged['수량_2024']>0].copy()
    mg4 = st.radio("성장률 기준",['수량','금액'],horizontal=True,key='g1')
    gc = '수량_성장률' if mg4=='수량' else '금액_성장률'
    valid = mg.dropna(subset=[gc])

    tg = valid.nlargest(20,gc); bg = valid.nsmallest(20,gc)
    c1,c2 = st.columns(2)
    def growth_bar(df_g, title):
        colors = ['#059669' if v>=0 else '#dc2626' for v in df_g[gc]]
        fig = go.Figure(go.Bar(y=df_g['상품명'],x=df_g[gc],orientation='h',
            marker_color=colors,text=df_g[gc].apply(lambda v:f"{v:+.1f}%"),textposition='outside'))
        fig.update_layout(title=title,height=580,plot_bgcolor='white',paper_bgcolor='white',
                          yaxis=dict(autorange='reversed') if '상위' in title else {},margin=dict(r=80))
        fig.add_vline(x=0,line_color='gray',line_dash='dash')
        return fig
    with c1: st.plotly_chart(growth_bar(tg,'📈 성장률 상위 20'),use_container_width=True)
    with c2: st.plotly_chart(growth_bar(bg,'📉 성장률 하위 20'),use_container_width=True)

    st.markdown('<div class="sec">성장률 분포</div>', unsafe_allow_html=True)
    fig9 = px.histogram(valid,x=gc,nbins=30,color='카테고리',title="성장률 분포",
                        color_discrete_map=CAT_COLORS)
    fig9.add_vline(x=0,line_color='red',line_dash='dash',annotation_text="0% 기준선")
    fig9.update_layout(height=340,plot_bgcolor='white',paper_bgcolor='white')
    st.plotly_chart(fig9,use_container_width=True)

    s1,s2,s3,s4 = st.columns(4)
    s1.metric("평균 성장률",f"{valid[gc].mean():+.1f}%")
    s2.metric("중간값",f"{valid[gc].median():+.1f}%")
    s3.metric("성장 제품",f"{(valid[gc]>0).sum()}개")
    s4.metric("감소 제품",f"{(valid[gc]<0).sum()}개")

# ─── TAB 5 카테고리 ───────────────────────────────────────────────────────────
with tab5:
    st.markdown('<div class="sec">카테고리별 분석</div>', unsafe_allow_html=True)
    yr5 = st.radio("연도",['2024','2025'],horizontal=True,key='c1')
    pdc = (df24 if yr5=='2024' else df25).copy()
    cagg = pdc.groupby('카테고리').agg(총수량=('합계_수량','sum'),총금액=('합계_금액','sum'),제품수=('상품코드','count')).reset_index()

    c1,c2,c3 = st.columns(3)
    for col_v, title_v, ax in [('총수량','수량 비중',c1),('총금액','금액 비중',c2),('제품수','제품 수',c3)]:
        fig = px.pie(cagg,values=col_v,names='카테고리',title=title_v,
                     color='카테고리',color_discrete_map=CAT_COLORS,hole=0.42)
        fig.update_layout(height=320,paper_bgcolor='white')
        ax.plotly_chart(fig,use_container_width=True)

    st.markdown('<div class="sec">카테고리별 연도 비교</div>', unsafe_allow_html=True)
    agg24c = df24.groupby('카테고리').agg(총수량=('합계_수량','sum'),총금액=('합계_금액','sum')).reset_index(); agg24c['연도']='2024'
    agg25c = df25.groupby('카테고리').agg(총수량=('합계_수량','sum'),총금액=('합계_금액','sum')).reset_index(); agg25c['연도']='2025'
    cc = pd.concat([agg24c,agg25c])
    c1,c2 = st.columns(2)
    for metric_c,title_c,ax in [('총수량','수량 비교',c1),('총금액','금액 비교',c2)]:
        fig = px.bar(cc,x='카테고리',y=metric_c,color='연도',barmode='group',title=title_c,
                     color_discrete_map={'2024':'#94a3b8','2025':'#3b82f6'})
        fig.update_layout(height=370,plot_bgcolor='white',paper_bgcolor='white')
        ax.plotly_chart(fig,use_container_width=True)

    st.markdown('<div class="sec">카테고리별 월별 추이</div>', unsafe_allow_html=True)
    cm = monthly[monthly['연도'].isin(year_f)].groupby(['연도','월','월_순서','카테고리']).agg(수량=('수량','sum')).reset_index().sort_values('월_순서')
    fig15 = px.line(cm,x='월',y='수량',color='카테고리',facet_col='연도',markers=True,
                    category_orders={'월':MONTHS},color_discrete_map=CAT_COLORS,
                    title='카테고리 × 연도 월별 추이')
    fig15.update_layout(height=370,plot_bgcolor='white',paper_bgcolor='white')
    fig15.update_xaxes(showgrid=False,tickangle=-45)
    st.plotly_chart(fig15,use_container_width=True)

# ─── TAB 6 검색 ───────────────────────────────────────────────────────────────
with tab6:
    st.markdown('<div class="sec">제품 검색</div>', unsafe_allow_html=True)
    q = st.text_input("🔍 제품명 또는 코드 검색","",placeholder="예: K2, LP, SC409...")

    all_p = merged.copy()
    if q:
        mask = (all_p['상품명'].str.contains(q,case=False,na=False)|
                all_p['상품코드'].str.contains(q,case=False,na=False))
        res = all_p[mask]
    else:
        res = all_p

    st.caption(f"검색 결과: {len(res)}개 제품")

    if not res.empty:
        opts = res['상품명'].tolist()
        sel = st.selectbox("제품 선택 (월별 상세 조회)", opts)
        scode = res[res['상품명']==sel]['상품코드'].values[0]
        pm = monthly[monthly['상품코드']==scode].groupby(['연도','월','월_순서']).agg(수량=('수량','sum'),금액=('금액','sum')).reset_index().sort_values('월_순서')
        if not pm.empty:
            figs = px.line(pm,x='월',y='수량',color='연도',markers=True,
                           title=f"'{sel}' 월별 판매수량",
                           color_discrete_map={'2024':'#94a3b8','2025':'#3b82f6'},
                           category_orders={'월':MONTHS})
            figs.update_traces(line_width=2.5,marker_size=9)
            figs.update_layout(height=370,plot_bgcolor='white',paper_bgcolor='white')
            st.plotly_chart(figs,use_container_width=True)

        disp = res[['상품코드','상품명','카테고리','수량_2024','수량_2025','수량_성장률','금액_2024','금액_2025']].copy().reset_index(drop=True)
        disp['수량_2024'] = disp['수량_2024'].apply(lambda x:f"{int(x):,}")
        disp['수량_2025'] = disp['수량_2025'].apply(lambda x:f"{int(x):,}")
        disp['수량_성장률'] = disp['수량_성장률'].apply(lambda x:f"{x:+.1f}%" if pd.notna(x) else "-")
        disp['금액_2024'] = disp['금액_2024'].apply(lambda x:f"₩{int(x):,}")
        disp['금액_2025'] = disp['금액_2025'].apply(lambda x:f"₩{int(x):,}")
        st.dataframe(disp,use_container_width=True,height=400)

st.divider()
st.caption("👟 안전화 판매량 분석 대시보드 | 데이터: 2024~2025 | Built with Streamlit + Plotly")
