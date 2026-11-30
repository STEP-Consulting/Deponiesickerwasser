
# -*- coding: utf-8 -*-
"""
Streamlit-Oberfläche: Deponiesickerwasser-Simulation (NF, FCDI, ADS).
Rechenkern: deponie_simulation.py
"""

import hmac
import os
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import simulation as sim

st.set_page_config(
    page_title="Deponiesickerwasser-Simulation: NF, FCDI & ADS",
    page_icon="♻️",
    layout="wide",
)


def hole_passwort():
    try:
        return st.secrets["password"]
    except Exception:
        return os.environ.get("APP_PASSWORD")


def check_password():
    if st.session_state.get("password_correct", False):
        return True
    soll = hole_passwort()
    if not soll:
        return True
    st.subheader("🔒 Passwortgeschützter Bereich")
    pwd = st.text_input("Passwort eingeben:", type="password")
    if st.button("Anmelden"):
        if hmac.compare_digest(pwd.encode("utf-8"), str(soll).encode("utf-8")):
            st.session_state["password_correct"] = True
            st.rerun()
        else:
            st.error("Falsches Passwort!")
    return False


if not check_password():
    st.stop()


def fmt_de(wert, stellen=1):
    if wert is None or (isinstance(wert, float) and not np.isfinite(wert)):
        return "–"
    text = f"{wert:,.{stellen}f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


st.title("♻️ Behandlung von Deponiesickerwasser: NF, FCDI & Adsorption")

with st.expander("💡 Bedienung & Modellübersicht", expanded=False):
    st.markdown("""
    Übertragenes Simulationsmodell für Deponiesickerwasser auf Basis deiner Excel-Auswertungen
    (**NF**, **FCDI**, **ADS / Freundlich-Isothermen** sowie kombinierte Konzepte).
    - **Zielwerte:** PFAS-20 ≤ 1.000 ng/L, PFOA/PFOS (PFAS-4) ≤ 300 ng/L, CSB ≤ 300 mg/L.
    - **Registerkarten:** *Einzelkonzept* zeigt Zielwerte, Stoffbilanz, Freundlich-Tabelle und Diagramme;
      *Konzeptvergleich* stellt alle fünf Konzepte nebeneinander.
    """)

from html import escape
import streamlit.components.v1 as components

# =========================================================
# PROZESSFLIEßBILD (SVG, schwarz-weiß, dynamisch je Konzept)
# =========================================================

st.subheader("🗺️ Anlagen-Prozessfließbild")


