"""Hediye Seçici — vllm-sr/d3-flash (9B, BF16) Çanta Zevk Modeli Eğitimi, Kör Test & Google Drive Yedekleme.

Colab Pro L4 (24 GB) üzerinde 16 GB VRAM ile sıfır OOM riskiyle çalışır.
"""
from __future__ import annotations

import concurrent.futures
import json
import math
import time
from pathlib import Path
from typing import Any

import httpx
import numpy as np
import torch
from PIL import Image
from scipy.optimize import minimize
from scipy.stats import spearmanr
from transformers import AutoModel

BASE_SITE = "https://emreealtinbas.github.io/emrekadoyaasik/"
RATINGS_URL = "https://raw.githubusercontent.com/emreealtinbas/emrekadoyaasik/main/canta_ratings.json"
WORK_DIR = Path("/content/canta_train")
IMG_DIR = WORK_DIR / "images"
DRIVE_OUT = Path("/content/drive/MyDrive/HediyeSecici/canta_d3_flash")
LOCAL_OUT = WORK_DIR / "output"

MODEL_ID = "vllm-sr/d3-flash"

# Çantaya özel 12 yüksek-ayırt-edici görsel soru (55+ sürekli olasılık + skor)
BAG_QUESTIONS: dict[str, dict[str, Any]] = {
    "bag_type": {
        "type": "choice",
        "instructions": "Exact style/type of women's handbag shown",
        "criteria": {
            "shoulder_baguette": "Compact underarm shoulder bag or baguette bag",
            "hobo_slouchy": "Soft slouchy hobo or crescent shoulder bag",
            "crossbody_messenger": "Long-strap crossbody or messenger bag",
            "tote_shopper": "Large open tote or shopper bag",
            "top_handle_satchel": "Structured top-handle handbag or satchel",
            "mini_clutch_evening": "Tiny mini bag, evening clutch or party bag",
            "backpack": "Backpack",
            "wallet_pouch": "Wallet, cardholder or small zip pouch",
        },
    },
    "material": {
        "type": "choice",
        "instructions": "Primary surface material and finish of the bag",
        "criteria": {
            "smooth_leather": "Smooth matte or semi-matte leather / faux leather",
            "patent_glossy": "Shiny patent, glossy or metallic leather",
            "suede_nubuck": "Soft suede, nubuck or velvet texture",
            "quilted_padded": "Quilted, puffed or stitched padded leather",
            "fabric_canvas_nylon": "Canvas, denim, nylon or casual textile",
            "woven_straw_beaded": "Woven, braided, straw, crochet or beaded",
            "fur_plush_shearling": "Plush faux fur or shearling",
        },
    },
    "color_tone": {
        "type": "choice",
        "instructions": "Primary color of the bag",
        "criteria": {
            "black": "Black or charcoal",
            "brown_chocolate_tan": "Dark brown, chocolate, cognac or camel tan",
            "burgundy_cherry": "Burgundy, wine red or dark cherry",
            "cream_beige_white": "White, ivory, cream, ecru or light beige",
            "pastel_soft": "Soft pastel pink, baby blue, mint or lavender",
            "olive_khaki_green": "Olive, khaki, forest green or grey",
            "vivid_metallic": "Bright red/vivid color, gold, silver or leopard/animal print",
        },
    },
    "hardware_detail": {
        "type": "choice",
        "instructions": "Main decorative hardware or trim detail",
        "criteria": {
            "buckles_studs_grommets": "Bold buckles, metal studs, eyelets or biker cargo pockets",
            "chain_strap": "Metal chain strap or chain accent",
            "minimal_clean": "Very clean, minimal or hidden hardware",
            "logo_monogram": "Visible brand logo, monogram print or large emblem",
            "bow_charm_ruffle": "Bow, cute charm, tassel, gather or romantic detail",
            "gold_clasp_classic": "Classic gold turn-lock, frame clasp or vintage hardware",
        },
    },
    "metal_color": {
        "type": "choice",
        "instructions": "Color of buckles, zippers or chains on the bag",
        "criteria": {
            "silver": "Silver or gunmetal cool metal",
            "gold": "Gold or warm brass metal",
            "none": "No noticeable metal hardware",
        },
    },
    "aesthetic": {
        "type": "choice",
        "instructions": "Overall fashion aesthetic of the bag",
        "criteria": {
            "y2k_edgy_cool": "Trendy Y2K, edgy cool-girl, biker or Bershka/street-chic vibe",
            "minimal_modern": "Clean modern minimalist quiet-luxury",
            "classic_mature": "Traditional classic, office or mature formal style",
            "cute_romantic": "Cute, girly, soft romantic or coquette",
            "casual_sporty": "Everyday casual, sporty or utilitarian",
            "boho_vintage": "Bohemian, rustic or retro vintage",
        },
    },
    "size_scale": {
        "type": "score",
        "instructions": "Bag size from tiny mini to oversized large",
        "criteria": ["tiny mini", "small", "medium", "large", "oversized"],
    },
    "edginess": {
        "type": "score",
        "instructions": "How edgy/cool/youthful vs traditional/classic?",
        "criteria": ["very traditional", "classic", "modern neutral", "cool trendy", "very edgy/Y2K"],
    },
    "softness": {
        "type": "score",
        "instructions": "How soft/slouchy vs rigid/boxy structured?",
        "criteria": ["very boxy rigid", "structured", "balanced", "soft", "very slouchy"],
    },
    "minimalism": {
        "type": "score",
        "instructions": "How clean/plain vs heavily detailed with pockets/buckles/chains?",
        "criteria": ["very busy/detailed", "detailed", "balanced", "clean", "ultra minimal"],
    },
    "youthful_trend": {
        "type": "score",
        "instructions": "How trendy for a stylish 20-year-old woman?",
        "criteria": ["dated/older", "plain basic", "nice everyday", "stylish trendy", "peak gen-z IT-bag"],
    },
    "evening_vs_daily": {
        "type": "score",
        "instructions": "Casual everyday use vs dressy night-out?",
        "criteria": ["very casual", "everyday", "day-to-night", "dressy", "party/evening"],
    },
}

