import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as ob
from plotly.subplots import make_subplots

# 1. 관리도 계수 표 (X바-R용: n = 2 ~ 10)
CONTROL_CHART_CONSTANTS = {
    2:  {"A2": 1.880, "D3": 0.000, "D4": 3.267, "d2": 1.128},
    3:  {"A2": 1.023, "D3": 0.000, "D4": 2.574, "d2": 1.693},
    4:  {"A2": 0.729, "D3": 0.000, "D4": 2.282, "d2": 2.059},
    5:  {"A2": 0.577, "D3": 0.000, "D4": 2.114, "d2": 2.326},
    6:  {"A2": 0.483, "D3": 0.000, "D4": 2.004, "d2": 2.534},
    7:  {"A2": 0.419, "D3": 0.076, "D4": 1.924, "d2": 2.704},
    8:  {"A2": 0.373, "D3": 0.136, "D4": 1.864, "d2": 2.847},
    9:  {"A2": 0.337, "D3": 0.184, "D4": 1.816, "d2": 2.970},
    10: {"A2": 0.308, "D3": 0.223, "D4": 1.777, "d2": 3.078}
}

# I-MR 관리도 고정 계수 (n=2 이동범위 기준)
IMR_CONSTANTS = {"E2": 2.660, "D3": 0.000, "D4": 3.267, "d2": 1.128}

st.set_page_config(layout="wide", page_title="자동 관리도 및 공정능력분석 시스템")

st.title(" 통계적 공정관리(SPC) & Cpk 분석 시스템")
st.markdown("X바-R 관리도 및 I-MR 관리도를 모두 지원하며, 공정능력지수(Cpk)를 자동으로 계산합니다.")

# --- 차트 표시 옵션 (상단 고정) ---
st.markdown("###  차트 표시 옵션")
col_opt1, col_opt2, col_opt3, col_opt4, col_opt5 = st.columns(5)
show_mean = col_opt1.checkbox("전체 평균선", value=True)
show_ucl = col_opt2.checkbox("UCL (관리 상한)", value=True)
show_lcl = col_opt3.checkbox("LCL (관리 하한)", value=True)
show_usl = col_opt4.checkbox("USL (규격 상한)", value=False)
show_lsl = col_opt5.checkbox("LSL (규격 하한)", value=False)
st.markdown("---")

# --- 사이드바: 설정 영역 ---
st.sidebar.header(" 분석 설정")

# 1. 파일 업로드
uploaded_file = st.sidebar.file_uploader("엑셀 파일을 업로드하세요 (.xlsx)", type=["xlsx"])

