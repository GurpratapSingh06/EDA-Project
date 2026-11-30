"""
Reproducible Machine Learning & Data Mining Experiments
Produces verified, cached JSON/CSV outputs in outputs/ml_experiments/ for:
  1. Association Rule Mining (Apriori, FP-Growth, Pure-Python ECLAT, Multilevel)
  2. Decision Tree Classification (CART Gini vs. Binary Entropy proxy; conceptual ID3/C4.5 comparison)
  3. Regression Analysis (10 models on chronological Area-Daily split, zero leakage)
"""

import json
import os
import sys
import time
from itertools import combinations
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

import numpy as np
import pandas as pd
import psutil
import psycopg2
from mlxtend.frequent_patterns import apriori, association_rules, fpgrowth
from mlxtend.preprocessing import TransactionEncoder
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import ElasticNet, Lasso, LinearRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.preprocessing import PolynomialFeatures
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor, export_text

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.settings import BATCH_PG, CURATED_CSV_PATH, OUTPUTS_DIR

ML_OUT_DIR = OUTPUTS_DIR / "ml_experiments"


def _load_area_daily_df() -> Tuple[pd.DataFrame, str]:
    try:
        conn = psycopg2.connect(**BATCH_PG.to_psycopg2_kwargs(connect_timeout=3))
        sql = """
        SELECT f.DateKey, d.FullDate, d.Year, d.Month, d.DayOfWeek, d.IsWeekend,
               f.CommunityArea, f.TotalIncidentCount AS AreaDailyIncidentCount
        FROM dw.FactAreaDailyPublicSafety f
        JOIN dw.DimDate d ON f.DateKey = d.DateKey
        ORDER BY f.CommunityArea, d.FullDate;
        """
        df = pd.read_sql(sql, conn)
        conn.close()
        df.columns = [c.lower() for c in df.columns]
        return df, "PostgreSQL dw.FactAreaDailyPublicSafety"
    except Exception:
        df = pd.read_csv(
            CURATED_CSV_PATH,
            usecols=["date", "year", "month", "day_of_week", "is_weekend", "community_area"],
            low_memory=False,
        )
        df = df[df["community_area"] > 0].copy()
        df["fulldate"] = pd.to_datetime(df["date"]).dt.date
        agg = (
            df.groupby(["fulldate", "year", "month", "day_of_week", "is_weekend", "community_area"])
            .size()
            .reset_index(name="areadailyincidentcount")
        )
        agg = agg.rename(columns={"day_of_week": "dayofweek", "community_area": "communityarea"})
        return agg, "Curated CSV Area-Daily Aggregation"


def _load_incident_ml_df() -> Tuple[pd.DataFrame, str]:
    try:
        conn = psycopg2.connect(**BATCH_PG.to_psycopg2_kwargs(connect_timeout=3))
        sql = """
        SELECT Date, PrimaryType, CrimeCategoryGroup, LocationGroup, District,
               TimeBand, Hour, DayOfWeek, IsWeekend, DomesticFlag, IsNightIncident, ArrestFlag
        FROM mart.PublicSafetyAnalyticsMart;
        """
        cur = conn.cursor()
        cur.execute(sql)
        cols = [d[0].lower() for d in cur.description]
        df = pd.DataFrame(cur.fetchall(), columns=cols)
        cur.close()
        conn.close()
        return df, "PostgreSQL mart.PublicSafetyAnalyticsMart"
    except Exception:
        cols = [
            "date", "primary_type", "crime_category_group", "location_group", "district",
            "time_band", "hour", "day_of_week", "is_weekend", "domestic_flag",
            "is_night_incident", "arrest_flag",
        ]
        df = pd.read_csv(CURATED_CSV_PATH, usecols=cols, low_memory=False)
        df.columns = [c.replace("_", "") for c in df.columns]
        return df, "Curated CSV (crimes_curated.csv)"


