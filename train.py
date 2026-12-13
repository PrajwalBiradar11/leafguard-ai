
from pathlib import Path
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Subset, TensorDataset
from torchvision import datasets, transforms
from collections import defaultdict

from model import HybridPlantDiseaseModel

# ---------------- Settings ----------------
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "plantvillage_split"
MODEL_DIR = ROOT / "models"
CACHE_DIR = ROOT / "data" / "feature_cache"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR.mkdir(parents=True, exist_ok=True)

BATCH_SIZE = 2
TRAIN_PER_CLASS = 50
VAL_PER_CLASS = 20
EPOCHS = 5
LEARNING_RATE = 0.001

device = torch.device("cpu")
print("Device:", device)

# ---------------- Dataset ----------------
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])

train_full = datasets.ImageFolder(
    str(DATA_DIR / "train"), transform=transform
)
val_full = datasets.ImageFolder(
    str(DATA_DIR / "val"), transform=transform
)

class_names = train_full.classes
num_classes = len(class_names)

if num_classes != 38:
    raise ValueError(f"Expected 38 classes, found {num_classes}")

if val_full.classes != class_names:
    raise ValueError("Training and validation class orders do not match.")

def balanced_indices(dataset, limit):
    per_class = defaultdict(list)

    for index, (_, label) in enumerate(dataset.samples):
        per_class[label].append(index)

    chosen = []
    for label in range(len(dataset.classes)):
        if len(per_class[label]) < limit:
            raise ValueError(
                f"Class {dataset.classes[label]} has too few images."
            )
        chosen.extend(per_class[label][:limit])

    return chosen

train_data = Subset(
    train_full, balanced_indices(train_full, TRAIN_PER_CLASS)
)
val_data = Subset(
    val_full, balanced_indices(val_full, VAL_PER_CLASS)
)

train_loader = DataLoader(
    train_data, batch_size=BATCH_SIZE, shuffle=False, num_workers=0
)
val_loader = DataLoader(
    val_data, batch_size=BATCH_SIZE, shuffle=False, num_workers=0
)

print("Categories:", num_classes)
print("Training images:", len(train_data))
print("Validation images:", len(val_data))

# ---------------- Model ----------------
model = HybridPlantDiseaseModel(num_classes=num_classes).to(device)
model.eval()

# Only the classifier will be trained.
for parameter in model.parameters():
    parameter.requires_grad = False

for parameter in model.classifier.parameters():
    parameter.requires_grad = True


# ---------------- Extract and cache features ----------------
def extract_features(loader, cache_file):
    if cache_file.exists():
        print("Using cached features:", cache_file.name)
        saved = torch.load(cache_file, map_location="cpu", weights_only=True)
        return saved["features"], saved["labels"]

    all_features = []
    all_labels = []

    with torch.inference_mode():
        for step, (images, labels) in enumerate(loader, start=1):
            images = images.to(device)

            efficient = model.efficientnet(images)
            swin = model.swin(images)

            combined = torch.cat([efficient, swin], dim=1)

            all_features.append(combined.cpu())
            all_labels.append(labels.cpu())

            if step % 50 == 0:
                print(f"Extracted batches: {step}/{len(loader)}")

    features = torch.cat(all_features)
    labels = torch.cat(all_labels)

    torch.save(
        {"features": features, "labels": labels},
        cache_file
    )
    print("Saved feature cache:", cache_file.name)

    return features, labels


train_features, train_labels = extract_features(
    train_loader, CACHE_DIR / "train_features.pt"
)
val_features, val_labels = extract_features(
    val_loader, CACHE_DIR / "val_features.pt"
)

# ---------------- Train classifier ----------------
classifier_train = DataLoader(
    TensorDataset(train_features, train_labels),
    batch_size=32,
    shuffle=True
)

classifier_val = DataLoader(
    TensorDataset(val_features, val_labels),
    batch_size=64,
    shuffle=False
)

criterion = nn.CrossEntropyLoss()
optimizer = torch.optim.AdamW(
    model.classifier.parameters(), lr=LEARNING_RATE
)

best_accuracy = 0.0
checkpoint_path = MODEL_DIR / "best_model.pth"

for epoch in range(EPOCHS):
    model.classifier.train()
    total_loss = 0.0

    for features, labels in classifier_train:
        optimizer.zero_grad()

        outputs = model.classifier(features)
        loss = criterion(outputs, labels)

        loss.backward()
        optimizer.step()

        total_loss += loss.item()

    model.classifier.eval()
    correct = 0
    total = 0

    with torch.inference_mode():
        for features, labels in classifier_val:
            outputs = model.classifier(features)
            predictions = outputs.argmax(dim=1)

            correct += (predictions == labels).sum().item()
            total += labels.size(0)

    accuracy = 100 * correct / total
    average_loss = total_loss / len(classifier_train)

    print(
        f"Epoch {epoch + 1}/{EPOCHS} | "
        f"Loss: {average_loss:.4f} | "
        f"Validation accuracy: {accuracy:.2f}%"
    )

    if accuracy > best_accuracy:
        best_accuracy = accuracy

        torch.save(
            {
                "model_state_dict": model.state_dict(),
                "class_names": class_names,
                "val_accuracy": accuracy
            },
            checkpoint_path
        )

        print("Saved best model:", checkpoint_path)

print("\nTraining complete.")
print(f"Best validation accuracy: {best_accuracy:.2f}%")
print("Model file:", checkpoint_path)
