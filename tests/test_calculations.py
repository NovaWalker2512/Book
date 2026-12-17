import pytest

from calculations import (
    calculate_ingredient_kbju,
    calculate_per_serving,
    calculate_recipe_kbju,
    calculate_total_amount_by_unit,
    calculate_total_kbju,
    compare_recipe_kbju,
    format_kbju,
    round_kbju,
    scale_ingredients,
)


@pytest.fixture
def ingredient():
    return {
        "name": "Макароны",
        "amount": 300,
        "unit": "г",
        "calories": 350,
        "protein": 12,
        "fat": 1.5,
        "carbs": 70,
    }


@pytest.fixture
def recipe(ingredient):
    return {"name": "Паста", "servings": 3, "ingredients": [ingredient]}


def test_round_kbju_rounds_values():
    values = {"calories": 10.126, "protein": 2, "fat": 1.556, "carbs": 3}
    result = round_kbju(values)
    expected = {"calories": 10.13, "protein": 2.0, "fat": 1.56, "carbs": 3.0}
    assert result == expected


def test_round_kbju_rejects_negative_values():
    with pytest.raises(ValueError):
        round_kbju({"calories": -1, "protein": 2, "fat": 1, "carbs": 3})


def test_scale_ingredients_doubles_amount(ingredient):
    result = scale_ingredients([ingredient], 2, 4)
    assert result[0]["amount"] == 600
    assert ingredient["amount"] == 300