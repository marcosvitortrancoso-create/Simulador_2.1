
"""Interface do simulador independente da unidade M1.
A corrente 5 é informada manualmente; C1 não é simulado neste aplicativo.
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modelo_m1 import (
    GAS_PADRAO, Y_AR, descrever_corrente5, m1_acidificar,
    recuperacao_reservatorio, recuperacao_gas_finito, verificar_conservacao
)
from quimica_carbonato import alfas_de_pH, capacidade_tamponante, especiar, pK_T

st.set_page_config(
    page_title="M1 | Acidificação e recuperação de CO₂",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .block-container {padding-top: 1.6rem; padding-bottom: 2.5rem; max-width: 1450px;}
    [data-testid="stMetric"] {
        background: #f6f8fa; border: 1px solid #e4e8ed;
        padding: 13px 15px; border-radius: 10px;
    }
    .process {
        background: #f5f8fb; border: 1px solid #dce4ec;
        padding: 13px 16px; border-radius: 10px; text-align: center;
        min-height: 78px;
    }
    .process strong {font-size: 1.05rem;}
    .muted {color: #657386; font-size: .9rem;}
    div[data-testid="stDataFrame"] {border: 1px solid #e7ebef; border-radius: 8px;}
</style>
""", unsafe_allow_html=True)

st.title("Unidade M1 — acidificação da corrente líquida")
st.caption(
    "Simulador independente de M1. Informe as propriedades da corrente 5, "
    "proveniente de C1; a unidade C1 não é calculada neste aplicativo."
)

# ----------------------------- ENTRADAS ------------------------------------
with st.sidebar:
    st.header("Dados de entrada")
    st.caption("Defina as condições da corrente 5 e da operação de M1.")

    with st.expander("1. Corrente 5 — alimentação de M1", expanded=True):
        pH5_in = st.number_input("pH informado da corrente 5", 0.0, 14.0, 10.0, 0.1)
        CT5 = st.number_input("Carbono inorgânico total, CT₅ (mol/m³)", 0.0, value=100.0, step=5.0)
        Q5_Lh = st.number_input("Vazão volumétrica, Q₅ (L/h)", 0.001, value=280.0, step=10.0)
        usar_na = st.checkbox("Informar [Na⁺] da corrente 5", value=False)
        Na5_input = None
        if usar_na:
            Na5_input = st.number_input("[Na⁺]₅ (mol/L)", 0.0, value=0.1, step=0.01, format="%.5f")
            st.caption("Com Na⁺ informado, o pH da corrente será recalculado pelo balanço de carga.")
        else:
            st.caption("Sem Na⁺ informado, ele é inferido a partir de pH₅, CT₅ e eletroneutralidade.")

    with st.expander("2. Acidificação — corrente 6", expanded=True):
        T_C = st.number_input("Temperatura (°C)", 0.0, 60.0, 25.0, 1.0)
        alvo = st.slider("Meta mínima de α₀ na corrente 7", 0.90, 0.999, 0.99, 0.001, format="%.3f")
        c_HCl = st.number_input("Concentração da solução de HCl (mol/L)", 0.001, 12.0, 1.0, 0.1)
        atividade = st.toggle("Considerar coeficientes de atividade (Davies)", value=False)
        if atividade:
            st.caption("Davies é uma aproximação; use cautela para força iônica acima de ~0,5 mol/L.")

    with st.expander("3. Contato líquido–gás", expanded=True):
        gas_nome = st.selectbox("Composição do gás", list(GAS_PADRAO) + ["Personalizado"])
        y_gas = st.number_input("Fração molar de CO₂ no gás", 0.0, 1.0,
                                float(GAS_PADRAO["Ar atmosférico (420 ppm)"]), 0.001,
                                format="%.6f") if gas_nome == "Personalizado" else GAS_PADRAO[gas_nome]
        P_atm = st.number_input("Pressão total (atm)", 0.001, 100.0, 1.0, 0.1)
        tipo_gas = st.radio("Modelo de fase gasosa", ["Reservatório infinito", "Vazão de gás finita"])
        G_gas = None
        if tipo_gas == "Vazão de gás finita":
            G_gas = st.number_input("Vazão molar de gás (mmol/s)", 0.000001, value=1.0, step=0.1) * 1e-3


# Streamlit recalcula ao mudar os widgets; botão é uma indicação visual de ação.
Q5_m3s = Q5_Lh / 3.6e6

