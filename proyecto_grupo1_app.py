import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Retención de tarjetas", layout="wide")

# ---------- 1. Paleta: gris = contexto, rojo = lo que queremos que vean ----------
GRIS, ROJO, AZUL = "#AAB4C0", "#C8374A", "#1F3A5F"
INGRESOS = ["Less than $40K", "$40K - $60K", "$60K - $80K",
            "$80K - $120K", "$120K +", "Not Available"]


# ---------- 2. Datos: limpieza y variable calculada ----------
@st.cache_data
def cargar():
    df = pd.read_csv("BankChurners.csv")
    df = df.drop(columns=[c for c in df.columns if c.startswith("Naive_Bayes")])
    df["Cancelo"] = (df["Attrition_Flag"] == "Attrited Customer").astype(int)
    cols = ["Income_Category", "Education_Level", "Marital_Status"]
    df[cols] = df[cols].replace("Unknown", "Not Available")
    df["Estado"] = df["Cancelo"].map({0: "Sigue", 1: "Canceló"})
    # Variable calculada: cuántas señales de alerta tiene cada cliente (0 a 3)
    df["Senales"] = (
        (df["Total_Trans_Ct"] <= 60).astype(int)
        + (df["Total_Ct_Chng_Q4_Q1"] < 0.6).astype(int)
        + (df["Total_Relationship_Count"] <= 2).astype(int)
    )
    return df


def tasa(data, col):
    t = data.groupby(col)["Cancelo"].agg(["mean", "size"]).reset_index()
    t["pct"] = t["mean"] * 100
    return t


def limpiar(fig, titulo):
    fig.update_layout(title=titulo, template="plotly_white",
                      font_color=AZUL, margin=dict(t=60, l=10, r=10, b=10))
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=False)
    return fig


def mostrar(fig):
    st.plotly_chart(fig, use_container_width=True, theme=None)


df = cargar()

# ---------- 3. Filtros globales (tres tipos distintos) ----------
st.sidebar.header("Filtros")
ingresos = st.sidebar.multiselect("Ingreso anual", INGRESOS, default=INGRESOS)
edad_min, edad_max = int(df.Customer_Age.min()), int(df.Customer_Age.max())
edad = st.sidebar.slider("Edad", edad_min, edad_max, (edad_min, edad_max))
genero = st.sidebar.selectbox("Género", ["Todos", "F", "M"])

d = df[df.Income_Category.isin(ingresos) & df.Customer_Age.between(*edad)]
if genero != "Todos":
    d = d[d.Gender == genero]

with st.sidebar.expander("Fuentes y uso de IA"):
    st.markdown("**Datos:** Sakshigoyal7. (s.f.). *Credit card customers* "
                "[Conjunto de datos]. Kaggle. "
                "https://www.kaggle.com/datasets/sakshigoyal7/credit-card-customers")
    st.markdown("**IA:** Anthropic. (2026). *Claude* (Claude Sonnet 5.5) "
                "[Modelo de lenguaje grande]. https://claude.ai")

st.title("¿Quién está por cancelar su tarjeta?")

if len(d) < 30 or d.Cancelo.nunique() < 2:
    st.warning("Hay muy pocos clientes con estos filtros. Amplíen la selección.")
    st.stop()

# ---------- 4. Métricas ----------
riesgo = d[(d.Cancelo == 0) & (d.Senales >= 2)]
m1, m2, m3, m4 = st.columns(4)
m1.metric("Clientes", f"{len(d):,}")
m2.metric("Tasa de cancelación", f"{d.Cancelo.mean():.1%}")
m3.metric("Transacciones (mediana)", f"{d.Total_Trans_Ct.median():.0f}")
m4.metric("Activos en riesgo", f"{len(riesgo):,}")
st.caption("En riesgo = sigue en el banco y tiene 2 o 3 señales: 60 transacciones o menos, "
           "razón de transacciones Q4/Q1 menor a 0,6, o 2 productos o menos. "
           "'Not Available' es información que no consta en la base.")

t1, t2, t3, t4 = st.tabs(["¿Quiénes se van?", "¿Cómo usan la tarjeta?",
                          "¿Los productos protegen?", "Recomendaciones"])

# ---------- 5. Demografía ----------
with t1:
    st.markdown("Comparamos el **porcentaje** que cancela en cada grupo, porque los grupos "
                "tienen distinto tamaño. La línea punteada es el promedio.")
    ti = tasa(d, "Income_Category")
    de = d.assign(Rango=pd.cut(d.Customer_Age, [0, 35, 45, 55, 100],
                               labels=["Hasta 35", "36-45", "46-55", "56+"]).astype(str))
    te = tasa(de, "Rango")
    c1, c2 = st.columns(2)
    for col, t, x, nombre in [(c1, ti, "Income_Category", "ingreso"), (c2, te, "Rango", "edad")]:
        fig = px.bar(t, x=x, y="pct", text_auto=".1f", hover_data=["size"],
                     category_orders={"Income_Category": INGRESOS,
                                      "Rango": ["Hasta 35", "36-45", "46-55", "56+"]},
                     labels={"pct": "% que cancela", x: ""})
        fig.update_traces(marker_color=[ROJO if v == t.pct.max() else GRIS for v in t.pct])
        fig.add_hline(y=d.Cancelo.mean() * 100, line_dash="dot", line_color=AZUL)
        with col:
            mostrar(limpiar(fig, f"Por {nombre}: de {t.pct.min():.1f}% a {t.pct.max():.1f}%"))
    st.info(f"Entre rangos de ingreso hay {ti.pct.max() - ti.pct.min():.1f} puntos "
            "porcentuales de diferencia.")

