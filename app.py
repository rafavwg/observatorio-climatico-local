import altair as alt
import duckdb
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Observatório Climático Local — Curitiba (PR)",
    page_icon="🌤️",
    layout="wide",
)

@st.cache_data
def carregar_dados():
    con = duckdb.connect("dados/observatorio.duckdb", read_only=True)
    df = con.execute("SELECT * FROM clima_diario ORDER BY data_registro").df()
    con.close()
    df["data_registro"] = pd.to_datetime(df["data_registro"])
    df["amplitude_c"] = (df["temp_max_c"] - df["temp_min_c"]).round(1)

    def classificar(row):
        if row["flag_qualidade"] != "OK" or pd.isna(row["precipitacao_mm"]) or pd.isna(row["temp_min_c"]) or pd.isna(row["temp_max_c"]):
            return "Indeterminado"
        if row["precipitacao_mm"] >= 15.0:
            return "Crítico: Chuva forte (>= 15 mm)"
        if row["amplitude_c"] >= 12.0:
            return "Crítico: Amplitude brusca (>= 12 °C)"
        if row["temp_max_c"] >= 30.0:
            return "Crítico: Calor intenso (>= 30 °C)"
        return "Regular"

    df["status_contingencia"] = df.apply(classificar, axis=1)
    return df

df = carregar_dados()

# --- SIDEBAR: FILTROS E METADADOS ---
st.sidebar.header("Filtros & Contexto")
st.sidebar.text_input("Localidade Monitorada", value="Curitiba - PR (Centro)", disabled=True)

data_min = df["data_registro"].min().date()
data_max = df["data_registro"].max().date()
intervalo = st.sidebar.date_input(
    "Intervalo de Datas",
    value=(data_min, data_max),
    min_value=data_min,
    max_value=data_max,
)

apenas_criticos = st.sidebar.checkbox("Exibir apenas dias críticos / indeterminados", value=False)

st.sidebar.markdown("---")
st.sidebar.subheader("Fonte & Unidades")
st.sidebar.markdown(
    "- **API:** Open-Meteo Historical\n"
    "- **Coords solicitadas:** `-25.4284, -49.2733`\n"
    "- **Coords grade API:** `-25.4130, -49.2416`\n"
    "- **Fuso horário:** `America/Sao_Paulo`\n"
    "- **Unidades:** Temperatura (`°C`), Chuva (`mm`)\n"
    "- **Público-alvo:** Feirantes e organizadores de eventos ao ar livre (ex.: Feira do Largo da Ordem)"
)

if isinstance(intervalo, tuple) and len(intervalo) == 2:
    df_filt = df[(df["data_registro"].dt.date >= intervalo[0]) & (df["data_registro"].dt.date <= intervalo[1])].copy()
else:
    df_filt = df.copy()

if apenas_criticos:
    df_tabela = df_filt[df_filt["status_contingencia"] != "Regular"].copy()
else:
    df_tabela = df_filt.copy()

# --- CABEÇALHO PRINCIPAL ---
st.title("🌤️ Observatório Climático Local — Curitiba (PR)")
st.caption(
    "Recorte histórico: 01/10/2026 a 30/10/2026 (30 dias)  •  "
    "Apoio logístico para feiras comunitárias e eventos ao ar livre na Região Central de Curitiba"
)

# --- 3 INDICADORES (KPIs) ---
df_ok = df_filt[df_filt["flag_qualidade"] == "OK"]
chuva_total = df_ok["precipitacao_mm"].sum()
dias_chuvosos = int((df_ok["precipitacao_mm"] >= 1.0).sum())
pct_chuvosos = (100.0 * dias_chuvosos / len(df_ok)) if len(df_ok) > 0 else 0.0

amp_media = df_ok["amplitude_c"].mean()
amp_max = df_ok["amplitude_c"].max()
temp_min_abs = df_ok["temp_min_c"].min()
temp_max_abs = df_ok["temp_max_c"].max()

n_crit = int((df_filt["status_contingencia"].str.startswith("Crítico")).sum())
n_reg = int((df_filt["status_contingencia"] == "Regular").sum())
n_ind = int((df_filt["status_contingencia"] == "Indeterminado").sum())
pct_crit = (100.0 * n_crit / len(df_filt)) if len(df_filt) > 0 else 0.0

d_chuva = int((df_ok["precipitacao_mm"] >= 15.0).sum())
d_amp = int((df_ok["amplitude_c"] >= 12.0).sum())
d_calor = int((df_ok["temp_max_c"] >= 30.0).sum())

c1, c2, c3 = st.columns(3)
with c1:
    st.metric(
        label="KPI 1: Pluviosidade & Dias Chuvosos",
        value=f"{chuva_total:.1f} mm ({dias_chuvosos} dias)",
        delta=f"{pct_chuvosos:.1f}% dias ≥ 1,0 mm • Média {df_ok['precipitacao_mm'].mean():.2f} mm/dia",
        delta_color="off",
    )
