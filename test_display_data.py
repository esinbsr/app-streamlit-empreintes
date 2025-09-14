import streamlit as st
import sqlite3
import os

st.title('Affichage des données')

# je récupère ma bdd
db_path = os.path.join('..', 'data', 'empreintes.db')

# je crée la connexion à la bdd
conn = sqlite3.connect(db_path, check_same_thread=False)

# j'utilise cursor pour exécuter des requêtes sql
cursor = conn.cursor()

# fonction qui récupère les données d'empreintes depuis ma bdd et les affiche
def displayInfo():
    cursor.execute('SELECT * FROM species')
    rows = cursor.fetchall()

    col_names = []                   
    for description in cursor.description:  
        col_name = description[0]  
        col_names.append(col_name)   

    for row in rows :
        data = dict(zip(col_names, row)) # zip crée pair / valeur : avec nom colonne / valeur; dict transforme le résultat en dictionnaire
        st.subheader(data["species_name"])
        st.write(f"**Nom latin :** {data['latin_name']}")
        st.write(f"**Famille :** {data['family']}")
        st.write(f"**Taille :** {data['size']}")
        st.write(f"**Région :** {data['region']}")
        st.write(f"**Habitat :** {data['habitat']}")
        st.write(f"**Fun fact :** {data['fun_fact']}")
        st.image(data['image_link'])
        st.markdown('---')

displayInfo()
conn.close()