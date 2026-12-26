import numpy as np
import numpy.typing as npt
import pandas as pd
from sparse_table import SparseTable
from trade import Trade
import plotly.graph_objects as go

class CandleData:
    def __init__(self, file_name: str, convert_to_utc: bool):
        df = pd.read_csv(file_name)
        if convert_to_utc:
            timestamps = pd.to_datetime(df["timestamp"], utc=True)
        else:
            timestamps = [pd.Timestamp(s).tz_localize(None).to_datetime64() for s in df["timestamp"]]

        self.timestamps: npt.NDArray[np.datetime64] = np.array(timestamps, dtype="datetime64[ns]")
        self.open: npt.NDArray[np.float64] = df["open"].to_numpy(dtype=np.float64)
        self.high: npt.NDArray[np.float64] = df["high"].to_numpy(dtype=np.float64)
        self.low: npt.NDArray[np.float64] = df["low"].to_numpy(dtype=np.float64)
        self.close: npt.NDArray[np.float64] = df["close"].to_numpy(dtype=np.float64)

        assert len(self.timestamps) >= 2, "Data too short"
        delta = self.timestamps[1] - self.timestamps[0]
        self.resolution = int(delta / np.timedelta64(1, "s"))
        self.range_min = SparseTable(self.low, np.minimum)
        self.range_max = SparseTable(self.high, np.maximum)

    def __len__(self) -> int:
        return len(self.timestamps)

    def _get_range(
        self,
        timestamp: np.datetime64,
        candle_width: int,
        time_is_open_time: bool,
    ) -> tuple[int, int] | None:
        """
        Return [l, r), the indices of the candles covered by the
        requested time range.
        """

        assert self.resolution is not None
        assert candle_width > 0
        assert candle_width % self.resolution == 0, (candle_width, self.resolution)

        width = np.timedelta64(candle_width, "s")

        if time_is_open_time:
            start_time = timestamp
            end_time = timestamp + width
        else:
            end_time = timestamp
            start_time = timestamp - width

        l = int(np.searchsorted(self.timestamps, start_time, side="left"))
        r = l + candle_width // self.resolution

        if self.timestamps[l] >= end_time:
            return None

        while self.timestamps[l] < start_time:
            l += 1
        while self.timestamps[r - 1] >= end_time:
            r -= 1
        return l, r

    def get_ohlc(
        self,
        timestamp: np.datetime64,
        candle_width: int,
        time_is_open_time: bool,
    ) -> tuple[float, float, float, float] | None:
        """
        Return (open, high, low, close) for the requested time range.
        """

        lr_tuple = self._get_range(
            timestamp,
            candle_width,
            time_is_open_time,
        )

        if lr_tuple is None:
            return None
        l, r = lr_tuple

        return (
            float(self.open[l]),
            float(self.high[l:r].max()),
            float(self.low[l:r].min()),
            float(self.close[r - 1]),
        )

    def get_low(
        self,
        timestamp: np.datetime64,
        candle_width: int,
        time_is_open_time: bool,
    ) -> float | None:
        lr_tup = self._get_range(
            timestamp,
            candle_width,
            time_is_open_time,
        )
        if lr_tup is None:
            return None
        l, r = lr_tup

        return float(self.range_min[l, r - 1])

    def get_high(
        self,
        timestamp: np.datetime64,
        candle_width: int,
        time_is_open_time: bool,
    ) -> float:
        lr_tup = self._get_range(
            timestamp,
            candle_width,
            time_is_open_time,
        )
        if lr_tup is None:
            return None
        l, r = lr_tup

        return float(self.range_max[l, r - 1])

    def get_open(
        self,
        timestamp: np.datetime64,
        candle_width: int,
        time_is_open_time: bool,
    ) -> float:
        lr_tup = self._get_range(
            timestamp,
            candle_width,
            time_is_open_time,
        )
        if lr_tup is None:
            return None
        l, _ = lr_tup

        return float(self.open[l])

    def get_close(
        self,
        timestamp: np.datetime64,
        candle_width: int,
        time_is_open_time: bool,
    ) -> float:
        lr_tup = self._get_range(
            timestamp,
            candle_width,
            time_is_open_time,
        )
        if lr_tup is None:
            return None
        _, r = lr_tup

        return float(self.close[r - 1])
    
    def _attempt_sale(self, candle_index: int, trade : Trade) -> bool:
        # sells the trade if possible and returns True, else returns False
        timestamp: np.datetime64 = self.timestamps[candle_index] + np.timedelta64(self.resolution, "s")
        h, l = self.high[candle_index], self.low[candle_index]
        if trade.is_long_trade:
            high_limit = trade.target
            low_limit = trade.stop_loss
        else:
            high_limit = trade.stop_loss
            low_limit = trade.target

        if h >= high_limit and l <= low_limit:
            if (h + l) / 2 > trade.buy_price:
                trade.sell(high_limit, timestamp)
                return True
            else:
                trade.sell(low_limit, timestamp)
                return True
        elif h >= high_limit:
            trade.sell(high_limit, timestamp)
            return True
        elif l <= low_limit:
            trade.sell(low_limit, timestamp)
            return True
        return False

    def run_strategy(self,
            starting_amount: float,
            start_time: np.datetime64,
            end_time: np.datetime64, # exclusive
            on_tick: callable,
            indicators: dict[str, object],
            params,
            fine_data = None, # type -> CandleData | None
        ) -> tuple[float, list[Trade]]:
        # print(f"started : {start_time}")
        current_amount = starting_amount
        l = int(np.searchsorted(self.timestamps, start_time))
        r = min(len(self.timestamps), int(np.searchsorted(self.timestamps, end_time)))
        trades: list[Trade] = []
        i = l
        while i < r:
            # we are at the start time of the ith candle
            if trades and trades[-1].end_time is None:
                # trade sell attempted here
                op, high, low, cl = self.get_ohlc(self.timestamps[i - 1], self.resolution, True)
                if trades[-1].is_long_trade:
                    high_trigger = trades[-1].target
                    low_trigger = trades[-1].stop_loss
                else:
                    high_trigger = trades[-1].stop_loss
                    low_trigger = trades[-1].target
                if high >= high_trigger or low <= low_trigger:
                    if fine_data is not None:
                        lf, rf = fine_data._get_range(self.timestamps[i - 1], self.resolution, True)
                        for j in range(lf, rf):
                            if fine_data._attempt_sale(j, trades[-1]):
                                break
                    else:
                        self._attempt_sale(i - 1, trades[-1])
                    assert trades[-1].sell_price is not None, "Error: Assumed that trade is sold here"
                    current_amount += trades[-1].profit
            
            # run ontick
            on_tick(self, current_amount, self.timestamps[i], trades, indicators, params)

            if trades and trades[-1].end_time is None:
                # last trade still open
                # jump to trade-sale candle
                if trades[-1].is_long_trade:
                    high_trigger = trades[-1].target
                    low_trigger = trades[-1].stop_loss
                else:
                    high_trigger = trades[-1].stop_loss
                    low_trigger = trades[-1].target
                lo = i
                hi = r - 1
                while lo < hi:
                    mid = (lo + hi) // 2
                    if (self.range_max[i, mid] >= high_trigger):
                        hi = mid
                    else:
                        lo = mid + 1
                jump_to = lo + 1
                lo = i
                hi = r - 1
                while lo < hi:
                    mid = (lo + hi) // 2
                    if (self.range_min[i, mid] <= low_trigger):
                        hi = mid
                    else:
                        lo = mid + 1
                jump_to = min(jump_to, lo + 1)
                i = jump_to
            else:
                i += 1
        profit = current_amount - starting_amount
        return profit, trades
    

    def plot_candles(
        self,
        start_time: np.datetime64,
        end_time: np.datetime64,
        candle_width: int,
    ):
        assert start_time < end_time
        assert candle_width > 0
        assert candle_width % self.resolution == 0

        candles_per_bar = candle_width // self.resolution

        l = int(np.searchsorted(self.timestamps, start_time, side="left"))
        r = int(np.searchsorted(self.timestamps, end_time, side="left"))

        n = (r - l) // candles_per_bar
        r = l + n * candles_per_bar

        if n == 0:
            return

        opens = self.open[l:r].reshape(n, candles_per_bar)
        highs = self.high[l:r].reshape(n, candles_per_bar)
        lows = self.low[l:r].reshape(n, candles_per_bar)
        closes = self.close[l:r].reshape(n, candles_per_bar)

        o = opens[:, 0]
        h = highs.max(axis=1)
        low = lows.min(axis=1)
        c = closes[:, -1]

        times = self.timestamps[l:r:candles_per_bar]

        fig = go.Figure(
            go.Candlestick(
                x=times,
                open=o,
                high=h,
                low=low,
                close=c,
            )
        )

        fig.update_layout(
            title=f"{candle_width}s Candles",
            xaxis_title="Time",
            yaxis_title="Price",
            xaxis_rangeslider_visible=False,
        )

        fig.show()