import io
import numpy as np
import pandas as pd
import streamlit as st
from datetime import timedelta
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
import plotly.express as px
from plotly.subplots import make_subplots
import plotly.graph_objects as go

# Optional LightGBM
try:
    from lightgbm import LGBMRegressor
    HAS_LGBM = True
except Exception:
    HAS_LGBM = False

# Optional PDF/XLSX exports
try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    HAS_PDF = True
except Exception:
    HAS_PDF = False

try:
    import xlsxwriter
    HAS_XLSX = True
except Exception:
    HAS_XLSX = False

st.set_page_config(page_title="AI-Driven Sales Forecasting Dashboard", layout="wide")
st.title("🧠 AI-Driven Sales Forecasting Dashboard")

# ---------- Sidebar Controls ----------
st.sidebar.header("⚙️ Controls")
model_choice = st.sidebar.selectbox("Model", ["RandomForest", "LightGBM (if available)", "Baseline (Seasonal/Naive)"])
horizon = st.sidebar.slider("Forecast horizon (days)", min_value=7, max_value=90, value=14, step=1)
show_ci = st.sidebar.checkbox("Show prediction intervals", value=True)
ci_alpha = st.sidebar.slider("Confidence (±Z·σ)", 80, 99, 90, step=1)
download_name = st.sidebar.text_input("Export base filename", value="forecast")

uploaded = st.file_uploader("Upload CSV (required: 'date','sales' | optional: 'store_id','ad_spend','promo_flag')", type=["csv"])

# ---- Load data ----
def load_df():
    if uploaded:
        return pd.read_csv(uploaded)
    # fallback: tiny demo if none
    return pd.read_csv("data/sample_sales.csv")

df = load_df()

# Basic checks
if "date" not in df.columns or "sales" not in df.columns:
    st.error("CSV must contain at least 'date' and 'sales'. Optional: 'store_id','ad_spend','promo_flag'.")
    st.stop()

# Cleaning
df["date"] = pd.to_datetime(df["date"], errors="coerce")
df = df.dropna(subset=["date","sales"]).sort_values("date").reset_index(drop=True)

# Store selection (if multi-store present)
store_col = None
if "store_id" in df.columns:
    store_col = "store_id"
    stores = ["(All stores - aggregated)"] + sorted(map(str, df["store_id"].dropna().unique().tolist()))
    choose = st.selectbox("Store", stores)
    if choose != "(All stores - aggregated)":
        use_df = df[df["store_id"].astype(str) == choose].copy()
    else:
        # aggregate by date
        use_df = df.groupby("date", as_index=False).agg({"sales":"sum", **({} if "ad_spend" not in df.columns else {"ad_spend":"sum"}), **({} if "promo_flag" not in df.columns else {"promo_flag":"max"})})
else:
    use_df = df.copy()

st.write("### Data Preview", use_df.head())

if len(use_df) < 10:
    st.warning("Tip: Add more rows (≥ 20) for better forecasts. The app will still run with safeguards.")

# ---- Feature engineering ----
work = use_df.copy()
work["dayofweek"] = work["date"].dt.dayofweek
work["month"] = work["date"].dt.month

if "ad_spend" not in work.columns:
    work["ad_spend"] = np.nan
if "promo_flag" not in work.columns:
    work["promo_flag"] = np.nan

# Lags
use_lag7 = len(work) >= 8
work["lag_1"] = work["sales"].shift(1)
if use_lag7:
    work["lag_7"] = work["sales"].shift(7)

feature_cols = ["dayofweek","month","lag_1","ad_spend","promo_flag"] + (["lag_7"] if use_lag7 else [])
work = work.dropna(subset=feature_cols+["sales"]).reset_index(drop=True)

# ---- Split ----
def safe_split(w: pd.DataFrame):
    if len(w) < 3:
        return w.iloc[:0], w.iloc[:0], w["sales"].iloc[:0], w["sales"].iloc[:0]
    test_size = max(1, min( max(7, int(0.2*len(w))), len(w)-1 ))
    tr, te = w.iloc[:-test_size], w.iloc[-test_size:]
    return tr[feature_cols], te[feature_cols], tr["sales"], te["sales"]

X_train, X_test, y_train, y_test = safe_split(work)

# ---- Training / Evaluation ----
def _rmse(y_true, y_pred):
    return float(np.sqrt(mean_squared_error(y_true, y_pred)))

trained_model = None
metrics = {"MAE": None, "RMSE": None}

if len(X_train) == 0:
    # fallback baseline evaluation if cannot train
    season = 7 if use_lag7 else 1
    yhat_test = work["sales"].shift(season).iloc[-len(y_test):].fillna(method="bfill").values if len(y_test) else np.array([])
    if len(y_test):
        metrics["MAE"] = mean_absolute_error(y_test.values, yhat_test)
        metrics["RMSE"] = _rmse(y_test.values, yhat_test)
    model_used = "Baseline"
else:
    if model_choice.startswith("LightGBM") and HAS_LGBM:
        trained_model = LGBMRegressor(n_estimators=500, learning_rate=0.05, subsample=0.9, colsample_bytree=0.9, random_state=42)
    elif model_choice.startswith("Baseline"):
        trained_model = None
    else:
        trained_model = RandomForestRegressor(n_estimators=400, random_state=42)
    # Evaluate
    if trained_model is None: # Baseline
        season = 7 if use_lag7 else 1
        yhat_test = work["sales"].shift(season).iloc[-len(y_test):].fillna(method="bfill").values
    else:
        trained_model.fit(X_train, y_train)
        yhat_test = trained_model.predict(X_test)
    metrics["MAE"] = mean_absolute_error(y_test, yhat_test) if len(y_test) else None
    metrics["RMSE"] = _rmse(y_test, yhat_test) if len(y_test) else None
    model_used = ("LightGBM" if (model_choice.startswith("LightGBM") and HAS_LGBM) else ("RandomForest" if trained_model is not None else "Baseline"))