LABELS_TR: dict[str, str] = {
    "d3_bag_type_shoulder_baguette": "Omuz / baget çanta formu",
    "d3_bag_type_hobo_slouchy": "Yumuşak hobo / yarım ay form",
    "d3_bag_type_crossbody_messenger": "Çapraz askılı çanta",
    "d3_bag_type_tote_shopper": "Büyük tote / shopper çanta",
    "d3_bag_type_top_handle_satchel": "Kısa saplı kalıplı el çantası",
    "d3_bag_type_mini_clutch_evening": "Mini / gece portföy çantası",
    "d3_bag_type_backpack": "Sırt çantası",
    "d3_bag_type_wallet_pouch": "Cüzdan / küçük kese form",
    "d3_material_smooth_leather": "Düz mat deri görünümü",
    "d3_material_patent_glossy": "Parlak / rugan / metalik yüzey",
    "d3_material_suede_nubuck": "Süet / nubuk / kadife doku",
    "d3_material_quilted_padded": "Kapitone / şişme dikişli doku",
    "d3_material_fabric_canvas_nylon": "Kanvas / kumaş / naylon",
    "d3_material_woven_straw_beaded": "Örgü / hasır / boncuk doku",
    "d3_material_fur_plush_shearling": "Peluş / kürk doku",
    "d3_color_tone_black": "Siyah / koyu ton",
    "d3_color_tone_brown_chocolate_tan": "Kahverengi / çikolata / taba",
    "d3_color_tone_burgundy_cherry": "Bordo / vişne rengi",
    "d3_color_tone_cream_beige_white": "Krem / bej / ekru / beyaz",
    "d3_color_tone_pastel_soft": "Yumuşak pastel ton",
    "d3_color_tone_olive_khaki_green": "Haki / zeytin / yeşil / gri",
    "d3_color_tone_vivid_metallic": "Canlı renk / metalik / leopar",
    "d3_hardware_detail_buckles_studs_grommets": "Toka / zımba / kargo cep detayı",
    "d3_hardware_detail_chain_strap": "Zincir askı / zincir detay",
    "d3_hardware_detail_minimal_clean": "Minimal sade donanım",
    "d3_hardware_detail_logo_monogram": "Belirgin logo / monogram baskı",
    "d3_hardware_detail_bow_charm_ruffle": "Fiyonk / charm / büzgü detay",
    "d3_hardware_detail_gold_clasp_classic": "Klasik altın kilit / klips",
    "d3_metal_color_silver": "Gümüş rengi metal aksesuar",
    "d3_metal_color_gold": "Altın rengi metal aksesuar",
    "d3_metal_color_none": "Metal detaysız",
    "d3_aesthetic_y2k_edgy_cool": "Y2K / havalı edgy-trend stil",
    "d3_aesthetic_minimal_modern": "Modern minimalist şıklık",
    "d3_aesthetic_classic_mature": "Klasik / olgun ofis tarzı",
    "d3_aesthetic_cute_romantic": "Tatlı / romantik feminen tarz",
    "d3_aesthetic_casual_sporty": "Günlük spor / sade tarz",
    "d3_aesthetic_boho_vintage": "Bohem / vintage hava",
    "d3_score_size_scale": "Daha büyük çanta boyutu",
    "d3_score_edginess": "Edgy / havalı genç çizgi",
    "d3_score_softness": "Yumuşak / dökümlü form (kalıpsız)",
    "d3_score_minimalism": "Sade / desensiz minimalist yüzey",
    "d3_score_youthful_trend": "Genç & trend IT-bag havası",
    "d3_score_evening_vs_daily": "Gece / şık kullanıma yakınlık",
}


