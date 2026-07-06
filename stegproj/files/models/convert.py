import os
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
import json
import keras
from keras import layers

with open("best_stego_model.keras/config.json", "r") as f:
    config = json.load(f)

model = keras.Sequential([
    keras.Input(shape=(512, 512, 3)),
    layers.RandomFlip("horizontal_and_vertical"),
    layers.Conv2D(3, (3,3), padding="same", name="SRM_Filter", trainable=False),
    layers.Conv2D(32, (3,3), padding="same", activation="relu"),
    layers.BatchNormalization(momentum=0.99, epsilon=0.001),
    layers.AveragePooling2D((2,2)),
    layers.Conv2D(64, (3,3), padding="same", activation="relu"),
    layers.BatchNormalization(momentum=0.99, epsilon=0.001),
    layers.AveragePooling2D((2,2)),
    layers.Conv2D(128, (3,3), padding="same", activation="relu"),
    layers.BatchNormalization(momentum=0.99, epsilon=0.001),
    layers.AveragePooling2D((2,2)),
    layers.GlobalAveragePooling2D(),
    layers.Dense(128, activation="relu"),
    layers.Dropout(0.2),
    layers.Dense(64, activation="relu"),
    layers.Dropout(0.2),
    layers.Dense(1, activation="sigmoid"),
])

model.load_weights("best_stego_model.keras/model.weights.h5")
model.save("best_stego_model.h5")
print("Done! best_stego_model.h5 created.")