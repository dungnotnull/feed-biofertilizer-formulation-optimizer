# هيكل تدريب مبسَّط (PyTorch) لنموذج زمني + سمات ثابتة
# يعتمد على: torch, pandas, scikit-learn

import torch
from torch import nn
from torch.utils.data import Dataset, DataLoader
import pandas as pd

class TabularDataset(Dataset):
    def __init__(self, parquet_path, feature_cols, target_col):
        df = pd.read_parquet(parquet_path)
        self.X = df[feature_cols].fillna(0).values.astype('float32')
        self.y = df[target_col].fillna(0).values.astype('float32')
    def __len__(self):
        return len(self.y)
    def __getitem__(self, idx):
        return torch.from_numpy(self.X[idx]), torch.from_numpy(self.y[idx])

class SimpleMLP(nn.Module):
    def __init__(self, in_dim):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_dim, 128),
            nn.ReLU(),
            nn.Linear(128,64),
            nn.ReLU(),
            nn.Linear(64,1)
        )
    def forward(self,x):
        return self.net(x).squeeze(-1)

def train():
    feature_cols = ['feed_intake_kg','day_of_year','weight_kg']
    target_col = 'milk_kg'

    train_ds = TabularDataset('data/processed/train.parquet', feature_cols, target_col)
    val_ds = TabularDataset('data/processed/val.parquet', feature_cols, target_col)

    train_loader = DataLoader(train_ds, batch_size=64, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=256)

    model = SimpleMLP(len(feature_cols))
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    loss_fn = nn.MSELoss()

    for epoch in range(1, 21):
        model.train()
        total_loss = 0.0
        for X,y in train_loader:
            pred = model(X)
            loss = loss_fn(pred, y)
            opt.zero_grad()
            loss.backward()
            opt.step()
            total_loss += loss.item() * X.size(0)
        avg_loss = total_loss / len(train_ds)
        print(f"Epoch {epoch} train_loss={avg_loss:.4f}")

        model.eval()
        val_loss = 0.0
        with torch.no_grad():
            for X,y in val_loader:
                val_loss += loss_fn(model(X), y).item() * X.size(0)
        val_loss /= len(val_ds)
        print(f"Epoch {epoch} val_loss={val_loss:.4f}")

    torch.save(model.state_dict(), 'models/model_final.pth')

if __name__ == '__main__':
    train()
