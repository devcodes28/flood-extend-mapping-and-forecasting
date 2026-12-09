import argparse, json, random
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from preprocessing import load_daily_csv, build_observation_features, chronological_split, make_supervised
from model import WaterLevelLSTM
from metrics import regression_metrics


def seed_all(seed):
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv', default='data/raw/temporal/pathanamthitta_hydro_features.csv')
    ap.add_argument('--out', default='results/temporal/lstm_daily')
    ap.add_argument('--epochs', type=int, default=25)
    ap.add_argument('--hidden', type=int, default=32)
    ap.add_argument('--layers', type=int, default=1)
    ap.add_argument('--sequence-length', type=int, default=14)
    ap.add_argument('--seed', type=int, default=42)
    args = ap.parse_args(); seed_all(args.seed)
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    df = build_observation_features(load_daily_csv(args.csv))
    train, val, test = chronological_split(df)
    features = ['water_level_m','rainfall_mm','rain_lag1','rain_lag2','rain_rolling3','rain_rolling7','level_lag1','level_lag2','month_sin','month_cos']
    # Fit normalization on train only. Train means are also used to fill missing inputs.
    mu = train[features].mean(); sigma = train[features].std().replace(0, 1.0)
    def norm(x):
        x = x.copy(); target = x['water_level_m'].copy(); x[features] = x[features].fillna(mu); x[features] = (x[features] - mu) / sigma; x['water_level_m'] = target; return x
    train, val, test = norm(train), norm(val), norm(test)
    device = torch.device('cpu')
    all_results = {}
    for horizon in (1, 2, 3, 7):
        Xtr, ytr, _ = make_supervised(train, horizon, args.sequence_length, features)
        Xva, yva, _ = make_supervised(val, horizon, args.sequence_length, features)
        Xte, yte, meta = make_supervised(test, horizon, args.sequence_length, features)
        if min(len(Xtr), len(Xva), len(Xte)) == 0: raise RuntimeError(f'No samples for horizon {horizon}')
        model = WaterLevelLSTM(len(features), args.hidden, args.layers).to(device)
        opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
        loss_fn = nn.SmoothL1Loss()
        loader = DataLoader(TensorDataset(torch.tensor(Xtr, dtype=torch.float32), torch.tensor(ytr, dtype=torch.float32)), batch_size=64, shuffle=False)
        best, best_state, history = float('inf'), None, []
        for epoch in range(args.epochs):
            model.train(); losses=[]
            for xb, yb in loader:
                opt.zero_grad(); loss=loss_fn(model(xb), yb); loss.backward(); opt.step(); losses.append(loss.item())
            model.eval()
            with torch.no_grad(): val_loss=loss_fn(model(torch.tensor(Xva,dtype=torch.float32)),torch.tensor(yva,dtype=torch.float32)).item()
            history.append({'epoch': epoch+1, 'train_loss': float(np.mean(losses)), 'val_loss': float(val_loss)})
            if val_loss < best: best=val_loss; best_state={k:v.detach().clone() for k,v in model.state_dict().items()}
        model.load_state_dict(best_state); model.eval()
        with torch.no_grad(): pred=model(torch.tensor(Xte,dtype=torch.float32)).numpy()
        persistence=np.array([test.water_level_m.iloc[max(0, i-1)] for i in range(args.sequence_length-1, len(test)-horizon) if np.isfinite(test.water_level_m.iloc[max(0, i-1)])])
        metrics=regression_metrics(yte,pred); base=regression_metrics(yte,persistence[:len(yte)])
        hdir=out/f'horizon_{horizon}d'; hdir.mkdir(exist_ok=True)
        torch.save({'model':model.state_dict(),'features':features,'sequence_length':args.sequence_length,'horizon_days':horizon,'mean':mu.to_dict(),'std':sigma.to_dict(),'config':vars(args)},hdir/'best.pt')
        np.savez(hdir/'test_predictions.npz', actual=yte, predicted=pred)
        json.dump({'horizon_days':horizon,'model':metrics,'persistence':base,'n_test':len(yte),'history':history},open(hdir/'evaluation.json','w'),indent=2)
        all_results[str(horizon)]={'model':metrics,'persistence':base,'n_test':len(yte)}
    json.dump({'config':vars(args),'features':features,'train_period':[str(train.timestamp.min()),str(train.timestamp.max())],'test_period':[str(test.timestamp.min()),str(test.timestamp.max())],'results':all_results},open(out/'evaluation.json','w'),indent=2)
    print(json.dumps(all_results, indent=2))

if __name__ == '__main__': main()
