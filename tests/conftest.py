import os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["OVERHEAT_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
