import streamlit as st
from keras.models import load_model
from PIL import ImageOps, Image 
import numpy as np 
import pandas as pd
import os
from testapp import get_image_metadata
import uuid
import espèces



# Charger tes logos
logo_vert = Image.open("logo_vert.png")
logo_blanc = Image.open("logo_blanc.png")
wild_logo = Image.open("wildaware-high-resolution-color-logo.png")

st.set_page_config(page_title="WildAiPrint", layout="wide")


# --- SIDEBAR ---
st.sidebar.image(logo_vert, width=150)
st.sidebar.title("To know them is to love them")

choix = st.sidebar.radio("Aller à :", ["Accueil", "Les espèces reconnaissables"])

if choix == "Accueil":
    #interface 
    st.image(wild_logo, width="stretch")
    st.markdown("""
        <style>
        .stApp {
            background-color: #e7ede4;
            color: #354a2f;
        }
        </style>
    """, unsafe_allow_html=True)
    # --- HEADER ---
    col1, col2 = st.columns([1,4])
    with col1:
        st.image(logo_blanc, width=100)
    with col2:
        st.markdown('<h1 style="color:#30c48d;">WildAiPrint</h1>', unsafe_allow_html=True)
        st.subheader("Ton guide intelligent pour identifier les traces animales 🐾")

    st.markdown("---")

    #uploadfile
    st.markdown("### 📸 Importes ou captures une empreinte")
    st.markdown('Prends bien en photo une seule empreinte bien nette, pas une traînée ou plusieurs à la fois!')

    st.markdown("""
        <style>
        /* Upload container */
        section[data-testid="stFileUploader"] {
            border: 2px dashed #30c48d;
            background-color: #ffffff;
            border-radius: 12px;
            padding: 1em;
        }
        </style>
    """, unsafe_allow_html=True)


    flex = st.container(horizontal=True, horizontal_alignment="right")
    uploaded_file = flex.file_uploader('', type=['jpeg', 'img', 'png', 'jpg'])
    camera_image = flex.camera_input(label = '')

    #load model 
    model = load_model(r"C:\Users\Utilisateur\Desktop\wildia\modeltest.keras", safe_mode=False)

    #load classe
    classes= pd.read_csv(r"C:\Users\Utilisateur\Desktop\wildia\app\table_app.csv")
    class_names = classes.iloc[:, 0].tolist()
    users_img = pd.DataFrame(columns=["Image_links", "prediction", "Confidence", "DateTime", "Latitude", "Longitude"])


    st.markdown("""
        <style>
        /* Boutons */
        div.stButton > button {
            background-color: #30c48d;
            color: white;
            border-radius: 10px;
            padding: 0.6em 1.2em;
            border: none;
            font-weight: bold;
        }
        div.stButton > button:hover {
            background-color: #386c5f;
            color: #ffffff;
        }
                
        /* Encadrés de résultat */
        .stSuccess, .stInfo, .stError {
            border-radius: 12px;
            color: #354a2f;
            padding: 12px;
            font-size: 16px;
        }
        </style>
    """, unsafe_allow_html=True)

    if st.button("Prediction"):
        # Déterminer la source d'image
        img_source = uploaded_file or camera_image
        if img_source:
            image = Image.open(img_source).convert("RGB")

            # Préparation des données pour le modèle
            data = np.ndarray(shape=(1, 128, 128, 3), dtype=np.float32)
            image_fit = ImageOps.fit(image, (128, 128), Image.Resampling.LANCZOS)
            image_array = np.asarray(image_fit)

            # Normalisation comme pendant l'entraînement
            normalized_image_array = image_array.astype(np.float32) / 255.0
            data[0] = normalized_image_array

            # Prédiction
            prediction = model.predict(data)
            predicted_class = np.argmax(prediction, axis=1)[0]
            predicted_label = class_names[predicted_class]
            confidence = float(np.max(prediction)) * 100
            
            # Résultats
            description = classes.loc[classes['Espèce'] == predicted_label, 'Description'].iloc[0]
            image_path = classes.loc[classes['Espèce'] == predicted_label, 'Image'].iloc[0]

            if confidence == 0:
                st.image(image_fit)
                st.error("L'empreinte n'a pas été reconnue, désolé.")
            else :
                flex = st.container(horizontal=True, vertical_alignment="center", horizontal_alignment= "center" )
                flex.image(Image.open(image_path).resize((300, 300)))
                flex.image(image_fit.resize((300, 300)))

                flexx = st.container(horizontal=True, horizontal_alignment="right")
                flexx.success(f"Ces empreintes ont été laissées par un(e) **{predicted_label}**")
                flexx.info(f"Confiance du modèle : {confidence:.2f}%")

                st.info(f"**{description}**")


            # Sauvegarde de l'image
        os.makedirs("images_uploads", exist_ok=True)
        filename = os.path.basename(img_source.name) if hasattr(img_source, "name") else f"{uuid.uuid4()}.png"
        save_path = os.path.join("images_uploads", filename)
        image_fit.save(save_path)

        # Sauvegarde dans users_img si confiance suffisante
        if confidence > 80:
            meta = get_image_metadata(image_fit)
            new_row = {
                "Image_links": save_path,
                "prediction": prediction,
                "Confidence": confidence,
                "DateTime": meta["DateTime"],
                "Latitude": meta["Latitude"],
                "Longitude": meta["Longitude"]
            }
                
            try:
                users_img
            except NameError:
                users_img = pd.DataFrame(columns=new_row.keys())

                users_img = pd.concat([users_img, pd.DataFrame([new_row])], ignore_index=True)
                #st.success("Image enregistrée dans users_img")
        
elif choix == "Les espèces reconnaissables":
    espèces.show()


