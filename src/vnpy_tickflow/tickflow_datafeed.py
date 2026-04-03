from tickflow import TickFlow
from datetime import timedelta, datetime
from collections.abc import Callable
from copy import deepcopy
import re
import math
import pandas as pd
from pandas import DataFrame

from vnpy.trader.setting import SETTINGS
from vnpy.trader.datafeed import BaseDatafeed
from vnpy.trader.constant import Exchange, Interval
from vnpy.trader.object import BarData, HistoryRequest
from vnpy.trader.utility import round_to, ZoneInfo

# Data frequency mapping.
INTERVAL_VT2TF: dict[Interval, str] = {
    Interval.DAILY: "1d",
    Interval.WEEKLY: "1w"
}

# Exchange name mapping from vnpy to akshare.
EXCHANGE_VT2TF: dict[Exchange, str] = {
    Exchange.SSE: "SH",
    Exchange.SZSE: "SZ",
    Exchange.BSE: "BJ",

    Exchange.NYSE: "US",
    Exchange.NASDAQ: "US",
    Exchange.AMEX: "US",
    Exchange.SEHK: "HK",
}

# Time adjustment between vnpy and akshare mapping.
INTERVAL_ADJUSTMENT_MAP: dict[Interval, timedelta] = {
    Interval.MINUTE: timedelta(minutes=1),
    Interval.HOUR: timedelta(hours=1),
    Interval.DAILY: timedelta()
}

# China Shanghai Time Zone.
CHINA_TZ = ZoneInfo("Asia/Shanghai")

def to_tf_symbol(symbol: str, exchange: Exchange) -> str | None:
    """Convert vnpy exchange code to tickflow code"""
    if exchange in EXCHANGE_VT2TF:
        exchange_tf = EXCHANGE_VT2TF[exchange]
        return f"{symbol}.{exchange_tf}"
    return None

def to_tf_timestamp(dt:datetime) ->int:
    ts = pd.Timestamp(dt)
    if ts.tz is None:
        ts = ts.tz_localize(CHINA_TZ)
    else:
        ts = ts.tz_convert(CHINA_TZ)
    return int(ts.normalize().timestamp() * 1000)

class TickFlowDataFeed(BaseDatafeed):
    """TickFlow Data Service Interface"""
    def __init__(self) -> None:
        self.inited: bool = False

    def init(self, output: Callable = print) -> bool:
        if self.inited:
            return True
        self.tf = TickFlow.free()
        self.inited = True
        return True

    def query_bar_history(self, req: HistoryRequest, output: Callable = print) -> list[BarData] | None:
        """Query K Line data"""
        if not self.inited:
            self.init(output)

        symbol: str = req.symbol
        exchange: Exchange = req.exchange
        interval: Interval = req.interval
        start: datetime = req.start
        end: datetime = req.end

        tf_symbol: str | None = to_tf_symbol(symbol, exchange)
        if not tf_symbol:
            return None

        tf_period: str | None = INTERVAL_VT2TF.get(interval)
        if not tf_period:
            return None

        tf_starttime: int = to_tf_timestamp(start)
        tf_endtime: int = to_tf_timestamp(end)
        
        tf_count: int = (tf_endtime - tf_starttime) / 86400000
        if tf_count < 0:
            return None
        elif tf_count == 0:
            tf_count = 1
        else:
            tf_count = math.ceil(tf_count)
        
        adjustment: timedelta = INTERVAL_ADJUSTMENT_MAP[interval]

        try:
            df: DataFrame = self.tf.klines.get(
                symbol=tf_symbol,
                period=tf_period,
                count=tf_count,
                start_time=tf_starttime,
                end_time=tf_endtime,
                as_dataframe=True
            )
            # Filter time range.
            if not df.empty and 'trade_date' in df.columns:
                df['date'] = pd.to_datetime(df['trade_date'])
                start_date = pd.to_datetime(start.date())
                end_date = pd.to_datetime(end.date())
                df = df[(df['date'] >= start_date) & (df['date'] <= end_date)]
        except Exception as ex:
            output(f"An error occurred: {ex}")
            return []

        bar_dict: dict[datetime, BarData] = {}
        data: list[BarData] = []

        # Handling NaN values in raw data.
        if df is not None and not df.empty:
            # Fill NaN with 0.
            df.fillna(0, inplace=True)
                        
            # Ensure the necessary columns exist.
            required_columns = ['date', 'open', 'high', 'low', 'close', 'volume']
            if not all(col in df.columns for col in required_columns):
                output(f"The data format is incorrect; required columns are missing: {df.columns.tolist()}")
                return []

            for _ix, row in df.iterrows():
                # Handling date formats.
                if 'date' in row:
                    dt_str: str = str(row["date"])
                    try:
                        if len(dt_str) == 8 and dt_str.isdigit():  # YYYYMMDD
                            dt = datetime.strptime(dt_str, "%Y%m%d")
                        elif len(dt_str) == 10:  # YYYY-MM-DD
                            dt = datetime.strptime(dt_str[:10], "%Y-%m-%d")
                        else:  # Other formats try direct conversion.
                            dt = pd.to_datetime(dt_str).to_pydatetime()
                    except ValueError:
                        output(f"Unable to parse date format: {dt_str}")
                        continue
                else:
                    continue
                # In order to convert the akshare timestamp (at the end of the K-line) 
                # to the vnpy timestamp (at the start of the K-line).
                # Vnpy strategy know this K-line starts at time (dt-adjustment), When the data arrives at dt, 
                # the framework knows that this candlestick has ended and can trigger the strategy logic.
                dt: datetime = dt - adjustment

                # Ensure that timestamps include the time zone to facilitate data alignment across time zones.
                dt = dt.replace(tzinfo=CHINA_TZ)

                # Turnover calculation: Preferably use the turnover field; if not available, estimate using volume × close.
                turnover = row.get("amount", 0)
                if turnover == 0:
                    turnover = row.get("volume", 0) * row.get("close", 0)

                # Ensure that all price fields exist.
                open_price = row.get("open", 0)
                high_price = row.get("high", 0)
                low_price = row.get("low", 0)
                close_price = row.get("close", 0)
                volume = row.get("volume", 0)

                # Stocks and funds need to convert the trading volume unit from lots to shares.
                volume *= 100

                bar: BarData = BarData(
                    symbol=symbol,
                    exchange=exchange,
                    interval=interval,
                    datetime=dt,
                    open_price=round_to(open_price, 0.000001),  # Keep 6 decimal places.
                    high_price=round_to(high_price, 0.000001),
                    low_price=round_to(low_price, 0.000001),
                    close_price=round_to(close_price, 0.000001),
                    volume=volume,
                    turnover=turnover,
                    open_interest=0,
                    gateway_name="TF"
                )
                bar_dict[dt] = bar

        bar_keys = sorted(bar_dict.keys(), reverse=False)
        for i in bar_keys:
            data.append(bar_dict[i])

        return data