# =====================================================================
# 1. REGRESSION EXPERIMENTS (10 Models, Chronological Split, Zero Leakage)
# =====================================================================
def run_regression_experiments() -> Dict[str, Any]:
    print("[ML] Running Regression Experiments...")
    ML_OUT_DIR.mkdir(parents=True, exist_ok=True)
    df, source = _load_area_daily_df()
    df["fulldate"] = pd.to_datetime(df["fulldate"])

    df_list = []
    for _, grp in df.groupby("communityarea"):
        g = grp.sort_values("fulldate").copy()
        g["previousdaycount"] = g["areadailyincidentcount"].shift(1)
        g["previousweekaverage"] = g["areadailyincidentcount"].shift(1).rolling(7).mean()
        df_list.append(g)

    df_feat = pd.concat(df_list, ignore_index=True).dropna().copy()
    train_df = df_feat[df_feat["fulldate"] < "2025-09-01"].copy()
    test_df = df_feat[df_feat["fulldate"] >= "2025-09-01"].copy()

    target = "areadailyincidentcount"
    y_train = train_df[target].values
    y_test = test_df[target].values

    feature_cols = ["previousdaycount", "previousweekaverage", "dayofweek", "month", "isweekend", "communityarea"]
    X_train_enc = pd.get_dummies(train_df[feature_cols], columns=["communityarea", "month", "dayofweek"], drop_first=True)
    X_test_enc = pd.get_dummies(test_df[feature_cols], columns=["communityarea", "month", "dayofweek"], drop_first=True)
    X_test_enc = X_test_enc.reindex(columns=X_train_enc.columns, fill_value=0)

    # Polynomial degree 2 on continuous lag features + encoded categoricals
    poly = PolynomialFeatures(degree=2, include_bias=False)
    X_train_poly_num = poly.fit_transform(train_df[["previousdaycount", "previousweekaverage"]])
    X_test_poly_num = poly.transform(test_df[["previousdaycount", "previousweekaverage"]])
    cat_cols = [c for c in X_train_enc.columns if c not in ("previousdaycount", "previousweekaverage")]
    X_train_poly = np.hstack([X_train_poly_num, X_train_enc[cat_cols].values.astype(float)])
    X_test_poly = np.hstack([X_test_poly_num, X_test_enc[cat_cols].values.astype(float)])

    results: List[Dict[str, Any]] = []
    preds_map: Dict[str, np.ndarray] = {}

    def _eval(name: str, family: str, y_pred: np.ndarray, train_sec: float):
        mae = float(mean_absolute_error(y_test, y_pred))
        mse = float(mean_squared_error(y_test, y_pred))
        rmse = float(np.sqrt(mse))
        r2 = float(r2_score(y_test, y_pred))
        results.append({
            "Model": name,
            "Family": family,
            "MAE": round(mae, 3),
            "MSE": round(mse, 3),
            "RMSE": round(rmse, 3),
            "R2": round(r2, 4),
            "TrainTimeSec": round(train_sec, 3),
        })
        preds_map[name] = y_pred

    # 1. Naive Baseline
    _eval("Naive Baseline (Lag-1 Persistence)", "Baseline", test_df["previousdaycount"].values, 0.0)

    # 2. Simple Linear Regression
    t0 = time.perf_counter()
    slr = LinearRegression().fit(train_df[["previousweekaverage"]].values, y_train)
    _eval("Simple Linear Regression (PrevWeekAvg)", "Linear", slr.predict(test_df[["previousweekaverage"]].values), time.perf_counter() - t0)

    # 3. Multiple Linear Regression
    t0 = time.perf_counter()
    mlr = LinearRegression().fit(X_train_enc, y_train)
    _eval("Multiple Linear Regression", "Linear", mlr.predict(X_test_enc), time.perf_counter() - t0)

    # 4. Polynomial Regression (Degree=2 + Ridge stability)
    t0 = time.perf_counter()
    poly_reg = Ridge(alpha=10.0).fit(X_train_poly, y_train)
    _eval("Polynomial Regression (Degree=2, Ridge)", "Linear/Poly", poly_reg.predict(X_test_poly), time.perf_counter() - t0)

    # 5. Ridge Regression
    t0 = time.perf_counter()
    ridge = Ridge(alpha=10.0).fit(X_train_enc, y_train)
    _eval("Ridge Regression (alpha=10.0)", "Regularized Linear", ridge.predict(X_test_enc), time.perf_counter() - t0)

    # 6. Lasso Regression
    t0 = time.perf_counter()
    lasso = Lasso(alpha=0.01, max_iter=5000).fit(X_train_enc, y_train)
    _eval("Lasso Regression (alpha=0.01)", "Regularized Linear", lasso.predict(X_test_enc), time.perf_counter() - t0)

    # 7. ElasticNet
    t0 = time.perf_counter()
    enet = ElasticNet(alpha=0.01, l1_ratio=0.5, max_iter=5000).fit(X_train_enc, y_train)
    _eval("ElasticNet (alpha=0.01, l1=0.5)", "Regularized Linear", enet.predict(X_test_enc), time.perf_counter() - t0)

    # 8. Decision Tree Regressor
    t0 = time.perf_counter()
    dtr = DecisionTreeRegressor(max_depth=8, min_samples_leaf=20, random_state=42).fit(X_train_enc, y_train)
    _eval("Decision Tree Regressor (depth=8)", "Tree", dtr.predict(X_test_enc), time.perf_counter() - t0)

    # 9. Random Forest Regressor
    t0 = time.perf_counter()
    rfr = RandomForestRegressor(n_estimators=100, max_depth=12, random_state=42, n_jobs=-1).fit(X_train_enc, y_train)
    _eval("Random Forest Regressor (depth=12)", "Ensemble", rfr.predict(X_test_enc), time.perf_counter() - t0)

    # 10. Gradient Boosting Regressor
    t0 = time.perf_counter()
    gbr = GradientBoostingRegressor(n_estimators=150, max_depth=4, learning_rate=0.08, random_state=42).fit(X_train_enc, y_train)
    _eval("Gradient Boosting Regressor", "Ensemble", gbr.predict(X_test_enc), time.perf_counter() - t0)

    res_df = pd.DataFrame(results).sort_values("RMSE", ascending=True).reset_index(drop=True)
    res_df.to_csv(ML_OUT_DIR / "regression_all_models.csv", index=False)

    best_model = res_df.iloc[0].to_dict()
    best_name = best_model["Model"]
    best_preds = preds_map[best_name]

    # Save sample predictions + residuals for interactive Plotly charts
    sample_idx = np.linspace(0, len(test_df) - 1, min(2500, len(test_df)), dtype=int)
    pred_sample = pd.DataFrame({
        "fulldate": test_df["fulldate"].dt.strftime("%Y-%m-%d").values[sample_idx],
        "communityarea": test_df["communityarea"].values[sample_idx],
        "actual": y_test[sample_idx],
        "predicted": np.round(best_preds[sample_idx], 3),
        "residual": np.round(y_test[sample_idx] - best_preds[sample_idx], 3),
    })
    pred_sample.to_csv(ML_OUT_DIR / "regression_test_sample.csv", index=False)

    # Tree/Ensemble Feature Importance (from GBR & RF)
    fi_df = pd.DataFrame({
        "Feature": X_train_enc.columns,
        "GBR_Importance": gbr.feature_importances_,
        "RF_Importance": rfr.feature_importances_,
    }).sort_values("GBR_Importance", ascending=False).head(15)
    fi_df.to_csv(ML_OUT_DIR / "regression_feature_importance.csv", index=False)

    # Learning Curve (train size fractions on best linear model Ridge vs GBR)
    lc_rows = []
    for frac in [0.1, 0.25, 0.5, 0.75, 1.0]:
        n = max(100, int(len(X_train_enc) * frac))
        m_r = Ridge(alpha=10.0).fit(X_train_enc.iloc[:n], y_train[:n])
        m_g = GradientBoostingRegressor(n_estimators=100, max_depth=4, learning_rate=0.08, random_state=42).fit(X_train_enc.iloc[:n], y_train[:n])
        lc_rows.append({
            "TrainFraction": int(frac * 100),
            "TrainRows": n,
            "Ridge_RMSE": round(float(np.sqrt(mean_squared_error(y_test, m_r.predict(X_test_enc)))), 3),
            "GBR_RMSE": round(float(np.sqrt(mean_squared_error(y_test, m_g.predict(X_test_enc)))), 3),
        })
    pd.DataFrame(lc_rows).to_csv(ML_OUT_DIR / "regression_learning_curve.csv", index=False)

    meta = {
        "source": source,
        "target": "AreaDailyIncidentCount",
        "prediction_unit": "Community Area x Date",
        "total_rows": int(len(df_feat)),
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "train_period": f"{train_df['fulldate'].min().date()} to {train_df['fulldate'].max().date()}",
        "test_period": f"{test_df['fulldate'].min().date()} to {test_df['fulldate'].max().date()}",
        "best_model": best_model,
    }
    (ML_OUT_DIR / "regression_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[ML] Regression complete. Best by RMSE: {best_name} (RMSE={best_model['RMSE']}, R2={best_model['R2']})")
    return meta


