# Presentation summary

This project combines a fixed Group E U-Net spatial reference layer with a daily water-level LSTM. The spatial model achieved IoU 0.7738 and Dice 0.8725 against heuristic labels. The LSTM achieved NSE 0.749 at one day and 0.444 at seven days on the chronological 2023–2024 test period, outperforming persistence at every tested horizon.

The results support daily water-level forecasting, not hourly forecasting or discharge prediction. Spatial scores should be presented as agreement with heuristic labels, with the missing G: drive checkpoint and recession-stage imagery limitations stated explicitly.
