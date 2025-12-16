import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense, Dropout, Input
import numpy as np
import os
import json

class GestureClassifier:
    def __init__(self, input_shape=(63,), num_classes=3):
        self.model = Sequential([
            Input(shape=input_shape),
            Dense(128, activation='relu'),
            Dropout(0.2),
            Dense(64, activation='relu'),
            Dense(num_classes, activation='softmax')
        ])
        self.model.compile(optimizer='adam',
                           loss='sparse_categorical_crossentropy',
                           metrics=['accuracy'])

    def train(self, X, y, epochs=50):
        # Ensure correct shape
        X = np.array(X, dtype=np.float32)
        y = np.array(y, dtype=np.int32)
        
        print(f"Training with X shape: {X.shape}, y shape: {y.shape}")
        
        if len(X.shape) == 1:
            # Reshape if flattened
            X = X.reshape(-1, 63)
        
        self.model.fit(X, y, epochs=epochs, batch_size=32, verbose=1)

    def save_model(self, path):
        self.model.save(path)

    def load_model(self, path):
        self.model = tf.keras.models.load_model(path)

    def predict(self, landmarks):
        # landmarks: list or np array of shape (63,)
        input_data = np.array([landmarks], dtype=np.float32)
        prediction = self.model.predict(input_data, verbose=0)
        return int(np.argmax(prediction)), float(np.max(prediction))

def train_user_model(user_id):
    user_dir = os.path.join("data", "users", user_id)
    data_path = os.path.join(user_dir, "raw_data.npy")
    
    if not os.path.exists(data_path):
        print("No data found for user.")
        return

    raw_data = np.load(data_path, allow_pickle=True).item()
    
    X = []
    y = []
    label_map = {}
    
    for i, (gesture, landmarks_list) in enumerate(raw_data.items()):
        label_map[i] = gesture
        print(f"Gesture '{gesture}': {len(landmarks_list)} samples")
        for landmarks in landmarks_list:
            # Ensure each landmark is a flat list of 63 floats
            flat_landmarks = np.array(landmarks, dtype=np.float32).flatten()
            if len(flat_landmarks) == 63:
                X.append(flat_landmarks)
                y.append(i)
            else:
                print(f"Warning: Skipping invalid sample with {len(flat_landmarks)} features")
    
    if len(X) == 0:
        print("No valid training data found!")
        return
            
    X = np.array(X, dtype=np.float32)
    y = np.array(y, dtype=np.int32)
    
    print(f"Total samples: {len(X)}, Features: {X.shape[1] if len(X.shape) > 1 else 'N/A'}")
    
    classifier = GestureClassifier(input_shape=(63,), num_classes=len(label_map))
    classifier.train(X, y)
    
    model_path = os.path.join(user_dir, "model.h5")
    classifier.save_model(model_path)
    
    # Save label map
    with open(os.path.join(user_dir, "labels.json"), "w") as f:
        json.dump(label_map, f)
        
    print(f"Model trained and saved to {model_path}")
    print(f"Labels: {label_map}")
