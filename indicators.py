import numpy as np
from candle_data import CandleData
from copy import deepcopy

class SMA:
    def __init__(self, data: CandleData, window_size: int):
        self.data = data
        self.window_size = window_size
        self.arr = np.full(len(data), np.nan, dtype=np.float64)
        pref_sum = deepcopy(self.data.close)
        for i in range(1, len(self.arr)):
            pref_sum[i] += pref_sum[i - 1]
        self.arr[self.window_size - 1] = pref_sum[self.window_size - 1]
        for i in range(self.window_size, len(self.arr)):
            self.arr[i] = pref_sum[i] - pref_sum[i - self.window_size]
        self.arr /= self.window_size

    def __call__(self, timestamp: np.datetime64) -> np.float64:
        l = self.data._get_range(timestamp, self.data.resolution, True)[0] - 1
        return self.arr[l]

class EMA:
    def __init__(self, data: CandleData, period: int):
        self.data = data
        self.arr = deepcopy(self.data.close)
        alpha = 2 / (period + 1)  # smoothing factor
        self.arr[period - 1] = np.mean(self.arr[:period])
        for i in range(period - 1):
            self.arr[i] = np.nan
        arr_cp = deepcopy(self.arr)
        for i in range(period, len(self.arr)):
            self.arr[i] = arr_cp[i] * alpha + (1 - alpha) * arr_cp[i - 1]

    def __call__(self, timestamp: np.datetime64) -> np.float64:
        l = self.data._get_range(timestamp, self.data.resolution, True)[0] - 1
        return self.arr[l]

class ATR:
    def __init__(self, data: CandleData, period: int):
        self.data = data
        self.arr = np.full(len(data), np.nan, dtype=np.float64)
        alpha = 1 / period
        self.arr[period] = np.mean(
            np.max(
                (data.high[1 : period + 1] - data.low[1 : period + 1],
                np.abs(data.close[:period] - data.high[1 : period + 1]),
                np.abs(data.close[:period] - data.low[1 : period + 1]),)
            )
        )
        for i in range(period + 1, len(data)):
            self.arr[i] = (alpha * np.max(
                (data.high[i] - data.low[i],
                np.abs(data.close[i - 1] - data.low[i]),
                np.abs(data.close[i - 1] - data.high[i]),)
            ) + (1 - alpha) * self.arr[i - 1])

    def __call__(self, timestamp: np.datetime64) -> np.float64:
        l = self.data._get_range(timestamp, self.data.resolution, True)[0] - 1
        return self.arr[l]

class BollingerBands:
    def __init__(self, data: CandleData, period: int, multiplier: float):
        self.data = data
        self.mean = np.full(len(data), np.nan, dtype=np.float64)
        self.delta = np.full(len(data), np.nan, dtype=np.float64)
        for i in range(period - 1, len(data)):
            self.mean[i] = np.mean(self.data.close[i - period + 1 : i + 1])
            self.delta[i] = multiplier * np.std(self.data.close[i - period + 1 : i + 1])

    def __call__(self, timestamp: np.datetime64) -> tuple[np.float64, np.float64, np.float64]:
        l = self.data._get_range(timestamp, self.data.resolution, True)[0] - 1
        mid = self.mean[l]
        d = self.delta[l]
        return mid - d, mid, mid + d
