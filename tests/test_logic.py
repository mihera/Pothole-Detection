"""Tests for the parts that don't need the trained model.  Run:  python tests/test_logic.py"""
import os, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["DATA_DIR"] = tempfile.mkdtemp()
import numpy as np
from backend import database as db
from backend.severity import classify_severity, polygon_area_percent
from backend.duplicate_filter import find_duplicate, haversine_m, dhash_hex, hamming_hex
from backend.detection import parse_result, draw_overlay


def test_severity():
    sq = [[0, 0], [0.5, 0], [0.5, 0.5], [0, 0.5]]
    assert abs(polygon_area_percent(sq) - 25.0) < 1e-6
    assert classify_severity("pothole", 1.0) == "minor"
    assert classify_severity("pothole", 3.0) == "moderate"
    assert classify_severity("pothole", 9.0) == "severe"
    assert classify_severity("crack", 0.6) == "moderate"
    assert classify_severity("crack", 2.5) == "severe"


def test_haversine():
    d = haversine_m(21.1458, 79.0882, 21.1459, 79.0882)   # ~0.0001 deg lat = ~11.1 m
    assert 10 < d < 12.5


def test_db_and_duplicates():
    db.init_db()
    now = time.time()
    r = db.insert_report("pothole", "moderate", 0.8, 21.1458, 79.0882, "a.jpg", 3.0,
                         [[0, 0], [1, 0], [1, 1]], [0, 0, 1, 1], "f" * 16)
    assert r["id"] == 1 and db.get_report(1)["class_name"] == "pothole" and db.get_report(99) is None
    recent = db.recent_for_duplicates("pothole", now - 200)
    assert len(recent) == 1
    # ~5.5 m away, seconds later, same class -> duplicate
    assert find_duplicate("pothole", 21.14585, 79.0882, time.time(), "0" * 16, recent)
    # ~110 m away -> new report
    assert not find_duplicate("pothole", 21.1468, 79.0882, time.time(), "0" * 16, recent)
    # other class at the same place -> new report
    assert not find_duplicate("crack", 21.1458, 79.0882, time.time(), "0" * 16, recent)
    # same place but long ago (10 min): not within 5 m? it IS within 5 m same-spot rule (1 h) -> duplicate
    assert find_duplicate("pothole", 21.1458, 79.0882, time.time() + 600, "0" * 16, recent)
    # 12 m away, 10 minutes later -> new (outside 120 s window and >5 m)
    assert not find_duplicate("pothole", 21.14591, 79.0882, time.time() + 600, "0" * 16, recent)
    assert len(db.list_reports()) == 1 and db.list_reports(class_name="crack") == []


def test_hash():
    a = np.random.RandomState(0).randint(0, 255, (120, 160, 3), dtype=np.uint8)
    assert hamming_hex(dhash_hex(a), dhash_hex(a)) == 0


class _T:  # fake torch-like tensor
    def __init__(self, a): self.a = np.array(a)
    def cpu(self): return self
    def numpy(self): return self.a


def test_parse_and_overlay():
    class B: cls = _T([0, 1]); conf = _T([0.9, 0.6]); xyxyn = _T([[.1, .1, .5, .5], [.6, .6, .9, .7]]); 
    B.__len__ = lambda s: 2
    class M: xyn = [np.array([[.1, .1], [.5, .1], [.5, .5], [.1, .5]]),
                    np.array([[.6, .6], [.9, .6], [.9, .605], [.6, .605]])]
    class R: boxes = B(); masks = M(); names = {0: "pothole", 1: "crack"}
    dets = parse_result(R())
    assert [d["class_name"] for d in dets] == ["pothole", "crack"]
    assert dets[0]["severity"] == "severe" and dets[1]["severity"] == "minor"
    img = np.zeros((200, 300, 3), np.uint8)
    out = draw_overlay(img, dets)
    assert out.shape == img.shape and out.sum() > 0

    class R2: boxes = None; masks = None; names = {}
    assert parse_result(R2()) == []


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("PASS", n)