try:
    # A função retorna a estimativa de Na+ baseada em pH e CT. Se o usuário
    # informar Na+, esse valor prevalece e a especiação real é recalculada.
    s5_estimativa = descrever_corrente5(pH5_in, CT5, Q5_m3s, T_C, atividade, None)
    Na5 = float(Na5_input) if Na5_input is not None else float(s5_estimativa["Na_molL"])
    s5 = especiar(Na5, 0.0, CT5 / 1000.0, T_C, atividade)
    m1 = m1_acidificar(
        pH5_in, CT5, Q5_m3s, alvo, c_HCl, T_C, atividade,
        na5_molL=Na5
    )
    if tipo_gas == "Reservatório infinito":
        rec = recuperacao_reservatorio(m1, y_gas, P_atm, T_C, atividade)
    else:
        rec = recuperacao_gas_finito(m1, G_gas, y_gas, P_atm, T_C, atividade)
    conserv = verificar_conservacao(m1, rec if tipo_gas == "Vazão de gás finita" else None)
except Exception as exc:
    st.error(f"Não foi possível calcular este cenário: {exc}")
    st.stop()

pH5_calc = float(s5["pH"])
erro_ph = abs(pH5_calc - pH5_in)
if Na5_input is not None and erro_ph > 0.05:
    st.warning(
        f"Incompatibilidade entre os dados informados: o pH calculado a partir de CT₅ e [Na⁺]₅ "
        f"é {pH5_calc:.3f}, diferente do pH digitado ({pH5_in:.3f}). "
        "O modelo utiliza [Na⁺]₅ informado e o pH recalculado por eletroneutralidade."
    )
if Na5 < 0:
    st.error("A combinação de pH₅ e CT₅ implica [Na⁺] negativa. Revise os dados de entrada.")
    st.stop()
if m1["ja_acido"]:
    st.info("A corrente 5 já atende à meta de α₀. A demanda calculada de HCl é zero.")
if atividade and m1["forca_ionica_M"] > 0.5:
    st.warning("A força iônica ultrapassa a faixa usual de aplicação da equação de Davies.")
if not atividade and m1["forca_ionica_M"] > 0.05:
    st.warning("A solução pode apresentar não idealidade relevante; compare com o modelo com atividade.")

# ----------------------------- FLUXOGRAMA ----------------------------------
st.markdown("### Fluxo de processo")
a, b, c, d, e = st.columns([1.2, .25, 1.2, .25, 1.2])
with a:
    st.markdown(f"""<div class="process"><strong>Corrente 5</strong><br>
    <span class="muted">Entrada manual de C1</span><br>Q₅ = {Q5_Lh:.3g} L/h · pH = {pH5_calc:.3f}</div>""", unsafe_allow_html=True)
with b:
    st.markdown("<div style='text-align:center;padding-top:25px;font-size:1.5rem'>→</div>", unsafe_allow_html=True)
with c:
    st.markdown(f"""<div class="process"><strong>M1 — tanque</strong><br>
    <span class="muted">Mistura + acidificação</span><br>HCl = {m1['nHCl_mol_s']:.3g} mol/s</div>""", unsafe_allow_html=True)
with d:
    st.markdown("<div style='text-align:center;padding-top:25px;font-size:1.5rem'>→</div>", unsafe_allow_html=True)
with e:
    st.markdown(f"""<div class="process"><strong>Corrente 7</strong><br>
    <span class="muted">Saída calculada de M1</span><br>Q₇ = {m1['Q7_L_h']:.3g} L/h · pH = {m1['pH7']:.3f}</div>""", unsafe_allow_html=True)
st.caption("A corrente 6 (HCl) alimenta M1 lateralmente; a corrente 7 segue para a etapa de recuperação de CO₂.")

tab1, tab2, tab3, tab4 = st.tabs([
    "Visão geral", "Correntes e especiação", "Recuperação de CO₂", "Balanços e hipóteses"
])

def tabela_especies(estado, CT_molm3, Q_Lh, nome):
    """Tabela de concentração e vazão molar das espécies carbonatadas."""
    Q_m3s = Q_Lh / 3.6e6
    alfas = [estado["a0"], estado["a1"], estado["a2"]]
    nomes = ["H₂CO₃* (CO₂(aq) + H₂CO₃)", "HCO₃⁻", "CO₃²⁻"]
    conc = [CT_molm3 * x for x in alfas]
    return pd.DataFrame({
        "Espécie": nomes,
        "Fração do CT (%)": [100*x for x in alfas],
        "Concentração (mol/m³)": conc,
        "Vazão molar (mol/s)": [x * Q_m3s for x in conc],
    })