def extract_color_features(img_path: Path) -> dict[str, float]:
    img = Image.open(img_path).convert("RGB").resize((160, 160), Image.Resampling.LANCZOS)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    crop = arr[20:140, 20:140, :]
    r, g, b = crop[:, :, 0], crop[:, :, 1], crop[:, :, 2]
    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    delta = cmax - cmin
    sat = np.where(cmax > 1e-6, delta / np.maximum(cmax, 1e-6), 0.0)
    val = cmax
    fg = ~((val > 0.92) & (sat < 0.08))
    if np.mean(fg) < 0.12:
        fg = np.ones_like(val, dtype=bool)
    gray = 0.299 * r + 0.587 * g + 0.114 * b
    gx = np.abs(np.diff(gray, axis=1))
    gy = np.abs(np.diff(gray, axis=0))
    return {
        "vis_r": float(np.mean(r[fg])),
        "vis_g": float(np.mean(g[fg])),
        "vis_b": float(np.mean(b[fg])),
        "vis_sat": float(np.mean(sat[fg])),
        "vis_val": float(np.mean(val[fg])),
        "vis_dark": float(np.mean(val[fg] < 0.25)),
        "vis_light": float(np.mean((val[fg] > 0.78) & (sat[fg] < 0.25))),
        "vis_vivid": float(np.mean((sat[fg] > 0.5) & (val[fg] > 0.3))),
        "vis_edge": float(min(0.5 * (np.mean(gx) + np.mean(gy)) * 6.0, 1.0)),
        "vis_contrast": float(min(float(np.std(gray)) * 3.0, 1.0)),
    }


def sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30.0, 30.0)))


def fit_ridge(X: np.ndarray, y: np.ndarray, alpha: float) -> tuple[np.ndarray, float]:
    xm = X.mean(axis=0)
    ym = float(y.mean())
    Xc = X - xm
    yc = y - ym
    w = np.linalg.solve(Xc.T @ Xc + alpha * np.eye(X.shape[1]), Xc.T @ yc)
    b = ym - float(xm @ w)
    return w, b


def fit_logistic(X: np.ndarray, y_bin: np.ndarray, reg: float, pos_weight: float = 1.0) -> tuple[np.ndarray, float]:
    n, d = X.shape
    sw = np.where(y_bin == 1, pos_weight, 1.0)
    sw = sw / np.mean(sw)

    def fg(params: np.ndarray) -> tuple[float, np.ndarray]:
        w, b = params[:-1], params[-1]
        p = sigmoid(X @ w + b)
        eps = 1e-9
        loss = -float(np.mean(sw * (y_bin * np.log(p + eps) + (1.0 - y_bin) * np.log(1.0 - p + eps))))
        loss += 0.5 * (reg / n) * float(w @ w)
        diff = sw * (p - y_bin) / n
        return loss, np.append(X.T @ diff + (reg / n) * w, float(np.sum(diff)))

    res = minimize(fg, np.zeros(d + 1), jac=True, method="L-BFGS-B")
    return res.x[:-1], float(res.x[-1])


