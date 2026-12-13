
import torch
import torch.nn as nn
import timm


class HybridPlantDiseaseModel(nn.Module):
    def __init__(self, num_classes=38):
        super().__init__()

        self.efficientnet = timm.create_model(
            "efficientnet_b0",
            pretrained=True,
            num_classes=0
        )

        self.swin = timm.create_model(
            "swin_tiny_patch4_window7_224",
            pretrained=True,
            num_classes=0
        )

        # Freeze both feature extractors
        for param in self.efficientnet.parameters():
            param.requires_grad = False

        for param in self.swin.parameters():
            param.requires_grad = False

        efficient_features = self.efficientnet.num_features
        swin_features = self.swin.num_features

        self.classifier = nn.Sequential(
            nn.Linear(efficient_features + swin_features, 512),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(512, num_classes)
        )

    def forward(self, x):
        with torch.no_grad():
            efficient_features = self.efficientnet(x)
            swin_features = self.swin(x)

        combined_features = torch.cat(
            [efficient_features, swin_features],
            dim=1
        )

        return self.classifier(combined_features)


if __name__ == "__main__":
    model = HybridPlantDiseaseModel(num_classes=38)
    sample = torch.randn(1, 3, 224, 224)

    with torch.no_grad():
        output = model(sample)

    print("Hybrid model created successfully!")
    print("Output shape:", output.shape)