with tab1:
    st.subheader("Indicadores principais")
    x1, x2, x3, x4 = st.columns(4)
    x1.metric("pH da corrente 5", f"{pH5_calc:.3f}", help="pH recalculado quando [Na⁺] é informada.")
    x2.metric("pH da corrente 7", f"{m1['pH7']:.3f}")
    x3.metric("HCl requerido", f"{m1['nHCl_mol_s']:.4g} mol/s")
    x4.metric("Recuperação de equilíbrio", f"{rec['recuperacao_pct']:.2f}%")
    x1, x2, x3, x4 = st.columns(4)
    x1.metric("Vazão Q₅", f"{Q5_Lh:.4g} L/h")
    x2.metric("Vazão Q₆ (solução HCl)", f"{m1['Q6_L_h']:.4g} L/h")
    x3.metric("Vazão Q₇", f"{m1['Q7_L_h']:.4g} L/h")
    x4.metric("Diluição por Q₆/Q₅", f"{m1['diluicao_pct']:.3f}%")
    st.subheader("Corrente 6 — solução de HCl")
    z1, z2, z3 = st.columns(3)
    z1.metric("Concentração", f"{c_HCl:.4g} mol/L")
    z2.metric("Vazão volumétrica", f"{m1['Q6_L_h']:.5g} L/h")
    z3.metric("Vazão mássica de HCl puro", f"{m1['mHCl_kg_h']:.5g} kg/h")
    st.subheader("Especificação de acidificação")
    st.write(
        f"A meta definida é α₀ ≥ **{alvo:.3%}**. Na solução calculada, "
        f"α₀₇ = **{m1['alfa0_7']:.3%}** e pH₇ = **{m1['pH7']:.4f}**."
    )
    st.caption("O cálculo determina a menor quantidade de HCl que satisfaz a meta de α₀, considerando a diluição causada pela corrente 6.")

with tab2:
    st.subheader("Comparação entre corrente 5 e corrente 7")
    st.markdown("As concentrações são expressas em mol/m³ e as vazões molares em mol/s.")
    # Estado 7 reconstruído a partir das frações e CT fornecidos pelo modelo.
    estado7 = {"a0": m1["alfa0_7"], "a1": m1["alfa1_7"], "a2": m1["alfa2_7"]}
    t5 = tabela_especies(s5, CT5, Q5_Lh, "5")
    t7 = tabela_especies(estado7, m1["CT7_molm3"], m1["Q7_L_h"], "7")
    l, r = st.columns(2)
    with l:
        st.markdown("**Corrente 5 — alimentação**")
        st.metric("pH₅", f"{pH5_calc:.4f}")
        st.dataframe(t5, hide_index=True, use_container_width=True)
        st.caption(f"CT₅ = {CT5:.5g} mol/m³ · [Na⁺]₅ = {Na5:.5g} mol/L")
    with r:
        st.markdown("**Corrente 7 — saída de M1**")
        st.metric("pH₇", f"{m1['pH7']:.4f}")
        st.dataframe(t7, hide_index=True, use_container_width=True)
        st.caption(f"CT₇ = {m1['CT7_molm3']:.5g} mol/m³ · [Na⁺]₇ = {m1['Na7_molL']:.5g} mol/L · [Cl⁻]₇ = {m1['Cl7_molL']:.5g} mol/L")
    st.subheader("Resumo das correntes")
    resumo = pd.DataFrame([
        {"Corrente": "5 — alimentação", "Descrição": "Efluente informado de C1", "Vazão (L/h)": Q5_Lh, "pH": pH5_calc, "CT (mol/m³)": CT5},
        {"Corrente": "6 — ácido", "Descrição": "Solução de HCl", "Vazão (L/h)": m1["Q6_L_h"], "pH": np.nan, "CT (mol/m³)": 0.0},
        {"Corrente": "7 — saída", "Descrição": "Mistura após acidificação", "Vazão (L/h)": m1["Q7_L_h"], "pH": m1["pH7"], "CT (mol/m³)": m1["CT7_molm3"]},
    ])
    st.dataframe(resumo, hide_index=True, use_container_width=True)
    st.download_button("Baixar tabela das correntes (CSV)",
                       pd.concat([t5.assign(Corrente="5"), t7.assign(Corrente="7")]).to_csv(index=False).encode("utf-8-sig"),
                       "especiacao_correntes_M1.csv", "text/csv")

