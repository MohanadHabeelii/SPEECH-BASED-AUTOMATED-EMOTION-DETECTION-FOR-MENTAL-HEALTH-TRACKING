# Speech-Based Automated Emotion Detection

An AI-powered speech emotion recognition system that analyzes vocal patterns to classify emotional states and support mental health monitoring workflows.

## Project Overview

This project provides an end-to-end web application that utilizes machine learning to process audio inputs and predict emotional states. By integrating advanced deep learning models with a responsive frontend, the system enables users to record or upload voice snippets for real-time emotion analysis. The goal is to provide continuous, non-invasive mental health monitoring through speech analysis.

## Key Features

- **Audio Processing**: Secure audio upload, segmentation, and automated feature extraction from voice recordings.
- **Machine Learning Inference**: Real-time emotion classification using a tuned deep learning model.
- **Role-Based Access Control**: Different dashboards and functionality for patients, doctors, and system administrators.
- **Appointment Booking**: Built-in scheduling system allowing users to book sessions with specialists.
- **Patient History tracking**: Secure record-keeping of predicted emotional states for long-term health tracking.

## System Architecture

The application is structured into clearly separated components:
- `src/app`: The main Flask web application containing routing, views, templates, and static assets.
- `src/app/ml_model.py`: The interface to the trained TensorFlow/Keras and Scikit-Learn models.
- `models/`: Stored serialized models (`.h5`, `.keras`, `.pkl`) loaded by the backend.
- `notebooks/`: Jupyter Notebook containing the training pipeline (Hybrid CNN + Bi-LSTM / SVM / RNN).
- `data/`: The root directory for audio dataset (e.g., TESS/RAVDESS).

## Technology Stack

- **Backend**: Python, Flask, SQLAlchemy, SQLite
- **Machine Learning**: TensorFlow, Keras, Scikit-Learn, Librosa
- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5

## Machine Learning Approach

The speech emotion recognition pipeline relies on extracting spectral features (e.g., MFCCs, Mel-spectrograms) from audio files. 

1. **Feature Extraction**: Using `librosa` to analyze the frequency and time-domain characteristics of the voice data.
2. **Model Architecture**: The core emotion classifier explores a hybrid approach including Convolutional Neural Networks (CNN) for spatial feature maps and Bidirectional Long Short-Term Memory (Bi-LSTM) networks for sequential dependencies. 
3. **Inference**: The `best_emotion_model.h5` and `label_encoder.pkl` are loaded into memory upon application startup, allowing predictions on new user input immediately.

## Installation

### Prerequisites
- Python 3.8+
- pip (Python package installer)

### Setup Instructions

1. Clone the repository and navigate to the root directory.
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Verify the required models exist in the `models/` directory.

## Configuration

The application uses environment variables for configuration. You can create a `.env` file in the `src/` directory based on the following keys:
- `FLASK_CONFIG`: Environment name (e.g. `production` or `development`)
- `SECRET_KEY`: Flask session secret key
- `DATABASE_URL`: Optional custom database URI (defaults to `instance/speech_emotion.db`)

## Usage

1. Initialize the application from the `src` directory:
   ```bash
   cd src
   python run.py
   ```
2. The web server will start, typically at `http://localhost:5000`.
3. Open a browser and navigate to the URL.
4. **Admin Access**: Upon first run, an admin user is seeded automatically. You can log in with username `admin` and password `12345` (change this immediately in a production environment).

## License

This project is open-source and available under standard MIT License terms.