st.subheader(f"Model Evaluation ({model_used})")
if metrics["MAE"] is not None:
    c1, c2 = st.columns(2)
    with c1: st.metric("Mean Absolute Error", f"{metrics['MAE']:.2f}")
    with c2: st.metric("Root Mean Square Error", f"{metrics['RMSE']:.2f}")
else:
    st.info("Not enough data to compute validation metrics.")

# ---- Forecast future ----
last_date = use_df["date"].max()
future_dates = pd.date_range(last_date + timedelta(days=1), periods=horizon, freq="D")
future = pd.DataFrame({"date": future_dates, "dayofweek": future_dates.dayofweek, "month": future_dates.month})

last_ad = work["ad_spend"].ffill().bfill().iloc[-1] if work["ad_spend"].notna().any() else 500
last_promo = int(pd.Series(work["promo_flag"]).ffill().bfill().iloc[-1]) if work["promo_flag"].notna().any() else 0
future["ad_spend"] = last_ad
future["promo_flag"] = last_promo
future["lag_1"] = work["sales"].iloc[-1] if len(work) else np.nan
if use_lag7:
    future["lag_7"] = work["sales"].iloc[-7] if len(work) >= 7 else work["sales"].iloc[-1]

# Use model or baseline
if trained_model is not None:
    future["forecast"] = trained_model.predict(future[feature_cols])
else:
    if use_lag7 and len(work) >= 7:
        last_week = work["sales"].iloc[-7:].values
        reps = int(np.ceil(horizon/7))
        future["forecast"] = np.tile(last_week, reps)[:horizon]
    else:
        future["forecast"] = work["sales"].iloc[-1] if len(work) else 0.0

# Prediction intervals from residual std (simple)
lower = upper = None
if show_ci and metrics["RMSE"] is not None and len(X_test) > 0:
    sigma = metrics["RMSE"]
    # Z for confidence
    from scipy.stats import norm
    z = norm.ppf(0.5 + ci_alpha/200.0)
    lower = future["forecast"] - z * sigma
    upper = future["forecast"] + z * sigma

# ---- Plotly chart ----
hist = use_df[["date","sales"]].rename(columns={"sales":"Actual"})
fut = future[["date","forecast"]].rename(columns={"forecast":"Forecast"})
fig = go.Figure()
fig.add_trace(go.Scatter(x=hist["date"], y=hist["Actual"], mode="lines", name="Actual"))
fig.add_trace(go.Scatter(x=fut["date"], y=fut["Forecast"], mode="lines+markers", name="Forecast"))
if lower is not None:
    fig.add_trace(go.Scatter(x=fut["date"], y=upper, mode="lines", name=f"{ci_alpha}% Upper", line=dict(dash="dash")))
    fig.add_trace(go.Scatter(x=fut["date"], y=lower, mode="lines", name=f"{ci_alpha}% Lower", line=dict(dash="dash")))
fig.update_layout(title="Actual Sales vs Forecast", xaxis_title="Date", yaxis_title="Sales", xaxis=dict(rangeslider=dict(visible=True)))
st.plotly_chart(fig, use_container_width=True)

# ---- Exports ----
# CSV
csv_bytes = fut.rename(columns={"Forecast":"forecast"}).to_csv(index=False).encode()
st.download_button("⬇️ Download Forecast (CSV)", data=csv_bytes, file_name=f"{download_name}.csv", mime="text/csv")

# Excel
def build_excel_bytes():
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        hist.to_excel(writer, sheet_name="Actuals", index=False)
        fut.to_excel(writer, sheet_name="Forecast", index=False)
        if metrics["MAE"] is not None:
            pd.DataFrame([metrics]).to_excel(writer, sheet_name="Metrics", index=False)
    return output.getvalue()

if HAS_XLSX:
    st.download_button("⬇️ Download Full Report (Excel)", data=build_excel_bytes(), file_name=f"{download_name}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
else:
    st.caption("Install 'xlsxwriter' to enable Excel export.")

# PDF (simple text summary)
def build_pdf_bytes():
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    y = height - 40
    def line(txt):
        nonlocal y
        c.drawString(40, y, txt)
        y -= 20
    c.setFont("Helvetica-Bold", 14)
    line("Sales Forecast Report")
    c.setFont("Helvetica", 11)
    line(f"Model: {model_used}")
    if metrics["MAE"] is not None:
        line(f"MAE: {metrics['MAE']:.2f}")
        line(f"RMSE: {metrics['RMSE']:.2f}")
    line("")
    line("Next periods forecast:")
    for d,v in zip(fut['date'].dt.strftime('%Y-%m-%d'), fut['Forecast']):
        line(f"  {d}: {v:.2f}")
        if y < 60:
            c.showPage(); y = height - 40
    c.showPage()
    c.save()
    pdf = buf.getvalue()
    buf.close()
    return pdf

if HAS_PDF:
    st.download_button("⬇️ Download Summary (PDF)", data=build_pdf_bytes(), file_name=f"{download_name}.pdf", mime="application/pdf")
else:
    st.caption("Install 'reportlab' to enable PDF export.")

st.success("Ready. Tweak controls in the sidebar, upload your own CSV, and export results!")
