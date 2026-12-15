import base64
import re
from pathlib import Path
from string import Template

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.colors import sample_colorscale

st.set_page_config(page_title="Pana Bank · Retención de tarjetas", page_icon="🙂", layout="wide")

# ---------- 1. Identidad visual de Pana Bank ----------
# Azul = marca y "sigue siendo cliente". Coral = riesgo / canceló. Gris = contexto.
AZUL = "#004CF0"         # azul del logo
AZUL_CLARO = "#9DB5F5"
AZUL_HIELO = "#EEF3FF"
TINTA = "#0A1A3F"        # texto principal
GRIS = "#C5CCD8"         # barras de contexto
GRIS_TXT = "#5B6478"     # texto secundario
CORAL = "#FF5A36"        # énfasis: riesgo / canceló
CORAL_HIELO = "#FFF1EC"
FONDO_CARD = "#F4F6FB"
FUENTE = "Manrope, 'Plus Jakarta Sans', Arial, sans-serif"

INGRESOS = ["Less than $40K", "$40K - $60K", "$60K - $80K",
            "$80K - $120K", "$120K +", "Not Available"]
ETQ_INGRESO = dict(zip(INGRESOS, ["< $40K", "$40-60K", "$60-80K", "$80-120K", "$120K+", "Sin dato"]))
EDADES = ["Hasta 35", "36-45", "46-55", "56+"]
ORDEN_PANAS = ["Pana del alma", "Pana de confianza", "Pana tranqui",
               "Pana de ocasión", "Pana que se aleja"]
PANAS_RIESGO = ["Pana de ocasión", "Pana que se aleja"]
PANAS_INFO = {
    "Pana del alma": ("Usa la tarjeta todo el tiempo", "Proteger"),
    "Pana de confianza": ("Uso constante, gasto moderado", "Hacer crecer"),
    "Pana tranqui": ("Usa poco, pero sigue apareciendo", "Vigilar"),
    "Pana de ocasión": ("Gasta mucho, pero en pocas compras", "Retener"),
    "Pana que se aleja": ("Usa poco y lleva meses sin aparecer", "Rescatar ya"),
}