def build_deponie_svg(konzept, kenn):
    parts = []

    def text(x, y, label, cls="label", anchor="middle"):
        return f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{escape(label)}</text>'

    def line(points, arrow=False, cls="pipe"):
        coords = " ".join(f"{x},{y}" for x, y in points)
        marker = ' marker-end="url(#arrow)"' if arrow else ""
        return f'<polyline points="{coords}" class="{cls}"{marker}/>'

    def box(x, y, w, h, label, sub=None):
        sub_html = (
            f'<text x="{x + w / 2}" y="{y + h / 2 + 18}" class="subtitle" text-anchor="middle">{escape(sub)}</text>'
            if sub else ""
        )
        y_main = y + h / 2 + (1 if sub else 5)
        return f"""
        <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5"/>
        <text x="{x + w / 2}" y="{y_main}" class="box-label" text-anchor="middle">{escape(label)}</text>
        {sub_html}
        """

    def junction(x, y):
        return f'<circle cx="{x}" cy="{y}" r="3.5" class="junction"/>'

    parts.append("""
    <svg xmlns="http://www.w3.org/2000/svg" width="100%" viewBox="0 0 1280 310" preserveAspectRatio="xMidYMid meet" role="img">
      <defs>
        <marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto" markerUnits="userSpaceOnUse">
          <path d="M0,0 L8,4 L0,8 Z" class="arrowhead"/>
        </marker>
      </defs>
      <style>
        text { font-family: Arial, sans-serif; font-size: 13px; fill: #000; }
        .subtitle { font-size: 11px; fill: #444; }
        .box-label { font-size: 14px; font-weight: bold; }
        .label { font-size: 11px; fill: #222; }
        .pipe { fill: none; stroke: #000; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
        .arrowhead { fill: #000; stroke: none; }
        rect { fill: #fff; stroke: #000; stroke-width: 1.8; }
        .junction { fill: #000; stroke: none; }
      </style>
    """)

    q_feed = kenn["q_feed"]
    q_prod = kenn["q_prod"]

    # Zulauf links
    parts.append(text(15, 92, "Deponie-", anchor="start"))
    parts.append(text(15, 109, "sickerwasser", anchor="start"))
    parts.append(text(15, 127, f"Q = {q_feed:.1f} m³/h", "label", "start"))

    if konzept == "ads":
        parts.append(text(435, 22, "Direkte Adsorption (GAK / AK)", "subtitle"))
        parts.append(line([(115, 105), (360, 105)], arrow=True))
        parts.append(box(360, 70, 150, 70, "ADS / GAK", f"Q = {kenn['q_ads']:.1f} m³/h"))
        parts.append(line([(510, 105), (790, 105)], arrow=True))
        parts.append(text(805, 98, "Behandeltes", anchor="start"))
        parts.append(text(805, 115, "Wasser", anchor="start"))
        parts.append(text(805, 132, f"Q = {q_prod:.1f} m³/h", "label", "start"))

    elif konzept == "fcdi_ads":
        parts.append(text(385, 22, "FCDI", "subtitle"))
        parts.append(text(715, 22, "Konzentrat-ADS", "subtitle"))
        parts.append(line([(115, 105), (310, 105)], arrow=True))
        parts.append(box(310, 70, 150, 70, "FCDI"))

        # Diluat oben rechts zum Mischpunkt
        parts.append(line([(460, 90), (860, 90)], arrow=False))
        parts.append(text(620, 81, f"Diluat ({kenn['q_fcdi_dil']:.1f} m³/h)", "label"))

        # Konzentrat unten in ADS
        parts.append(line([(460, 125), (535, 125), (535, 210), (640, 210)], arrow=True))
        parts.append(text(545, 200, f"Konz. ({kenn['q_fcdi_konz']:.1f} m³/h)", "label", "start"))
        parts.append(box(640, 175, 150, 70, "ADS / GAK", f"Q = {kenn['q_ads']:.1f} m³/h"))
        parts.append(line([(790, 210), (860, 210), (860, 90)], arrow=True))
        parts.append(junction(860, 90))

        # Gesamtprodukt
        parts.append(line([(860, 90), (940, 90)], arrow=True))
        parts.append(text(955, 84, "Gesamtprodukt", anchor="start"))
        parts.append(text(955, 102, f"Q = {q_prod:.1f} m³/h", "label", "start"))

    elif konzept == "nf_ads":
        parts.append(text(385, 22, "Nanofiltration", "subtitle"))
        parts.append(text(715, 162, "Konzentrat-ADS", "subtitle"))
        parts.append(line([(115, 105), (310, 105)], arrow=True))
        parts.append(box(310, 70, 150, 70, "NF", "Modul B"))

        # Permeat oben
        parts.append(line([(460, 90), (860, 90)], arrow=False))
        parts.append(text(620, 81, f"Permeat ({kenn['q_nf_perm']:.1f} m³/h)", "label"))

        # Konzentrat unten in ADS
        parts.append(line([(460, 125), (535, 125), (535, 210), (640, 210)], arrow=True))
        parts.append(text(545, 200, f"Konz. ({kenn['q_fcdi_konz'] if kenn['q_fcdi_konz']>0 else (q_feed - kenn['q_nf_perm']):.1f} m³/h)", "label", "start"))
        parts.append(box(640, 175, 150, 70, "ADS / GAK", f"Q = {kenn['q_ads']:.1f} m³/h"))
        parts.append(line([(790, 210), (860, 210), (860, 90)], arrow=True))
        parts.append(junction(860, 90))

        # Gesamtprodukt
        parts.append(line([(860, 90), (940, 90)], arrow=True))
        parts.append(text(955, 84, "Gesamtprodukt", anchor="start"))
        parts.append(text(955, 102, f"Q = {q_prod:.1f} m³/h", "label", "start"))

    elif konzept == "nf_fcdi":
        parts.append(text(325, 22, "Nanofiltration", "subtitle"))
        parts.append(text(625, 162, "FCDI (Konz.-Aufarbeitung)", "subtitle"))
        parts.append(line([(115, 105), (250, 105)], arrow=True))
        parts.append(box(250, 70, 150, 70, "NF", "Modul B"))

        # NF Permeat oben
        parts.append(line([(400, 90), (850, 90)], arrow=False))
        parts.append(text(590, 81, f"NF-Permeat ({kenn['q_nf_perm']:.1f} m³/h)", "label"))

        # NF Konzentrat in FCDI
        parts.append(line([(400, 125), (465, 125), (465, 210), (550, 210)], arrow=True))
        parts.append(box(550, 175, 150, 70, "FCDI"))

        # FCDI Diluat zurück zum Mischpunkt
        parts.append(line([(700, 200), (850, 200), (850, 90)], arrow=True))
        parts.append(junction(850, 90))
        parts.append(text(775, 191, f"Diluat ({kenn['q_fcdi_dil']:.1f} m³/h)", "label"))

        # FCDI Konzentrat-Abzug
        parts.append(line([(700, 225), (850, 225)], arrow=True))
        parts.append(text(865, 229, f"FCDI-Konzentrat ({kenn['q_fcdi_konz']:.1f} m³/h)", "label", "start"))

        # Gesamtprodukt
        parts.append(line([(850, 90), (930, 90)], arrow=True))
        parts.append(text(945, 84, "Gesamtprodukt", anchor="start"))
        parts.append(text(945, 102, f"Q = {q_prod:.1f} m³/h", "label", "start"))

    elif konzept == "nf_fcdi_ads":
        parts.append(text(285, 22, "Nanofiltration", "subtitle"))
        parts.append(text(565, 162, "FCDI", "subtitle"))
        parts.append(text(835, 162, "ADS / GAK", "subtitle"))

        parts.append(line([(115, 105), (210, 105)], arrow=True))
        parts.append(box(210, 70, 150, 70, "NF", "Modul B"))

        # NF Permeat oben durch
        parts.append(line([(360, 90), (1010, 90)], arrow=False))
        parts.append(text(540, 81, f"NF-Permeat ({kenn['q_nf_perm']:.1f} m³/h)", "label"))

        # NF Konzentrat -> FCDI
        parts.append(line([(360, 125), (420, 125), (420, 210), (490, 210)], arrow=True))
        parts.append(box(490, 175, 150, 70, "FCDI"))

        # FCDI Diluat -> oben
        parts.append(line([(640, 195), (710, 195), (710, 90)], arrow=True))
        parts.append(junction(710, 90))
        parts.append(text(675, 186, f"Diluat ({kenn['q_fcdi_dil']:.1f})", "label"))

        # FCDI Konzentrat -> ADS
        parts.append(line([(640, 225), (760, 225)], arrow=True))
        parts.append(box(760, 175, 150, 70, "ADS / GAK", f"Q = {kenn['q_ads']:.1f} m³/h"))

        # ADS Ablauf -> oben
        parts.append(line([(910, 210), (1010, 210), (1010, 90)], arrow=True))
        parts.append(junction(1010, 90))

        # Gesamtprodukt
        parts.append(line([(1010, 90), (1075, 90)], arrow=True))
        parts.append(text(1090, 84, "Gesamtprodukt", anchor="start"))
        parts.append(text(1090, 102, f"Q = {q_prod:.1f} m³/h", "label", "start"))

    parts.append("</svg>")
    return "".join(parts)


