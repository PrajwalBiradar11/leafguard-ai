
from solutions import CLASS_NAMES, get_solution
from validation_utils import is_valid_prediction_result


def test_prediction_and_solution_integration():
    # Check that supported disease classes are available
    assert len(CLASS_NAMES) >= 3

    # Simulate valid model prediction results
    predictions = [
        (CLASS_NAMES[0], 85.0),
        (CLASS_NAMES[1], 10.0),
        (CLASS_NAMES[2], 5.0)
    ]

    # Validate the prediction results
    assert is_valid_prediction_result(predictions) is True

    # Fetch disease information for the top prediction
    solution = get_solution(predictions[0][0])

    # Verify that the solution database returns usable data
    assert isinstance(solution, dict)
    assert isinstance(solution.get("crop", "Plant"), str)
    assert isinstance(solution.get("disease", predictions[0][0]), str)
