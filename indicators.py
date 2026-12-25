import numpy as np
from candle_data import CandleData
import copy

class SMA:
    def __init__(self, candle_data: CandleData, window_size: int):
        self.data = candle_data
        self.window_size = window_size
        self.arr = copy.deepcopy(self.data.close)
        for i in range(1, len(self.arr)):
            self.arr[i] += self.arr[i - 1]
        for i in range(self.window_size, len(self.arr)):
            self.arr[i] -= self.arr[i - self.window_size]
        self.arr[i] /= self.window_size

    def __call__(self, timestamp: np.datetime64) -> np.float64:
        l, _ = self.data._get_range(timestamp, self.data.resolution, False)
        return self.arr[l];


class EMA:
    def __init__(self, candle_data: CandleData, period: int):
        self.data = candle_data
        self.arr = copy.deepcopy(self.data.close)
        alpha = 2 / (period + 1) # smoothing factor
        self.arr[period - 1] = np.mean(self.arr[:period])
        for i in range(period - 1):
            self.arr[i] = np.nan
        for i in range(period, len(self.arr)):
            self.arr[i] = self.arr[i] * alpha + (1 - alpha) * self.arr[i - 1]

    def __call__(self, timestamp: np.datetime64) -> np.float64:
        l, _ = self.data._get_range(timestamp, self.data.resolution, False)
        return self.arr[l];
