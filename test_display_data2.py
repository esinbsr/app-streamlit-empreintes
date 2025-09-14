import streamlit as st

conn = st.connection('empreintes_db', type='sql')

st.title("Catalogue des espèces")

rows = conn.query("SELECT * FROM species", ttl=600)

# Parcours et affichage
for row in rows.itertuples(index=False):
    with st.container():
        st.subheader(row.species_name)   
        st.markdown(f"**Nom latin :** {row.latin_name}")
        st.markdown(f"**Description :** {row.description}")  
        st.markdown(f"**Famille :** {row.family}")
        st.markdown(f"**Taille :** {row.size}")
        st.markdown(f"**Habitat :** {row.habitat}")
        st.markdown(f"**Region:** {row.region}")
        st.markdown(f"**Fait étonnant :** {row.fun_fact}")
        st.image(row.image_link, width=200)  
        st.divider()