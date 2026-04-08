"""
Merchant Center data-laag: haal producten en performance data op via Content API.
"""
from __future__ import annotations

import datetime
from typing import Optional

import pandas as pd
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build


def _content_service(creds: Credentials):
    return build("content", "v2.1", credentials=creds)


# ── Producten ─────────────────────────────────────────────────────────────────

def fetch_products(creds: Credentials, merchant_id: str) -> pd.DataFrame:
    """
    Haal alle producten op uit het Merchant Center.
    Geeft een DataFrame terug met kolommen: item_id, title, brand, price, currency.
    """
    service = _content_service(creds)
    products = []
    page_token = None

    while True:
        req = service.products().list(merchantId=merchant_id, maxResults=250, pageToken=page_token)
        resp = req.execute()
        for p in resp.get("resources", []):
            products.append({
                "item_id": p.get("id", ""),
                "title": p.get("title", ""),
                "brand": p.get("brand", ""),
                "price": float(p.get("price", {}).get("value", 0) or 0),
                "currency": p.get("price", {}).get("currency", ""),
            })
        page_token = resp.get("nextPageToken")
        if not page_token:
            break

    return pd.DataFrame(products)


# ── Performance data ──────────────────────────────────────────────────────────

def fetch_performance_data(
    creds: Credentials,
    merchant_id: str,
    weeks: int = 52,
    metric: str = "clicks",
) -> pd.DataFrame:
    """
    Haal historische performance data op via de MC Reporting API.

    Parameters
    ----------
    weeks : int
        Aantal weken terug om data op te halen (max 52).
    metric : str
        Een van: clicks, impressions, conversions, conversionsValue.

    Returns
    -------
    pd.DataFrame met kolommen: item_id, week_id, <metric>
    Geschikt om direct aan feedx SimulationAnalysis te geven.
    """
    metric_map = {
        "clicks": "metrics.clicks",
        "impressions": "metrics.impressions",
        "conversions": "metrics.conversions",
        "conversionsValue": "metrics.conversionsValue",
        "revenue": "metrics.conversionsValue",
    }
    mc_metric = metric_map.get(metric, "metrics.clicks")
    metric_col = metric if metric != "revenue" else "conversionsValue"

    end_date = datetime.date.today() - datetime.timedelta(days=1)
    start_date = end_date - datetime.timedelta(weeks=weeks)

    query = f"""
        SELECT
            segments.date,
            segments.productId,
            {mc_metric}
        FROM MerchantPerformanceView
        WHERE segments.date BETWEEN '{start_date.isoformat()}' AND '{end_date.isoformat()}'
    """

    service = _content_service(creds)
    rows = []
    page_token = None

    while True:
        body = {"query": query.strip()}
        if page_token:
            body["pageToken"] = page_token
        resp = service.reports().search(merchantId=merchant_id, body=body).execute()

        for row in resp.get("results", []):
            date_str = row.get("segments", {}).get("date", "")
            product_id = row.get("segments", {}).get("productId", "")
            value = row.get("metrics", {}).get(metric_col, 0) or 0
            rows.append({
                "_date": date_str,
                "item_id": product_id,
                metric: float(value),
            })

        page_token = resp.get("nextPageToken")
        if not page_token:
            break

    if not rows:
        return pd.DataFrame(columns=["item_id", "week_id", metric])

    df = pd.DataFrame(rows)
    df["_date"] = pd.to_datetime(df["_date"])
    # week_id = ISO-weeknummer als geheel getal (bijv. 202401)
    df["week_id"] = df["_date"].dt.isocalendar().year * 100 + df["_date"].dt.isocalendar().week
    df["week_id"] = df["week_id"].astype(int)

    result = (
        df.groupby(["item_id", "week_id"], as_index=False)[metric]
        .sum()
    )
    return result