_kenn_svg = sim.simuliere({**p_basis, "konzept": konzept})["kenn"]
svg_deponie = build_deponie_svg(konzept, _kenn_svg)
html_deponie = f"""
<div style="background: #ffffff; padding: 16px; border-radius: 8px; border: 1px solid #000000; width: 100%; box-sizing: border-box; overflow-x: auto;">
    <div style="min-width: 820px; max-width: 1280px; margin: 0 auto;">{svg_deponie}</div>
</div>
"""
components.html(html_deponie, height=340, scrolling=False)
st.divider()

KONZEPT_LABELS = {
    "ads": "Adsorption (ADS)",
    "fcdi_ads": "FCDI + ADS",
    "nf_ads": "NF + ADS",
    "nf_fcdi": "NF + FCDI",
    "nf_fcdi_ads": "NF + FCDI + ADS",
}

st.sidebar.header("⚙️ Verfahrensauswahl")
konzept = st.sidebar.radio(
    "Konzept (Einzelansicht)",
    list(KONZEPT_LABELS.keys()),
    index=2,
    format_func=lambda k: KONZEPT_LABELS[k],
)

with st.sidebar.expander("🔀 Mengenströme & Energie", expanded=True):
    q_feed = st.slider("Zulaufvolumenstrom Q_Feed (m³/h)", 1.0, 100.0, 10.0, 1.0)
    nf_ausbeute = st.slider("NF-Ausbeute Y_NF", 0.20, 0.90, 0.50, 0.05)
    fcdi_ausbeute = st.slider("FCDI-Ausbeute Y_FCDI", 0.20, 0.90, 0.50, 0.05)
    nf_sec = st.number_input("Spez. Energie NF (kWh/m³ Permeat)", 0.0, 10.0, 0.4074, 0.05)
    fcdi_sec = st.number_input("Spez. Energie FCDI (kWh/m³ Diluat)", 0.0, 20.0, 2.542, 0.1)