with tab3:
    st.subheader("Equilíbrio líquido–gás")
    q1, q2, q3 = st.columns(3)
    q1.metric("CO₂ potencialmente liberável", f"{rec['liberavel_mol_s']:.5g} mol/s")
    q2.metric("CO₂ remanescente no líquido", f"{rec['remanescente_mol_s']:.5g} mol/s")
    q3.metric("pH após equilíbrio", f"{rec['pH_eq']:.4f}" if np.isfinite(rec["pH_eq"]) else "—")
    if tipo_gas == "Reservatório infinito":
        st.write(
            f"Pressão parcial imposta de CO₂: **{y_gas*P_atm:.5g} atm**. "
            f"Pressão parcial de equilíbrio inicial calculada: **{rec['P_eq_atm']:.5g} atm**."
        )
        st.caption("O reservatório infinito mantém a composição do gás constante durante o equilíbrio.")
    else:
        q4, q5 = st.columns(2)
        q4.metric("Fração molar de CO₂ no gás de saída", f"{rec['y_gas_saida']:.5g}")
        q5.metric("Vazão molar total do gás de saída", f"{rec['G_gas_saida_mol_s']:.5g} mol/s")
        st.caption("Modelo ideal de um estágio, com balanço de carbono nas fases líquida e gasosa.")
    st.warning(
        "A recuperação calculada é um limite termodinâmico de equilíbrio. "
        "Não representa diretamente a recuperação real de um tanque: faltam cinética, "
        "transferência de massa, área interfacial, agitação e tempo de residência."
    )

    st.subheader("Distribuição das espécies em função do pH")
    pk1, pk2, pkw = pK_T(T_C)
    ph_grid = np.linspace(0, 14, 400)
    I_ref = m1["forca_ionica_M"] if atividade else 0.0
    a0, a1, a2 = alfas_de_pH(ph_grid, T_C, I_ref, atividade)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ph_grid, y=a0, name="H₂CO₃*"))
    fig.add_trace(go.Scatter(x=ph_grid, y=a1, name="HCO₃⁻"))
    fig.add_trace(go.Scatter(x=ph_grid, y=a2, name="CO₃²⁻"))
    fig.add_vline(x=pH5_calc, line_dash="dot", annotation_text=f"pH₅ = {pH5_calc:.2f}")
    fig.add_vline(x=m1["pH7"], line_dash="dash", annotation_text=f"pH₇ = {m1['pH7']:.2f}")
    fig.add_hline(y=alvo, line_dash="dash", annotation_text=f"Meta α₀ = {alvo:.3f}")
    fig.update_layout(height=420, xaxis_title="pH", yaxis_title="Fração do carbono inorgânico total",
                      yaxis_range=[0, 1], legend_title="Espécie")
    st.plotly_chart(fig, use_container_width=True)
    st.caption(f"Constantes usadas: pK₁ = {pk1:.3f}; pK₂ = {pk2:.3f}; pKᵥ = {pkw:.3f}.")
    beta = capacidade_tamponante(ph_grid, CT5/1000.0, T_C, I_ref, atividade) * 1000.0
    fb = go.Figure(go.Scatter(x=ph_grid, y=beta, name="Capacidade tamponante"))
    fb.add_vline(x=pH5_calc, line_dash="dot", annotation_text="pH₅")
    fb.add_vline(x=m1["pH7"], line_dash="dash", annotation_text="pH₇")
    fb.update_layout(height=330, xaxis_title="pH", yaxis_title="β (mol/m³ por unidade de pH)", yaxis_type="log")
    st.plotly_chart(fb, use_container_width=True)

with tab4:
    st.subheader("Verificação dos balanços")
    cons_df = pd.DataFrame([{"Verificação": k, "Resíduo": v} for k, v in conserv.items()])
    st.dataframe(cons_df, hide_index=True, use_container_width=True)
    st.caption("Resíduos próximos de zero indicam fechamento numérico dos balanços implementados.")
    st.subheader("Hipóteses adotadas no modelo")
    st.markdown("""
- A corrente 5 é informada pelo usuário; C1 não é simulada.
- M1 é tratado como misturador fechado e isotérmico, com volumes aditivos.
- As reações ácido–base são consideradas em equilíbrio instantâneo.
- Os íons fortes considerados são Na⁺ e Cl⁻; outros sais e íons da corrente 5 não estão incluídos.
- O sistema carbonato é representado por H₂CO₃*/HCO₃⁻/CO₃²⁻.
- A lei de Henry é aplicada ao CO₂ molecular dissolvido, conforme a implementação do módulo químico.
- A opção Davies é aproximada e deve ser usada dentro de sua faixa de validade.
- A recuperação calculada é termodinâmica; não inclui transferência de massa nem desempenho real do equipamento.
    """)
    st.subheader("Observações para uso acadêmico")
    st.info(
        "As correlações de temperatura e as constantes de equilíbrio estão documentadas em "
        "`quimica_carbonato.py`. O próprio módulo recomenda conferir os coeficientes e as fontes "
        "bibliográficas antes de publicação ou uso como dado validado."
    )

st.divider()
st.markdown(
    '<p class="muted">Modelo de equilíbrio e balanços para a unidade M1 · '
    'Resultados dependem das hipóteses e dos dados informados.</p>',
    unsafe_allow_html=True
)
