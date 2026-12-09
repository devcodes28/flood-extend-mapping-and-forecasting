"""Optional PyTorch LSTM. Importing this module fails clearly if torch is absent."""
try:
    import torch
    from torch import nn
except ImportError as exc:
    raise ImportError("Temporal LSTM requires PyTorch; install torch in the project environment") from exc


class WaterLevelLSTM(nn.Module):
    def __init__(self, input_size, hidden_size=64, layers=1, dropout=0.0):
        super().__init__()
        self.rnn = nn.LSTM(input_size, hidden_size, layers, batch_first=True,
                           dropout=dropout if layers > 1 else 0.0)
        self.head = nn.Linear(hidden_size, 1)

    def forward(self, x):
        y, _ = self.rnn(x)
        return self.head(y[:, -1]).squeeze(-1)