def knn_predict(X_tr: np.ndarray, y_tr: np.ndarray, X_q: np.ndarray, k: int = 11, temp: float = 0.25) -> np.ndarray:
    ntr = np.linalg.norm(X_tr, axis=1, keepdims=True) + 1e-8
    nq = np.linalg.norm(X_q, axis=1, keepdims=True) + 1e-8
    sims = (X_q / nq) @ (X_tr / ntr).T
    idx = np.argsort(-sims, axis=1)[:, : min(k, X_tr.shape[0])]
    out = np.zeros(X_q.shape[0])
    for i in range(X_q.shape[0]):
        s = sims[i, idx[i]]
        w = np.exp((s - np.max(s)) / temp)
        w /= np.sum(w)
        out[i] = float(w @ y_tr[idx[i]])
    return out


def roc_auc(y_bin: np.ndarray, scores: np.ndarray) -> float:
    pos = scores[y_bin == 1]
    neg = scores[y_bin == 0]
    if len(pos) == 0 or len(neg) == 0:
        return 0.5
    wins = sum(float(np.sum(p > neg)) + 0.5 * float(np.sum(p == neg)) for p in pos)
    return wins / (len(pos) * len(neg))


def avg_precision(y_bin: np.ndarray, scores: np.ndarray) -> float:
    order = np.argsort(-scores)
    y_sorted = y_bin[order]
    n_pos = int(np.sum(y_sorted))
    if n_pos == 0:
        return 0.0
    hits = 0
    prec_sum = 0.0
    for rank, val in enumerate(y_sorted, start=1):
        if val == 1:
            hits += 1
            prec_sum += hits / rank
    return prec_sum / n_pos


def stratified_split(scores: list[int], test_ratio: float = 0.2, seed: int = 42) -> tuple[list[int], list[int]]:
    rng = np.random.default_rng(seed)
    by_s: dict[int, list[int]] = {}
    for i, s in enumerate(scores):
        by_s.setdefault(int(s), []).append(i)
    tr, te = [], []
    for s in sorted(by_s):
        g = by_s[s].copy()
        rng.shuffle(g)
        nt = max(1, int(round(len(g) * test_ratio)))
        te.extend(g[:nt])
        tr.extend(g[nt:])
    return sorted(tr), sorted(te)


