
import pytest

from validation_utils import is_valid_prediction_result


def test_valid_prediction():
    results = [
        ("Tomato___Early_blight", 85.5),
        ("Tomato___Late_blight", 10.0),
        ("Tomato___healthy", 4.5)
    ]

    assert is_valid_prediction_result(results) is True


@pytest.mark.parametrize("results", [
    [],
    None,
    [("Tomato___healthy", 90)],
    [("", 90), ("Tomato___Early_blight", 5), ("Tomato___Late_blight", 5)],
    [("Tomato___healthy", -5), ("Tomato___Early_blight", 50), ("Tomato___Late_blight", 55)],
    [("Tomato___healthy", 110), ("Tomato___Early_blight", 5), ("Tomato___Late_blight", 5)],
    [("Tomato___healthy", "invalid"), ("Tomato___Early_blight", 5), ("Tomato___Late_blight", 5)],
    [("Tomato___healthy", float("nan")), ("Tomato___Early_blight", 5), ("Tomato___Late_blight", 5)]
])
def test_invalid_predictions(results):
    assert is_valid_prediction_result(results) is False
