from datetime import datetime
from vnpy.trader.constant import Exchange, Interval
from vnpy.trader.object import HistoryRequest
from vnpy_tickflow import Datafeed

def req_and_resp(symbol: str, exchange: Exchange, interval: Interval, start: datetime, end: datetime):
    datafeed = Datafeed()
    if not datafeed.init():
        print("tickflow datafeed init failed")
        return
    req = HistoryRequest(
        symbol=symbol,           
        exchange=exchange,    
        interval=interval,
        start=start,
        end=end
    )
    resp = datafeed.query_bar_history(req)
    if resp:
        print(f"\ntotal data len of {symbol}.{exchange}: {len(resp)}")
        for bar in resp[:10]:
            print(
                f"{bar.datetime.date()}: "
                f"Open={bar.open_price}, High={bar.high_price}, "
                f"Low={bar.low_price}, Close={bar.close_price}, "
                f"Volume={bar.volume}, Amount={bar.turnover}"
            ) 

def main():
    start_time = datetime(2025,1,1)
    end_time = datetime(2026,1,1)
    req_and_resp("000001", Exchange.SSE, Interval.DAILY, start_time, end_time)  
    # req_and_resp("399001", Exchange.SZSE, Interval.DAILY, start_time, end_time) 
    # req_and_resp("899050", Exchange.BSE, Interval.DAILY, start_time, end_time) 
    # req_and_resp("00700", Exchange.SEHK, Interval.DAILY, start_time, end_time) 
    # req_and_resp("NVDA", Exchange.NASDAQ, Interval.DAILY, start_time, end_time) 

if __name__ == "__main__":
    main()