with c2:
    st.metric(
        label="KPI 2: Amplitude Térmica Diária",
        value=f"Méd {amp_media:.2f} °C | Máx {amp_max:.1f} °C",
        delta=f"Extremos do mês: {temp_min_abs:.1f} °C a {temp_max_abs:.1f} °C",
        delta_color="off",
    )
with c3:
    st.metric(
        label="KPI 3: Dias Críticos (3 Estados)",
        value=f"{n_crit} Críticos ({pct_crit:.1f}%)",
        delta=f"Reg: {n_reg} | Indet: {n_ind} • Disparos: {d_chuva} chuva, {d_amp} amp, {d_calor} calor",
        delta_color="off",
    )

st.markdown("---")

# --- 2 GRÁFICOS LADO A LADO ---
g1, g2 = st.columns(2)

with g1:
    st.subheader("Gráfico 1: Precipitação Diária Acumulada (mm)")
    df_plot = df_filt.copy()
    df_plot["data_str"] = df_plot["data_registro"].dt.strftime("%d/%m")
    df_plot["categoria_chuva"] = df_plot["precipitacao_mm"].apply(
        lambda v: "Chuva forte (>= 15 mm)" if v >= 15.0 else "Demais dias (< 15 mm)"
    )
    bars = (
        alt.Chart(df_plot)
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            x=alt.X("data_str:N", title="Data (Outubro/2026)", sort=None),
            y=alt.Y("precipitacao_mm:Q", title="Precipitação (mm)"),
            color=alt.Color(
                "categoria_chuva:N",
                scale=alt.Scale(
                    domain=["Chuva forte (>= 15 mm)", "Demais dias (< 15 mm)"],
                    range=["#DC2626", "#0284C7"],
                ),
                legend=alt.Legend(orient="top", title=None),
            ),
            tooltip=["data_str", "precipitacao_mm", "status_contingencia"],
        )
        .properties(height=280)
    )
    rule = alt.Chart(pd.DataFrame({"y": [15.0]})).mark_rule(color="#DC2626", strokeDash=[5, 5]).encode(y="y:Q")
    st.altair_chart(bars + rule, use_container_width=True)

with g2:
    st.subheader("Gráfico 2: Temperaturas Mínima e Máxima (°C)")
    df_temp = df_filt[["data_registro", "temp_min_c", "temp_max_c"]].copy()
    df_temp["data_str"] = df_temp["data_registro"].dt.strftime("%d/%m")
    df_melt = df_temp.melt(
        id_vars=["data_registro", "data_str"],
        value_vars=["temp_max_c", "temp_min_c"],
        var_name="Série",
        value_name="Temperatura (°C)",
    )
    df_melt["Série"] = df_melt["Série"].map({"temp_max_c": "Máxima (°C)", "temp_min_c": "Mínima (°C)"})
    lines = (
        alt.Chart(df_melt)
        .mark_line(point=True, strokeWidth=2.5)
        .encode(
            x=alt.X("data_str:N", title="Data (Outubro/2026)", sort=None),
            y=alt.Y("Temperatura (°C):Q", title="Temperatura (°C)", scale=alt.Scale(zero=False)),
            color=alt.Color(
                "Série:N",
                scale=alt.Scale(domain=["Máxima (°C)", "Mínima (°C)"], range=["#EA580C", "#2563EB"]),
                legend=alt.Legend(orient="top", title=None),
            ),
            tooltip=["data_str", "Série", "Temperatura (°C)"],
        )
        .properties(height=280)
    )
    st.altair_chart(lines, use_container_width=True)

# --- TABELA DE REGISTROS ---
st.subheader("Tabela de Consulta dos Registros Diários (clima_diario)")
df_show = df_tabela[[
    "data_registro", "localidade", "temp_min_c", "temp_max_c",
    "amplitude_c", "precipitacao_mm", "flag_qualidade", "status_contingencia"
]].copy()
df_show["data_registro"] = df_show["data_registro"].dt.strftime("%Y-%m-%d")
st.dataframe(df_show, use_container_width=True, hide_index=True, height=220)

# --- LIMITAÇÕES E CONTEXTO SIMEPAR ---
st.info(
    "**Nota Metodológica, Contexto Histórico (Simepar) e Limitações:** "
    "Outubro de 2026 foi o outubro mais chuvoso da série histórica do Simepar em Curitiba, com alerta vermelho da Defesa Civil. "
    "No dia crítico 24/10/2026, a reanálise em grade espacial da Open-Meteo registrou **50,5 mm**, enquanto a estação física pontual "
    "do Simepar mediu **96,8 mm** — evidenciando que modelos em grade suavizam picos extremos locais. Os dados aqui apresentados "
    "retratam o comportamento histórico passado para planejamento preventivo e não substituem boletins oficiais de previsão do tempo."
)
