# -*- coding: utf-8 -*-
"""
===================================
QmtFetcher - MiniQMT / QMT HTTP 行情源
===================================

对接迅投 QMT，逻辑对齐课程脚本「1-行情数据采集-QMT.py」：
- MiniQMT：本地 xtquant（WUCAI_QMT=miniqmt / xtquant）
- QMT HTTP：本机 HTTP 服务（默认，WUCAI_QMT=qmt）

仅支持 A 股 / 北交所日线；未配置时不实例化，避免无效探测。
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, Optional

import pandas as pd
import requests

from .base import (
    BaseFetcher,
    DataFetchError,
    STANDARD_COLUMNS,
    _is_hk_market,
    is_bse_code,
    normalize_stock_code,
)

logger = logging.getLogger(__name__)

_MINIQMT_TOKENS = frozenset({"miniqmt", "xtquant", "mini_qmt"})
_TRUTHY = frozenset({"1", "true", "yes", "on"})


def _env_truthy(name: str) -> bool:
    return (os.getenv(name) or "").strip().lower() in _TRUTHY


def _to_ymd(date_str: str) -> str:
    """将 YYYY-MM-DD / YYYYMMDD 转为 YYYYMMDD。"""
    s = (date_str or "").strip().replace("-", "")
    return s[:8] if len(s) >= 8 else s


class QmtFetcher(BaseFetcher):
    """
    QMT 日线数据源（MiniQMT 或 QMT HTTP）。

    启用条件（满足其一即可，见 has_configured_endpoint）：
    - QMT_ENABLED=true（WebUI 数据源页开关）
    - 配置了 QMT_BASE_URL / QMT_MODE
    - 配置了 WUCAI_QMT（与课程脚本一致）
    """

    name = "QmtFetcher"
    priority = int(os.getenv("QMT_PRIORITY", "0"))

    def __init__(self) -> None:
        cfg = self._load_config()
        # 优先级：Config（WebUI 保存后热加载）> 环境变量
        priority_raw = getattr(cfg, "qmt_priority", None) if cfg is not None else None
        if isinstance(priority_raw, int):
            self.priority = priority_raw
        else:
            self.priority = int(os.getenv("QMT_PRIORITY", "0"))

        self._mode = self._resolve_mode(cfg)
        base_url = ""
        if cfg is not None:
            base_url = (getattr(cfg, "qmt_base_url", None) or "").strip()
        if not base_url:
            base_url = (os.getenv("QMT_BASE_URL") or "http://127.0.0.1:15588").strip()
        self._base_url = base_url.rstrip("/") or "http://127.0.0.1:15588"

        token = ""
        if cfg is not None:
            token = (getattr(cfg, "qmt_token", None) or "").strip()
        if not token:
            token = (os.getenv("QMT_TOKEN") or "learning_ai_with_dr_chen").strip()
        self._token = token

        sector = ""
        if cfg is not None:
            sector = (getattr(cfg, "qmt_sector", None) or "").strip()
        if not sector:
            sector = (os.getenv("QMT_SECTOR") or "沪深A股").strip()
        self._sector = sector or "沪深A股"

        self._connected = False
        self._stock_name_cache: Dict[str, str] = {}
        logger.info(
            "[QmtFetcher] 初始化完成: mode=%s base_url=%s priority=%s",
            self._mode,
            self._base_url,
            self.priority,
        )

    @staticmethod
    def _load_config():
        """读取运行时 Config；失败时退回纯环境变量。"""
        try:
            from src.config import get_config

            return get_config()
        except Exception:
            return None

    @classmethod
    def _resolve_mode(cls, cfg=None) -> str:
        """返回 miniqmt 或 http。"""
        mode = ""
        if cfg is not None:
            mode = (getattr(cfg, "qmt_mode", None) or "").strip().lower()
        if not mode:
            mode = (os.getenv("QMT_MODE") or "").strip().lower()
        if not mode:
            mode = (os.getenv("WUCAI_QMT") or "").strip().lower()
        if mode in _MINIQMT_TOKENS:
            return "miniqmt"
        return "http"

    @classmethod
    def has_configured_endpoint(cls) -> bool:
        """是否已配置 QMT（opt-in，未配置则不注册）。"""
        if _env_truthy("QMT_ENABLED"):
            return True
        if (os.getenv("QMT_BASE_URL") or "").strip():
            return True
        if (os.getenv("WUCAI_QMT") or "").strip():
            return True
        if (os.getenv("QMT_MODE") or "").strip():
            return True
        cfg = cls._load_config()
        if cfg is None:
            return False
        if bool(getattr(cfg, "qmt_enabled", False)):
            return True
        if (getattr(cfg, "qmt_base_url", None) or "").strip():
            return True
        if (getattr(cfg, "qmt_mode", None) or "").strip():
            return True
        return False

    def _http_call(
        self,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
        method: str = "POST",
    ) -> Dict[str, Any]:
        """调用本机 QMT HTTP；强制禁用代理，避免 VPN 劫持 127.0.0.1。"""
        url = f"{self._base_url}{path}"
        try:
            resp = requests.request(
                method,
                url,
                headers={"Content-Type": "application/json", "X-Token": self._token},
                json=payload if method.upper() != "GET" else None,
                timeout=120,
                proxies={"http": None, "https": None},
            )
            resp.raise_for_status()
            body = resp.json()
            if not isinstance(body, dict):
                raise DataFetchError(f"QMT HTTP 响应格式异常: {type(body)}")
            return body
        except DataFetchError:
            raise
        except Exception as exc:
            raise DataFetchError(f"QMT HTTP 请求失败 {path}: {exc}") from exc

    def _ensure_connected(self) -> None:
        """按需连接 MiniQMT 或探测 HTTP。"""
        if self._connected:
            return
        if self._mode == "miniqmt":
            try:
                from xtquant import xtdata
            except ImportError as exc:
                raise DataFetchError(
                    "MiniQMT 模式需要安装并配置 xtquant（迅投 QMT）"
                ) from exc
            try:
                xtdata.connect()
            except Exception as exc:
                raise DataFetchError(f"MiniQMT 连接失败: {exc}") from exc
            self._connected = True
            logger.info("[QmtFetcher] MiniQMT 已连接")
            return

        # HTTP：探测 python_version
        try:
            ver = self._http_call("/api/sys/python_version", method="GET")
            logger.info(
                "[QmtFetcher] QMT HTTP 已连接 (Python %s)",
                str(ver.get("python_version", "?"))[:32],
            )
            self._connected = True
        except Exception as exc:
            raise DataFetchError(f"QMT HTTP 连接失败: {exc}") from exc

    def _to_qmt_code(self, stock_code: str) -> str:
        """将 DSA 股票代码转为 QMT 格式，如 600519 -> 600519.SH。"""
        raw = (stock_code or "").strip()
        if not raw:
            raise DataFetchError("股票代码为空")

        if _is_hk_market(raw):
            raise DataFetchError(f"QmtFetcher 不支持港股 {raw}")

        upper = raw.upper()
        # 已是 QMT / 交易所后缀
        if "." in upper:
            base, suffix = upper.rsplit(".", 1)
            if suffix == "SS":
                suffix = "SH"
            if suffix in ("SH", "SZ", "BJ") and base.isdigit():
                return f"{base}.{suffix}"

        code = normalize_stock_code(raw)
        if not (code.isdigit() and len(code) == 6):
            raise DataFetchError(f"QmtFetcher 仅支持 A 股/北交所 6 位代码，收到: {stock_code}")

        if is_bse_code(code):
            return f"{code}.BJ"
        if code.startswith(("5", "6", "9")):
            # 900xxx 为沪市 B 股；其余 5/6 开头多为沪市
            return f"{code}.SH"
        if code.startswith(("0", "1", "2", "3")):
            return f"{code}.SZ"
        raise DataFetchError(f"无法识别市场后缀: {stock_code}")

    def _fetch_kline_miniqmt(
        self, qmt_code: str, start_ymd: str, end_ymd: str
    ) -> Optional[pd.DataFrame]:
        from xtquant import xtdata

        xtdata.download_history_data(qmt_code, "1d", start_time=start_ymd, end_time=end_ymd or "")
        data = xtdata.get_market_data_ex(
            field_list=["open", "high", "low", "close", "volume", "amount"],
            stock_list=[qmt_code],
            period="1d",
            start_time=start_ymd,
            end_time=end_ymd or "",
            dividend_type="front",
        )
        if not data:
            return None
        return data.get(qmt_code)

    def _fetch_kline_http(
        self, qmt_code: str, start_ymd: str, end_ymd: str
    ) -> Optional[pd.DataFrame]:
        fields = ["open", "high", "low", "close", "volume", "amount"]
        body = self._http_call(
            "/api/data/market_data_ex",
            {
                "stock_code": qmt_code,
                "fields": ",".join(fields),
                "period": "1d",
                "start_time": start_ymd,
                "end_time": end_ymd or "",
                "count": -1,
                "dividend_type": "front",
            },
        )
        per_stock = (body.get("data") or {}).get(qmt_code, {})
        if not per_stock:
            return None
        keys = sorted({k for fld in per_stock.values() for k in fld.keys()})
        rows = {k: {fld: per_stock.get(fld, {}).get(k) for fld in fields} for k in keys}
        return pd.DataFrame.from_dict(rows, orient="index")

    def _fetch_raw_data(self, stock_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        """从 QMT 获取前复权日线原始数据。"""
        self._ensure_connected()
        qmt_code = self._to_qmt_code(stock_code)
        start_ymd = _to_ymd(start_date)
        end_ymd = _to_ymd(end_date)
        if not start_ymd:
            raise DataFetchError(f"无效开始日期: {start_date}")

        try:
            if self._mode == "miniqmt":
                df = self._fetch_kline_miniqmt(qmt_code, start_ymd, end_ymd)
            else:
                df = self._fetch_kline_http(qmt_code, start_ymd, end_ymd)
        except DataFetchError:
            raise
        except Exception as exc:
            raise DataFetchError(f"QMT 获取日线失败 {qmt_code}: {exc}") from exc

        if df is None or len(df) == 0:
            raise DataFetchError(f"QMT 返回空日线: {qmt_code} {start_ymd}~{end_ymd}")

        # 索引为交易日 YYYYMMDD，落到列便于标准化
        out = df.copy()
        if "date" not in out.columns:
            out = out.reset_index()
            # reset_index 后首列可能是 index / time / date
            first = out.columns[0]
            if first != "date":
                out = out.rename(columns={first: "date"})
        return out

    def _normalize_data(self, df: pd.DataFrame, stock_code: str) -> pd.DataFrame:
        """映射为 STANDARD_COLUMNS；成交量为 QMT 原始单位（手）。"""
        out = df.copy()
        # 日期统一为 YYYY-MM-DD
        date_raw = out["date"].astype(str).str.replace("-", "", regex=False).str[:8]
        out["date"] = (
            date_raw.str.slice(0, 4)
            + "-"
            + date_raw.str.slice(4, 6)
            + "-"
            + date_raw.str.slice(6, 8)
        )

        for col in ("open", "high", "low", "close", "volume", "amount"):
            if col in out.columns:
                out[col] = pd.to_numeric(out[col], errors="coerce")

        out = out.sort_values("date").drop_duplicates(subset=["date"], keep="last")
        if "pct_chg" not in out.columns:
            out["pct_chg"] = out["close"].pct_change() * 100.0
        else:
            out["pct_chg"] = pd.to_numeric(out["pct_chg"], errors="coerce")

        out["code"] = normalize_stock_code(stock_code)
        keep = ["code"] + [c for c in STANDARD_COLUMNS if c in out.columns]
        return out[keep].reset_index(drop=True)

    def get_stock_name(self, stock_code: str) -> Optional[str]:
        """获取证券简称（MiniQMT 优先；HTTP 无稳定接口时返回 None）。"""
        code_key = normalize_stock_code(stock_code)
        if code_key in self._stock_name_cache:
            return self._stock_name_cache[code_key]

        try:
            self._ensure_connected()
            qmt_code = self._to_qmt_code(stock_code)
        except DataFetchError:
            return None

        name: Optional[str] = None
        try:
            if self._mode == "miniqmt":
                from xtquant import xtdata

                detail = xtdata.get_instrument_detail(qmt_code) or {}
                name = (
                    detail.get("InstrumentName")
                    or detail.get("InstrumentNameCN")
                    or detail.get("name")
                )
            else:
                # 部分 QMT HTTP 网关提供 instrument_detail；失败则忽略
                try:
                    body = self._http_call(
                        "/api/data/instrument_detail",
                        {"stockcode": qmt_code},
                    )
                    detail = body.get("data") or body
                    if isinstance(detail, dict):
                        name = (
                            detail.get("InstrumentName")
                            or detail.get("InstrumentNameCN")
                            or detail.get("name")
                        )
                except Exception:
                    name = None
        except Exception as exc:
            logger.debug("[QmtFetcher] 获取名称失败 %s: %s", stock_code, exc)
            return None

        if name:
            name = str(name).strip()
            if name:
                self._stock_name_cache[code_key] = name
                return name
        return None

    def get_stock_list(self) -> Optional[pd.DataFrame]:
        """获取沪深 A 股列表（code, name）；name 可能为空。"""
        try:
            self._ensure_connected()
            if self._mode == "miniqmt":
                from xtquant import xtdata

                codes = xtdata.get_stock_list_in_sector(self._sector) or []
            else:
                body = self._http_call(
                    "/api/data/stock_list_in_sector",
                    {"sectorname": self._sector},
                )
                codes = (body or {}).get("stocks") or []

            rows = []
            for c in codes:
                c_str = str(c).strip().upper()
                if "." not in c_str:
                    continue
                bare = c_str.split(".")[0]
                if not (bare.isdigit() and len(bare) == 6):
                    continue
                rows.append({"code": bare, "name": ""})

            if not rows:
                return None
            return pd.DataFrame(rows)
        except Exception as exc:
            logger.warning("[QmtFetcher] 获取股票列表失败: %s", exc)
            return None

    def close(self) -> None:
        """释放连接标记（xtquant 无统一 disconnect 要求）。"""
        self._connected = False