if uploaded_file is not None:
    df = pd.read_excel(uploaded_file)
    st.success(" 파일이 성공적으로 로드되었습니다!")
    
    with st.sidebar.expander(" 원본 데이터 미리보기", expanded=False):
        st.dataframe(df.head(10))
    
    # 2. 컬럼 및 관리도 종류 선택
    columns = df.columns.tolist()
    id_col = st.sidebar.selectbox("일련번호(구분) 컬럼 선택", columns)
    data_col = st.sidebar.selectbox("데이터(측정치) 컬럼 선택", columns)
    
    st.sidebar.markdown("---")
    chart_type = st.sidebar.radio(" 관리도 종류 선택", ["I-MR 관리도 (개별 데이터)", "X바-R 관리도 (그룹 데이터)"])
    
    # 3. 규격치 입력 (Cpk용)
    st.sidebar.markdown("---")
    st.sidebar.subheader(" 공정 규격 입력 (Cpk용)")
    usl = st.sidebar.number_input("규격 상한 (USL)", value=float(df[data_col].max() + 0.01), format="%.3f", step=0.001)
    lsl = st.sidebar.number_input("규격 하한 (LSL)", value=float(df[data_col].min() - 0.01), format="%.3f", step=0.001)
    
    if lsl >= usl:
        st.sidebar.error(" LSL은 USL보다 작아야 합니다.")
        st.stop()

    # =========================================================================
    # 데이터 처리 및 계산 로직 (관리도 종류에 따라 분기)
    # =========================================================================
    
    if chart_type == "X바-R 관리도 (그룹 데이터)":
        st.sidebar.markdown("---")
        n = st.sidebar.slider("서브그룹 크기 (n)", min_value=2, max_value=10, value=2)
        
        constants = CONTROL_CHART_CONSTANTS[n]
        A2, D3, D4, d2 = constants["A2"], constants["D3"], constants["D4"], constants["d2"]
        st.sidebar.info(f" **적용된 계수 (n={n})**\n- A2: {A2}\n- D3: {D3}\n- D4: {D4}\n- d2: {d2}")

        grouped = df.groupby(id_col, sort=False)[data_col]
        if (grouped.count() != n).any():
            st.warning(f" 일부 그룹의 데이터 개수가 설정된 크기(n={n})와 일치하지 않습니다.")

        subgroup_labels = list(grouped.groups.keys())
        x_values = grouped.mean().values
        r_values = (grouped.max() - grouped.min()).values
        
        grand_x_bar = np.mean(x_values)
        mean_r = np.mean(r_values)
        
        x_ucl = grand_x_bar + (A2 * mean_r)
        x_lcl = grand_x_bar - (A2 * mean_r)
        r_ucl = mean_r * D4
        r_lcl = mean_r * D3
        
        sigma_within = mean_r / d2
        chart_title = f" X바-R 관리도 (n={n})"
        y1_label, y2_label = "X-bar (평균)", "R (범위)"

    else:
        # I-MR 관리도 처리
        st.sidebar.info(f" **적용된 계수 (I-MR 고정)**\n- E2: {IMR_CONSTANTS['E2']}\n- D3: {IMR_CONSTANTS['D3']}\n- D4: {IMR_CONSTANTS['D4']}\n- d2: {IMR_CONSTANTS['d2']}")
        
        subgroup_labels = df[id_col].astype(str).tolist()
        x_values = df[data_col].values
        
        # 이동 범위(MR) 계산: 첫 번째 값은 NaN으로 처리하여 인덱스 길이 맞춤
        mr_values = np.append([np.nan], np.abs(np.diff(x_values)))
        
        grand_x_bar = np.mean(x_values)
        mean_r = np.nanmean(mr_values) # NaN을 제외한 MR 평균
        
        E2, D3, D4, d2 = IMR_CONSTANTS["E2"], IMR_CONSTANTS["D3"], IMR_CONSTANTS["D4"], IMR_CONSTANTS["d2"]
        
        x_ucl = grand_x_bar + (E2 * mean_r)
        x_lcl = grand_x_bar - (E2 * mean_r)
        r_ucl = mean_r * D4
        r_lcl = mean_r * D3
        
        sigma_within = mean_r / d2
        r_values = mr_values
        chart_title = " I-MR 관리도 (개별 데이터 및 이동범위)"
        y1_label, y2_label = "I (개별값)", "MR (이동범위)"

    # =========================================================================
    # 공정능력(Cpk) 산출 및 대시보드 지표
    # =========================================================================
    
    cpu = (usl - grand_x_bar) / (3 * sigma_within)
    cpl = (grand_x_bar - lsl) / (3 * sigma_within)
    cpk = min(cpu, cpl)
    
    st.subheader(" 주요 품질 분석 지표")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric(label="전체 평균 (Center Line)", value=f"{grand_x_bar:.4f}")
    col2.metric(label=f"평균 산포 ({'MR-bar' if chart_type.startswith('I') else 'R-bar'})", value=f"{mean_r:.4f}")
    col3.metric(label="추정 표준편차 (σ)", value=f"{sigma_within:.4f}")
    
    if cpk >= 1.33:
        col4.metric(label="공정능력지수 (Cpk)", value=f"{cpk:.2f}", delta="우수 (≥1.33)", delta_color="normal")
    elif cpk >= 1.0:
        col4.metric(label="공정능력지수 (Cpk)", value=f"{cpk:.2f}", delta="보통 (1.0~1.33)", delta_color="off")
    else:
        col4.metric(label="공정능력지수 (Cpk)", value=f"{cpk:.2f}", delta="부족 (<1.0)", delta_color="inverse")

    # =========================================================================
    # Plotly 시각화 
    # =========================================================================
    st.markdown("---")
    
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, 
                        subplot_titles=(f"{y1_label} Chart", f"{y2_label} Chart"),
                        vertical_spacing=0.12)

    # 1) 메인 차트 (X-bar 또는 I)
    fig.add_trace(ob.Scatter(x=subgroup_labels, y=x_values, mode='lines+markers', name=y1_label, line=dict(color='blue', width=2)), row=1, col=1)
    if show_ucl: fig.add_hline(y=x_ucl, line_color="red", line_width=1.5, line_dash="dash", annotation_text=f"UCL: {x_ucl:.3f}", annotation_position="top right", row=1, col=1)
    if show_mean: fig.add_hline(y=grand_x_bar, line_color="green", line_width=1.5, annotation_text=f"CL: {grand_x_bar:.3f}", annotation_position="top right", row=1, col=1)
    if show_lcl: fig.add_hline(y=x_lcl, line_color="red", line_width=1.5, line_dash="dash", annotation_text=f"LCL: {x_lcl:.3f}", annotation_position="bottom right", row=1, col=1)
    if show_usl: fig.add_hline(y=usl, line_color="orange", line_width=1.5, line_dash="dot", annotation_text=f"USL: {usl:.3f}", annotation_position="top left", row=1, col=1)
    if show_lsl: fig.add_hline(y=lsl, line_color="orange", line_width=1.5, line_dash="dot", annotation_text=f"LSL: {lsl:.3f}", annotation_position="bottom left", row=1, col=1)

    # 2) 산포 차트 (R 또는 MR)
    fig.add_trace(ob.Scatter(x=subgroup_labels, y=r_values, mode='lines+markers', name=y2_label, line=dict(color='purple', width=2)), row=2, col=1)
    if show_ucl: fig.add_hline(y=r_ucl, line_color="red", line_width=1.5, line_dash="dash", annotation_text=f"UCL: {r_ucl:.3f}", annotation_position="top right", row=2, col=1)
    if show_mean: fig.add_hline(y=mean_r, line_color="green", line_width=1.5, annotation_text=f"CL: {mean_r:.3f}", annotation_position="top right", row=2, col=1)
    if show_lcl: fig.add_hline(y=r_lcl, line_color="red", line_width=1.5, line_dash="dash", annotation_text=f"LCL: {r_lcl:.3f}", annotation_position="bottom right", row=2, col=1)
    
    fig.update_layout(height=650, title_text=chart_title, showlegend=False, hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)

    # =========================================================================
    # 하단: 이상 관리요건 이탈 알림창 (Expander로 숨김)
    # =========================================================================
    x_out_ucl = np.where(x_values > x_ucl)[0]
    x_out_lcl = np.where(x_values < x_lcl)[0]
    
    # MR의 경우 np.nan 값이 포함될 수 있으므로 분기 처리 및 경고 방지
    r_out_ucl = np.where((r_values > r_ucl) & pd.notna(r_values))[0]
    r_out_lcl = np.where((r_values < r_lcl) & pd.notna(r_values))[0]
    
    has_violation = (len(x_out_ucl) > 0 or len(x_out_lcl) > 0 or len(r_out_ucl) > 0 or len(r_out_lcl) > 0)

    # 차트 밑으로 배치 + 접기/펴기 적용
    with st.expander(f" 관리한계선(Control Limit) 이탈 현황 상세보기 {'(이탈 없음 ✅)' if not has_violation else '(이탈 발생 ❌)'}", expanded=has_violation):
        if not has_violation:
            st.success("현재 모든 그룹/데이터가 관리한계선(UCL-LCL) 내부에서 안정적으로 관리되고 있습니다.")
        else:
            for idx in x_out_ucl:
                st.error(f" **[{y1_label} 이탈]** 구분 '{subgroup_labels[idx]}'의 값이 상한선(UCL) 초과! (값: {x_values[idx]:.4f} > UCL: {x_ucl:.4f})")
            for idx in x_out_lcl:
                st.error(f" **[{y1_label} 이탈]** 구분 '{subgroup_labels[idx]}'의 값이 하한선(LCL) 미달! (값: {x_values[idx]:.4f} < LCL: {x_lcl:.4f})")
            for idx in r_out_ucl:
                st.warning(f" **[{y2_label} 이탈]** 구분 '{subgroup_labels[idx]}'의 산포가 상한선(UCL) 초과! (값: {r_values[idx]:.4f} > UCL: {r_ucl:.4f})")
            if r_lcl > 0:
                for idx in r_out_lcl:
                    st.warning(f" **[{y2_label} 이탈]** 구분 '{subgroup_labels[idx]}'의 산포가 하한선(LCL) 미달! (값: {r_values[idx]:.4f} < LCL: {r_lcl:.4f})")

else:
    st.info(" 왼쪽 사이드바에서 분석할 엑셀 파일(.xlsx)을 업로드해 주세요.")