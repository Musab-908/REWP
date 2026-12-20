"""Resumable Colab driver: runs the official erc-fhv/loadforecasting models (MIT) on the authors' 20 London
communities, baseline config (50 households, 12 months train, 5k params, Q4 2013 test).

Writes one JSON line per (community, model, transfer-learning) to <out>/results.jsonl; reruns skip finished keys.
Usage (Colab):  python -m ml.official_run --out /content/drive/MyDrive/rewp_run [--quick]
Requires: pip install --no-deps -e <repo>/src/loadforecasting_models -e <repo> plus the pinned deps (see notebook).
"""
import argparse, hashlib, json, os, time
from pathlib import Path

DISPLAY = {"Knn": "KNN", "xLstm": "xLSTM", "Lstm": "LSTM", "Transformer": "Transformer", "Persistence": "Persistence"}
DEEP = ("xLstm", "Lstm", "Transformer")


def seed_for(*parts) -> int:
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:8], 16)


def seed_everything(seed: int):
    import random, numpy as np, torch
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def done_keys(path: Path):
    keys = set()
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "nmae" in r:
                keys.add((r["ec"], r["model"], r["tl"]))
    return keys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--models", nargs="+", default=["Persistence", "Knn", "xLstm", "Lstm", "Transformer"])
    ap.add_argument("--tl", nargs="+", default=["yes", "no"])
    ap.add_argument("--ecs", type=int, default=20)
    ap.add_argument("--epochs", type=int, default=100)
    ap.add_argument("--quick", action="store_true", help="smoke test: 2 communities, 3 epochs")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    if a.quick:
        a.ecs, a.epochs = 2, 3
    # Force CPU: the models are tiny (xLSTM ~30 s/run on CPU) and xlstm 1.0.6 crashes at import on CUDA runtimes
    # with recent torch (include_paths(cuda=True) was removed). Must be set before torch is imported.
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    os.environ["HOME"] = str(out / "home")          # pretrained weights go to <out>/home/.loadforecasting_models (persistent, per run dir)
    (out / "home").mkdir(exist_ok=True)

    import pandas as pd, torch
    from loadforecasting_framework import simulation_config as sc, import_weather_data as iw
    from loadforecasting_framework import DataPreprocessor, ModelTrainer
    from loadforecasting_models import Normalizer
    from demandlib import bdew

    # cache the Meteostat download so reruns work offline
    cache = out / "weather.pkl"
    orig = iw.WeatherMeasurements.get_data

    def cached(self, *args, **kw):
        if cache.exists():
            return pd.read_pickle(cache)
        d = orig(self, *args, **kw); d.to_pickle(cache); return d
    iw.WeatherMeasurements.get_data = cached

    cfg = sc.ConfigOfOneRun(sc.Model.SIZE_5k, True, a.ecs, sc.UsedModels.ALL, sc.AggregationCount.FIFTY_HOUSEHOLDS,
                            sc.DataSplit.TRAIN_12_MONTH, a.epochs)
    trainer = ModelTrainer()
    profiles, weather, hols = trainer.load_data(cfg)
    print("weather columns:", list(weather.columns), "rows:", len(weather), flush=True)
    assert weather.shape[1] == 6, "expected 6 weather variables (temp, dew point, humidity, wind dir, wind speed, pressure)"

    # standard (BDEW H0) load profile for pretraining, as in the official ModelTrainer.preprocess_data
    start = profiles[0].index[0].to_pydatetime().replace(tzinfo=None)
    end = profiles[0].index[-1].to_pydatetime().replace(tzinfo=None)
    parts = [bdew.ElecSlp(y, holidays=hols).get_profile({"h0": 1000}) for y in range(start.year, end.year + 1)]
    std = pd.concat(parts)["h0"]
    std = std[(std.index >= start) & (std.index <= end)].tz_localize("UTC")
    n_std = Normalizer()
    xs, ys = DataPreprocessor(normalizer=n_std, data_split=cfg.data_split, num_of_weather_features=weather.shape[1],
                              add_calendar_year_feature=False).transform_data(std, None, hols)

    use_tl = [t == "yes" for t in a.tl]
    wanted = [m for m in a.models]
    if any(use_tl):
        for m in [m for m in wanted if m in DEEP]:
            wfile = out / "home" / ".loadforecasting_models" / f"pretrained_weights_{m}.pth"
            if wfile.exists():
                print("pretrained weights present:", m); continue
            print("pretraining", m, flush=True); t0 = time.time()
            seed_everything(seed_for(a.seed, "pretrain", m))
            ModelTrainer.create_model(m, n_std, sim_config=cfg, do_training=True, x_train=xs["all"], y_train=ys["all"],
                                      pretrain_now=True, finetune_now=False)
            print(f"  done in {time.time()-t0:.0f}s", flush=True)

    res = out / "results.jsonl"
    done = done_keys(res)
    import importlib.metadata as md
    meta = {"torch": torch.__version__, "cuda": torch.cuda.is_available()}
    for ec in range(a.ecs):
        norm = Normalizer()
        x, y = DataPreprocessor(normalizer=norm, data_split=cfg.data_split, add_calendar_year_feature=False
                                ).transform_data(profiles[ec], weather, hols)
        assert x["train"].shape[1:] == (24, 20), x["train"].shape       # paper: (batch, 24, 20)
        for m in wanted:
            for tl in ([None] if m in ("Persistence", "Knn") else use_tl):
                key = (ec, DISPLAY[m], tl)
                if key in done:
                    continue
                run_cfg = cfg._replace(do_transfer_learning=bool(tl))
                t0 = time.time()
                try:
                    seed_everything(seed_for(a.seed, ec, m, tl))
                    model, hist = ModelTrainer.create_model(
                        m, norm, sim_config=run_cfg, do_training=True, x_train=x["train"], y_train=y["train"],
                        pretrain_now=False, finetune_now=bool(tl), do_evaluation=True,
                        x_test=x["test"], y_test=y["test"])
                    nm = float(hist["test_loss_relative"][0])
                    n_par = None
                    try:
                        n_par = sum(p.numel() for p in model.my_pytorch_helper.my_model.parameters())
                    except Exception:
                        pass
                    row = {"ec": ec, "model": DISPLAY[m], "tl": tl, "nmae": nm, "params": n_par,
                           "epochs": a.epochs, "seconds": round(time.time() - t0, 1), "quick": a.quick, **meta}
                except Exception as e:                      # keep going; failed keys are retried on the next run
                    row = {"ec": ec, "model": DISPLAY[m], "tl": tl, "error": repr(e)[:300]}
                with res.open("a") as f:
                    f.write(json.dumps(row) + "\n")
                print(row, flush=True)


if __name__ == "__main__":
    main()
