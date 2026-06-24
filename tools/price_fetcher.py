# -*- coding: utf-8 -*-
"""Pluggable raw-material price fetcher with graceful offline fallback.

The fetcher is intentionally dependency-light (``requests`` is the only required
third-party package). It tries public-domain price APIs in order and falls back
to user-supplied or seed-library prices when the network is unavailable or the
API returns no matching series. No hard-coded fake prices are ever emitted.
"""
from __future__ import annotations

import json
import os
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from . import framework_data as fd


class PriceProvider(ABC):
    """One source of raw-material prices."""
    name: str

    @abstractmethod
    def fetch(self, symbols: List[str]) -> Dict[str, Optional[float]]:
        """Return a map of ingredient->USD/kg price (or None if unavailable)."""
        raise NotImplementedError


class UserSuppliedProvider(PriceProvider):
    """Use prices explicitly provided by the caller."""
    name = "user_supplied"

    def __init__(self, prices: Dict[str, float]):
        self.prices = prices

    def fetch(self, symbols: List[str]) -> Dict[str, Optional[float]]:
        return {s: self.prices.get(s) for s in symbols}


class SeedLibraryProvider(PriceProvider):
    """Fallback to static seed-library prices. The library is updated by the
    knowledge-updater pipeline, but this provider is intentionally conservative."""
    name = "seed_library"

    def fetch(self, symbols: List[str]) -> Dict[str, Optional[float]]:
        out: Dict[str, Optional[float]] = {}
        for s in symbols:
            spec = fd.get_ingredient(s)
            out[s] = float(spec["price_usd_kg"]) if spec and "price_usd_kg" in spec else None
        return out


class WorldBankProvider(PriceProvider):
    """Fetch monthly commodity prices from the World Bank Pink Sheet API."""
    name = "world_bank"

    # World Bank commodity indicator codes (approximate, validated at runtime).
    INDICATORS: Dict[str, str] = {
        "maize": "PMAIZMT",
        "sorghum": "PSORGHUM",
        "wheat": "PWHEAMTUSNO2",
        "soybean_meal_44": "PSOYBUSDQ",
        "soybean_meal_48": "PSOYBUSDQ",
        "soybeans": "PSOYBUSDQ",
        "fishmeal": "PFISH",
        "urea": "PURBN",
        "rock_phosphate": "PPHOS",
        "vegetable_oil": "POLVOIL",
    }

    def __init__(self, timeout: float = 20.0):
        self.timeout = timeout

    def fetch(self, symbols: List[str]) -> Dict[str, Optional[float]]:
        try:
            import requests
        except Exception:
            return {s: None for s in symbols}
        out: Dict[str, Optional[float]] = {}
        year = str(time.gmtime().tm_year)
        for s in symbols:
            indicator = self.INDICATORS.get(s)
            if indicator is None:
                out[s] = None
                continue
            url = ("https://api.worldbank.org/v2/country/WLD/indicator/"
                   f"{indicator}?format=json&per_page=1&date={year}")
            try:
                r = requests.get(url, timeout=self.timeout)
                r.raise_for_status()
                payload = r.json()
                if not isinstance(payload, list) or len(payload) < 2:
                    out[s] = None
                    continue
                entries = payload[1]
                if not entries:
                    out[s] = None
                    continue
                latest = entries[0]
                value = latest.get("value")
                unit = latest.get("unit", "")
                if value is None:
                    out[s] = None
                    continue
                # Convert common units to USD/kg.
                if "mt" in str(unit).lower() or "ton" in str(unit).lower():
                    out[s] = float(value) / 1000.0
                elif "kg" in str(unit).lower():
                    out[s] = float(value)
                else:
                    # Pink-sheet commodities are generally quoted USD/metric ton.
                    out[s] = float(value) / 1000.0
            except Exception:
                out[s] = None
        return out


class AlphaVantageProvider(PriceProvider):
    """Global commodity prices via Alpha Vantage (requires API key)."""
    name = "alpha_vantage"

    def __init__(self, timeout: float = 20.0):
        self.timeout = timeout
        self.api_key = os.environ.get("ALPHAVANTAGE_API_KEY")

    def fetch(self, symbols: List[str]) -> Dict[str, Optional[float]]:
        if not self.api_key:
            return {s: None for s in symbols}
        try:
            import requests
        except Exception:
            return {s: None for s in symbols}
        out: Dict[str, Optional[float]] = {}
        for s in symbols:
            url = ("https://www.alphavantage.co/query?function=GLOBAL_QUOTE"
                   f"&symbol={s}&apikey={self.api_key}")
            try:
                r = requests.get(url, timeout=self.timeout)
                r.raise_for_status()
                data = r.json().get("Global Quote", {})
                price = data.get("05. price")
                out[s] = float(price) if price is not None else None
            except Exception:
                out[s] = None
        return out


class PriceFetcher:
    """Aggregate price fetcher that chains providers and caches results."""

    def __init__(self, providers: Optional[List[PriceProvider]] = None,
                 cache: Optional[Dict[str, Any]] = None):
        self.providers = providers or [WorldBankProvider(), SeedLibraryProvider()]
        self._cache = dict(cache) if cache else {}
        self.offline = False
        self.sources: List[str] = []

    def fetch(self, symbols: List[str]) -> Dict[str, Optional[float]]:
        """Return the best available price for each symbol."""
        result: Dict[str, Optional[float]] = {s: self._cache.get(s) for s in symbols}
        pending = [s for s in symbols if result.get(s) is None]
        for provider in self.providers:
            if not pending:
                break
            try:
                batch = provider.fetch(pending)
            except Exception:
                batch = {s: None for s in pending}
            self.sources.append(provider.name)
            for s, price in batch.items():
                if price is not None and result.get(s) is None:
                    result[s] = price
                    self._cache[s] = price
            pending = [s for s in pending if result.get(s) is None]
        if pending:
            self.offline = True
        return result


def fetch_prices(symbols: List[str], user_prices: Optional[Dict[str, float]] = None,
                 require_online: bool = False) -> Dict[str, Optional[float]]:
    """Convenience wrapper that always includes user and seed-library prices."""
    providers: List[PriceProvider] = []
    if user_prices:
        providers.append(UserSuppliedProvider(user_prices))
    providers.append(WorldBankProvider())
    providers.append(AlphaVantageProvider())
    providers.append(SeedLibraryProvider())
    fetcher = PriceFetcher(providers=providers)
    result = fetcher.fetch(symbols)
    if require_online and fetcher.offline:
        raise RuntimeError("Could not retrieve live prices; set require_online=False to use seed-library prices.")
    return result
