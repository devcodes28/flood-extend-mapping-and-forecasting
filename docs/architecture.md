# Architecture

The system has two decoupled branches. The spatial branch is a PyTorch U-Net using the established Group E 17-channel preprocessing and an external checkpoint. The temporal branch is a daily water-level LSTM using chronological splits and training-only normalization. The React/Vite dashboard consumes local reference GeoJSON and backend model metadata; it does not mutate the fixed Group E layer during simulation.

The FastAPI backend exposes `/health`, `/models/spatial`, and `/models/temporal`. Large satellite assets, U-Net checkpoints, and prediction arrays remain external or ignored.