def main() -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    LOCAL_OUT.mkdir(parents=True, exist_ok=True)

    use_drive = Path("/content/drive/MyDrive").exists()
    if use_drive:
        DRIVE_OUT.mkdir(parents=True, exist_ok=True)
        print(f"[Drive] Bağlı! Eğitilmiş model buraya yedeklenecek: {DRIVE_OUT}", flush=True)
    else:
        print("[Drive] Bağlı değil — sonuçlar /content/canta_train/output içine kaydedilecek.", flush=True)

    # 1. Puanları indir
    print("1) 253 çanta puanı indiriliyor...", flush=True)
    r = httpx.get(RATINGS_URL, timeout=20.0, follow_redirects=True)
    r.raise_for_status()
    ratings_list = r.json()["ratings"]
    print(f"   Toplam puanlanan çanta: {len(ratings_list)}", flush=True)

    # 2. Çanta fotoğraflarını paralel indir
    print("2) Çanta fotoğrafları indiriliyor...", flush=True)
    t0 = time.perf_counter()

    def dl_one(row: dict[str, Any]) -> tuple[dict[str, Any], Path]:
        rel = row["image"].lstrip("./")
        dst = IMG_DIR / Path(rel).name
        if not dst.exists():
            resp = httpx.get(BASE_SITE + rel, timeout=20.0, follow_redirects=True)
            resp.raise_for_status()
            dst.write_bytes(resp.content)
            im = Image.open(dst).convert("RGB")
            im.thumbnail((384, 384))
            im.save(dst, format="JPEG", quality=88)
        return row, dst

    items: list[tuple[dict[str, Any], Path]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        for res in ex.map(dl_one, ratings_list):
            items.append(res)
    print(f"   {len(items)} fotoğraf hazır ({time.perf_counter()-t0:.1f} sn).", flush=True)

    # 3. vllm-sr/d3-flash (BF16) yükle (L4'te 15.6 GB VRAM, önbellekte hazırsa ~15 sn!)
    print(f"3) {MODEL_ID} (BF16) yükleniyor...", flush=True)
    t_load = time.perf_counter()
    model = AutoModel.from_pretrained(MODEL_ID, trust_remote_code=True, device_map="auto", torch_dtype=torch.bfloat16)
    vram_gb = torch.cuda.memory_allocated() / (1024 ** 3)
    print(f"   Yüklendi ({time.perf_counter()-t_load:.1f} sn) | VRAM: {vram_gb:.2f} GB", flush=True)

    # 4. 253 çantadan d3-flash görsel Stil-DNA + renk parmak izi çıkar (önbellekli!)
    feat_cache_path = (DRIVE_OUT if use_drive else LOCAL_OUT) / "canta_d3_features_cache.json"
    feat_cache: dict[str, dict[str, float]] = {}
    if feat_cache_path.exists():
        try:
            feat_cache = json.loads(feat_cache_path.read_text(encoding="utf-8"))
        except Exception:
            feat_cache = {}

    print("4) vllm-sr/d3-flash tüm 253 çantayı görsel olarak analiz ediyor...", flush=True)
    t_ext = time.perf_counter()
    feature_rows: list[dict[str, float]] = []
    for idx, (row, img_path) in enumerate(items, start=1):
        pid = row["id"]
        if pid in feat_cache:
            feature_rows.append(feat_cache[pid])
            continue

        res = model.system_one(
            state="Analyze this women's handbag photo in detail: bag silhouette, material, color, hardware, aesthetic and trendiness.",
            images=[str(img_path)],
            questions=BAG_QUESTIONS,
        )
        ans = res.get("answers", {})
        feats: dict[str, float] = {}
        for qname, qspec in BAG_QUESTIONS.items():
            a = ans.get(qname, {})
            if qspec["type"] == "choice":
                probs = a.get("probabilities", {})
                for opt in qspec["criteria"]:
                    feats[f"d3_{qname}_{opt}"] = float(probs.get(opt, 0.0))
            else:
                max_lvl = max(len(qspec["criteria"]) - 1, 1)
                feats[f"d3_score_{qname}"] = float(a.get("score", max_lvl / 2.0)) / max_lvl
        feats.update(extract_color_features(img_path))
        feat_cache[pid] = feats
        feature_rows.append(feats)

        if idx % 25 == 0 or idx == len(items):
            elapsed = time.perf_counter() - t_ext
            eta = (elapsed / idx) * (len(items) - idx)
            print(f"   Analiz: {idx}/{len(items)} ({elapsed:.0f} sn geçti, tahmini kalan ~{eta:.0f} sn)", flush=True)
            feat_cache_path.write_text(json.dumps(feat_cache), encoding="utf-8")

    peak_vram = torch.cuda.max_memory_allocated() / (1024 ** 3)
    print(f"   Tüm 253 çanta analiz edildi! Peak VRAM: {peak_vram:.2f} GB", flush=True)

    # 5. %80 Eğitim (202 çanta) / %20 Kör Test (51 çanta) + 5-Katlı CV
    fnames = sorted(feature_rows[0].keys())
    X_raw = np.array([[r.get(k, 0.0) for k in fnames] for r in feature_rows], dtype=np.float64)
    y = np.array([float(row["score"]) for row, _ in items], dtype=np.float64)
    y_bin = (y >= 4.0).astype(np.float64)

    tr_idx, te_idx = stratified_split([int(v) for v in y], test_ratio=0.2, seed=42)
    mu = X_raw[tr_idx].mean(axis=0)
    sigma = np.where(X_raw[tr_idx].std(axis=0) < 1e-6, 1.0, X_raw[tr_idx].std(axis=0))
    X_tr = (X_raw[tr_idx] - mu) / sigma
    X_te = (X_raw[te_idx] - mu) / sigma
    y_tr, y_te = y[tr_idx], y[te_idx]
    yb_tr, yb_te = y_bin[tr_idx], y_bin[te_idx]

    # 5-fold CV ile en iyi regülarizasyon ve ensemble oranını seç
    rng = np.random.default_rng(42)
    folds = np.array_split(rng.permutation(len(tr_idx)), 5)

    best_reg = 15.0
    best_cv_auc = -1.0
    best_oof_log = np.zeros(len(tr_idx))
    for reg in [2.0, 5.0, 12.0, 25.0, 50.0, 100.0]:
        oof = np.zeros(len(tr_idx))
        for fi in range(5):
            vf = folds[fi]
            tf = np.concatenate([folds[j] for j in range(5) if j != fi])
            wl, bl = fit_logistic(X_tr[tf], yb_tr[tf], reg=reg, pos_weight=2.0)
            oof[vf] = sigmoid(X_tr[vf] @ wl + bl)
        a = roc_auc(yb_tr, oof)
        if a > best_cv_auc:
            best_cv_auc = a
            best_reg = reg
            best_oof_log = oof

    best_alpha = 40.0
    best_cv_mae = 999.0
    best_oof_ridge = np.zeros(len(tr_idx))
    for al in [5.0, 15.0, 40.0, 100.0, 250.0]:
        oof = np.zeros(len(tr_idx))
        for fi in range(5):
            vf = folds[fi]
            tf = np.concatenate([folds[j] for j in range(5) if j != fi])
            wr, br = fit_ridge(X_tr[tf], y_tr[tf], alpha=al)
            oof[vf] = np.clip(X_tr[vf] @ wr + br, 1.0, 5.0)
        mae = float(np.mean(np.abs(oof - y_tr)))
        if mae < best_cv_mae:
            best_cv_mae = mae
            best_alpha = al
            best_oof_ridge = oof

    # OOF k-NN
    oof_knn = np.zeros(len(tr_idx))
    for fi in range(5):
        vf = folds[fi]
        tf = np.concatenate([folds[j] for j in range(5) if j != fi])
        oof_knn[vf] = knn_predict(X_tr[tf], yb_tr[tf], X_tr[vf], k=11, temp=0.25)

    best_blend = 0.7
    best_ens_auc = -1.0
    for bl in [1.0, 0.85, 0.7, 0.55, 0.4]:
        comb = bl * best_oof_log + (1.0 - bl) * oof_knn
        a = roc_auc(yb_tr, comb)
        if a > best_ens_auc:
            best_ens_auc = a
            best_blend = bl

    # Eğitim setiyle kör test değerlendirmesi (51 çanta HİÇ GÖRMEDİ!)
    w_log_tr, b_log_tr = fit_logistic(X_tr, yb_tr, reg=best_reg, pos_weight=2.0)
    w_r_tr, b_r_tr = fit_ridge(X_tr, y_tr, alpha=best_alpha)

    p_log_te = sigmoid(X_te @ w_log_tr + b_log_tr)
    p_knn_te = knn_predict(X_tr, yb_tr, X_te, k=11, temp=0.25)
    p_ens_te = best_blend * p_log_te + (1.0 - best_blend) * p_knn_te
    pred_score_te = np.clip(X_te @ w_r_tr + b_r_tr, 1.0, 5.0)

    # Optimal karar eşiği (eğitim OOF'tan F1 maksimize eden)
    oof_ens = best_blend * best_oof_log + (1.0 - best_blend) * oof_knn
    best_thr, best_f1 = 0.5, -1.0
    for thr in np.linspace(0.25, 0.75, 21):
        tp = np.sum((oof_ens >= thr) & (yb_tr == 1))
        fp = np.sum((oof_ens >= thr) & (yb_tr == 0))
        fn = np.sum((oof_ens < thr) & (yb_tr == 1))
        f1 = (2 * tp) / max(2 * tp + fp + fn, 1)
        if f1 > best_f1:
            best_f1 = f1
            best_thr = float(thr)

    te_auc = roc_auc(yb_te, p_ens_te)
    te_ap = avg_precision(yb_te, p_ens_te)
    te_rho = float(spearmanr(y_te, p_ens_te).statistic)
    te_acc = float(np.mean((p_ens_te >= best_thr) == (yb_te == 1))) * 100.0
    order_te = np.argsort(-p_ens_te)
    top5 = int(np.sum(yb_te[order_te[:5]] == 1))
    top10 = int(np.sum(yb_te[order_te[:10]] == 1))
    top15 = int(np.sum(yb_te[order_te[:15]] == 1))
    bot20_safe = int(np.sum(yb_te[order_te[-20:]] == 0))

    # 6. Tüm 253 çanta üzerinde nihai üretim modelini eğit + Zevk Profili çıkar
    mu_all = X_raw.mean(axis=0)
    sigma_all = np.where(X_raw.std(axis=0) < 1e-6, 1.0, X_raw.std(axis=0))
    X_all = (X_raw - mu_all) / sigma_all
    w_log_all, b_log_all = fit_logistic(X_all, y_bin, reg=best_reg, pos_weight=2.0)
    w_r_all, b_r_all = fit_ridge(X_all, y, alpha=best_alpha)

    labeled_w = [(LABELS_TR[k], float(w)) for k, w in zip(fnames, w_log_all) if k in LABELS_TR]
    top_likes = sorted([x for x in labeled_w if x[1] > 0.05], key=lambda x: -x[1])[:8]
    top_dislikes = sorted([x for x in labeled_w if x[1] < -0.05], key=lambda x: x[1])[:8]

    artifact = {
        "category": "Çanta",
        "model_id": MODEL_ID,
        "trained_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "n_total": len(items),
        "n_train": len(tr_idx),
        "n_test": len(te_idx),
        "feature_names": fnames,
        "mu": mu_all.tolist(),
        "sigma": sigma_all.tolist(),
        "log_w": w_log_all.tolist(),
        "log_b": float(b_log_all),
        "ridge_w": w_r_all.tolist(),
        "ridge_b": float(b_r_all),
        "blend_weight": float(best_blend),
        "decision_threshold": round(best_thr, 3),
        "ref_X": X_all.tolist(),
        "ref_y_bin": y_bin.tolist(),
        "ref_scores": y.tolist(),
        "ref_ids": [row["id"] for row, _ in items],
        "likes": [{"label": l, "weight": round(w, 3)} for l, w in top_likes],
        "dislikes": [{"label": l, "weight": round(w, 3)} for l, w in top_dislikes],
        "blind_test_metrics": {
            "roc_auc": round(te_auc, 3),
            "pr_auc": round(te_ap, 3),
            "spearman": round(te_rho, 3),
            "accuracy_pct": round(te_acc, 1),
            "top5_hits": f"{top5}/5",
            "top10_hits": f"{top10}/10",
            "top15_hits": f"{top15}/15",
            "bottom20_correctly_rejected": f"{bot20_safe}/20",
            "base_like_rate_pct": round(float(np.mean(yb_te)) * 100.0, 1),
            "cv_auc": round(best_ens_auc, 3),
        },
    }

    for out_dir in ([LOCAL_OUT, DRIVE_OUT] if use_drive else [LOCAL_OUT]):
        (out_dir / "canta_d3_flash_model.json").write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")

    # Kullanıma hazır tahmin betiği de Drive'a kaydet
    predict_code = '''"""Drive'daki eğitilmiş vllm-sr/d3-flash Çanta Zevk Modeliyle yeni bir çanta fotoğrafını puanlar."""
import json
from pathlib import Path
import numpy as np
import torch
from PIL import Image
from transformers import AutoModel
from train_canta import BAG_QUESTIONS, LABELS_TR, extract_color_features, knn_predict, sigmoid

MODEL_JSON = Path("/content/drive/MyDrive/HediyeSecici/canta_d3_flash/canta_d3_flash_model.json")

def score_bag_image(image_path: str, d3_model=None):
    art = json.loads(MODEL_JSON.read_text(encoding="utf-8"))
    if d3_model is None:
        d3_model = AutoModel.from_pretrained(art["model_id"], trust_remote_code=True, device_map="auto", torch_dtype=torch.bfloat16)
    res = d3_model.system_one(
        state="Analyze this women's handbag photo in detail: bag silhouette, material, color, hardware, aesthetic and trendiness.",
        images=[image_path],
        questions=BAG_QUESTIONS,
    )
    ans = res.get("answers", {})
    feats = {}
    for qname, qspec in BAG_QUESTIONS.items():
        a = ans.get(qname, {})
        if qspec["type"] == "choice":
            probs = a.get("probabilities", {})
            for opt in qspec["criteria"]:
                feats[f"d3_{qname}_{opt}"] = float(probs.get(opt, 0.0))
        else:
            max_lvl = max(len(qspec["criteria"]) - 1, 1)
            feats[f"d3_score_{qname}"] = float(a.get("score", max_lvl / 2.0)) / max_lvl
    feats.update(extract_color_features(Path(image_path)))

    fnames = art["feature_names"]
    x = (np.array([feats.get(k, 0.0) for k in fnames]) - np.array(art["mu"])) / np.array(art["sigma"])
    p_log = float(sigmoid(np.array([x @ np.array(art["log_w"]) + art["log_b"]]))[0])
    p_knn = float(knn_predict(np.array(art["ref_X"]), np.array(art["ref_y_bin"]), x[None, :], k=11)[0])
    like_prob = art["blend_weight"] * p_log + (1.0 - art["blend_weight"]) * p_knn
    pred_score = float(np.clip(x @ np.array(art["ridge_w"]) + art["ridge_b"], 1.0, 5.0))

    contribs = x * np.array(art["log_w"])
    pos = [LABELS_TR[fnames[i]] for i in np.argsort(-contribs) if fnames[i] in LABELS_TR and contribs[i] > 0.05][:4]
    neg = [LABELS_TR[fnames[i]] for i in np.argsort(contribs) if fnames[i] in LABELS_TR and contribs[i] < -0.05][:4]

    verdict = "GÜÇLÜ ADAY — Çok büyük ihtimalle beğenir!" if like_prob >= 0.65 else ("ORTA / SINIRDA" if like_prob >= 0.42 else "RİSKLİ — Muhtemelen pas geçer")
    print(f"\\n>>> TAHMİN: Beğenme Olasılığı %{like_prob*100:.1f} | Tahmini Puan: {pred_score:.2f}/5 | Karar: {verdict}")
    print("    + Artıları:", ", ".join(pos) or "-")
    print("    - Eksileri:", ", ".join(neg) or "-")
    return {"like_prob_pct": round(like_prob * 100, 1), "pred_score": round(pred_score, 2), "verdict": verdict, "pos": pos, "neg": neg}
'''
    if use_drive:
        (DRIVE_OUT / "predict_bag.py").write_text(predict_code, encoding="utf-8")

    # 7. Çarpıcı Final Raporu Yazdır!
    m = artifact["blind_test_metrics"]
    print("\n" + "=" * 68)
    print("   ÇANTA ZEVK MODELİ (vllm-sr/d3-flash) — %20 KÖR TEST RAPORU")
    print("=" * 68)
    print(f"Toplam Veri     : {len(items)} çanta (Eğitim: {len(tr_idx)} | Kör Test: {len(te_idx)})")
    print(f"Rastgele Baz    : %{m['base_like_rate_pct']} beğeni oranı")
    print(f"ROC-AUC         : {m['roc_auc']}  (0.50 = rastgele, 0.80+ = çok güçlü, 0.85+ = harika!)")
    print(f"PR-AUC          : {m['pr_auc']}  (baz: {m['base_like_rate_pct']/100:.2f})")
    print(f"Spearman Corr   : {m['spearman']}")
    print(f"Doğruluk        : %{m['accuracy_pct']} (eşik: {best_thr:.2f})")
    print(f"İlk 5 Öneri     : {m['top5_hits']} gerçekten beğendi!")
    print(f"İlk 10 Öneri    : {m['top10_hits']} gerçekten beğendi!")
    print(f"İlk 15 Öneri    : {m['top15_hits']} gerçekten beğendi!")
    print(f"En Alt 20 Eleme : {m['bottom20_correctly_rejected']} doğru elendi (pas)!")
    print("-" * 68)
    print("EN ÇOK SEVDİĞİ ÇANTA ÖZELLİKLERİ:")
    for x in top_likes:
        print(f"  + {x[0]} ({x[1]:+.2f})")
    print("EN ÇOK KAÇINDIĞI / PAS GEÇTİĞİ ÖZELLİKLER:")
    for x in top_dislikes:
        print(f"  - {x[0]} ({x[1]:+.2f})")
    print("-" * 68)
    if use_drive:
        print(f"GOOGLE DRIVE YEDEĞİ HAZIR: {DRIVE_OUT / 'canta_d3_flash_model.json'}")
    print("=" * 68)


if __name__ == "__main__":
    main()
