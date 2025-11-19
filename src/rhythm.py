# src/rhythm.py
import numpy as np

def quantize_intervals(timestamps, threshold_ratio=0.6):
    """
    Given timestamps list (seconds) for taps, compute intervals and quantize to 0/1.
    threshold_ratio chooses a split between 'short' and 'long'.
    """
    if len(timestamps) < 2:
        return []
    intervals = np.diff(np.array(timestamps))
    # Normalize by median to be robust
    med = np.median(intervals)
    if med == 0:
        med = intervals.mean() if intervals.mean() != 0 else 0.1
    # threshold = med * threshold_ratio (if interval < threshold => short (0) else long (1))
    thr = med * (1 + (1 - threshold_ratio))
    # Another option: cluster with mean
    bits = [1 if iv > thr else 0 for iv in intervals]
    return bits

def pad_or_trim(seq, target_len):
    s = list(seq)
    if len(s) >= target_len:
        return s[:target_len]
    else:
        # pad with 0s at end
        return s + [0]*(target_len - len(s))

def hamming_distance(a, b):
    a = list(a); b = list(b)
    n = min(len(a), len(b))
    # compare equal length
    if len(a) != len(b):
        # pad shorter
        if len(a) < len(b):
            a = pad_or_trim(a, len(b))
        else:
            b = pad_or_trim(b, len(a))
    return sum(1 for x,y in zip(a,b) if x!=y)

def match_rhythm(template_bits, probe_bits, max_hamming=2):
    """Return True if hamming distance <= max_hamming (threshold)."""
    # pad/truncate to same length
    tlen = max(len(template_bits), len(probe_bits))
    a = pad_or_trim(template_bits, tlen)
    b = pad_or_trim(probe_bits, tlen)
    h = hamming_distance(a, b)
    return h <= max_hamming, h
