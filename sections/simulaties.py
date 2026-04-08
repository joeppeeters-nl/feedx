import streamlit as st
import pandas as pd
import plotly.express as px
from utils.style import CHART_COLORS
from utils import google_auth


def render():
    st.title("Simulaties")
    st.markdown("Hier testen we of je experiment betrouwbaar genoeg is voordat je het echt uitvoert.")
    st.markdown("---")

    design = st.session_state.get("design")
    if design is None:
        st.warning("Je hebt nog geen experiment aangemaakt. Ga eerst naar de **Experiment designer**.")
        return

    # Huidig design samenvatting
    st.markdown(
        f"<div class='hh-card'>Actief experiment: <strong>{runtime_label(design)}</strong> · "
        f"<strong>{design.n_items_before_trimming:,} producten</strong> · "
        f"Metric: <strong>{design.primary_metric.capitalize()}</strong></div>",
        unsafe_allow_html=True,
    )

    st.markdown("### Je data")

    connected = google_auth.is_connected()
    merchant_id = google_auth.get_merchant_id()

    data_source = st.radio(
        "Databron",
        options=["merchant_center", "csv", "demo"] if connected and merchant_id else ["csv", "demo"],
        format_func=lambda x: {
            "merchant_center": f"Merchant Center ({merchant_id})",
            "csv": "CSV uploaden",
            "demo": "Demo data",
        }[x],
        horizontal=True,
    )

    uploaded = None
    if data_source == "csv":
        uploaded = st.file_uploader(
            "Upload een CSV met historische performance data",
            type=["csv"],
            help="Verwacht kolommen: item_id, week_id en de gekozen metric (bijv. clicks).",
        )

    use_synthetic = data_source == "demo"

    st.markdown("---")
    st.markdown("### Nauwkeurigheid van de simulatie")
    n_simulations = st.select_slider(
        "Hoeveel simulaties wil je uitvoeren?",
        options=[100, 250, 500, 1000, 2000],
        value=500,
        help="Meer simulaties = nauwkeuriger resultaat, maar duurt langer. 500 is een goede balans.",
        format_func=lambda x: {100: "Snel (100)", 250: "Normaal (250)", 500: "Goed (500)", 1000: "Nauwkeurig (1.000)", 2000: "Zeer nauwkeurig (2.000)"}[x],
    )

    run_btn = st.button("Simulaties starten", type="primary")

    if run_btn:
        try:
            from feedx import experiment_simulations, data_preparation
            import numpy as np

            with st.spinner("Simulaties worden uitgevoerd... dit kan even duren."):
                rng = np.random.default_rng(42)

                if use_synthetic:
                    historical_data = data_preparation.generate_synthetic_data(rng)
                elif data_source == "merchant_center":
                    from utils import merchant_center
                    creds = google_auth.load_credentials()
                    metric = design.primary_metric
                    historical_data = merchant_center.fetch_performance_data(
                        creds, merchant_id, weeks=52, metric=metric
                    )
                    if historical_data.empty:
                        st.warning("Geen performance data gevonden in Merchant Center. Controleer je account ID en probeer opnieuw.")
                        return
                else:
                    if uploaded is None:
                        st.info("Upload een CSV of kies een andere databron.")
                        return
                    historical_data = pd.read_csv(uploaded)

                sim = experiment_simulations.SimulationAnalysis(
                    design=design,
                    historical_data=historical_data,
                    n_simulations=int(n_simulations),
                    rng=rng,
                )

            st.session_state["sim"] = sim
            _toon_simulatie_resultaten(sim)

        except Exception as e:
            st.error(f"Er ging iets mis: {e}")

    elif "sim" in st.session_state:
        _toon_simulatie_resultaten(st.session_state["sim"])


def runtime_label(design):
    return f"{design.runtime_weeks} weken"


def _toon_simulatie_resultaten(sim):
    st.markdown("---")
    st.markdown("### Resultaten")

    results = sim.results if hasattr(sim, "results") else {}
    alpha = getattr(sim, "alpha", 0.1)
    power = getattr(sim, "power", 0.8)

    mde = getattr(sim, "minimum_detectable_effect", None)
    fp_rate = results.get("false_positive_rate")
    tp_rate = results.get("true_positive_rate")
    bias = results.get("relative_bias")

    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric(
            "Kleinste detecteerbaar effect",
            f"{mde:.1%}" if mde else "—",
            help="Het kleinste verschil dat dit experiment betrouwbaar kan aantonen.",
        )
    with c2:
        st.metric(
            "Kans op vals alarm",
            f"{fp_rate:.1%}" if fp_rate is not None else "—",
            help=f"Hoe vaak het experiment ten onrechte een effect ziet. Moet onder de {alpha:.0%} blijven.",
        )
    with c3:
        st.metric(
            "Kans op echte detectie",
            f"{tp_rate:.1%}" if tp_rate is not None else "—",
            help=f"Hoe groot de kans is dat een echt effect ook gevonden wordt. Doel: {power:.0%} of hoger.",
        )

    # Validatie oordeel bovenaan
    st.markdown("---")
    if fp_rate is not None and tp_rate is not None:
        if fp_rate <= alpha + 0.01 and tp_rate >= power:
            st.success(
                f"Je experiment is betrouwbaar. De kans op een vals alarm is laag ({fp_rate:.1%}) "
                f"en de kans dat een echt effect wordt gevonden is hoog ({tp_rate:.1%}). "
                "Je kunt veilig live gaan."
            )
        elif fp_rate > alpha + 0.01:
            st.error(
                f"De kans op een vals alarm is te hoog ({fp_rate:.1%}). "
                "Probeer een langere pretest-periode of meer producten in te stellen."
            )
        else:
            st.warning(
                f"De kans op detectie is wat laag ({tp_rate:.1%}). "
                "Overweeg een langere looptijd of meer producten om het experiment krachtiger te maken."
            )
    else:
        st.info("Geen oordeel beschikbaar.")

    # Grafieken
    with st.expander("Technische grafieken bekijken"):
        tab1, tab2 = st.tabs(["P-waarden verdeling", "Effect grootte verdeling"])

        with tab1:
            p_values = results.get("p_values", [])
            if len(p_values) > 0:
                fig = px.histogram(
                    x=p_values,
                    nbins=40,
                    labels={"x": "P-waarde", "y": "Aantal simulaties"},
                    color_discrete_sequence=[CHART_COLORS["blue1"]],
                )
                fig.add_vline(x=alpha, line_dash="dash", line_color=CHART_COLORS["salmon1"],
                              annotation_text=f"Drempelwaarde α = {alpha}")
                fig.update_layout(
                    plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF",
                    font_family="Montserrat", font_color=CHART_COLORS["primary"],
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Geen p-waarden beschikbaar.")

        with tab2:
            effects = results.get("estimated_effects", [])
            if len(effects) > 0:
                fig2 = px.histogram(
                    x=effects,
                    nbins=40,
                    labels={"x": "Geschat effect", "y": "Aantal simulaties"},
                    color_discrete_sequence=[CHART_COLORS["accent"]],
                )
                fig2.update_layout(
                    plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF",
                    font_family="Montserrat", font_color=CHART_COLORS["primary"],
                )
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("Geen effect-schattingen beschikbaar.")