with st.sidebar.expander("🧪 Rückhalte & Aktivkohle (ADS)", expanded=False):
    nf_ret_pfas20 = st.slider("NF-Rückhalt PFAS-20 (%)", 0.0, 100.0, 99.94, 0.05)
    nf_ret_csb = st.slider("NF-Rückhalt CSB (%)", 0.0, 100.0, 96.80, 0.5)
    fcdi_ret_pfas20 = st.slider("FCDI-Rückhalt PFAS-20 (%)", 0.0, 100.0, 92.27, 0.5)
    fcdi_ret_csb = st.slider("FCDI-Rückhalt CSB (%)", 0.0, 100.0, 9.47, 0.5)
    ads_ret_pfas20 = st.slider("ADS-Rückhalt PFAS-20 (%)", 0.0, 100.0, 96.89, 0.5)
    ads_ret_csb = st.slider("ADS-Rückhalt CSB (%)", 0.0, 100.0, 50.0, 5.0)
    csb_qe = st.number_input("CSB-Beladung Q_e (mg/g)", 10.0, 1000.0, 345.0, 10.0)

with st.sidebar.expander("💶 Kostenannahmen", expanded=False):
    strompreis = st.number_input("Strompreis (€/kWh)", 0.05, 1.00, 0.18, 0.01)
    gak_preis = st.number_input("GAK-/AK-Preis (€/kg)", 0.20, 15.00, 2.00, 0.10)

st.header("🧪 Zulaufkonzentrationen (Deponiesickerwasser)")
if "dep_feed" not in st.session_state:
    st.session_state.dep_feed = dict(sim.DEFAULT_FEED)

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    st.session_state.dep_feed["pfas_20"] = st.number_input("PFAS-20 (ng/L)", 0.0, value=float(st.session_state.dep_feed["pfas_20"]), step=500.0)
with c2:
    st.session_state.dep_feed["pfas_4"] = st.number_input("PFAS-4 (ng/L)", 0.0, value=float(st.session_state.dep_feed["pfas_4"]), step=100.0)
with c3:
    st.session_state.dep_feed["pfas_kurz"] = st.number_input("PFAS kurzk. (ng/L)", 0.0, value=float(st.session_state.dep_feed["pfas_kurz"]), step=500.0)
with c4:
    st.session_state.dep_feed["pfas_lang"] = st.number_input("PFAS langk. (ng/L)", 0.0, value=float(st.session_state.dep_feed["pfas_lang"]), step=100.0)
with c5:
    st.session_state.dep_feed["csb"] = st.number_input("CSB (mg/L)", 0.0, value=float(st.session_state.dep_feed["csb"]), step=25.0)

p_basis = sim.standard_parameter()
p_basis.update({
    "q_feed": q_feed,
    "feed": dict(st.session_state.dep_feed),
    "nf_ausbeute": nf_ausbeute,
    "fcdi_ausbeute": fcdi_ausbeute,
    "nf_sec_kwh_m3_perm": nf_sec,
    "fcdi_sec_kwh_m3_dil": fcdi_sec,
    "nf_ret_pfas20": nf_ret_pfas20,
    "nf_ret_csb": nf_ret_csb,
    "fcdi_ret_pfas20": fcdi_ret_pfas20,
    "fcdi_ret_csb": fcdi_ret_csb,
    "ads_ret_pfas20": ads_ret_pfas20,
    "ads_ret_csb": ads_ret_csb,
    "csb_qe_mg_g": csb_qe,
    "strompreis_eur_kwh": strompreis,
    "gak_preis_eur_kg": gak_preis,
})