# =====================================================================
# 2. DECISION TREE EXPERIMENTS (CART Gini vs. Binary Entropy Proxy)
# =====================================================================
def run_decision_tree_experiments() -> Dict[str, Any]:
    print("[ML] Running Decision Tree Experiments...")
    ML_OUT_DIR.mkdir(parents=True, exist_ok=True)
    df, source = _load_incident_ml_df()
    df["date"] = pd.to_datetime(df["date"])

    feature_cols = ["primarytype", "locationgroup", "district", "hour", "dayofweek", "isweekend", "domesticflag", "isnightincident"]
    cat_cols = ["primarytype", "locationgroup", "district"]
    train_mask = df["date"] < "2025-09-01"
    test_mask = df["date"] >= "2025-09-01"
    X_train = pd.get_dummies(df.loc[train_mask, feature_cols], columns=cat_cols, drop_first=True)
    X_test = pd.get_dummies(df.loc[test_mask, feature_cols], columns=cat_cols, drop_first=True).reindex(
        columns=X_train.columns, fill_value=0
    )
    y = df["arrestflag"].astype(int).values
    y_train, y_test = y[train_mask], y[test_mask]

    configs = [
        ("CART (Gini, depth=5, Balanced)", "gini", 5, "Implemented (scikit-learn CART)"),
        ("CART (Gini, depth=8, Balanced)", "gini", 8, "Implemented (scikit-learn CART)"),
        ("Entropy Binary Split (depth=5, Balanced)", "entropy", 5, "Library Binary Entropy (ID3/C4.5 Proxy)"),
        ("Entropy Binary Split (depth=8, Balanced)", "entropy", 8, "Library Binary Entropy (ID3/C4.5 Proxy)"),
    ]

    rows = []
    roc_points = []
    tree_texts = {}
    best_imp_df = None

    for name, crit, depth, impl_type in configs:
        t0 = time.perf_counter()
        clf = DecisionTreeClassifier(
            criterion=crit,
            max_depth=depth,
            min_samples_split=100,
            min_samples_leaf=50,
            class_weight="balanced",
            random_state=42,
        )
        clf.fit(X_train, y_train)
        train_sec = round(time.perf_counter() - t0, 3)

        y_pred = clf.predict(X_test)
        y_prob = clf.predict_proba(X_test)[:, 1]
        cm = confusion_matrix(y_test, y_pred)

        rows.append({
            "Model": name,
            "Criterion": crit,
            "MaxDepth": depth,
            "Implementation": impl_type,
            "Accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "Precision": round(float(precision_score(y_test, y_pred)), 4),
            "Recall": round(float(recall_score(y_test, y_pred)), 4),
            "F1_Score": round(float(f1_score(y_test, y_pred)), 4),
            "ROC_AUC": round(float(roc_auc_score(y_test, y_prob)), 4),
            "TN": int(cm[0, 0]),
            "FP": int(cm[0, 1]),
            "FN": int(cm[1, 0]),
            "TP": int(cm[1, 1]),
            "TrainTimeSec": train_sec,
        })

        fpr, tpr, _ = roc_curve(y_test, y_prob)
        step = max(1, len(fpr) // 120)
        for f_val, t_val in zip(fpr[::step], tpr[::step]):
            roc_points.append({"Model": name, "FPR": round(float(f_val), 4), "TPR": round(float(t_val), 4)})

        if depth == 5:
            tree_texts[name] = export_text(clf, feature_names=list(X_train.columns), max_depth=4)
        if name == "CART (Gini, depth=5, Balanced)":
            best_imp_df = pd.DataFrame({
                "Feature": X_train.columns,
                "Importance": clf.feature_importances_,
            }).sort_values("Importance", ascending=False).head(15)

    pd.DataFrame(rows).to_csv(ML_OUT_DIR / "dt_comparison.csv", index=False)
    pd.DataFrame(roc_points).to_csv(ML_OUT_DIR / "dt_roc_curves.csv", index=False)
    if best_imp_df is not None:
        best_imp_df.to_csv(ML_OUT_DIR / "dt_feature_importance.csv", index=False)
    (ML_OUT_DIR / "dt_tree_rules.json").write_text(json.dumps(tree_texts, indent=2), encoding="utf-8")

    meta = {
        "source": source,
        "target": "ArrestFlag (0/1)",
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "positive_rate_pct": round(float(y.mean() * 100.0), 2),
        "models_evaluated": len(rows),
    }
    (ML_OUT_DIR / "dt_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[ML] Decision Tree experiments complete ({len(rows)} models).")
    return meta


# =====================================================================
# 3. ASSOCIATION RULE MINING (Apriori, FP-Growth, Pure-Python ECLAT, Multilevel)
# =====================================================================
def _eclat_vertical(df_bool: pd.DataFrame, min_support: float) -> Tuple[pd.DataFrame, float]:
    """
    Genuine ECLAT implementation using vertical tidset intersections.
    Returns (DataFrame[support, itemsets], elapsed_seconds).
    """
    t0 = time.perf_counter()
    n_tx = len(df_bool)
    min_count = int(np.ceil(min_support * n_tx))

    # Build vertical tidsets for 1-itemsets using integer bitmasks (fast & exact)
    tidsets: Dict[str, int] = {}
    for col in df_bool.columns:
        idx = np.flatnonzero(df_bool[col].values)
        if len(idx) >= min_count:
            mask = 0
            for i in idx:
                mask |= (1 << int(i))
            tidsets[col] = mask

    frequent: List[Tuple[float, frozenset]] = []
    for item, mask in tidsets.items():
        frequent.append((mask.bit_count() / n_tx, frozenset([item])))

    def _recurse(prefix: Tuple[str, ...], prefix_mask: int, items: List[Tuple[str, int]]):
        for i in range(len(items)):
            item_a, mask_a = items[i]
            new_prefix = prefix + (item_a,)
            suffix_items = []
            for j in range(i + 1, len(items)):
                item_b, mask_b = items[j]
                inter = mask_a & mask_b
                cnt = inter.bit_count()
                if cnt >= min_count:
                    frequent.append((cnt / n_tx, frozenset(new_prefix + (item_b,))))
                    suffix_items.append((item_b, inter))
            if suffix_items:
                _recurse(new_prefix, mask_a, suffix_items)

    sorted_items = sorted(tidsets.items(), key=lambda kv: kv[0])
    for i in range(len(sorted_items)):
        item_a, mask_a = sorted_items[i]
        suffix = []
        for j in range(i + 1, len(sorted_items)):
            item_b, mask_b = sorted_items[j]
            inter = mask_a & mask_b
            cnt = inter.bit_count()
            if cnt >= min_count:
                frequent.append((cnt / n_tx, frozenset([item_a, item_b])))
                suffix.append((item_b, inter))
        if suffix:
            _recurse((item_a,), mask_a, suffix)

    elapsed = time.perf_counter() - t0
    out_df = pd.DataFrame(frequent, columns=["support", "itemsets"])
    return out_df, elapsed


def run_arm_experiments() -> Dict[str, Any]:
    print("[ML] Running Association Rule Mining Experiments (Apriori, FP-Growth, ECLAT, Multilevel)...")
    ML_OUT_DIR.mkdir(parents=True, exist_ok=True)
    df, source = _load_incident_ml_df()

    def _region(d):
        s = str(d).zfill(3)
        if s in ("001", "018"):
            return "Region:Downtown"
        if s in ("002", "003", "007", "008", "009"):
            return "Region:South"
        if s in ("010", "011", "015"):
            return "Region:West"
        if s in ("014", "016", "017", "019", "020", "024"):
            return "Region:North"
        return "Region:FarSouth"

    df["region"] = df["district"].apply(_region)
    df["cat_l1"] = "Cat:" + df["crimecategorygroup"].astype(str)
    df["type_l2"] = "Type:" + df["primarytype"].astype(str)
    df["loc"] = "Loc:" + df["locationgroup"].astype(str)
    df["time"] = "Time:" + df["timeband"].astype(str)
    df["dayperiod"] = np.where(df["isweekend"] == 1, "Weekend", "Weekday")
    df["domestic"] = np.where(df["domesticflag"] == 1, "Domestic:Yes", "Domestic:No")
    df["arrest"] = np.where(df["arrestflag"] == 1, "Arrest:Yes", "Arrest:No")

    # Transaction Set 1: Incident Context Baskets (497,919 rows)
    tx_l2 = df[["type_l2", "loc", "region", "time", "dayperiod", "domestic", "arrest"]].values.tolist()
    te = TransactionEncoder()
    df_bool_l2 = pd.DataFrame(te.fit(tx_l2).transform(tx_l2), columns=te.columns_)

    min_sup = 0.02
    proc = psutil.Process(os.getpid())

    # Apriori
    mem_before = proc.memory_info().rss
    t0 = time.perf_counter()
    fi_ap = apriori(df_bool_l2, min_support=min_sup, use_colnames=True)
    t_ap = time.perf_counter() - t0
    peak_ap = max(proc.memory_info().rss - mem_before, 0)

    # FP-Growth
    mem_before = proc.memory_info().rss
    t0 = time.perf_counter()
    fi_fp = fpgrowth(df_bool_l2, min_support=min_sup, use_colnames=True)
    t_fp = time.perf_counter() - t0
    peak_fp = max(proc.memory_info().rss - mem_before, 0)

    # Matched 50,000-row sample comparison (Apriori, FP-Growth, ECLAT on identical sample)
    df_sample_50k = df_bool_l2.sample(n=50000, random_state=42)
    mem_before = proc.memory_info().rss
    t0 = time.perf_counter()
    fi_ap_50k = apriori(df_sample_50k, min_support=min_sup, use_colnames=True)
    t_ap_50k = time.perf_counter() - t0
    peak_ap_50k = max(proc.memory_info().rss - mem_before, 0)

    mem_before = proc.memory_info().rss
    t0 = time.perf_counter()
    fi_fp_50k = fpgrowth(df_sample_50k, min_support=min_sup, use_colnames=True)
    t_fp_50k = time.perf_counter() - t0
    peak_fp_50k = max(proc.memory_info().rss - mem_before, 0)

    mem_before = proc.memory_info().rss
    fi_ec, t_ec = _eclat_vertical(df_sample_50k, min_support=min_sup)
    peak_ec = max(proc.memory_info().rss - mem_before, 0)

    # Rules from full 497,919 FP-Growth itemsets
    all_rules = association_rules(fi_fp, metric="confidence", min_threshold=0.20)
    all_rules["antecedents_str"] = all_rules["antecedents"].apply(lambda x: ", ".join(sorted(list(x))))
    all_rules["consequents_str"] = all_rules["consequents"].apply(lambda x: ", ".join(sorted(list(x))))
    save_rules = all_rules[["antecedents_str", "consequents_str", "support", "confidence", "lift"]].copy()
    save_rules = save_rules.sort_values("lift", ascending=False)
    save_rules.to_csv(ML_OUT_DIR / "arm_rules_full.csv", index=False)

    # Top Frequent Itemsets
    fi_save = fi_fp.copy()
    fi_save["itemset"] = fi_save["itemsets"].apply(lambda x: ", ".join(sorted(list(x))))
    fi_save["length"] = fi_save["itemsets"].apply(len)
    fi_save[["itemset", "length", "support"]].sort_values("support", ascending=False).head(60).to_csv(
        ML_OUT_DIR / "arm_frequent_itemsets.csv", index=False
    )

    # Multilevel ARM: Level 1 (CrimeCategoryGroup, min_sup=0.05) vs Level 2 (PrimaryType, min_sup=0.02)
    tx_l1 = df[["cat_l1", "loc", "region", "time", "dayperiod", "domestic", "arrest"]].values.tolist()
    te_l1 = TransactionEncoder()
    df_bool_l1 = pd.DataFrame(te_l1.fit(tx_l1).transform(tx_l1), columns=te_l1.columns_)
    fi_l1 = fpgrowth(df_bool_l1, min_support=0.05, use_colnames=True)
    rules_l1 = association_rules(fi_l1, metric="confidence", min_threshold=0.30)
    rules_l1 = rules_l1[rules_l1["lift"] > 1.2].copy()
    rules_l1["Level"] = "Level 1 (CrimeCategoryGroup, sup>=0.05)"
    rules_l1["antecedents_str"] = rules_l1["antecedents"].apply(lambda x: ", ".join(sorted(list(x))))
    rules_l1["consequents_str"] = rules_l1["consequents"].apply(lambda x: ", ".join(sorted(list(x))))

    rules_l2_sub = all_rules[all_rules["lift"] > 1.25].head(30).copy()
    rules_l2_sub["Level"] = "Level 2 (PrimaryType, sup>=0.02)"

    ml_rules = pd.concat([
        rules_l1[["Level", "antecedents_str", "consequents_str", "support", "confidence", "lift"]].sort_values("lift", ascending=False).head(25),
        rules_l2_sub[["Level", "antecedents_str", "consequents_str", "support", "confidence", "lift"]],
    ], ignore_index=True)
    ml_rules.to_csv(ML_OUT_DIR / "arm_multilevel_rules.csv", index=False)

    # Secondary Spatiotemporal Basket: District x Date x TimeBand -> co-occurring CrimeCategoryGroups
    baskets = (
        df.groupby(["district", df["date"].astype(str).str[:10], "timeband"])["crimecategorygroup"]
        .apply(lambda s: list(set(s)))
        .tolist()
    )
    te_sp = TransactionEncoder()
    df_sp = pd.DataFrame(te_sp.fit(baskets).transform(baskets), columns=te_sp.columns_)
    fi_sp = fpgrowth(df_sp, min_support=0.10, use_colnames=True)
    rules_sp = association_rules(fi_sp, metric="confidence", min_threshold=0.50)
    rules_sp["antecedents_str"] = rules_sp["antecedents"].apply(lambda x: ", ".join(sorted(list(x))))
    rules_sp["consequents_str"] = rules_sp["consequents"].apply(lambda x: ", ".join(sorted(list(x))))
    rules_sp[["antecedents_str", "consequents_str", "support", "confidence", "lift"]].sort_values("lift", ascending=False).to_csv(
        ML_OUT_DIR / "arm_spatiotemporal_rules.csv", index=False
    )

    algo_comp = pd.DataFrame([
        {
            "Algorithm": "Apriori (mlxtend)",
            "Scope": "Full (497,919)",
            "DatasetRows": len(df_bool_l2),
            "MinSupport": min_sup,
            "FrequentItemsets": len(fi_ap),
            "RuntimeSec": round(t_ap, 3),
            "PeakMemMB": round(peak_ap / (1024 * 1024), 2),
            "Approach": "Horizontal BFS + Candidate Generation",
        },
        {
            "Algorithm": "FP-Growth (mlxtend)",
            "Scope": "Full (497,919)",
            "DatasetRows": len(df_bool_l2),
            "MinSupport": min_sup,
            "FrequentItemsets": len(fi_fp),
            "RuntimeSec": round(t_fp, 3),
            "PeakMemMB": round(peak_fp / (1024 * 1024), 2),
            "Approach": "Compressed FP-Tree (No Candidate Gen)",
        },
        {
            "Algorithm": "Apriori (mlxtend)",
            "Scope": "Sample (50,000)",
            "DatasetRows": len(df_sample_50k),
            "MinSupport": min_sup,
            "FrequentItemsets": len(fi_ap_50k),
            "RuntimeSec": round(t_ap_50k, 3),
            "PeakMemMB": round(peak_ap_50k / (1024 * 1024), 2),
            "Approach": "Horizontal BFS + Candidate Generation (50K sample)",
        },
        {
            "Algorithm": "FP-Growth (mlxtend)",
            "Scope": "Sample (50,000)",
            "DatasetRows": len(df_sample_50k),
            "MinSupport": min_sup,
            "FrequentItemsets": len(fi_fp_50k),
            "RuntimeSec": round(t_fp_50k, 3),
            "PeakMemMB": round(peak_fp_50k / (1024 * 1024), 2),
            "Approach": "Compressed FP-Tree (50K sample)",
        },
        {
            "Algorithm": "ECLAT (Pure-Python Vertical Tidset)",
            "Scope": "Sample (50,000)",
            "DatasetRows": len(df_sample_50k),
            "MinSupport": min_sup,
            "FrequentItemsets": len(fi_ec),
            "RuntimeSec": round(t_ec, 3),
            "PeakMemMB": round(peak_ec / (1024 * 1024), 2),
            "Approach": "Vertical Bitmask Intersection (50K sample)",
        },
    ])
    algo_comp.to_csv(ML_OUT_DIR / "arm_algorithm_comparison.csv", index=False)

    meta = {
        "source": source,
        "incident_transactions": int(len(df_bool_l2)),
        "spatiotemporal_baskets": int(len(baskets)),
        "total_rules_mined": int(len(save_rules)),
        "multilevel_rules": int(len(ml_rules)),
    }
    (ML_OUT_DIR / "arm_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[ML] ARM complete: Apriori={t_ap:.2f}s, FP-Growth={t_fp:.2f}s, ECLAT(50K)={t_ec:.2f}s, Rules={len(save_rules)}")
    return meta


if __name__ == "__main__":
    run_regression_experiments()
    run_decision_tree_experiments()
    run_arm_experiments()
    print("[ML] All ML & Data Mining experiments saved to outputs/ml_experiments/.")
