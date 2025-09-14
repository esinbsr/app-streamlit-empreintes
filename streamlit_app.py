import streamlit as st
import numpy as np
from PIL import Image, ExifTags
import os
from datetime import datetime
from sqlalchemy import Table, Column, Integer, String, Float, MetaData, ForeignKey
from sqlalchemy.orm import sessionmaker
from keras.models import load_model
import geocoder

# configuration  ***************************************************************
st.set_page_config(page_title="Identification d'empreintes animales 🐾", layout="wide")

MODEL_PATH = "./empreintes_model.keras"
IMG_SIZE = (224, 224)
UPLOAD_DIR = "validated_images"
os.makedirs(UPLOAD_DIR, exist_ok=True)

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
    Column('image_link', String)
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
st.title("Identification d'empreintes animales 🐾")
st.write("## Choisis une méthode :")

col1, col2 = st.columns(2)
uploaded_image = None

with col1:
    st.markdown('<h3 class="method-box">📷 Caméra</h3>', unsafe_allow_html=True)
    uploaded_image = st.camera_input("Prends une photo de l’empreinte")

with col2:
    st.markdown('<h3 class="method-box">📂 Téléverser une image</h3>', unsafe_allow_html=True)
    uploaded_image = st.file_uploader("Téléverse une image", type=["png", "jpg", "jpeg"])

# traitement image 
if uploaded_image is not None:
    image = Image.open(uploaded_image).convert("RGB")
    st.image(image, caption="Image sélectionnée", use_container_width=True)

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

    st.success(f"C'est un {pred_class_name} avec {pred_confidence:.2f}% de confiance !")

    query = session.query(species_table).filter_by(species_name=pred_class_name).first()
    species_id = query.species_id if query else None

    if query:
        st.markdown(f"""
        <div class="species-card">
            <h3>{pred_class_name} 🐾</h3>
            <p><span class="label">Nom scientifique :</span> {query.latin_name}</p>
            <p><span class="label">Description :</span> {query.description}</p>
            <p><span class="label">Famille :</span> {query.family}</p>
            <p><span class="label">Taille / habitat :</span> {query.size} / {query.habitat}</p>
            <p><span class="label">Région :</span> {query.region}</p>
            <p><span class="label">Fun fact :</span> {query.fun_fact}</p>
        </div>
        """, unsafe_allow_html=True)
        st.image(query.image_link, use_container_width=True)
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
