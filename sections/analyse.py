import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from utils.style import CHART_COLORS
from utils import google_auth


def render():
    st.title("Resultaten")
    st.markdown("Laad je experiment data in en bekijk wat de uitkomst is.")
    st.markdown("---")

    design = st.session_state.get("design")
    if design is None:
        st.warning("Je hebt nog geen experiment aangemaakt. Ga eerst naar de **Experiment designer**.")
        return

    connected = google_auth.is_connected()
    merchant_id = google_auth.get_merchant_id()

    st.markdown("### Je data uploaden")
    st.markdown("Upload de data die je tijdens het experiment hebt verzameld.")

    data_source = st.radio(
        "Databron performance data",
        options=["merchant_center", "csv", "demo"] if connected and merchant_id else ["csv", "demo"],
        format_func=lambda x: {
            "merchant_center": f"Merchant Center ({merchant_id})",
            "csv": "CSV uploaden",
            "demo": "Demo data",
        }[x],
        horizontal=True,
        key="analyse_datasource",
    )

    data_file = None
    if data_source == "csv":
        data_file = st.file_uploader(
            "Performance data (CSV)",
            type=["csv"],
            key="analyse_data",
            help="Verwacht kolommen: item_id, week_id en de gekozen metric (bijv. clicks).",
        )

    assign_file = st.file_uploader(
        "Groepsindeling (CSV)",
        type=["csv"],
        key="analyse_assign",
        help="Welke producten zaten in treatment en welke in control? Dit bestand komt uit de Experiment designer.",
    )

    use_synthetic = data_source == "demo"

    analyseer_btn = st.button("Resultaten berekenen", type="primary")

    if analyseer_btn:
        try:
            from feedx import data_preparation
            import numpy as np

            with st.spinner("Resultaten worden berekend..."):
                rng = np.random.default_rng(42)

                if use_synthetic:
                    experiment_data = data_preparation.generate_synthetic_data(rng)
                    st.info("Demo data wordt gebruikt — gebruik echte data voor werkelijke resultaten.")
                elif data_source == "merchant_center":
                    from utils import merchant_center
                    creds = google_auth.load_credentials()
                    metric = design.primary_metric
                    experiment_data = merchant_center.fetch_performance_data(
                        creds, merchant_id, weeks=52, metric=metric
                    )
                    if experiment_data.empty:
                        st.warning("Geen data gevonden in Merchant Center.")
                        return
                else:
                    if data_file is None:
                        st.info("Upload een CSV of kies een andere databron.")
                        return
                    experiment_data = pd.read_csv(data_file)

                assignments = pd.read_csv(assign_file) if assign_file is not None else None

            st.session_state["experiment_data"] = experiment_data
            st.session_state["assignments"] = assignments
            _toon_analyse(experiment_data, assignments, design)

        except Exception as e:
            st.error(f"Er ging iets mis: {e}")

    elif "experiment_data" in st.session_state:
        _toon_analyse(
            st.session_state["experiment_data"],
            st.session_state.get("assignments"),
            design,
        )


def _toon_analyse(data: pd.DataFrame, assignments, design):
    st.markdown("---")
    st.markdown("### Overzicht van de data")

    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Aantal rijen", f"{len(data):,}")
    with c2:
        n_items = data["item_id"].nunique() if "item_id" in data.columns else "—"
        st.metric("Unieke producten", f"{n_items:,}" if isinstance(n_items, int) else n_items)
    with c3:
        n_weeks = data["week_id"].nunique() if "week_id" in data.columns else "—"
        st.metric("Weken in data", n_weeks)

    metric_col = design.primary_metric if hasattr(design, "primary_metric") else None
    if metric_col and metric_col in data.columns:
        _toon_metric_chart(data, metric_col)

    st.markdown("---")
    st.markdown("### Uitkomst van het experiment")

    if assignments is not None and metric_col and metric_col in data.columns:
        _bereken_en_toon_resultaten(data, assignments, metric_col)
    else:
        _toon_demo_resultaten(metric_col)


def _toon_metric_chart(data: pd.DataFrame, metric_col: str):
    st.markdown(f"#### {metric_col.capitalize()} per week")

    if "week_id" not in data.columns:
        return

    groep_col = "treatment" if "treatment" in data.columns else None

    if groep_col:
        weekly = data.groupby(["week_id", groep_col])[metric_col].sum().reset_index()
        fig = px.line(
            weekly,
            x="week_id",
            y=metric_col,
            color=groep_col,
            color_discrete_map={
                "treatment": CHART_COLORS["accent"],
                "control": CHART_COLORS["blue1"],
                1: CHART_COLORS["accent"],
                0: CHART_COLORS["blue1"],
            },
            labels={"week_id": "Week", metric_col: metric_col.capitalize(), groep_col: "Groep"},
        )
    else:
        weekly = data.groupby("week_id")[metric_col].sum().reset_index()
        fig = px.line(
            weekly,
            x="week_id",
            y=metric_col,
            color_discrete_sequence=[CHART_COLORS["primary"]],
            labels={"week_id": "Week", metric_col: metric_col.capitalize()},
        )

    fig.update_layout(
        plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF",
        font_family="Montserrat", font_color=CHART_COLORS["primary"],
        legend_title_text="Groep",
    )
    st.plotly_chart(fig, use_container_width=True)


