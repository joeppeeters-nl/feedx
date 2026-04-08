import streamlit as st
import pandas as pd
from utils.style import CHART_COLORS


def render():
    st.title("Experiment designer")
    st.markdown("Beantwoord een paar vragen over je feed en doelstelling. Wij stellen het experiment voor je in.")
    st.markdown("---")

    # Stap 1
    st.markdown("### Stap 1 — Je feed")
    c1, c2 = st.columns(2)
    with c1:
        n_items = st.number_input(
            "Hoeveel producten zitten er in je feed?",
            min_value=100,
            max_value=100000,
            value=1000,
            step=100,
            help="Vul het totale aantal actieve producten in. Minimaal 1.000 is aanbevolen.",
        )
    with c2:
        primary_metric = st.selectbox(
            "Wat wil je verbeteren?",
            ["clicks", "impressions", "conversions", "revenue"],
            format_func=lambda x: {
                "clicks": "Klikken (aanbevolen)",
                "impressions": "Vertoningen",
                "conversions": "Conversies",
                "revenue": "Omzet",
            }[x],
            help="Kies de metric die je wilt optimaliseren. Klikken werkt het beste voor de meeste feeds.",
        )

    st.markdown("---")

    # Stap 2
    st.markdown("### Stap 2 — Looptijd")
    c3, c4 = st.columns(2)
    with c3:
        runtime_weeks = st.slider(
            "Hoe lang wil je het experiment laten lopen?",
            min_value=2,
            max_value=24,
            value=8,
            format="%d weken",
            help="Langer = betrouwbaarder resultaat. 6–8 weken is een goede start.",
        )
    with c4:
        pretest_weeks = st.slider(
            "Hoeveel weken historische data heb je?",
            min_value=2,
            max_value=12,
            value=4,
            format="%d weken",
            help="FeedX gebruikt historische data om het experiment nauwkeuriger te maken. 4 weken is minimaal.",
        )

    st.markdown("---")

    # Stap 3
    st.markdown("### Stap 3 — Experiment type")
    is_crossover = st.toggle(
        "Gebruik crossover design (aanbevolen)",
        value=True,
        help="Bij een crossover design wisselen treatment en control halverwege. Dit levert betrouwbaardere resultaten op met minder producten.",
    )

    if is_crossover:
        st.info("Bij een crossover design worden de groepen halverwege omgewisseld. Hierdoor heb je minder producten nodig voor hetzelfde resultaat.")
        washout_weeks = 1
    else:
        st.info("Bij een parallel design blijven de groepen gedurende het hele experiment hetzelfde. Hiervoor heb je meer producten nodig.")
        washout_weeks = 0

    # Geavanceerde instellingen
    with st.expander("Geavanceerde instellingen (optioneel)"):
        st.markdown("Deze instellingen zijn voor gevorderde gebruikers. De standaardwaarden werken goed voor de meeste experimenten.")
        gc1, gc2 = st.columns(2)
        with gc1:
            if is_crossover:
                washout_weeks = st.slider(
                    "Overgangsweken (washout)",
                    min_value=0,
                    max_value=4,
                    value=1,
                    help="Aantal weken na de wissel die niet worden meegeteld, om naijleffecten te vermijden.",
                )
            pre_trim = st.slider(
                "Uitschieters bovenaan weggooien (%)",
                min_value=0.0,
                max_value=10.0,
                value=0.1,
                step=0.1,
                help="Producten met extreem hoge waarden worden uitgesloten van het experiment.",
            )
        with gc2:
            pre_trim_bottom = st.slider(
                "Uitschieters onderaan weggooien (%)",
                min_value=0.0,
                max_value=10.0,
                value=0.0,
                step=0.1,
                help="Producten met extreem lage waarden worden uitgesloten van het experiment.",
            )
            post_trim = st.slider(
                "Analyse-trimming (%)",
                min_value=0.0,
                max_value=10.0,
                value=10.0,
                step=0.5,
                help="Percentage uitschieters dat na afloop van het experiment wordt uitgesloten bij de analyse.",
            )

    # Defaults als geavanceerd niet geopend
    if "pre_trim" not in dir():
        pre_trim = 0.1
    if "pre_trim_bottom" not in dir():
        pre_trim_bottom = 0.0
    if "post_trim" not in dir():
        post_trim = 10.0

    st.markdown("---")

    # Samenvatting
    effectieve_weken = runtime_weeks - washout_weeks if is_crossover else runtime_weeks
    items_na_trim = int(n_items * (1 - pre_trim / 100))

    col_sum, col_btn = st.columns([3, 1])
    with col_sum:
        st.markdown("**Samenvatting van je experiment:**")
        col_a, col_b, col_c = st.columns(3)
        with col_a:
            st.metric("Type", "Crossover" if is_crossover else "Parallel")
            st.metric("Looptijd", f"{runtime_weeks} weken")
        with col_b:
            st.metric("Effectieve weken", f"{effectieve_weken}")
            st.metric("Historische data", f"{pretest_weeks} weken")
        with col_c:
            st.metric("Producten", f"{items_na_trim:,}")
            st.metric("Doelmetric", primary_metric.capitalize())

    with col_btn:
        st.markdown("<br><br>", unsafe_allow_html=True)
        genereer = st.button("Genereer experiment", type="primary", use_container_width=True)

    if genereer:
        try:
            from feedx.experiment_design import ExperimentDesign

            design = ExperimentDesign(
                n_items_before_trimming=n_items,
                runtime_weeks=runtime_weeks,
                pretest_weeks=pretest_weeks,
                is_crossover=is_crossover,
                crossover_washout_weeks=washout_weeks,
                primary_metric=primary_metric,
                pre_trim_top_percentile=pre_trim / 100,
                pre_trim_bottom_percentile=pre_trim_bottom / 100,
                post_trim_percentile=post_trim / 100,
            )

            st.session_state["design"] = design
            st.success("Je experiment is klaar. Ga naar **Simulaties** om te controleren of het design betrouwbaar genoeg is.")

        except Exception as e:
            import traceback
            st.error(f"Er ging iets mis: {e}")
            st.code(traceback.format_exc())
