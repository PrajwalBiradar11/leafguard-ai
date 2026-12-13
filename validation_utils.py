
import math


def is_valid_prediction_result(results):
    if not isinstance(results, (list, tuple)) or len(results) != 3:
        return False

    for item in results:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            return False

        class_name, score = item

        if not isinstance(class_name, str) or not class_name.strip():
            return False

        try:
            score = float(score)
        except (TypeError, ValueError):
            return False

        if not math.isfinite(score) or not 0 <= score <= 100:
            return False

    return True