# ---------- 6. Comportamiento (con filtro propio de la pestaña) ----------
with t2:
    st.markdown("Cada punto es un cliente. **Rojo** = canceló. El filtro de abajo solo "
                "cambia esta pestaña.")
    meses = st.slider("Meses inactivos en el último año", 0, 6, (0, 6))
    d2 = d[d.Months_Inactive_12_mon.between(*meses)]
    if d2.Cancelo.nunique() < 2:
        st.warning("No hay suficientes datos en ese rango.")
    else:
        med = d2.groupby("Estado")["Total_Trans_Ct"].median()
        colores = {"Sigue": GRIS, "Canceló": ROJO}
        c1, c2 = st.columns(2)
        with c1:
            fig = px.violin(d2, x="Estado", y="Total_Trans_Ct", color="Estado", box=True,
                            color_discrete_map=colores,
                            labels={"Total_Trans_Ct": "Transacciones", "Estado": ""})
            fig.update_layout(showlegend=False)
            mostrar(limpiar(fig, f"Quien cancela: {med['Canceló']:.0f} transacciones; "
                                 f"quien sigue: {med['Sigue']:.0f}"))
        with c2:
            fig = px.scatter(d2, x="Total_Trans_Ct", y="Total_Trans_Amt", color="Estado",
                             color_discrete_map=colores, opacity=0.5,
                             labels={"Total_Trans_Ct": "Número de transacciones",
                                     "Total_Trans_Amt": "Monto (USD)"})
            mostrar(limpiar(fig, "Número y monto de transacciones por cliente"))
        tm = tasa(d2, "Months_Inactive_12_mon")
        grandes = tm[tm["size"] >= 100]
        fig = px.line(tm, x="Months_Inactive_12_mon", y="pct", markers=True,
                      hover_data=["size"],
                      labels={"pct": "% que cancela", "Months_Inactive_12_mon": "Meses inactivos"})
        fig.update_traces(line_color=AZUL)
        titulo = "Cancelación según meses inactivos"
        if len(grandes):
            pico = grandes.loc[grandes.pct.idxmax()]
            x_pico = pico["Months_Inactive_12_mon"]
            titulo = f"Con {x_pico:.0f} meses inactivos cancela el {pico['pct']:.1f}%"
            fig.add_annotation(x=x_pico, y=pico["pct"], text="Máximo (grupos de 100+)",
                               font_color=ROJO, arrowcolor=ROJO)
        mostrar(limpiar(fig, titulo))
        st.info(f"En esta selección cancela el {d2.Cancelo.mean():.1%} de {len(d2):,} clientes. "
                "Los grupos con pocos clientes (pasen el cursor) no son concluyentes.")

# ---------- 7. Pregunta propia ----------
with t3:
    st.markdown("**Cómo surgió:** además del uso, quisimos saber si la relación con el banco "
                "importa. **Para qué sirve:** decidir si la campaña debe ofrecer otro producto. "
                "El mapa muestra el % que cancela; las celdas vacías tienen menos de 30 clientes.")
    g = d.groupby(["Contacts_Count_12_mon", "Total_Relationship_Count"])["Cancelo"]
    mapa = (g.mean() * 100).where(g.size() >= 30).unstack()
    fig = px.imshow(mapa, text_auto=".0f", aspect="auto",
                    color_continuous_scale=["#F4F5F7", ROJO],
                    labels={"x": "Productos con el banco", "y": "Contactos en 12 meses",
                            "color": "% cancela"})
    mostrar(limpiar(fig, "Cancelación según productos y contactos"))
    pocos = d[d.Total_Relationship_Count <= 2].Cancelo.mean()
    muchos = d[d.Total_Relationship_Count >= 3].Cancelo.mean()
    st.info(f"Con 1 o 2 productos cancela el {pocos:.1%}; con 3 o más, el {muchos:.1%}.")

# ---------- 8. Recomendaciones ----------
with t4:
    bajo = d[d.Total_Trans_Ct <= 60].Cancelo.mean()
    alto = d[d.Total_Trans_Ct > 60].Cancelo.mean()
    alerta = d[d.Senales >= 2].Cancelo.mean()
    st.markdown(f"""
1. **Dirigir la campaña a los {len(riesgo):,} clientes activos en riesgo.** Los clientes con 2 o 3 señales tienen una cancelación de {alerta:.1%}, frente a {d.Cancelo.mean():.1%} en general.
2. **Incentivar el uso de la tarjeta.** Con 60 transacciones o menos cancela el {bajo:.1%}; con más de 60, el {alto:.1%}.
3. **Probar la oferta de un segundo o tercer producto.** Con 1 o 2 productos cancela el {pocos:.1%}; con 3 o más, el {muchos:.1%}.
""")
    st.caption("Son asociaciones, no prueban causa: conviene probar la campaña con un grupo "
               "piloto y compararlo con un grupo sin campaña.")
