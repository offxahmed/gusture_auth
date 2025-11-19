# src/gesture.py
import numpy as np
from scipy.spatial.distance import euclidean

def resample(points, n=64):
    """Resample a stroke (list of (x,y)) to n evenly spaced points along path."""
    if len(points) == 0:
        return np.zeros((n,2))
    pts = np.array(points, dtype=float)
    # cumulative distances
    diffs = np.diff(pts, axis=0)
    seglen = np.sqrt((diffs**2).sum(axis=1))
    total = seglen.sum()
    if total == 0:
        return np.tile(pts[0], (n,1))
    cumulative = np.concatenate([[0.0], np.cumsum(seglen)])
    # desired distances
    distances = np.linspace(0, total, n)
    resampled = []
    j = 0
    for d in distances:
        while j < len(cumulative)-1 and cumulative[j+1] < d:
            j += 1
        if j == len(cumulative)-1:
            resampled.append(pts[-1])
            continue
        t = (d - cumulative[j]) / (cumulative[j+1] - cumulative[j]) if cumulative[j+1] - cumulative[j] != 0 else 0
        p = pts[j] + t * (pts[j+1] - pts[j])
        resampled.append(p)
    return np.array(resampled)

def normalize(pts):
    """Translate to centroid 0 and scale to unit size preserving aspect."""
    pts = np.array(pts, dtype=float)
    centroid = pts.mean(axis=0)
    pts = pts - centroid
    maxnorm = np.sqrt((pts**2).sum(axis=1)).max()
    if maxnorm > 0:
        pts = pts / maxnorm
    return pts

def signature_to_vector(points, n=64):
    """Convert raw stroke points to normalized vector."""
    r = resample(points, n=n)
    r = normalize(r)
    return r.flatten()

def cosine_similarity(a, b):
    a = np.array(a); b = np.array(b)
    if np.linalg.norm(a)==0 or np.linalg.norm(b)==0:
        return 0.0
    return np.dot(a,b) / (np.linalg.norm(a)*np.linalg.norm(b))

def signature_distance(a_points, b_points):
    """Distance measure between two raw strokes.
       We'll convert to vectors and use (1 - cosine_similarity) as distance."""
    a = signature_to_vector(a_points)
    b = signature_to_vector(b_points)
    sim = cosine_similarity(a, b)
    # similarity in [-1,1] -> higher is better. convert to distance.
    return 1.0 - sim
