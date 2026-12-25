"""One continuous clock. The story marker is for editing and review only."""
from dataclasses import dataclass
from math import ceil
import re

import numpy as np


@dataclass(frozen=True)
class Timeline:
    fps: float
    turn: float | None
    frames: int

    @classmethod
    def from_plan(cls, plan):
        fps = plan['fps']
        if fps < 30:
            raise ValueError('动画至少 30 fps，请按时间计算动作')
        mode = plan.get('mode', 'story')
        turn = plan.get('turn')
        if mode not in ('story', 'knowledge'):
            raise ValueError('mode 只能是 story 或 knowledge')
        if mode == 'knowledge' and turn is not None:
            raise ValueError('纯知识演示请删除 turn')
        if mode == 'story' and (not isinstance(turn, (int, float)) or isinstance(turn, bool)):
            raise ValueError('生活转折需要指定 turn 秒数')
        clock = cls(fps, turn, round(plan['duration'] * fps))
        if clock.frames < 1:
            raise ValueError('影片时长不足一帧')
        if turn is not None and not 0 < clock.cut < clock.frames:
            raise ValueError('转场前后都要有画面')
        for cue in plan['cues']:
            plain = re.sub(r'[\s*]', '', cue['text'])
            if re.fullmatch(r'我是[说指][.。…]*', plain):
                raise ValueError('删除单独的转折提示语，让动作直接衔接')
        return clock

    @property
    def cut(self):
        return self.frames if self.turn is None else ceil(self.turn * self.fps - 1e-8)

    @property
    def total(self):
        return self.frames

    @property
    def duration(self):
        return self.frames / self.fps

    def report(self):
        if self.turn is None:
            return None
        return dict(frame=self.cut, seconds=self.cut / self.fps)

    def seconds_at(self, frame):
        if not 0 <= frame < self.frames:
            raise ValueError('时间超出成片')
        return frame / self.fps

    def output(self, seconds):
        """Choose the nearest source frame without crossing the story boundary."""
        f = round(seconds * self.fps)
        if self.turn is None or seconds < self.turn:
            return max(0, min(f, self.cut - 1))
        return max(self.cut, min(f, self.frames - 1))

    def samples(self, times):
        frames = {self.output(t) for t in times}
        frames.update([0, self.output(.5), self.output(1), self.output(3), self.total-1])
        if self.turn is None:
            return sorted(frames)
        frames.update([self.cut - 1, self.cut,
                       min(self.frames - 1, self.cut + round(self.fps * .6))])
        return sorted(frames)

    def fit_effects(self, fx, rate):
        """Only trim or pad the tail to match rounding to whole video frames."""
        n = round(self.duration * rate)
        if len(fx) >= n:
            return fx[:n]
        return np.pad(fx, ((0, n - len(fx)), (0, 0)))
