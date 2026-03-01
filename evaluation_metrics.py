"""Compute evaluation metrics for trained models."""

from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, precision_score, recall_score


def evaluate(model, X_test, y_test):
    preds = model.predict(X_test)
    prob = None
    try:
        prob = model.predict_proba(X_test)[:, 1]
    except Exception:
        pass
    return {
        'accuracy': accuracy_score(y_test, preds),
        'precision': precision_score(y_test, preds),
        'recall': recall_score(y_test, preds),
        'f1': f1_score(y_test, preds),
        'roc_auc': roc_auc_score(y_test, prob) if prob is not None else None
    }