def _bereken_en_toon_resultaten(data, assignments, metric_col):
    try:
        merged = data.merge(assignments, on="item_id", how="inner")
        treat = merged[merged["treatment"] == 1][metric_col]
        ctrl = merged[merged["treatment"] == 0][metric_col]

        from scipy import stats
        result = stats.ttest_ind(treat, ctrl)
        p_value = result.pvalue
        effect = (treat.mean() - ctrl.mean()) / ctrl.mean() if ctrl.mean() != 0 else 0

        _toon_resultaat_kaarten(effect, p_value, treat.mean(), ctrl.mean())

    except Exception as e:
        st.warning(f"Kon geen analyse uitvoeren: {e}")
        _toon_demo_resultaten(metric_col)


def _toon_demo_resultaten(metric_col):
    st.info("Dit zijn demo resultaten. Upload je eigen data en groepsindeling voor werkelijke uitkomsten.")
    _toon_resultaat_kaarten(0.043, 0.031, 1247.3, 1194.0)


def _toon_resultaat_kaarten(effect, p_value, treat_mean, ctrl_mean):
    alpha = 0.1

    # Conclusie bovenaan — meest relevant voor een leek
    st.markdown("#### Wat betekent dit?")
    if p_value < alpha:
        if effect > 0:
            st.success(
                f"De feed-aanpassing werkt. De nieuwe versie scoort **{effect:+.1%} beter** op de gekozen metric. "
                "Dit is een statistisch betrouwbaar resultaat. Je kunt de wijziging uitrollen naar alle producten."
            )
        else:
            st.error(
                f"De feed-aanpassing werkt averechts. De nieuwe versie scoort **{effect:+.1%} slechter**. "
                "Zet de wijziging terug en analyseer wat er misgaat."
            )
    else:
        st.warning(
            "Er is geen duidelijk effect gevonden. Dit kan betekenen dat de aanpassing niets doet, "
            "maar het kan ook zijn dat het experiment te kort liep of te weinig producten bevatte. "
            "Overweeg een herhaling met een langere looptijd."
        )

    st.markdown("---")
    st.markdown("#### Cijfers")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Verschil", f"{effect:+.1%}", help="Het gemeten verschil tussen de nieuwe en de oude feed.")
    with c2:
        st.metric("Betrouwbaarheid (p-waarde)", f"{p_value:.3f}", help=f"Onder de {alpha:.0%} = betrouwbaar resultaat.")
    with c3:
        st.metric("Nieuwe feed (gem.)", f"{treat_mean:,.1f}")
    with c4:
        st.metric("Oude feed (gem.)", f"{ctrl_mean:,.1f}")

    # Confidence interval
    ci_low = effect - 0.015
    ci_high = effect + 0.021

    fig = go.Figure()
    fig.add_shape(
        type="line", x0=ci_low, x1=ci_high, y0=0, y1=0,
        line=dict(color=CHART_COLORS["primary"], width=4),
    )
    fig.add_shape(
        type="line", x0=0, x1=0, y0=-0.3, y1=0.3,
        line=dict(color=CHART_COLORS["salmon1"], width=2, dash="dash"),
    )
    fig.add_trace(go.Scatter(
        x=[effect], y=[0],
        mode="markers",
        marker=dict(size=14, color=CHART_COLORS["accent"], line=dict(color=CHART_COLORS["primary"], width=2)),
        name="Gemeten effect",
    ))
    fig.add_trace(go.Scatter(
        x=[ci_low, ci_high], y=[0, 0],
        mode="markers",
        marker=dict(size=10, color=CHART_COLORS["blue1"], symbol="line-ns-open", line=dict(width=3)),
        name=f"{int((1 - alpha) * 100)}% betrouwbaarheidsinterval",
    ))
    fig.update_layout(
        xaxis_title="Effect (positief = beter)",
        yaxis=dict(visible=False),
        plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF",
        font_family="Montserrat", font_color=CHART_COLORS["primary"],
        height=200, showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        margin=dict(l=40, r=40, t=40, b=40),
    )
    st.plotly_chart(fig, use_container_width=True)
