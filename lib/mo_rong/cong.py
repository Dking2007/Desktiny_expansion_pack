# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
"""What the plugins' public pages share: a small sum that keeps simple robots out, and codes people can read out."""

from __future__ import annotations

import random
import re
import secrets
import threading
import time

ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"  # no 0/O, 1/I/L: the code is read from paper and typed on a phone


class Challenge:
    """A sum to answer before sending a form; each works once, for half an hour. Kept in memory."""

    def __init__(self, seconds: int = 1800, most: int = 50_000):
        self.seconds, self.most, self.open, self.lock = seconds, most, {}, threading.Lock()

    def new(self) -> dict:
        now, a, b, key = time.monotonic(), random.randint(1, 9), random.randint(1, 9), secrets.token_hex(8)
        with self.lock:  # oldest first: what has run out, or is too many, is at the front
            while self.open and (len(self.open) >= self.most or next(iter(self.open.values()))[1] <= now - self.seconds):
                del self.open[next(iter(self.open))]
            self.open[key] = (a + b, now)
        return {"id": key, "noi_dung": f"{a} cộng {b} bằng mấy?"}

    def passed(self, body: dict) -> bool:
        """Whether `cau_hoi_id` and `tra_loi` in what the page sent answer an open sum; the sum is used up either way."""
        with self.lock:
            found = self.open.pop(str(body.get("cau_hoi_id", "")), None)
        return bool(found) and found[1] > time.monotonic() - self.seconds and str(found[0]) == str(body.get("tra_loi", "")).strip()


def phone(text) -> str:
    """A Vietnamese telephone number as 0…, or "" when it is not one: one person, one way of writing it."""
    digits = re.sub(r"[ .\-()]", "", str(text or "").strip())
    digits = "0" + digits[3:] if digits.startswith("+84") else digits
    return digits if re.fullmatch(r"0[0-9]{9,10}", digits) else ""


def short_code(length: int) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(length))
