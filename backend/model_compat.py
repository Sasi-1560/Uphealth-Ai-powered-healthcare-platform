"""Compatibility helpers for loading scikit-learn <= 1.6 joblib artifacts on newer versions."""

from collections import UserList
from pathlib import Path
from typing import Any, Optional, Set, Union

import joblib
import numpy as np
import sklearn.compose._column_transformer as _ct
from sklearn.impute import SimpleImputer


def ensure_sklearn_unpickle_compat() -> None:
    """Register compatibility shims for private scikit-learn classes removed in >= 1.7."""
    if not hasattr(_ct, "_RemainderColsList"):
        class _RemainderColsList(UserList):
            """Shim for ColumnTransformer._RemainderColsList removed in scikit-learn >= 1.7."""

            def __init__(
                self,
                columns: Any = (),
                *,
                future_dtype: Any = None,
                warning_was_emitted: bool = False,
                warning_enabled: bool = True,
            ) -> None:
                super().__init__(columns)
                self.future_dtype = future_dtype
                self.warning_was_emitted = warning_was_emitted
                self.warning_enabled = warning_enabled

        _ct._RemainderColsList = _RemainderColsList


def patch_loaded_estimator(obj: Any, _seen: Optional[Set[int]] = None) -> Any:
    """Recursively backfill estimator attributes expected by newer scikit-learn releases."""
    if _seen is None:
        _seen = set()
    obj_id = id(obj)
    if obj_id in _seen:
        return obj
    _seen.add(obj_id)

    if isinstance(obj, SimpleImputer) and not hasattr(obj, "_fill_dtype"):
        obj._fill_dtype = getattr(obj, "_fit_dtype", np.float64)

    if isinstance(obj, dict):
        for val in obj.values():
            patch_loaded_estimator(val, _seen)
    if hasattr(obj, "steps"):
        for _, step in obj.steps:
            patch_loaded_estimator(step, _seen)
    if hasattr(obj, "transformers_"):
        for _, transformer, _ in obj.transformers_:
            patch_loaded_estimator(transformer, _seen)

    return obj


def load_compatible_joblib(model_path: Union[str, Path]) -> Any:
    """Load a joblib artifact with scikit-learn cross-version compatibility shims."""
    ensure_sklearn_unpickle_compat()
    loaded = joblib.load(str(model_path))
    return patch_loaded_estimator(loaded)