tab_ein, tab_vgl, tab_ads = st.tabs(["📌 Einzelkonzept", "⚖️ Konzeptvergleich", "📉 Freundlich-Isothermen"])

with tab_ein:
    p_ein = dict(p_basis)
    p_ein["konzept"] = konzept
    out = sim.simuliere(p_ein)
    df_res, kenn = out["df"], out["kenn"]

    st.subheader(f"🎯 Zielwerte & Kennzahlen: {KONZEPT_LABELS[konzept]}")
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("PFAS-20 Endwasser", f"{fmt_de(kenn['pfas20_end'], 1)} ng/L",
              delta="≤ 1.000 ng/L" if kenn["pfas20_end"] <= 1000.0 else "> 1.000 ng/L",
              delta_color="normal" if kenn["pfas20_end"] <= 1000.0 else "inverse")
    m2.metric("PFAS-4 Endwasser", f"{fmt_de(kenn['pfas4_end'], 1)} ng/L",
              delta="≤ 300 ng/L" if kenn["pfas4_end"] <= 300.0 else "> 300 ng/L",
              delta_color="normal" if kenn["pfas4_end"] <= 300.0 else "inverse")
    m3.metric("CSB Endwasser", f"{fmt_de(kenn['csb_end'], 1)} mg/L",
              delta="≤ 300 mg/L" if kenn["csb_end"] <= 300.0 else "> 300 mg/L",
              delta_color="normal" if kenn["csb_end"] <= 300.0 else "inverse")
    m4.metric("Spez. Energie", f"{fmt_de(kenn['spez_energie_kwh_m3'], 3)} kWh/m³")
    m5.metric("Gesamtkosten", f"{fmt_de(kenn['kosten_gesamt_m3'], 2)} €/m³")

    st.dataframe(df_res.round(2), use_container_width=True, hide_index=True)

    fig = go.Figure()
    pfas_df = df_res[df_res["Einheit"] == "ng/L"]
    fig.add_trace(go.Bar(x=pfas_df["Parameter"], y=pfas_df["Feed"], name="Feed"))
    fig.add_trace(go.Bar(x=pfas_df["Parameter"], y=pfas_df["Endwasser"], name="Endwasser"))
    fig.update_layout(barmode="group", yaxis_type="log", yaxis_title="Konzentration [ng/L, log]", height=380)
    st.plotly_chart(fig, use_container_width=True)

    csv = df_res.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig")
    st.download_button("Ergebnisse als CSV herunterladen", data=csv, file_name="deponie_simulation.csv", mime="text/csv")

with tab_vgl:
    st.subheader("⚖️ Vergleich aller Konzepte")
    vgl_rows = []
    for key, title in KONZEPT_LABELS.items():
        p_k = dict(p_basis)
        p_k["konzept"] = key
        k_res = sim.simuliere(p_k)["kenn"]
        vgl_rows.append({
            "Konzept": title,
            "PFAS-20 [ng/L]": round(k_res["pfas20_end"], 1),
            "PFAS-4 [ng/L]": round(k_res["pfas4_end"], 1),
            "CSB [mg/L]": round(k_res["csb_end"], 1),
            "Energie [kWh/m³]": round(k_res["spez_energie_kwh_m3"], 3),
            "AK-Verbrauch [t/a]": round(k_res["ak_gesamt_t_a"], 1),
            "Kosten [€/m³]": round(k_res["kosten_gesamt_m3"], 2),
        })
    df_vgl = pd.DataFrame(vgl_rows)
    st.dataframe(df_vgl, use_container_width=True, hide_index=True)

with tab_ads:
    st.subheader("📉 Freundlich-Adsorptionsmodell (PFAS)")
    ce_wert = st.slider("Gleichgewichtskonzentration Ce (ng/L)", 100.0, 5000.0, 1000.0, 100.0)
    st.dataframe(sim.berechne_freundlich_tabelle(ce_wert).round(2), use_container_width=True, hide_index=True)
