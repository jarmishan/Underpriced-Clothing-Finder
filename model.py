import json

import torch
import torch.nn as nn
import torch.optim as optim
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

def load_data(inputs_path: str, targets_path: str):
    # Load encoded input attributes from CSV
    encoded_inputs_df = pd.read_csv(inputs_path)

    # Load target prices from CSV
    price_targets_df = pd.read_csv(targets_path)["price"]

    # Convert DataFrames to PyTorch format for training
    inputs_all = torch.from_numpy(encoded_inputs_df.values).float()
    prices_all = torch.from_numpy(price_targets_df.values).float().view(-1, 1)

    return inputs_all, prices_all


def preprocess_data(inputs_all, prices_all, test_size=0.2, random_state=42):
    # Split dataset into training and testing sets
    train_inputs, test_inputs, train_prices, test_prices = train_test_split(
        inputs_all, prices_all, test_size=test_size, random_state=random_state
    )

    # Standardize input attributes for stable training
    scaler = StandardScaler()
    train_inputs = torch.from_numpy(scaler.fit_transform(train_inputs)).float()
    test_inputs = torch.from_numpy(scaler.transform(test_inputs)).float()

    return train_inputs, test_inputs, train_prices, test_prices, scaler


class FashionPricePredictor(nn.Module):
    """Neural network that predicts fashion item prices from input attributes."""

    def __init__(self, num_inputs: int):
        super(FashionPricePredictor, self).__init__()

        # Define network architecture using Sequential
        self.model = nn.Sequential(
            nn.Linear(num_inputs, 128),  # Input layer: maps input attributes to 128 neurons
            nn.ReLU(),                    # Activation function
            nn.Linear(128, 64),           # Hidden layer 1: 64 neurons
            nn.ReLU(),
            nn.Linear(64, 32),            # Hidden layer 2: 32 neurons
            nn.ReLU(),
            nn.Linear(32, 1)              # Output layer: predicts a single price
        )

    def forward(self, x):
        # Forward pass through the network.
        return self.model(x)


def train_model(model, train_inputs, train_prices, num_epochs=1000, learning_rate=0.001):
    # Define mean squared error loss for regression
    loss_function = nn.MSELoss()

    # Use Adam optimizer for training
    optimizer = optim.Adam(model.parameters(), lr=learning_rate)

    # Training loop
    for epoch in range(num_epochs):
        model.train()
        optimizer.zero_grad() 

        # Forward pass: predict prices from training inputs
        predicted_prices = model(train_inputs)

        # Compute training loss
        loss = loss_function(predicted_prices, train_prices)

        # Backward pass: compute gradients
        loss.backward()

        # Update model weights
        optimizer.step()

        # Print training progress every 25 epochs
        if (epoch + 1) % 25 == 0:
            print(f"Epoch [{epoch+1}/{num_epochs}] - Training Loss: {loss.item():.4f}")

    return model


def evaluate_model(model, test_inputs, test_prices):
    model.eval()  # Set model to evaluation mode
    with torch.no_grad():  # Disable gradient computation
        # Predict prices from test inputs
        predictions = model(test_inputs)

        # Compute mean squared error on test set
        mse_loss = nn.MSELoss()(predictions, test_prices)
        print(f"\nTest MSE: {mse_loss.item():.4f}")
    return mse_loss.item()


def save_model(model, path: str):
    # Save the trained model
    torch.save(model.state_dict(), path)
    print(f"Model saved successfully to: {path}")


def load_model(model_class, path: str, num_inputs: int):
    # Load a trained model
    model = model_class(num_inputs)
    state_dict = torch.load(path, map_location=torch.device('cpu'))
    model.load_state_dict(state_dict)
    model.eval()
    print(f"Model loaded successfully from: {path}")
    return model


def load_encoder():
    # Load mappings from JSON file
    with open("encoder/encoder.json", "r") as f:
        encoders = json.load(f)
    return encoders


def evaluate_deal(actual_price, predicted_price):
    # Avoid division by zero
    if predicted_price <= 0 or actual_price <= 0:
        return 0

    # Compute ratio of predicted price to actual price
    ratio = predicted_price / actual_price

    # Linear mapping
    if ratio >= 2:
        score = 100

    elif ratio <= 0:
        score = 0

    else:
        # Map ratio 1–2 linearly to score 50–100
        # ratio = 1 then score = 50
        if ratio >= 1:
            score = 50 + (ratio - 1) * 50
        else:
            # Map ratio < 1 (price higher than predicted) linearly to 0–50
            score = ratio * 50

    # Ensure score is within 0–100
    score = max(0, min(100, int(score)))

    return score


def get_score(brand, size, condition, category, price):
    # Load the encoder dictionary (label encoders)
    encoder = load_encoder()

    # Load the trained model
    num_inputs = len(encoder.keys())
    model = load_model(FashionPricePredictor, "models/fashion_price_predictor.pth", num_inputs)

    # Encode categorical features to numeric values
    def encode_value(column, value):
        mapping = encoder.get(column, {})
        return mapping.get(value, 0)  # Default to 0 if unseen

    encoded_input = torch.tensor([[
        encode_value("brand", brand),
        encode_value("size", size),
        encode_value("condition", condition),
        encode_value("category", category)
    ]]).float()

    # Predict the estimated fair price
    with torch.no_grad():
        predicted_price = model(encoded_input).item()

    # Compute a "deal score" comparing actual vs predicted
    score = evaluate_deal(actual_price=price, predicted_price=predicted_price)

    print(f"Predicted price: £{predicted_price:.2f} | Actual: £{price:.2f} | Deal score: {score}/100")

    return score

def get_colour(score):
    if score <= 50:
        # Red to Yellow gradient
        r = 255
        g = int((score / 50) * 255)
        b = 0
    else:
        # Yellow to Green gradient
        r = int(255 - ((score - 50) / 50) * 255)
        g = 255
        b = 0

    return [r, g, b]