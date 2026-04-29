import torch
import torchvision.transforms as transforms
from torchvision import models
from PIL import Image
import os
import json

# ── Config — adjust these to match YOUR model ──────────────────────────

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'model', 'plant_disease_model.pth')
CLASSES_PATH = os.path.join(os.path.dirname(__file__), 'model', 'classes.json')

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
IMG_SIZE = 224

# ── Preprocessing (same as training) ─────────────────────────────────────────
_transform = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406],
                         std=[0.229, 0.224, 0.225]),
])

def load_model():
    """Load class list and model weights."""
    # 1. classes
    with open(CLASSES_PATH, "r") as f:
        classes = json.load(f)
    
    num_classes = len(classes)
    
    # 2. architecture - EXACTLY matching your training code
    from torch import nn
    model = models.efficientnet_b0(weights=None)  # We'll load weights from checkpoint
    
    # This matches your build_model function exactly
    in_features = model.classifier[1].in_features
    model.classifier = nn.Sequential(
        nn.Dropout(0.3),
        nn.Linear(in_features, 512),
        nn.ReLU(),
        nn.Dropout(0.2),
        nn.Linear(512, num_classes)
    )
    
    # 3. weights
    state = torch.load(MODEL_PATH, map_location=device, weights_only=False)
    # handle both raw state-dict and checkpoint dicts
    if isinstance(state, dict) and "model_state_dict" in state:
        state = state["model_state_dict"]
    
    # Load the state dict
    model.load_state_dict(state)
    
    model.to(device)
    model.eval()
    print(f"[dl-service] Model loaded on {device} with {num_classes} classes")
    return model

# Load the model globally
model = load_model()
print(f"[dl-service] Model loaded on {device}")

# ── Inference function ─────────────────────────────────────────────────
def predict(image: Image.Image) -> dict:
    """
    Takes a PIL Image, returns predicted class and confidence.
    """
    if image.mode != 'RGB':
        image = image.convert('RGB')

    tensor = _transform(image).unsqueeze(0).to(device)

    with torch.no_grad():
        outputs = model(tensor)
        probabilities = torch.nn.functional.softmax(outputs[0], dim=0)
        confidence, predicted_idx = torch.max(probabilities, 0)

    # Load classes for the prediction
    with open(CLASSES_PATH, "r") as f:
        CLASS_NAMES = json.load(f)

    return {
        'disease': CLASS_NAMES[predicted_idx.item()],
        'confidence': round(confidence.item() * 100, 2),
        'all_scores': {
            CLASS_NAMES[i]: round(probabilities[i].item() * 100, 2)
            for i in torch.topk(probabilities, min(5, len(CLASS_NAMES))).indices.tolist()
        }
    }