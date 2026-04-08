import streamlit as st
import pandas as pd
import os
import io
import base64
import requests
from PIL import Image


def _api_key():
    return os.getenv("GOOGLE_API_KEY", "")


def render():
    st.title("Creatief lab")
    st.markdown("Upload je productfeed en genereer automatisch alternatieve afbeeldingen met Google Imagen 4.")
    st.markdown("---")

    # Stap 1: feed uploaden
    st.markdown("### Stap 1 — Upload je feed")
    st.markdown("Upload een CSV of TSV met productdata. Verplichte kolom: `image_link`. Handig om ook `title` en `description` mee te geven.")

    uploaded = st.file_uploader("Productfeed (CSV of TSV)", type=["csv", "tsv"])

    if uploaded is None:
        st.info("Geen feed geüpload. Je kunt ook een voorbeeld-feed genereren om de werking te testen.")
        if st.button("Gebruik voorbeeldfeed"):
            st.session_state["feed"] = _voorbeeld_feed()
            st.rerun()
        return

    sep = "\t" if uploaded.name.endswith(".tsv") else ","
    df = pd.read_csv(uploaded, sep=sep)

    if "image_link" not in df.columns:
        st.error("De feed heeft geen `image_link` kolom. Controleer het bestand en probeer opnieuw.")
        return

    st.session_state["feed"] = df

    _toon_feed_en_genereer(df)


def _toon_feed_en_genereer(df: pd.DataFrame):
    st.markdown("---")
    st.markdown("### Stap 2 — Selecteer producten")

    label_col = "title" if "title" in df.columns else df.columns[0]
    opties = df[label_col].astype(str).tolist()

    geselecteerd = st.multiselect(
        "Kies voor welke producten je een alternatieve afbeelding wil genereren",
        options=range(len(opties)),
        format_func=lambda i: opties[i],
        default=[0] if len(opties) > 0 else [],
    )

    if not geselecteerd:
        return

    st.markdown("---")
    st.markdown("### Stap 3 — Stel de stijl in")

    stijl = st.selectbox(
        "Welke beeldstijl wil je?",
        [
            "Witte achtergrond (productfoto)",
            "Lifestyle — buitenomgeving",
            "Lifestyle — interieur",
            "Studio met kleurverloop achtergrond",
            "Plat neergelegd (flat lay)",
        ],
    )

    extra = st.text_input(
        "Extra instructies (optioneel)",
        placeholder="bijv. 'warm licht', 'zomer sfeer', 'minimalistische stijl'",
    )

    genereer_btn = st.button("Genereer afbeeldingen", type="primary")

    if genereer_btn:
        _genereer_afbeeldingen(df, geselecteerd, label_col, stijl, extra)


def _stijl_naar_prompt(stijl: str, titel: str, beschrijving: str, extra: str) -> str:
    stijl_map = {
        "Witte achtergrond (productfoto)": "professional product photo on a clean white background, studio lighting, sharp focus, e-commerce style",
        "Lifestyle — buitenomgeving": "lifestyle product photo in an outdoor natural setting, warm natural light, aspirational",
        "Lifestyle — interieur": "lifestyle product photo in a modern interior setting, soft warm light, home environment",
        "Studio met kleurverloop achtergrond": "professional product photo on a smooth gradient background, studio lighting, elegant",
        "Plat neergelegd (flat lay)": "flat lay product photography from above, clean background, neatly arranged",
    }
    stijl_omschrijving = stijl_map.get(stijl, "professional product photo")
    prompt = f"{stijl_omschrijving}, product: {titel}"
    if beschrijving:
        prompt += f", {beschrijving[:100]}"
    if extra:
        prompt += f", {extra}"
    return prompt


def _genereer_afbeeldingen(df, geselecteerd, label_col, stijl, extra):
    from google import genai
    from google.genai import types

    api_key = _api_key()
    if not api_key:
        st.error("Geen Google API key gevonden. Stel GOOGLE_API_KEY in als omgevingsvariabele.")
        return

    client = genai.Client(api_key=api_key)

    st.markdown("---")
    st.markdown("### Resultaten")

    for i in geselecteerd:
        rij = df.iloc[i]
        titel = str(rij.get("title", rij[label_col]))
        beschrijving = str(rij.get("description", "")) if "description" in df.columns else ""
        image_url = str(rij.get("image_link", ""))

        st.markdown(f"#### {titel}")

        col_orig, col_nieuw = st.columns(2)

        with col_orig:
            st.markdown("**Origineel**")
            if image_url.startswith("http"):
                try:
                    st.image(image_url, use_container_width=True)
                except Exception:
                    st.warning("Kon originele afbeelding niet laden.")
            else:
                st.info("Geen geldig image_link.")

        with col_nieuw:
            st.markdown("**Gegenereerd**")
            with st.spinner("Imagen genereert afbeelding..."):
                try:
                    prompt = _stijl_naar_prompt(stijl, titel, beschrijving, extra)
                    response = client.models.generate_images(
                        model="imagen-4.0-generate-001",
                        prompt=prompt,
                        config=types.GenerateImagesConfig(number_of_images=1),
                    )
                    img_bytes = response.generated_images[0].image.image_bytes
                    img = Image.open(io.BytesIO(img_bytes))
                    st.image(img, use_container_width=True)

                    # Downloadknop
                    buf = io.BytesIO()
                    img.save(buf, format="PNG")
                    st.download_button(
                        "Download afbeelding",
                        data=buf.getvalue(),
                        file_name=f"{titel[:40].replace(' ', '_')}_imagen.png",
                        mime="image/png",
                    )

                    with st.expander("Gebruikte prompt"):
                        st.code(prompt)

                except Exception as e:
                    st.error(f"Generatie mislukt: {e}")

        st.markdown("---")


def _voorbeeld_feed() -> pd.DataFrame:
    return pd.DataFrame([
        {
            "id": "001",
            "title": "Rode hardloopschoen Nike Air",
            "description": "Lichtgewicht hardloopschoen met air-zool, ideaal voor dagelijks gebruik.",
            "image_link": "https://storage.googleapis.com/gweb-uniblog-publish-prod/images/Google_Shoes_Pixel.width-1200.format-webp.webp",
        },
        {
            "id": "002",
            "title": "Zwarte leren handtas",
            "description": "Klassieke zwarte leren handtas met gouden gespen, handgemaakt.",
            "image_link": "https://upload.wikimedia.org/wikipedia/commons/thumb/5/56/White_shark.jpg/800px-White_shark.jpg",
        },
    ])