CSS = Template("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=Fredoka:wght@500;600&display=swap');
.logo-pana {display:inline-flex; align-items:center; gap:.32em; font-family:'Fredoka','Nunito','Arial Rounded MT Bold',Arial,sans-serif;
            font-weight:600; letter-spacing:-0.01em; line-height:1; white-space:nowrap;}
html, body, .stApp, .stApp p, .stApp li, .stApp label, .stApp input {font-family:'Manrope', Arial, sans-serif;}
.stApp {background:#FFFFFF; color:$TINTA;}
.block-container {padding-top:1.4rem; max-width:1500px;}
.stApp h1, .stApp h2, .stApp h3, .stApp h4 {font-family:'Manrope', Arial, sans-serif; color:$TINTA; letter-spacing:-0.02em;}
section[data-testid="stSidebar"] {background:$FONDO;}
section[data-testid="stSidebar"] [data-baseweb="tag"] {background:$AZUL !important; border-radius:999px;}
.side-logo {margin:.2rem 0 1.4rem 0;}
.foto-camp img {width:100%; height:300px; object-fit:cover; border-radius:14px; display:block;}
.foto-tag {color:$CORAL; font-weight:700; font-size:.78rem; letter-spacing:.04em; text-transform:uppercase; margin-top:.6rem;}
.foto-txt {color:$TINTA; font-size:.95rem; line-height:1.35; margin-top:.2rem;}
.side-logo img {width:170px;}
[data-testid="stSlider"] [role="slider"] {background-color:$AZUL !important; box-shadow:none !important;}
[data-testid="stSlider"] [data-testid="stSliderThumbValue"] p {color:$AZUL !important; font-weight:700;}
[data-testid="stSlider"] [data-baseweb="slider"] div[style*="height: 0.25rem"] {background:$AZUL !important;}
[data-testid="stMetricLabel"] div, [data-testid="stMetricLabel"] p {white-space:normal !important; overflow:visible !important;}
.side-titulo {font-size:.75rem; font-weight:800; letter-spacing:.12em; text-transform:uppercase; color:$GRIS_TXT;}

.hero {background:$AZUL; border-radius:30px; padding:32px 40px 34px 40px; color:#FFF; position:relative;
       overflow:hidden; display:flex; justify-content:space-between; align-items:flex-end; gap:28px; margin-bottom:18px;}
.hero:before {content:""; position:absolute; width:340px; height:340px; border-radius:50%;
              background:rgba(255,255,255,.10); right:-90px; top:-120px;}
.hero:after {content:""; position:absolute; width:180px; height:180px; border-radius:50%;
             background:rgba(255,255,255,.08); right:210px; bottom:-110px;}
.hero-logo {height:40px;}
.hero-kicker {font-size:.78rem; font-weight:700; letter-spacing:.14em; text-transform:uppercase; opacity:.8; margin-top:26px;}
.hero-title {font-size:3.2rem; font-weight:800; line-height:1.02; letter-spacing:-0.04em; margin:.35rem 0 .7rem 0;}
.hero-sub {font-size:1.02rem; opacity:.92; max-width:760px; line-height:1.45;}
.hero-side {position:relative; z-index:2; text-align:right; min-width:250px;}
.chip {display:inline-block; background:rgba(255,255,255,.16); border:1px solid rgba(255,255,255,.28);
       border-radius:999px; padding:7px 15px; font-size:.85rem; font-weight:600; margin:5px 0 5px 6px;}

[data-testid="stMetric"] {background:$FONDO; border-radius:22px; padding:18px 22px 16px 22px;}
[data-testid="stMetricLabel"] p {font-size:.86rem; color:$GRIS_TXT; font-weight:700;}
[data-testid="stMetricValue"] {font-size:2.3rem; font-weight:800; color:$TINTA; letter-spacing:-0.03em;}

.stTabs [data-baseweb="tab-list"] {gap:8px; border-bottom:none; flex-wrap:wrap;}
.stTabs [data-baseweb="tab"] {background:$FONDO; border-radius:999px; padding:10px 20px; height:auto; border:none;}
.stTabs [data-baseweb="tab"] p {font-weight:700; color:$TINTA; font-size:.95rem;}
.stTabs [aria-selected="true"] {background:$AZUL;}
.stTabs [aria-selected="true"] p {color:#FFFFFF;}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {display:none;}

div[data-testid="stVerticalBlockBorderWrapper"], div[data-testid="stVerticalBlock"][class*="border"] {border-radius:24px !important; border-color:#E6EAF2 !important;}

.intro {background:$FONDO; border-radius:22px; padding:18px 24px; margin:.6rem 0 1rem 0; line-height:1.55;}
.intro-k {font-size:.72rem; font-weight:800; letter-spacing:.14em; text-transform:uppercase; color:$AZUL; margin-bottom:4px;}
.aviso {background:$AZUL_HIELO; border-radius:18px; padding:14px 20px; margin:.6rem 0; color:$TINTA; line-height:1.5;
        border-left:6px solid $AZUL;}
.aviso.alerta {background:$CORAL_HIELO; border-left-color:$CORAL;}
.big {font-weight:800; font-size:4rem; line-height:1; letter-spacing:-0.04em;}
.big-txt {color:$GRIS_TXT; font-size:.9rem;}

.pana {background:$FONDO; border-radius:22px; padding:18px 18px 16px 18px; height:100%; min-height:205px;}
.pana.riesgo {background:$CORAL_HIELO;}
.pana-n {font-weight:800; font-size:1.05rem; color:$TINTA;}
.pana-d {font-size:.82rem; color:$GRIS_TXT; min-height:2.4em; margin:.15rem 0 .5rem 0;}
.pana-pct {font-size:2.7rem; font-weight:800; letter-spacing:-0.04em; line-height:1;}
.pana-s {font-size:.8rem; color:$GRIS_TXT; margin:.35rem 0 .6rem 0;}
.pill {display:inline-block; border-radius:999px; padding:4px 11px; font-size:.74rem; font-weight:800;
       background:#FFFFFF; color:$TINTA;}
.pana.riesgo .pill {background:$CORAL; color:#FFFFFF;}

.reco {background:$FONDO; border-radius:22px; padding:20px 22px; margin-bottom:14px; display:flex; gap:18px; align-items:flex-start;}
.reco-num {font-size:2.2rem; font-weight:800; color:$AZUL; line-height:1; min-width:3rem; white-space:nowrap;}
.reco-t {font-weight:800; font-size:1.02rem; margin-bottom:4px; color:$TINTA;}
.reco-x {color:$TINTA; line-height:1.5;}
.reco-t {font-size:1.12rem !important;}
.reco-lbl {font-size:.68rem; font-weight:800; letter-spacing:.12em; text-transform:uppercase; color:$AZUL; margin:12px 0 4px 0;}
.reco-ul {margin:0; padding-left:1.1rem; color:$TINTA; line-height:1.5;}
.reco-ul li {margin-bottom:4px;}

.senal {background:#FFFFFF; border:1px solid #E6EAF2; border-radius:26px; padding:48px 22px 20px 22px; margin:38px 0 10px 0;
        position:relative; text-align:center; box-shadow:0 12px 30px rgba(10,26,63,.06);}
.senal-ico {position:absolute; top:-32px; left:50%; transform:translateX(-50%); width:64px; height:64px; border-radius:20px;
            background:$AZUL; display:flex; align-items:center; justify-content:center; box-shadow:0 10px 22px rgba(0,76,240,.28);}
.senal-num {position:absolute; top:14px; right:18px; font-weight:800; color:#C5CCD8; font-size:.9rem;}
.senal-t {font-weight:800; font-size:1.18rem; color:$TINTA;}
.senal-s {color:$GRIS_TXT; font-size:.9rem; margin:.25rem 0 .5rem 0;}
.senal-code {font-family:Menlo,monospace; font-size:.72rem; color:$GRIS_TXT; background:$FONDO; border-radius:8px;
             padding:3px 9px; display:inline-block; margin-bottom:1rem;}
.senal-row {display:flex; justify-content:space-between; font-weight:700; font-size:.9rem; color:$TINTA;}
.barra {height:8px; background:#E9EDF5; border-radius:999px; margin:.45rem 0 1rem 0; overflow:hidden;}
.barra > div {height:100%; background:$AZUL; border-radius:999px;}
.senal-pie {display:flex; justify-content:space-between; align-items:center; gap:10px; font-size:.8rem;
            color:$GRIS_TXT; text-align:left; line-height:1.35;}
.ancla-pie {font-size:.8rem; color:$GRIS_TXT; margin-top:10px; line-height:1.4;}
.historia {background:$AZUL; color:#FFFFFF; border-radius:26px; padding:26px 32px; margin:.4rem 0 1rem 0;
            position:relative; overflow:hidden;}
.historia:after {content:""; position:absolute; width:220px; height:220px; border-radius:50%;
                 background:rgba(255,255,255,.09); right:-60px; top:-90px;}
.historia-k {font-size:.72rem; font-weight:800; letter-spacing:.14em; text-transform:uppercase; opacity:.8;}
.historia-t {font-size:1.45rem; font-weight:800; line-height:1.3; letter-spacing:-0.02em; margin-top:6px;
             max-width:1100px; position:relative; z-index:2;}
.insight {background:#FFFFFF; border:1px solid #E6EAF2; border-radius:22px; padding:18px 18px 20px 18px;
          height:100%; min-height:300px; margin-bottom:14px; box-shadow:0 10px 26px rgba(10,26,63,.05);}
.insight-top {display:flex; align-items:center; justify-content:space-between; margin-bottom:12px;}
.insight-ico {width:42px; height:42px; border-radius:14px; background:$AZUL; display:flex; align-items:center;
              justify-content:center;}
.insight-cat {font-size:.68rem; font-weight:800; letter-spacing:.12em; text-transform:uppercase; color:$AZUL;
              background:$AZUL_HIELO; border-radius:999px; padding:5px 10px;}
.insight-t {font-weight:800; font-size:1.05rem; color:$TINTA; line-height:1.25;}
.insight-n {font-weight:800; font-size:2.3rem; color:$CORAL; letter-spacing:-0.03em; line-height:1; margin:.7rem 0 .2rem 0;}
.insight-x {font-size:.85rem; color:$TINTA; line-height:1.45;}
.pill-azul {background:$AZUL_HIELO; color:$AZUL; border-radius:999px; padding:8px 14px; font-weight:800;
            font-size:.82rem; white-space:nowrap;}
.paso {background:$FONDO; border-radius:24px; padding:20px 20px 22px 20px; height:100%; min-height:360px;}
.paso.marca {background:$AZUL;}
.paso-top {display:flex; align-items:center; justify-content:space-between; margin-bottom:14px;}
.paso-ico {width:46px; height:46px; border-radius:15px; background:$AZUL; display:flex; align-items:center;
           justify-content:center; box-shadow:0 8px 18px rgba(0,76,240,.22);}
.paso.marca .paso-ico {background:rgba(255,255,255,.18); box-shadow:none;}
.paso-k {font-size:.7rem; font-weight:800; letter-spacing:.12em; text-transform:uppercase; color:$GRIS_TXT;}
.paso-t {font-weight:800; font-size:1.12rem; margin-bottom:6px; color:$TINTA;}
.paso-lbl {font-size:.68rem; font-weight:800; letter-spacing:.12em; text-transform:uppercase; color:$AZUL; margin-top:10px;}
.paso-x {font-size:.86rem; line-height:1.45; color:$TINTA;}
.paso.marca .paso-k, .paso.marca .paso-lbl {color:rgba(255,255,255,.75);}
.paso.marca .paso-t, .paso.marca .paso-x {color:#FFFFFF;}
.pill-coral {background:#FFE3DA; color:#C2361A; border-radius:999px; padding:8px 14px; font-weight:800;
             font-size:.82rem; white-space:nowrap;}
</style>""").substitute(AZUL=AZUL, TINTA=TINTA, FONDO=FONDO_CARD, GRIS_TXT=GRIS_TXT,
                        AZUL_HIELO=AZUL_HIELO, CORAL=CORAL, CORAL_HIELO=CORAL_HIELO)
st.markdown(CSS, unsafe_allow_html=True)


def imagen_b64(nombre):
    """Devuelve el logo en base64 para usarlo dentro de HTML (None si el archivo no está)."""
    p = Path(nombre)
    return base64.b64encode(p.read_bytes()).decode() if p.exists() else None


# Logo dibujado en código (la sonrisa de Pana Bank): se usa si no están los archivos .png
SONRISA = ("<svg viewBox='0 0 190 140' width='{w}' height='{h}' fill='none' stroke='{c}' "
           "stroke-width='17' stroke-linecap='round'>"
           "<path d='M30 42 A17 17 0 0 1 64 42'/><path d='M118 42 A17 17 0 0 1 152 42'/>"
           "<path d='M14 80 A88 88 0 0 0 176 80'/></svg>")


def logo_html(color, alto):
    sonrisa = SONRISA.format(w=round(alto * 1.36), h=alto, c=color)
    return (f"<span class='logo-pana' style='color:{color}; font-size:{alto * 1.05:.0f}px'>"
            f"{sonrisa}<span>pana bank</span></span>")


# Íconos (trazos blancos sobre un cuadro azul)
_SVG = ("<svg viewBox='0 0 24 24' width='{t}' height='{t}' fill='none' stroke='#FFFFFF' stroke-width='2' "
        "stroke-linecap='round' stroke-linejoin='round'>{p}</svg>")
_TRAZOS = {
    "tarjeta": "<rect x='2.5' y='5' width='19' height='14' rx='3'/><line x1='2.5' y1='10' x2='21.5' y2='10'/>"
               "<line x1='6' y1='15' x2='10' y2='15'/>",
    "baja": "<polyline points='3 6 9 12 13 8 21 16'/><polyline points='15 16 21 16 21 10'/>",
    "productos": "<polygon points='12 2 2 7 12 12 22 7 12 2'/><polyline points='2 17 12 22 22 17'/>"
                 "<polyline points='2 12 12 17 22 12'/>",
    "habito": "<polyline points='17 1 21 5 17 9'/><path d='M3 11V9a4 4 0 0 1 4-4h14'/>"
              "<polyline points='7 23 3 19 7 15'/><path d='M21 13v2a4 4 0 0 1-4 4H3'/>",
    "telefono": "<path d='M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 "
                "2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 "
                "6 6l1.3-1.3a2 2 0 0 1 2.1-.5c.9.3 1.9.6 2.8.7a2 2 0 0 1 1.7 2z'/>",
    "pulso": "<polyline points='22 12 18 12 15 21 9 3 6 12 2 12'/>",
    "regalo": "<polyline points='20 12 20 22 4 22 4 12'/><rect x='2' y='7' width='20' height='5'/>"
              "<line x1='12' y1='22' x2='12' y2='7'/><path d='M12 7H7.5a2.5 2.5 0 0 1 0-5C11 2 12 7 12 7z'/>"
              "<path d='M12 7h4.5a2.5 2.5 0 0 0 0-5C13 2 12 7 12 7z'/>",
    "corazon": "<path d='M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8l1.1 1.1L12 "
               "21.2l7.8-7.8 1.1-1.1a5.5 5.5 0 0 0 0-7.8z'/>",
    "usuarios": "<path d='M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2'/><circle cx='9' cy='7' r='4'/>"
                "<path d='M23 21v-2a4 4 0 0 0-3-3.9'/><path d='M16 3.1a4 4 0 0 1 0 7.8'/>",
    "cajon": "<polyline points='22 12 16 12 14 15 10 15 8 12 2 12'/><path d='M5.5 5.1 2 12v6a2 2 0 0 0 2 "
             "2h16a2 2 0 0 0 2-2v-6l-3.5-6.9A2 2 0 0 0 16.8 4H7.2a2 2 0 0 0-1.7 1.1z'/>",
    "estrella": "<polygon points='12 2 15.1 8.3 22 9.3 17 14.1 18.2 21 12 17.8 5.8 21 7 14.1 2 9.3 8.9 8.3 12 2'/>",
}


def icono(nombre, tam=30):
    return _SVG.format(t=tam, p=_TRAZOS[nombre])


ICONOS = {n: icono(n) for n in _TRAZOS}
SENALES = [
    ("tarjeta", "Pocas transacciones", "60 o menos en el último año",
     "Total_Trans_Ct ≤ 60", lambda x: x["Total_Trans_Ct"] <= 60),
    ("baja", "Uso en baja", "Último trimestre ÷ primer trimestre menor a 0.6",
     "Total_Ct_Chng_Q4_Q1 &lt; 0.6", lambda x: x["Total_Ct_Chng_Q4_Q1"] < 0.6),
    ("productos", "Pocos productos", "2 productos o menos con el banco",
     "Total_Relationship_Count ≤ 2", lambda x: x["Total_Relationship_Count"] <= 2),
]


def tarjetas_senales(data):
    """Una tarjeta por señal: qué es, cuántos clientes la tienen y cuánto cancelan (con los datos filtrados)."""
    for i, (col, (ico, titulo, sub, codigo, regla)) in enumerate(zip(st.columns(3), SENALES), 1):
        m = regla(data)
        share = m.mean()
        con = data.loc[m, "Cancelo"].mean()
        sin = data.loc[~m, "Cancelo"].mean()
        col.markdown(
            f"<div class='senal'><div class='senal-ico'>{ICONOS[ico]}</div><div class='senal-num'>0{i}</div>"
            f"<div class='senal-t'>{titulo}</div><div class='senal-s'>{sub}</div>"
            f"<div class='senal-code'>{codigo}</div>"
            f"<div class='senal-row'><span>Clientes con esta señal</span><span>{share:.0%}</span></div>"
            f"<div class='barra'><div style='width:{share * 100:.1f}%'></div></div>"
            f"<div class='senal-pie'><span>{int(m.sum()):,} clientes<br>Sin la señal cancela {pc(sin)}</span>"
            f"<span class='pill-coral'>Cancela {pc(con)}</span></div></div>",
            unsafe_allow_html=True)
    ts = data.groupby("Senales")["Cancelo"].mean()
    if 0 in ts.index and 3 in ts.index:
        aviso(f"**Cada señal suma 1 punto** (columna «Senales», de 0 a 3). Con 0 señales cancela el "
              f"**{pc(ts[0])}**; con las 3, el **{pc(ts[3])}**.")


def tarjeta_insight(ico, categoria, titulo, cifra, texto):
    """Tarjeta de un insight clave: categoría, título, cifra grande y explicación."""
    return (f"<div class='insight'><div class='insight-top'><div class='insight-ico'>{icono(ico, 20)}</div>"
            f"<span class='insight-cat'>{categoria}</span></div>"
            f"<div class='insight-t'>{titulo}</div><div class='insight-n'>{cifra}</div>"
            f"<div class='insight-x'>{md_a_html(texto)}</div></div>")


# ---------- 2. Datos: limpieza y variables calculadas ----------
@st.cache_data
def cargar():
    df = pd.read_csv("BankChurners.csv")
    df = df.drop(columns=[c for c in df.columns if c.startswith("Naive_Bayes")])
    df["Cancelo"] = (df["Attrition_Flag"] == "Attrited Customer").astype(int)
    cols = ["Income_Category", "Education_Level", "Marital_Status"]
    df[cols] = df[cols].replace("Unknown", "Not Available")
    df["Income_Category"] = pd.Categorical(df["Income_Category"], INGRESOS, ordered=True)
    df["Saldo_Cero"] = (df["Total_Revolving_Bal"] == 0).map({True: "En cero", False: "Con saldo"})
    df["Estado"] = df["Cancelo"].map({0: "Sigue", 1: "Canceló"})
    df["Rango_Edad"] = pd.cut(df["Customer_Age"], [0, 35, 45, 55, 100], labels=EDADES)

    # Variable calculada 1: señales de alerta por cliente (0 a 3)
    df["Senales"] = ((df["Total_Trans_Ct"] <= 60).astype(int)
                     + (df["Total_Ct_Chng_Q4_Q1"] < 0.6).astype(int)
                     + (df["Total_Relationship_Count"] <= 2).astype(int))

    # Variable calculada 3: índice de vínculo (0 a 4), una «ancla» por cada hábito que retiene al cliente
    df["Vinculo"] = ((df["Total_Trans_Ct"] > 60).astype(int)
                     + (df["Total_Relationship_Count"] >= 3).astype(int)
                     + (df["Contacts_Count_12_mon"] <= 2).astype(int)
                     + (df["Months_Inactive_12_mon"] <= 1).astype(int))

    # Variable calculada 2: puntaje RFM (1 a 3) y tipo de pana
    # Los cortes son los tercios de toda la base, así no cambian con los filtros.
    f1, f2 = df["Total_Trans_Ct"].quantile([1 / 3, 2 / 3])
    m1, m2 = df["Total_Trans_Amt"].quantile([1 / 3, 2 / 3])
    df["F"] = np.select([df["Total_Trans_Ct"] <= f1, df["Total_Trans_Ct"] <= f2], [1, 2], 3)
    df["M"] = np.select([df["Total_Trans_Amt"] <= m1, df["Total_Trans_Amt"] <= m2], [1, 2], 3)
    df["R"] = np.select([df["Months_Inactive_12_mon"] <= 1, df["Months_Inactive_12_mon"] == 2], [3, 2], 1)
    df["Pana"] = np.select(
        [df["F"] == 3, df["M"] > df["F"], df["F"] == 2, df["R"] == 3],
        ["Pana del alma", "Pana de ocasión", "Pana de confianza", "Pana tranqui"],
        "Pana que se aleja")
    cortes = {"f1": f1, "f2": f2, "m1": m1, "m2": m2}
    return df, cortes


def tasa(data, col):
    t = data.groupby(col, observed=True)["Cancelo"].agg(["mean", "size"]).reset_index()
    t["pct"] = t["mean"] * 100
    return t


def envolver(texto, ancho=42):
    """Parte el título en líneas de ~42 caracteres (Plotly no lo hace solo)."""
    lineas, actual = [], ""
    for palabra in texto.split():
        if actual and len(actual) + len(palabra) + 1 > ancho:
            lineas.append(actual)
            actual = palabra
        else:
            actual = f"{actual} {palabra}".strip()
    lineas.append(actual)
    return lineas


def limpiar(fig, titulo, alto=None, ancho_titulo=42):
    lineas = envolver(titulo, ancho_titulo)
    fig.update_layout(
        title=dict(text="<b>" + "<br>".join(lineas) + "</b>", x=0, xanchor="left",
                   font=dict(family=FUENTE, size=19, color=TINTA)),
        template="plotly_white", font=dict(family=FUENTE, color=TINTA, size=13),
        plot_bgcolor="white", paper_bgcolor="white",
        hoverlabel=dict(bgcolor="white", bordercolor="#E6EAF2", font=dict(family=FUENTE, color=TINTA)),
        margin=dict(t=45 + 26 * len(lineas), l=10, r=fig.layout.margin.r or 10, b=fig.layout.margin.b or 10))
    if alto:
        fig.update_layout(height=alto)
    fig.update_xaxes(showgrid=False, showline=False, zeroline=False)
    fig.update_yaxes(showgrid=False, showline=False, zeroline=False)
    return fig


def linea_ref(fig, y, texto, color=GRIS_TXT):
    """Línea punteada con su etiqueta en el margen derecho, para que no tape los datos."""
    fig.add_hline(y=y, line_dash="dot", line_color=color, line_width=1.5)
    fig.add_annotation(xref="paper", yref="y", x=1.01, y=y, text=texto, showarrow=False,
                       xanchor="left", yanchor="middle", font=dict(color=color, size=12))
    fig.update_layout(margin=dict(r=110))


def mostrar(fig):
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})


def nota(data, texto=""):
    st.caption(f"Fuente: Sakshigoyal7 (Kaggle). n = {len(data):,} clientes, "
               f"{data.Cancelo.sum():,} cancelados. {texto}")


def numero_grande(valor, color, titulo, detalle):
    st.markdown(f"<div class='big' style='color:{color}'>{valor}</div>"
                f"<div style='margin-top:6px'><b>{titulo}</b></div><div class='big-txt'>{detalle}</div>",
                unsafe_allow_html=True)


def md_a_html(texto):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", texto)


def aviso(texto, tipo="info"):
    """Recuadro con la paleta del dashboard (azul = dato, coral = alerta)."""
    clase = "aviso alerta" if tipo == "alerta" else "aviso"
    st.markdown(f"<div class='{clase}'>{md_a_html(texto)}</div>", unsafe_allow_html=True)


def intro(texto):
    st.markdown(f"<div class='intro'><div class='intro-k'>Qué muestra esta pestaña</div>"
                f"{md_a_html(texto)}</div>", unsafe_allow_html=True)


def pc(x):
    return "s/d" if pd.isna(x) else f"{x:.1%}"


FACTORES = [("Ingreso", "Income_Category", False, "Quién es"),
            ("Edad", "Customer_Age", True, "Quién es"),
            ("Género", "Gender", False, "Quién es"),
            ("Estado civil", "Marital_Status", False, "Quién es"),
            ("Educación", "Education_Level", False, "Quién es"),
            ("Número de transacciones", "Total_Trans_Ct", True, "Qué hace"),
            ("Monto de transacciones", "Total_Trans_Amt", True, "Qué hace"),
            ("Cambio de uso (Q4/Q1)", "Total_Ct_Chng_Q4_Q1", True, "Qué hace"),
            ("Meses inactivos", "Months_Inactive_12_mon", False, "Qué hace"),
            ("Productos con el banco", "Total_Relationship_Count", False, "Qué hace"),
            ("Contactos con el banco", "Contacts_Count_12_mon", False, "Qué hace"),
            ("Saldo revolvente en cero", "Saldo_Cero", False, "Qué hace")]


def brecha(data, col, numerica):
    """Puntos porcentuales entre el grupo que más cancela y el que menos (grupos de 100+)."""
    g = pd.qcut(data[col], 4, duplicates="drop") if numerica else data[col]
    t = data.groupby(g, observed=True)["Cancelo"].agg(["mean", "size"])
    t = t[t["size"] >= 100]
    return (t["mean"].max() - t["mean"].min()) * 100 if len(t) >= 2 else None


df, cortes = cargar()
logo_azul, logo_blanco = imagen_b64("pana_logo_azul.png"), imagen_b64("pana_logo_blanco.png")

# ---------- 3. Barra lateral: filtros globales (tres tipos distintos) ----------
if logo_azul:
    st.sidebar.markdown(f"<div class='side-logo'><img src='data:image/png;base64,{logo_azul}'></div>",
                        unsafe_allow_html=True)
else:
    st.sidebar.markdown(f"<div class='side-logo'>{logo_html(AZUL, 30)}</div>", unsafe_allow_html=True)
st.sidebar.markdown("<div class='side-titulo'>Filtros</div>", unsafe_allow_html=True)
st.sidebar.caption("Cambian todas las métricas y todos los gráficos.")
ingresos = st.sidebar.multiselect("Ingreso anual", INGRESOS, default=INGRESOS)
edad_min, edad_max = int(df.Customer_Age.min()), int(df.Customer_Age.max())
edad = st.sidebar.slider("Edad", edad_min, edad_max, (edad_min, edad_max))
genero = st.sidebar.selectbox("Género", ["Todos", "F", "M"])

d = df[df.Income_Category.isin(ingresos) & df.Customer_Age.between(*edad)]
if genero != "Todos":
    d = d[d.Gender == genero]

st.sidebar.write("")
with st.sidebar.expander("Fuentes y uso de IA"):
    st.markdown("**Datos:** Sakshigoyal7. (s.f.). *Credit card customers* "
                "[Conjunto de datos]. Kaggle. "
                "https://www.kaggle.com/datasets/sakshigoyal7/credit-card-customers")
    st.markdown("**IA:** Anthropic. (2026). *Claude* (Claude Opus 5.5) "
                "[Modelo de lenguaje grande]. https://claude.ai")
    st.markdown("**Imágenes de la campaña:** generadas con inteligencia artificial a partir de "
                "prompts del grupo; son bocetos ilustrativos, no fotografías reales.")

# ---------- 4. Encabezado ----------
logo_hero = (f"<img class='hero-logo' src='data:image/png;base64,{logo_blanco}'>" if logo_blanco
             else logo_html("#FFFFFF", 36))
st.markdown(
    "<div class='hero'><div style='position:relative;z-index:2'>" + logo_hero +
    "<div class='hero-kicker'>Dashboard de retención · Tarjetas de crédito</div>"
    "<div class='hero-title'>¿Qué panas están por<br>despedirse de Pana Bank?</div>"
    "<div class='hero-sub'>Pregunta principal: ¿qué factores, demográficos o de comportamiento, "
    "explican mejor que un cliente cancele su tarjeta? Y con eso, ¿a quién debe ir la próxima "
    "campaña de retención?</div></div>"
    "<div class='hero-side'>"
    f"<span class='chip'>{len(df):,} clientes en la base</span><br>"
    "<span class='chip'>Últimos 12 meses</span><br>"
    f"<span class='chip'>{len(d):,} clientes con los filtros</span></div></div>",
    unsafe_allow_html=True)

with st.expander("Cómo usar este dashboard"):
    st.markdown("""
1. **Filtros (barra lateral):** ingreso, edad y género. Al moverlos cambian **todas** las métricas y todos los gráficos.
2. **Métricas (arriba):** clientes, % que cancela, transacciones típicas y clientes activos en riesgo, comparados con toda la base.
3. **Pestañas:** empiecen por **El veredicto** y sigan el orden. *¿Cómo usan la tarjeta?* y *Los panas de Pana Bank* tienen su propio filtro, que solo cambia esa pestaña. *Recomendaciones* abre con los insights clave del comportamiento de nuestros panas.
4. **Recomendaciones:** qué hacer, con las cifras que las respaldan.
""")

if len(d) < 30 or d.Cancelo.nunique() < 2:
    aviso("Hay muy pocos clientes con estos filtros. Amplíen la selección.", "alerta")
    st.stop()

# ---------- 5. Métricas (con comparación contra toda la base) ----------
riesgo = d[(d.Cancelo == 0) & (d.Senales >= 2)]
rescatar = d[(d.Cancelo == 0) & d.Pana.isin(PANAS_RIESGO)]
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("Clientes", f"{len(d):,}")
m2.metric("Cancelación", f"{d.Cancelo.mean():.1%}",
          f"{(d.Cancelo.mean() - df.Cancelo.mean()) * 100:+.1f} pts vs. base",
          delta_color="inverse")
m3.metric("Transacciones/año", f"{d.Total_Trans_Ct.median():.0f}",
          f"{d.Total_Trans_Ct.median() - df.Total_Trans_Ct.median():+.0f} vs. base",
          delta_color="off")
m4.metric("Activos en riesgo", f"{len(riesgo):,}")
m5.metric("Panas por rescatar", f"{len(rescatar):,}")
st.caption("Transacciones/año = mediana. Activos en riesgo = siguen en el banco y tienen 2 o 3 señales de alerta. "
           "Panas por rescatar = siguen en el banco y son «Pana que se aleja» o «Pana de ocasión». "
           "'Not Available' es información que no consta en la base.")
with st.expander("¿Qué son las señales de alerta y cómo se calculan?"):
    st.markdown("Es una **variable calculada**: una columna nueva (`Senales`, de 0 a 3) que suma una señal "
                "por cada una de estas tres condiciones. Las cifras cambian con los filtros.")
    tarjetas_senales(d)
    st.markdown("""
**Por qué esos cortes** (en toda la base): la cancelación cae de 22% con 51-60 transacciones a 8% con 61-70; de 20% con un cambio de 0.5-0.6 a 10% con 0.6-0.7; y con 1 o 2 productos cancela cerca del 27%, contra 10% a 17% con 3 o más.

**Cuidado:** los cortes se eligieron mirando estos mismos datos, así que la variable describe lo que pasó; no es un modelo para predecir. Además, quien ya se está yendo suele usar menos la tarjeta.
""")

filas = [(n, tipo, brecha(d, c, num)) for n, c, num, tipo in FACTORES]
res = pd.DataFrame([f for f in filas if f[2] is not None],
                   columns=["Factor", "Tipo", "Brecha"]).sort_values("Brecha")
dem, comp = res[res.Tipo == "Quién es"], res[res.Tipo == "Qué hace"]
cero_c = d[d.Total_Revolving_Bal == 0].Cancelo.mean()
con_c = d[d.Total_Revolving_Bal > 0].Cancelo.mean()
n_cero = int((d.Total_Revolving_Bal == 0).sum())
bajo_c = d[d.Contacts_Count_12_mon <= 1].Cancelo.mean()
alto_c = d[d.Contacts_Count_12_mon >= 4].Cancelo.mean()
pocos = d[d.Total_Relationship_Count <= 2].Cancelo.mean()
muchos = d[d.Total_Relationship_Count >= 3].Cancelo.mean()

nuevos = d[d.Months_on_book <= 24].Cancelo.mean()
antiguos = d[d.Months_on_book > 48].Cancelo.mean()
sin_anclas = d[d.Vinculo == 0].Cancelo.mean()
con_anclas = d[d.Vinculo >= 3].Cancelo.mean()

t0, t1, t2, t3, t4, t5 = st.tabs(["El veredicto", "¿Quiénes se van?", "¿Cómo usan la tarjeta?",
                                  "¿Los productos protegen?", "Los panas de Pana Bank",
                                  "Recomendaciones"])

# ---------- 6. Veredicto: ¿quién es o qué hace? ----------
with t0:
    intro("¿Los clientes se van por **quiénes son** (ingreso, edad...) o por **qué hacen** (cómo usan "
          "la tarjeta)? Para cada factor medimos la **brecha**: cuántos puntos porcentuales separan al "
          "grupo que más cancela del que menos cancela. Los factores numéricos se parten en 4 grupos del "
          "mismo tamaño y se ignoran los grupos de menos de 100 clientes. **Coral = comportamiento, "
          "gris = demografía.**")
    if len(dem) == 0 or len(comp) == 0:
        aviso("Con estos filtros hay muy pocos clientes para comparar factores. Amplíen la selección.")
    else:
        td, tc = dem.iloc[-1], comp.iloc[-1]
        gana = tc["Brecha"] > td["Brecha"]
        aviso(f"**Veredicto con los filtros actuales:** el factor de comportamiento más fuerte "
              f"({tc['Factor']}: {tc['Brecha']:.0f} pts) {'supera' if gana else 'no supera'} al demográfico "
              f"más fuerte ({td['Factor']}: {td['Brecha']:.0f} pts). Gana la hipótesis "
              f"**{'de comportamiento' if gana else 'demográfica'}**.", "info" if gana else "alerta")
        with st.container(border=True):
            c1, c2 = st.columns([3, 1])
            with c1:
                fig = go.Figure()
                for _, r in res.iterrows():
                    col = CORAL if r["Tipo"] == "Qué hace" else GRIS
                    fig.add_trace(go.Scatter(x=[0, r["Brecha"]], y=[r["Factor"]] * 2, mode="lines",
                                             line=dict(color=col, width=3), hoverinfo="skip",
                                             showlegend=False))
                colores_p = [CORAL if t == "Qué hace" else GRIS for t in res["Tipo"]]
                fig.add_trace(go.Scatter(x=res["Brecha"], y=res["Factor"], mode="markers+text",
                                         text=[f"{v:.0f} pts" for v in res["Brecha"]],
                                         textposition="middle right",
                                         marker=dict(size=15, color=colores_p), showlegend=False,
                                         hovertemplate="%{y}<br>Brecha: %{x:.1f} pts<extra></extra>"))
                for nombre, col in [("Qué hace (comportamiento)", CORAL), ("Quién es (demografía)", GRIS)]:
                    fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=nombre,
                                             marker=dict(size=12, color=col)))
                fig.update_xaxes(visible=False, range=[0, res["Brecha"].max() * 1.3])
                fig.update_layout(margin=dict(b=60),
                                  legend=dict(orientation="h", y=-0.03, x=0, yanchor="top"))
                top = res.iloc[-1]
                mostrar(limpiar(fig, f"El factor que más separa a quienes cancelan es «{top['Factor']}»: "
                                     f"{top['Brecha']:.0f} puntos", alto=520, ancho_titulo=75))
            with c2:
                st.write("")
                st.write("")
                numero_grande(f"{tc['Brecha']:.0f} pts", CORAL, f"Brecha de «{tc['Factor']}»",
                              "el factor de comportamiento más fuerte")
                st.write("")
                numero_grande(f"{td['Brecha']:.0f} pts", GRIS_TXT, f"Brecha de «{td['Factor']}»",
                              "el factor demográfico más fuerte")
            nota(d, "Brecha = tasa de cancelación del grupo más propenso menos la del menos propenso.")
            st.caption("Es una asociación, no una causa: quien ya está por irse también usa menos la tarjeta.")
        aviso(f"**Saldo revolvente en cero:** los {n_cero:,} clientes sin saldo cancelan el "
              f"{pc(cero_c)}, contra {pc(con_c)} de quienes tienen saldo.")

# ---------- 7. Demografía ----------
with t1:
    intro("¿Cambia la cancelación según el **ingreso** o la **edad**? Comparamos el **porcentaje** que "
          "cancela en cada grupo, porque los grupos tienen distinto tamaño. La línea punteada es el "
          "promedio y el coral marca el grupo que más cancela.")
    ti = tasa(d, "Income_Category")
    te = tasa(d, "Rango_Edad")
    prom = d.Cancelo.mean() * 100
    c1, c2 = st.columns(2)
    for col, t, x, nombre in [(c1, ti, "Income_Category", "ingreso"), (c2, te, "Rango_Edad", "edad")]:
        etiquetas = ETQ_INGRESO if x == "Income_Category" else {e: e for e in EDADES}
        t = t.assign(**{x: t[x].astype(str).map(etiquetas)})
        t["Grupo"] = ["Mayor" if v == t.pct.max() else "Resto" for v in t.pct]
        fig = px.bar(t, x=x, y="pct", color="Grupo", custom_data=["size"],
                     color_discrete_map={"Mayor": CORAL, "Resto": GRIS}, labels={x: ""},
                     category_orders={x: list(etiquetas.values())})
        fig.update_xaxes(tickangle=0)
        fig.update_traces(texttemplate="%{y:.1f}%", textposition="outside", marker_cornerradius=8,
                          hovertemplate="%{x}<br>%{y:.1f}% cancela<br>%{customdata[0]:,} clientes<extra></extra>")
        fig.update_yaxes(visible=False, range=[0, t.pct.max() * 1.3])
        fig.update_layout(showlegend=False, bargap=0.35)
        linea_ref(fig, prom, f"Promedio<br>{prom:.1f}%")
        with col:
            with st.container(border=True):
                mostrar(limpiar(fig, f"Por {nombre}, la tasa solo va de {t.pct.min():.1f}% a "
                                     f"{t.pct.max():.1f}%", alto=420))
                nota(d, "Cada barra es el % de cancelación del grupo.")
    aviso(f"Entre rangos de ingreso hay **{ti.pct.max() - ti.pct.min():.1f} puntos** de diferencia y entre "
          f"rangos de edad, **{te.pct.max() - te.pct.min():.1f} puntos**. La demografía mueve poco la "
          f"cancelación frente al promedio de {prom:.1f}%.")

# ---------- 8. Comportamiento (con filtro propio de la pestaña) ----------
with t2:
    intro("¿En qué se diferencian quienes cancelan de quienes siguen, en **número de transacciones** y "
          "**meses sin usar la tarjeta**? **Coral = canceló, azul = sigue.** El filtro de abajo solo "
          "cambia esta pestaña.")
    meses = st.slider("Meses inactivos en el último año (filtro de esta pestaña)", 0, 6, (0, 6))
    d2 = d[d.Months_Inactive_12_mon.between(*meses)]
    if len(d2) < 30 or d2.Cancelo.nunique() < 2:
        aviso("No hay suficientes datos en ese rango.", "alerta")
    else:
        colores = {"Sigue": AZUL, "Canceló": CORAL}
        med = d2.groupby("Estado")["Total_Trans_Ct"].median()

        bandas = pd.cut(d2.Total_Trans_Ct, [0, 40, 60, 80, 500],
                        labels=["40 o menos", "41-60", "61-80", "más de 80"])
        tb = d2.groupby(bandas, observed=True)["Cancelo"].agg(["mean", "size"])
        tb = tb[tb["size"] >= 100]
        if len(tb) >= 2:
            mayor, menor = tb["mean"].idxmax(), tb["mean"].idxmin()
            e1, e2, e3 = st.columns([1, 1, 2])
            with e1:
                numero_grande(f"{tb.loc[mayor, 'mean']:.0%}", CORAL,
                              f"cancela con {mayor} transacciones",
                              f"{int(tb.loc[mayor, 'size']):,} clientes")
            with e2:
                numero_grande(f"{tb.loc[menor, 'mean']:.0%}", AZUL,
                              f"cancela con {menor} transacciones",
                              f"{int(tb.loc[menor, 'size']):,} clientes")
            with e3:
                aviso(f"En esta selección cancela el **{d2.Cancelo.mean():.1%}** de {len(d2):,} clientes. "
                      f"Quien cancela hace una mediana de **{med.get('Canceló', float('nan')):.0f}** "
                      f"transacciones al año; quien sigue, **{med.get('Sigue', float('nan')):.0f}**.")
            st.write("")

        c1, c2 = st.columns(2)
        with c1:
            with st.container(border=True):
                fig = px.violin(d2, x="Estado", y="Total_Trans_Ct", color="Estado", box=True,
                                color_discrete_map=colores,
                                category_orders={"Estado": ["Sigue", "Canceló"]},
                                labels={"Total_Trans_Ct": "Transacciones", "Estado": ""})
                linea_ref(fig, med["Sigue"], f"Mediana de<br>quienes siguen:<br>{med['Sigue']:.0f}")
                fig.update_layout(showlegend=False)
                mostrar(limpiar(fig, f"Quien cancela hace {med['Canceló']:.0f} transacciones; "
                                     f"quien sigue, {med['Sigue']:.0f}", alto=440))
                nota(d2, "Mediana de transacciones en el último año.")
        with c2:
            with st.container(border=True):
                # Línea: el tamaño del punto es el número de clientes del grupo
                tm = tasa(d2, "Months_Inactive_12_mon")
                conf = (tm["size"] >= 100).values
                tam = (10 + 30 * (tm["size"] / tm["size"].max()) ** 0.5).values
                x = tm["Months_Inactive_12_mon"]
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=x, y=tm.pct, mode="lines", hoverinfo="skip",
                                         line=dict(color=GRIS, width=2, dash="dot")))
                hover = "%{x} meses<br>%{y:.1f}% cancela<br>%{customdata:,} clientes<extra></extra>"
                titulo = "Cancelación según meses sin usar la tarjeta"
                if conf.any():
                    s = tm[conf]
                    pico = s.pct.idxmax()
                    col_pts = [CORAL if i == pico else AZUL for i in s.index]
                    fig.add_trace(go.Scatter(x=s["Months_Inactive_12_mon"], y=s.pct,
                                             mode="lines+markers", customdata=s["size"],
                                             hovertemplate=hover, line=dict(color=AZUL, width=3),
                                             marker=dict(color=col_pts, size=tam[conf])))
                    p = tm.loc[pico]
                    titulo = (f"El pico de cancelación es con {int(p['Months_Inactive_12_mon'])} "
                              f"meses sin uso: {p['pct']:.1f}%")
                if (~conf).any():
                    s = tm[~conf]
                    fig.add_trace(go.Scatter(x=s["Months_Inactive_12_mon"], y=s.pct, mode="markers",
                                             customdata=s["size"], hovertemplate=hover,
                                             marker=dict(color=GRIS, size=tam[~conf])))
                    for _, r in s.iterrows():
                        fig.add_annotation(x=r["Months_Inactive_12_mon"], y=r["pct"],
                                           text=f"Solo {int(r['size'])} clientes",
                                           font=dict(color=GRIS_TXT, size=11),
                                           arrowcolor=GRIS, ax=45, ay=-25)
                linea_ref(fig, d2.Cancelo.mean() * 100, f"Promedio<br>{d2.Cancelo.mean():.1%}")
                fig.update_layout(showlegend=False)
                fig.update_xaxes(dtick=1, title="Meses sin usar la tarjeta")
                fig.update_yaxes(ticksuffix="%", range=[0, tm.pct.max() * 1.2])
                mostrar(limpiar(fig, titulo, alto=440))
                nota(d2, "Tamaño del punto = clientes del grupo. En gris, grupos de menos de "
                         "100 clientes: no se interpretan.")

        st.markdown("#### Las tres señales de alerta")
        st.caption("A cada cliente le damos una señal por cada condición. Más señales = más cerca de cancelar. "
                   "Estas tarjetas usan los filtros de la barra lateral y el de meses inactivos.")
        tarjetas_senales(d2)
        ts = tasa(d2, "Senales")
        ts = ts[ts["size"] >= 30]
        if len(ts) >= 2:
            with st.container(border=True):
                ts["Grupo"] = ["Mayor" if v == ts["Senales"].max() else "Resto" for v in ts["Senales"]]
                ts["Senales"] = ts["Senales"].astype(str)
                fig = px.bar(ts, x="Senales", y="pct", color="Grupo", custom_data=["size"],
                             color_discrete_map={"Mayor": CORAL, "Resto": GRIS},
                             labels={"Senales": "Señales de alerta del cliente"})
                fig.update_traces(texttemplate="%{y:.0f}%", textposition="outside", marker_cornerradius=8,
                                  hovertemplate="%{x} señales<br>%{y:.1f}% cancela<br>%{customdata[0]:,} clientes<extra></extra>")
                fig.update_yaxes(visible=False, range=[0, ts.pct.max() * 1.25])
                fig.update_layout(showlegend=False, bargap=0.45)
                mostrar(limpiar(fig, f"Con {ts['Senales'].iloc[-1]} señales cancela el {ts.pct.iloc[-1]:.0f}%; "
                                     f"con {ts['Senales'].iloc[0]}, el {ts.pct.iloc[0]:.0f}%", alto=380, ancho_titulo=110))
                nota(d2, "Cada barra es el % de cancelación de los clientes con ese número de señales.")

        partes, tasas = [], []
        for k in range(4):
            sub = d2[d2.Senales >= k]
            if len(sub) < 30 or sub.Cancelo.nunique() < 2:
                continue
            etiqueta = (f"Todos · cancela {sub.Cancelo.mean():.0%}" if k == 0 else
                        f"{k}+ señales · cancela {sub.Cancelo.mean():.0%} · {len(sub):,}")
            tasas.append((k, sub.Cancelo.mean()))
            m = sub.sample(min(len(sub), 1500), random_state=1).assign(Paso=etiqueta)
            partes.append(m[["Total_Trans_Ct", "Total_Trans_Amt", "Estado", "Paso"]])
        if len(partes) >= 2:
            with st.container(border=True):
                st.markdown("**Ahora, en movimiento.** Denle **Play**: cada paso deja solo a los clientes "
                            "con más señales de alerta, y los puntos coral (los que cancelaron) pasan a ser mayoría. "
                            "En gris, los que siguen.")
                a = pd.concat(partes)
                fig = px.scatter(a, x="Total_Trans_Ct", y="Total_Trans_Amt", color="Estado",
                                 color_discrete_map={"Sigue": GRIS, "Canceló": CORAL},
                                 animation_frame="Paso",
                                 category_orders={"Estado": ["Sigue", "Canceló"]},
                                 range_x=[0, a.Total_Trans_Ct.max() + 5],
                                 range_y=[0, a.Total_Trans_Amt.max() * 1.05],
                                 labels={"Total_Trans_Ct": "Número de transacciones",
                                         "Total_Trans_Amt": "Monto (USD)"})
                fig.add_vrect(x0=0, x1=60, fillcolor=CORAL, opacity=0.06, line_width=0,
                              annotation_text="60 o menos transacciones",
                              annotation_position="top left", annotation_font_color=CORAL)
                fig.update_yaxes(tickformat="$,.0f")
                fig.update_layout(legend=dict(orientation="h", y=1.02, x=1, xanchor="right", title=None))
                btn = fig.layout.updatemenus[0].buttons[0].args[1]
                btn["frame"]["duration"] = 1400
                btn["transition"]["duration"] = 0
                fig.layout.sliders[0].currentvalue.prefix = ""
                fig.layout.sliders[0].update(x=0.1, len=0.8)
                # Énfasis: gris tenue para quien sigue, coral fuerte para quien canceló (también en cada paso)
                opac = {"Sigue": 0.45, "Canceló": 0.85}
                for tr in list(fig.data) + [t for fr in fig.frames for t in fr.data]:
                    tr.marker.opacity = opac.get(tr.name, 0.6)
                r_max = tasas[-1][1]
                fig = limpiar(fig, f"Al dejar solo a los clientes con más señales, los cancelados "
                                   f"pasan de {tasas[0][1]:.0%} a {r_max:.0%}", alto=520, ancho_titulo=110)
                fig.update_layout(margin=dict(t=75, l=10, r=10, b=90))
                mostrar(fig)
                nota(d2, "Cada paso suma clientes con al menos esas señales (se dibuja una muestra "
                         "de hasta 1,500 por paso; las cifras del título usan todos los clientes).")

# ---------- 9. Productos y contactos ----------
with t3:
    intro("¿Qué pasa con los clientes que tienen **pocos productos** con el banco y lo **contactan seguido**? "
          "Cada celda es un grupo de clientes: columnas = productos, filas = contactos en 12 meses. "
          "**Cada celda dice cuántos clientes cancelaron de cuántos tiene el grupo** (por ejemplo, «151 de 452»); "
          "más coral = mayor proporción que canceló. Las celdas en blanco tienen menos de 30 clientes.")
    g = d.groupby(["Contacts_Count_12_mon", "Total_Relationship_Count"])["Cancelo"]
    tam_c = g.size()
    canc_c = g.sum()
    pct_c = g.mean() * 100
    mapa = pct_c.where(tam_c >= 30).unstack()
    n_mapa = tam_c.unstack().reindex(index=mapa.index, columns=mapa.columns)
    canc_mapa = canc_c.unstack().reindex(index=mapa.index, columns=mapa.columns)
    texto = pd.DataFrame(
        [["" if pd.isna(v) else f"<b>{int(c):,}</b><br>de {int(n):,}"
          for v, c, n in zip(fila_v, fila_c, fila_n)]
         for fila_v, fila_c, fila_n in zip(mapa.values, canc_mapa.values, n_mapa.values)])
    fig = go.Figure(go.Heatmap(
        z=mapa.values, x=[str(c) for c in mapa.columns], y=[str(i) for i in mapa.index],
        text=texto.values, texttemplate="%{text}", customdata=n_mapa.values,
        colorscale=[[0, FONDO_CARD], [0.35, "#FFC9BA"], [1, CORAL]], zmin=0, zmax=100,
        showscale=False, xgap=4, ygap=4, textfont=dict(size=13, color=TINTA),
        hovertemplate="Productos: %{x}<br>Contactos: %{y}<br>%{customdata:,} clientes en el grupo"
                      "<br>%{z:.1f}% canceló<extra></extra>"))
    fig.update_yaxes(autorange="reversed", title="Contactos en 12 meses")
    fig.update_xaxes(title="Productos con el banco", side="bottom")
    validas = pct_c[tam_c >= 30]
    titulo3 = "Cancelación según productos y contactos"
    if len(validas):
        cc, pp = validas.idxmax()
        titulo3 = (f"Con {pp} producto{'s' if pp > 1 else ''} y {cc} contactos cancelaron "
                   f"{int(canc_c[(cc, pp)]):,} de {int(tam_c[(cc, pp)]):,} clientes ({validas.max():.0f}%)")
    with st.container(border=True):
        mostrar(limpiar(fig, titulo3, alto=500, ancho_titulo=110))
        nota(d, "Celdas con menos de 30 clientes en blanco. Pasen el mouse por una celda para ver el % que canceló.")
    aviso(f"Con 1 o 2 productos cancela el **{pc(pocos)}**; con 3 o más, el **{pc(muchos)}**. "
          f"Con 0 o 1 contactos cancela el **{pc(bajo_c)}**; con 4 o más, el **{pc(alto_c)}**.")
    st.caption("Ojo: muchos clientes contactan al banco justamente para cancelar o quejarse, así que los "
               "contactos son una alerta temprana, no necesariamente la causa.")

# ---------- 10. Pregunta propia: los panas (RFM) ----------
with t4:
    intro("**Nuestra pregunta:** ¿qué tipos de *panas* tiene Pana Bank y cuáles se están yendo? "
          "**Cómo surgió:** el veredicto mostró que pesa lo que el cliente *hace*, pero la gerencia "
          "no puede diseñar una campaña para «el número de transacciones»; necesita **tipos de clientes** "
          "con nombre y una acción para cada uno. Adaptamos el análisis **RFM** (recencia, frecuencia, "
          "monto). **Para qué sirve:** decidir a qué segmento va el presupuesto de retención y con qué "
          "mensaje.")
    with st.expander("¿Cómo se califica a cada pana? (variable calculada)"):
        st.markdown(f"""
Cada cliente recibe un puntaje de **1 (bajo) a 3 (alto)** en tres letras. Los cortes son los **tercios de toda la base**:

| Letra | Qué mide | Columna | 1 | 2 | 3 |
|---|---|---|---|---|---|
| **F** frecuencia | ¿Cada cuánto usa la tarjeta? | `Total_Trans_Ct` | {cortes['f1']:.0f} o menos | {cortes['f1']:.0f}–{cortes['f2']:.0f} | más de {cortes['f2']:.0f} |
| **M** monto | ¿Cuánto gasta? | `Total_Trans_Amt` | hasta \\${cortes['m1']:,.0f} | hasta \\${cortes['m2']:,.0f} | más de \\${cortes['m2']:,.0f} |
| **R** recencia | ¿Hace cuánto no aparece? | `Months_Inactive_12_mon` | 3+ meses inactivo | 2 meses | 0–1 mes |

Después se aplican estas reglas **en orden** (cada cliente cae en la primera que cumple):
1. **Pana del alma:** F = 3.
2. **Pana de ocasión:** M > F (gasta más de lo que su frecuencia sugiere).
3. **Pana de confianza:** F = 2.
4. **Pana tranqui:** F = 1 y R = 3.
5. **Pana que se aleja:** el resto (F = 1 y 2+ meses inactivo).

Luego medimos qué % de cada pana canceló (`Attrition_Flag`) y lo comparamos con el promedio.
""")

    tp = (d.groupby("Pana")["Cancelo"].agg(n="size", c="sum", tasa="mean")
          .reindex(ORDEN_PANAS).fillna(0))
    prom_p = d.Cancelo.mean()
    cols = st.columns(5)
    for col, nombre in zip(cols, ORDEN_PANAS):
        n, c, t = int(tp.loc[nombre, "n"]), int(tp.loc[nombre, "c"]), tp.loc[nombre, "tasa"]
        desc, rol = PANAS_INFO[nombre]
        alta = n > 0 and t > prom_p
        color = CORAL if alta else AZUL
        valor = ("s/d" if not n else f"{t:.1%}" if t < 0.1 else f"{t:.0%}")
        col.markdown(
            f"<div class='pana {'riesgo' if alta else ''}'><div class='pana-n'>{nombre}</div>"
            f"<div class='pana-d'>{desc}</div>"
            f"<div class='pana-pct' style='color:{color}'>{valor}</div>"
            f"<div class='pana-s'>cancela · {n:,} clientes ({n / len(d):.0%} de la base)</div>"
            f"<span class='pill'>{rol}</span></div>", unsafe_allow_html=True)

    n_r = int(tp.loc[PANAS_RIESGO, "n"].sum())
    c_r = int(tp.loc[PANAS_RIESGO, "c"].sum())
    share_n = n_r / len(d)
    share_c = c_r / max(int(d.Cancelo.sum()), 1)
    st.write("")
    aviso(f"Con los filtros actuales, **«Pana que se aleja» y «Pana de ocasión» son el {share_n:.0%} de "
          f"los clientes pero concentran el {share_c:.0%} de las cancelaciones.** Todavía hay "
          f"**{len(rescatar):,}** de ellos activos: ese es el público de la campaña.", "alerta")

    c1, c2 = st.columns([3, 2])
    with c1:
        with st.container(border=True):
            tt = tp[tp.n > 0].reset_index().rename(columns={"index": "Pana"})
            tt["pct"] = tt["tasa"] * 100
            # Color de cada pana según su % de cancelación (azul hielo = poco, coral = mucho)
            escala = [[0, "#E6ECFB"], [0.45, "#FFC9BA"], [1, CORAL]]
            colores_t = sample_colorscale(escala, list(tt.pct / max(tt.pct.max(), 1)))
            fig = go.Figure(go.Treemap(
                labels=tt["Pana"], parents=[""] * len(tt), values=tt["n"],
                customdata=np.c_[tt["pct"], tt["c"]],
                marker=dict(colors=colores_t, cornerradius=14, line=dict(color="white", width=4)),
                texttemplate="<b>%{label}</b><br>%{value:,} clientes<br><b>%{customdata[0]:.1f}% cancela</b>",
                textfont=dict(family=FUENTE, size=15, color=TINTA),
                hovertemplate="<b>%{label}</b><br>%{value:,} clientes<br>"
                              "%{customdata[0]:.1f}% cancela<br>%{customdata[1]:,.0f} cancelados<extra></extra>",
                tiling=dict(pad=2)))
            mostrar(limpiar(fig, f"Dos tipos de pana son el {share_n:.0%} de los clientes y el "
                                 f"{share_c:.0%} de las cancelaciones", alto=470, ancho_titulo=60))
            nota(d, "Tamaño = número de clientes. Color = % que canceló (más coral, más cancelación).")
    with c2:
        with st.container(border=True):
            sel = st.selectbox("Filtro de esta pestaña: elige un pana para compararlo con el promedio",
                               ORDEN_PANAS, index=4)
            sub = d[d.Pana == sel]
            VARS = [("Transacciones", "Total_Trans_Ct"), ("Monto gastado", "Total_Trans_Amt"),
                    ("Productos", "Total_Relationship_Count"), ("Saldo<br>revolvente", "Total_Revolving_Bal"),
                    ("Contactos<br>al banco", "Contacts_Count_12_mon"),
                    ("Meses<br>inactivo", "Months_Inactive_12_mon")]
            if len(sub) < 30:
                aviso("Hay muy pocos clientes de este pana con los filtros actuales.", "alerta")
            else:
                cats = [v[0] for v in VARS]
                idx = [sub[c].mean() / d[c].mean() * 100 for _, c in VARS]
                col = CORAL if sel in PANAS_RIESGO else AZUL
                relleno = "rgba(255,90,54,0.18)" if sel in PANAS_RIESGO else "rgba(0,76,240,0.14)"
                fig = go.Figure()
                fig.add_trace(go.Scatterpolar(r=[100] * (len(cats) + 1), theta=cats + [cats[0]],
                                              mode="lines", name="Promedio (= 100)",
                                              line=dict(color=GRIS_TXT, dash="dot", width=1.5),
                                              hoverinfo="skip"))
                fig.add_trace(go.Scatterpolar(r=idx + [idx[0]], theta=cats + [cats[0]], fill="toself",
                                              fillcolor=relleno, line=dict(color=col, width=3),
                                              name=sel, hovertemplate="%{theta}: %{r:.0f}<extra></extra>"))
                fig.update_layout(
                    polar=dict(bgcolor="white",
                               radialaxis=dict(range=[0, max(idx + [100]) * 1.1], showline=False,
                                               showticklabels=False, gridcolor="#E6EAF2"),
                               angularaxis=dict(gridcolor="#E6EAF2", linecolor="#E6EAF2",
                                                tickfont=dict(size=12))),
                    legend=dict(orientation="h", y=-0.12, x=0.5, xanchor="center"))
                k = int(np.argmax([abs(v - 100) for v in idx]))
                fig = limpiar(fig, f"«{sel}»: {cats[k].replace('<br>', ' ').lower()} {idx[k] - 100:+.0f}% frente al promedio",
                              alto=440, ancho_titulo=30)
                fig.update_layout(margin=dict(l=75, r=75, b=40))
                mostrar(fig)
                st.caption("Índice: promedio del pana ÷ promedio de los clientes filtrados × 100. "
                           "100 = igual al promedio.")

# ---------- 11. Recomendaciones ----------
with t5:
    intro("Primero, **lo que nos dice el comportamiento de nuestros panas**: los insights clave que salen de "
          "todas las pestañas, sobre dinero, productos, servicio y vínculo. Después, **qué hacer**. Todas las "
          "cifras cambian con los filtros de la barra lateral.")

    # --- Insights clave del comportamiento del consumidor (cifras sobre los datos filtrados) ---
    sigue, cancelo = d[d.Cancelo == 0], d[d.Cancelo == 1]
    tk_s = (sigue.Total_Trans_Amt / sigue.Total_Trans_Ct).median()
    tk_c = (cancelo.Total_Trans_Amt / cancelo.Total_Trans_Ct).median()
    ct_s, ct_c = sigue.Total_Trans_Ct.median(), cancelo.Total_Trans_Ct.median()
    chg_s, chg_c = sigue.Total_Ct_Chng_Q4_Q1.median(), cancelo.Total_Ct_Chng_Q4_Q1.median()
    cero_en_cancelados = (cancelo.Total_Revolving_Bal == 0).mean()
    prem = d[d.Card_Category.isin(["Gold", "Platinum"])].Cancelo.mean()
    blue = d[d.Card_Category == "Blue"].Cancelo.mean()
    lim_alto = d[d.Credit_Limit >= d.Credit_Limit.quantile(0.75)].Cancelo.mean()
    lim_bajo = d[d.Credit_Limit <= d.Credit_Limit.quantile(0.25)].Cancelo.mean()
    act_r = d[d.Months_Inactive_12_mon <= 1].Cancelo.mean()
    inact3 = d[d.Months_Inactive_12_mon >= 3].Cancelo.mean()
    brecha_dem = dem.Brecha.max() if len(dem) else float("nan")
    brecha_comp = comp.Brecha.max() if len(comp) else float("nan")

    st.markdown("<div class='historia'><div class='historia-k'>La historia en una frase</div>"
                "<div class='historia-t'>Pana Bank no pierde clientes por quiénes son, sino porque dejan de "
                "usarnos: primero bajan la frecuencia, dejan la tarjeta en cero, nos llaman con problemas y, "
                "como solo tienen un producto, irse les cuesta una llamada.</div></div>",
                unsafe_allow_html=True)
    st.markdown("#### Insights clave del comportamiento de nuestros panas")
    insights = [
        ("usuarios", "Perfil", "No importa quién es, sino qué hace",
         f"{brecha_dem:.0f} pts" if brecha_dem == brecha_dem else "s/d",
         f"Es la brecha máxima por ingreso, edad, género, estado civil o educación, frente a "
         f"**{brecha_comp:.0f} pts** del comportamiento. Se pierden panas en todos los segmentos por igual."),
        ("habito", "Dinero", "Compra lo mismo, pero menos veces",
         f"{ct_c:.0f} vs {ct_s:.0f}",
         f"Transacciones al año de quien cancela vs quien sigue. El ticket promedio es casi igual "
         f"(**&#36;{tk_c:.0f}** vs **&#36;{tk_s:.0f}**): la diferencia sale de la **frecuencia**. El hábito protege; "
         f"el monto no."),
        ("baja", "Dinero", "La alarma temprana es la frecuencia",
         f"{chg_c:.2f} vs {chg_s:.2f}",
         "Transacciones del último trimestre ÷ primer trimestre (quien cancela vs quien sigue). Antes de irse, "
         "el pana usa la tarjeta cada vez menos: hay que vigilar **cuántas veces** la usa, no cuánto factura."),
        ("cajon", "Dinero", "La tarjeta en el cajón",
         pc(cero_c),
         f"cancela con saldo revolvente en cero (vs **{pc(con_c)}** con saldo). El **{cero_en_cancelados:.0%}** de "
         f"los que se fueron tenía saldo cero: no hay deuda ni costumbre que lo ate, y no deja intereses al banco."),
        ("estrella", "Dinero", "Ni más cupo ni tarjeta premium",
         pc(prem),
         f"cancela con tarjeta Gold o Platinum (vs **{pc(blue)}** con Blue). Con el cupo más alto cancela "
         f"**{pc(lim_alto)}** y con el más bajo, **{pc(lim_bajo)}**. El plástico y el cupo no crean vínculo; "
         f"el uso sí. (Gold y Platinum son pocos clientes.)"),
        ("productos", "Productos", "Cada producto es una raíz",
         pc(pocos),
         f"cancela con 1 o 2 productos; con 3 o más, **{pc(muchos)}**. Quien solo tiene la tarjeta se va con "
         f"una llamada; con pocos productos y 4+ contactos se van casi todos."),
        ("telefono", "Servicio", "Cada contacto es un momento de verdad",
         pc(alto_c),
         f"cancela con 4 contactos o más (vs **{pc(bajo_c)}** con 0 o 1). Y hay una ventana para reaccionar: "
         f"con 0–1 mes inactivo cancela **{pc(act_r)}**; con 3 meses o más, **{pc(inact3)}**."),
        ("corazon", "Vínculo", "La lealtad no viene con el tiempo",
         pc(antiguos),
         f"cancela quien lleva más de 4 años (vs **{pc(nuevos)}** los de 2 años o menos). Lo que retiene son 4 "
         f"anclas (más de 60 transacciones, 3+ productos, 2 contactos o menos y 0–1 mes inactivo): sin "
         f"ninguna cancela **{pc(sin_anclas)}**; con 3 o más, **{pc(con_anclas)}**."),
    ]
    if len(cancelo) < 30 or len(sigue) < 30:
        aviso(f"Con estos filtros hay solo **{len(cancelo)}** clientes que cancelaron y **{len(sigue)}** que "
              "siguen: muy pocos para leer insights confiables. Amplíen los filtros de la barra lateral.",
              "alerta")
    else:
        for fila in (insights[:4], insights[4:]):
            for col, item in zip(st.columns(4), fila):
                col.markdown(tarjeta_insight(*item), unsafe_allow_html=True)

    with st.expander("Lo que los datos no dicen (y conviene reconocer)"):
        st.markdown("""
1. **¿Retener a todos o a los rentables?** El pana con saldo en cero se va más, pero también deja menos dinero (no paga intereses). El «Pana de ocasión» gasta mucho y también se va: quizá conviene priorizarlo.
2. **¿Causa o síntoma?** Usar poco la tarjeta, llamar mucho o estar inactivo pueden ser síntomas de que el cliente ya decidió irse. Por eso la campaña debe actuar **temprano**: al primer mes sin uso o en la tercera llamada.
3. **¿Qué falta?** No hay motivo de cancelación, satisfacción, quejas ni tasas de interés. Las recomendaciones se deben probar con un grupo piloto.
""")

    st.markdown("#### Recomendaciones para la gerencia")
    cn = d[d.Cancelo == 1]
    vals = [len(cn)] + [int((cn.Senales >= k).sum()) for k in (1, 2, 3)]
    c1, c2 = st.columns([2, 3])
    with c1:
        with st.container(border=True):
            fig = go.Figure(go.Funnel(
                y=["Clientes que cancelaron", "Con 1 o más señales", "Con 2 o más señales", "Con las 3 señales"],
                x=vals, textinfo="value+percent initial",
                marker=dict(color=[GRIS, GRIS, CORAL, CORAL]),
                connector=dict(line=dict(color=GRIS))))
            mostrar(limpiar(fig, f"El {vals[2] / max(vals[0], 1):.0%} de quienes cancelaron ya tenía "
                                 f"2 o más señales de alerta", alto=430, ancho_titulo=32))
            nota(d, "Solo clientes que cancelaron.")
    bajo = d[d.Total_Trans_Ct <= 60].Cancelo.mean()
    alto = d[d.Total_Trans_Ct > 60].Cancelo.mean()
    tasa_alerta = d[d.Senales >= 2].Cancelo.mean()
    t_aleja = tp.loc["Pana que se aleja", "tasa"]
    t_ocasion = tp.loc["Pana de ocasión", "tasa"]
    # Dato del mapa de calor (pestaña «¿Los productos protegen?»): la celda con más cancelación
    gm = d.groupby(["Contacts_Count_12_mon", "Total_Relationship_Count"])["Cancelo"].agg(["sum", "size"])
    gm = gm[gm["size"] >= 30]
    dato_seis = ""
    if len(gm):
        cc, pp = (gm["sum"] / gm["size"]).idxmax()
        fila = gm.loc[(cc, pp)]
        dato_seis = (f" En el mapa de calor, con {pp} producto{'s' if pp > 1 else ''} y {cc} contactos "
                     f"cancelaron <b>{int(fila['sum']):,} de {int(fila['size']):,}</b> clientes.")
    brecha_txt = (f"La brecha por ingreso, edad o género es de solo <b>{dem.Brecha.max():.0f} pts</b> "
                  f"(vs <b>{comp.Brecha.max():.0f} pts</b> del comportamiento): la campaña no se segmenta "
                  f"por demografía. " if len(dem) and len(comp) else "")
    recos = [
        ("Una campaña de marca cercana: «Pana de verdad»",
         f"{brecha_txt}Los años no crean lealtad (con más de 4 años cancela el <b>{pc(antiguos)}</b>), "
         f"pero el vínculo sí: sin anclas cancela el <b>{pc(sin_anclas)}</b> y con 3 o más, el "
         f"<b>{pc(con_anclas)}</b>.",
         ["Campaña emocional con historias reales de clientes y orgullo local, al estilo de las campañas "
          "cercanas de bancos ecuatorianos como Banco Guayaquil.",
          f"Dirigirla primero a los <b>{len(rescatar):,} panas activos por rescatar</b>, que concentran el "
          f"<b>{share_c:.0%}</b> de las cancelaciones.",
          f"Premiar el hábito con «Pana Puntos» por usar la tarjeta cada semana: con más de 60 "
          f"transacciones cancela el <b>{pc(alto)}</b>; con 60 o menos, el <b>{pc(bajo)}</b>."]),
        ("Mejorar el servicio al cliente",
         f"Cada contacto sube la cancelación: con 0 o 1 contactos cancela el <b>{pc(bajo_c)}</b>; con 4 o "
         f"más, el <b>{pc(alto_c)}</b>.{dato_seis}",
         ["Resolver en el primer contacto: menos llamadas repetidas.",
          "Al tercer contacto, pasar al cliente a un «pana asesor» que le dé seguimiento y lo llame de vuelta.",
          "Medir la satisfacción (NPS) después de cada llamada para saber por qué llama el cliente."]),
        ("Monitorear la data y personalizar la oferta",
         f"El <b>{vals[2] / max(vals[0], 1):.0%}</b> de quienes cancelaron ya tenía 2 o más señales: el "
         f"riesgo se ve venir. Con 2+ señales cancela el <b>{pc(tasa_alerta)}</b>, y hoy hay "
         f"<b>{len(riesgo):,}</b> clientes activos en esa situación.",
         ["Tablero mensual con las señales de alerta y el tipo de pana de cada cliente; alerta automática "
          "al primer mes sin uso.",
          f"Oferta según el pana: al «Pana de ocasión» (cancela el <b>{pc(t_ocasion)}</b>) débitos "
          f"recurrentes y cuotas; al «Pana que se aleja» (<b>{pc(t_aleja)}</b>) un beneficio de reactivación.",
          f"Ofrecer un segundo o tercer producto: con 1 o 2 cancela el <b>{pc(pocos)}</b>; con 3 o más, "
          f"el <b>{pc(muchos)}</b>.",
          "Probar cada acción con un grupo piloto y compararlo con uno sin campaña."]),
    ]
    with c2:
        for i, (titulo, porque, acciones) in enumerate(recos, 1):
            items = "".join(f"<li>{x}</li>" for x in acciones)
            st.markdown(f"<div class='reco'><div class='reco-num'>{i:02d}</div><div>"
                        f"<div class='reco-t'>{titulo}</div>"
                        f"<div class='reco-lbl'>Por qué</div><div class='reco-x'>{porque}</div>"
                        f"<div class='reco-lbl'>Cómo</div><ul class='reco-ul'>{items}</ul></div></div>",
                        unsafe_allow_html=True)
    nota(d, "Son asociaciones, no prueban causa: conviene probar la campaña con un grupo "
            "piloto y compararlo con uno sin campaña.")

    # Moodboard de la campaña (imágenes generadas con IA, carpeta img/)
    CAMPANA = [("Café quiteño al atardecer.png", "center", "01 · Campaña", "«En Pana Bank no eres un número, eres un pana.»"),
               ("tarjeta cajon.png", "center", "01 · Campaña", "«¿Tu tarjeta está en el cajón? Sácala, tenemos algo para ti.»"),
               ("Agente sonriente de Pana Bank.png", "68% center", "02 · Servicio", "«A la primera, como un buen pana.»"),
               ("uso de datos.png", "center", "03 · Data", "«Te conocemos: te ofrecemos lo que sí usas.»")]
    fotos = [(imagen_b64(Path(__file__).parent / "img" / f), pos, tag, txt) for f, pos, tag, txt in CAMPANA]
    if any(b for b, *_ in fotos):
        st.markdown("#### Así se vería la campaña «Pana de verdad»")
        st.caption("Bocetos de cada recomendación: un banco cercano, que atiende a la primera y que usa "
                   "la data para ofrecer lo que cada pana necesita. Imágenes generadas con IA, solo de referencia.")
        cols = st.columns(4)
        for col, (b, pos, tag, txt) in zip(cols, fotos):
            if b:
                col.markdown(f"<div class='foto-camp'><img src='data:image/png;base64,{b}' "
                             f"style='object-position:{pos}'><div class='foto-tag'>{tag}</div>"
                             f"<div class='foto-txt'>{txt}</div></div>", unsafe_allow_html=True)

