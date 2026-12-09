# Evaluation

The temporal test period is 2023-12-13 through 2024-12-31. LSTM results are recorded in `results/temporal/lstm_daily/evaluation.json` and are compared with persistence for each daily horizon. The LSTM improves RMSE, MAE, and NSE over persistence at 1, 2, 3, and 7 days.

The spatial Group E results are IoU 0.773785, Dice 0.872468, precision 0.804951, and recall 0.952348 at threshold 0.39. These values use the project's heuristic labels and held-out tiles; they are not independent real-world validation.
