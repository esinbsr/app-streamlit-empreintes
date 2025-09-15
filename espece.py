import streamlit as st
from sqlalchemy import select
from PIL import Image

def show(engine, species_table):
    st.title("Toutes les espèces reconnues")

    conn = engine.connect()

    query = select(species_table)
    result = conn.execute(query).fetchall()

    if not result:
        st.warning("Aucune espèce enregistrée dans la base.")
        return

    cols = st.columns(2)

    for i, row in enumerate(result):
        with cols[i % 2]: 
            st.subheader(row.species_name)
            st.markdown(f"**Nom scientifique :** {row.latin_name}")
            st.markdown(f"**Description :** {row.description}")
            st.markdown(f"**Famille :** {row.family}")
            st.markdown(f"**Taille :** {row.size}")
            st.markdown(f"**Habitat :** {row.habitat}")
            st.markdown(f"**Région :** {row.region}")
            st.markdown(f"**Fun fact :** {row.fun_fact}")

            if row.image_classe_link:
                try:
                    img = Image.open(row.image_classe_link)
                    img = img.resize((300, 300))  # redimensionne en carré
                    st.image(img, caption=f"{row.species_name}")
                except Exception as e:
                    st.warning(f"Impossible de charger l’image : {e}")

            st.divider()
