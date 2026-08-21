import os
import pickle
from tensorflow.keras.models import load_model

BASEDIR      = os.path.abspath(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
# point to your new HDF5 model
MODEL_PATH   = os.path.join(BASEDIR, 'models', 'best_emotion_model.h5')
ENCODER_PATH = os.path.join(BASEDIR, 'models', 'label_encoder.pkl')

# load the Keras model
model = load_model(MODEL_PATH)

# load the existing LabelEncoder (your classes order must match training)
with open(ENCODER_PATH, 'rb') as f:
    label_encoder = pickle.load(f)
