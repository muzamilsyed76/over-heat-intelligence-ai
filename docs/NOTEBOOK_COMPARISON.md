# Original notebook compared with the application

Source: `predictive_maintenance_final_(1).ipynb`. Code: `app/ml/original.py`. Dataset: 10,000 hourly rows, 15 failures.

| Item | Notebook | Application |
|---|---|---|
| Features | 3 sensors, 12h temperature mean, 12h vibration std | same |
| Target | shift(-24) | same; data that is not hourly is refused |
| Split | 6377 / 1595 / 1993 | same |
| Model | 300 trees, min_samples_leaf 2, balanced, seed 42 | same |
| Threshold | 0.273 (max validation F1) | 0.273 |
| Test precision / recall / F1 | 0.40 / 0.67 / 0.50 | 0.40 / 0.67 / 0.50 |
| PR-AUC | 0.497 | 0.497 |
| Confusion matrix | not quoted in text | [[1987, 3], [1, 2]] |

These match with scikit-learn 1.6, 1.7 and 1.8. With 1.9.1 the same code gave precision 0.25 and PR-AUC 0.325, so `requirements.txt` pins 1.7.2.

Observations, left unchanged to preserve the method:
- The split has no gap, so the 24-hour labels of the last training rows reach into the validation period.
- The threshold rests on 2 validation failures and the test set has 3, so the figures are very uncertain.

The enhanced model is separate code (`app/ml/pipeline.py`); a test checks that the two feature sets do not share engineered columns.
