import streamlit as st
import numpy as np
from PIL import Image, ExifTags
import os
from datetime import datetime
from sqlalchemy import Table, Column, Integer, String, Float, MetaData, ForeignKey
from sqlalchemy.orm import sessionmaker
from keras.models import load_model
import geocoder
import espece

# configuration  ***************************************************************
st.set_page_config(page_title="Identification d'empreintes animales (icône 🐾)", layout="wide")



MODEL_PATH = "./empreintes_model.keras"
IMG_SIZE = (224, 224)
UPLOAD_DIR = "validated_images"
os.makedirs(UPLOAD_DIR, exist_ok=True)
logo_vert = Image.open("./assets/img/logo.png")

# --- SIDEBAR ---
st.sidebar.image(logo_vert, width=150)
st.sidebar.title("To know them is to love them")

choix = st.sidebar.radio("Aller à :", ["Accueil", "Les espèces reconnaissables"])

# chargement de css ***************************************************************
def local_css(file_name):
    with open(file_name) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

local_css("./assets/style.css")

# chargement du modèle ***************************************************************
model = load_model(MODEL_PATH)

class_names = [
    'Castor', 'Chat', 'Chien', 'Coyote', 'Ecureuil', 'Lapin', 'Loup',
    'Lynx', 'Ours', 'Puma', 'Rat', 'Raton laveur', 'Renard'
]

# connexion bdd ***************************************************************
conn = st.connection("empreintes_db", type="sql")
engine = conn.engine
metadata = MetaData()

species_table = Table(
    'species', metadata,
    Column('species_id', Integer, primary_key=True),
    Column('species_name', String),
    Column('latin_name', String),
    Column('description', String),
    Column('family', String),
    Column('size', String),
    Column('habitat', String),
    Column('region', String),
    Column('fun_fact', String),
    Column('image_link', String),
    Column('image_classe_link', String)
)

user_images_table = Table(
    'user_images', metadata,
    Column('image_id', Integer, primary_key=True),
    Column('image_link', String),
    Column('predicted_class', String),
    Column('confidence', Float),
    Column('datetime', String),
    Column('latitude', Float),
    Column('longitude', Float),
    Column('species_id', Integer, ForeignKey('species.species_id'))
)

Session = sessionmaker(bind=engine)
session = Session()

# ---------------- Fonction GPS EXIF ----------------
def get_gps_from_exif(img):
    try:
        exif_data = img._getexif()
        if not exif_data:
            return None, None
        exif = {ExifTags.TAGS.get(k): v for k, v in exif_data.items() if k in ExifTags.TAGS}
        gps_info = exif.get("GPSInfo")
        if not gps_info:
            return None, None

        def convert_to_degrees(value):
            d, m, s = value
            return float(d) + float(m)/60 + float(s)/3600

        lat = convert_to_degrees(gps_info[2])
        if gps_info[1] != 'N':
            lat = -lat
        lon = convert_to_degrees(gps_info[4])
        if gps_info[3] != 'E':
            lon = -lon
        return lat, lon
    except:
        return None, None

# interface ***************************************************************

if choix == "Accueil":

    st.markdown('<html lang="fr">', unsafe_allow_html=True)


    st.title("Identification d'empreintes animales")
    st.subheader("Choisis une méthode :")

    col1, col2 = st.columns(2)
    uploaded_image = None

    with col1:
        st.header("Caméra")
        uploaded_image = st.camera_input("Prends une photo de l’empreinte (ouvrir caméra)")

    with col2:
        st.header("Téléverser une image")
        uploaded_image = st.file_uploader("Téléverse une image (sélectionne un fichier)", type=["png", "jpg", "jpeg"])

    # traitement image 
    if uploaded_image is not None:
        image = Image.open(uploaded_image).convert("RGB")
        st.image(image, caption="Image sélectionnée (photo de l'empreinte)", use_container_width=True)

        latitude, longitude = get_gps_from_exif(image)
        if latitude is None or longitude is None:
            g = geocoder.ip('me')
            if g.ok:
                latitude, longitude = g.latlng
            else:
                latitude, longitude = None, None

        img_array = np.array(image.resize(IMG_SIZE)) / 255.0
        img_array = np.expand_dims(img_array, axis=0)

        preds = model.predict(img_array)
        pred_index = np.argmax(preds)
        pred_confidence = float(preds[0][pred_index] * 100)
        pred_class_name = class_names[pred_index]

        st.success(f"C'est un {pred_class_name} avec {pred_confidence:.2f}% de confiance.")

        query = session.query(species_table).filter_by(species_name=pred_class_name).first()
        species_id = query.species_id if query else None

        if query:
            st.subheader(f"{pred_class_name}")
            st.markdown(f"**Nom scientifique :** {query.latin_name}")
            st.markdown(f"**Description :** {query.description}")
            st.markdown(f"**Famille :** {query.family}")
            st.markdown(f"**Taille / habitat :** {query.size} / {query.habitat}")
            st.markdown(f"**Région :** {query.region}")
            st.markdown(f"**Fun fact :** {query.fun_fact}")
            st.image(query.image_classe_link, caption=f"Photo représentative de l'espèce : {pred_class_name}", use_container_width=True)
        else:
            st.warning("Aucune information trouvée dans la base pour cette espèce.")

        if pred_confidence >= 70:
            save_path = os.path.join(UPLOAD_DIR, f"{pred_class_name}_{np.random.randint(1000)}.png")
            image.save(save_path)

            insert_stmt = user_images_table.insert().values(
                predicted_class=pred_class_name,
                image_link=save_path,
                confidence=pred_confidence,
                datetime=datetime.now().isoformat(),
                latitude=latitude,
                longitude=longitude,
                species_id=species_id
            )
            session.execute(insert_stmt)
            session.commit()

elif choix == "Les espèces reconnaissables":
    import espece
    espece.show(engine, species_table)
