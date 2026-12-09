# Model methodology

The temporal model predicts water level in metres from the previous 14 daily observations, rainfall history, lagged rainfall, trailing rainfall summaries, lagged water level, and cyclic month features. The split is chronological: 70% train, 15% validation, and 15% test. Normalization statistics are fitted on training data only. A one-layer, 32-hidden-unit LSTM was trained for 20 epochs with AdamW, SmoothL1 loss, seed 42, and validation checkpoint selection.

The spatial baseline is the existing Group E U-Net. Its architecture and preprocessing are preserved; the external checkpoint is not retrained or copied into the repository. Its scores are agreement with heuristic labels and must not be interpreted as independent flood-ground-truth accuracy.
