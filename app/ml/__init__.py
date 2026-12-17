from .pipeline import ALIASES, LIMITS, S, suggest, demo, clean, predict, analyze


def pipeline_read(path):
    import pandas as pd
    return pd.read_csv(path)
