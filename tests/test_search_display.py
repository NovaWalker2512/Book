import pytest

from search_display import (
    count_recipes,
    filter_by_servings,
    format_ingredient,
    format_recipe,
    format_recipe_list,
    search_by_ingredient,
    search_recipes,
    sort_recipes_by_name,
)


@pytest.fixture
def recipes():
    return [
        {
            "name": "Паста",
            "servings": 3,
            "ingredients": [
                {"name": "Макароны", "amount": 300, "unit": "г"},
                {"name": "Сыр", "amount": 100, "unit": "г"},
            ],
        },
        {
            "name": "Овощной суп",
            "servings": 4,
            "ingredients": [
                {"name": "Морковь", "amount": 2, "unit": "г"},
            ],
        },
    ]


def test_search_recipes_finds_part_of_name(recipes):
    assert len(search_recipes(recipes, "паст")) == 1


def test_search_recipes_returns_empty_for_no_match(recipes):
    assert search_recipes(recipes, "пицца") == []


def test_search_recipes_rejects_empty_query(recipes):
    with pytest.raises(ValueError):
        search_recipes(recipes, " ")


def test_search_by_ingredient_finds_recipe(recipes):
    result = search_by_ingredient(recipes, "сыр")
    assert len(result) == 1
    assert result[0]["name"] == "Паста"


def test_search_by_ingredient_returns_empty(recipes):
    assert search_by_ingredient(recipes, "шоколад") == []


def test_sort_recipes_by_name_does_not_change_original(recipes):
    result = sort_recipes_by_name(recipes)
    assert result[0]["name"] == "Овощной суп"
    assert recipes[0]["name"] == "Паста"


def test_format_ingredient_formats_line():
    ingredient = {"name": "Сыр", "amount": 100, "unit": "г"}
    assert format_ingredient(ingredient) == "- Сыр: 100 г"


def test_format_ingredient_rejects_unknown_unit():
    ingredient = {"name": "Сыр", "amount": 100, "unit": "кг"}
    with pytest.raises(ValueError):
        format_ingredient(ingredient)


def test_format_recipe_includes_name_and_ingredients(recipes):
    text = format_recipe(recipes[0])
    assert "Паста" in text
    assert "Макароны" in text


def test_format_recipe_rejects_invalid_servings(recipes):
    recipes[0]["servings"] = 0
    with pytest.raises(ValueError):
        format_recipe(recipes[0])


def test_format_recipe_list_returns_names(recipes):
    text = format_recipe_list(recipes)
    assert "1. Паста" in text
    assert "2. Овощной суп" in text


def test_format_recipe_list_handles_empty_list():
    assert "нет" in format_recipe_list([])


def test_count_recipes_counts_named_items(recipes):
    assert count_recipes(recipes) == 2


def test_filter_by_servings_returns_range(recipes):
    result = filter_by_servings(recipes, 3, 3)
    assert len(result) == 1
    assert result[0]["name"] == "Паста"


def test_filter_by_servings_rejects_wrong_range(recipes):
    with pytest.raises(ValueError):
        filter_by_servings(recipes, 5, 2)


def test_sort_recipes_by_name_rejects_non_list():
    with pytest.raises(ValueError):
        sort_recipes_by_name("Паста")


def test_count_recipes_rejects_non_list():
    with pytest.raises(ValueError):
        count_recipes("Паста")


def test_format_ingredient_does_not_show_piece_weight():
    ingredient = {
        "name": "Яйцо", "amount": 2, "unit": "шт", "unit_weight_g": 50
    }
    assert format_ingredient(ingredient) == "- Яйцо: 2 шт"


def test_format_recipe_includes_preparation_instructions(recipes):
    recipes[0]["instructions"] = "1. Вскипятить воду.\\n2. Добавить макароны."
    text = format_recipe(recipes[0])
    assert "Этапы приготовления" in text
    assert "Добавить макароны" in text


def test_format_ingredient_rejects_fractional_pieces():
    with pytest.raises(ValueError):
        format_ingredient({"name": "Яйцо", "amount": 1.5, "unit": "шт"})


def test_format_ingredient_rejects_nan():
    with pytest.raises(ValueError):
        format_ingredient({"name": "Соль", "amount": float("nan"), "unit": "г"})


def test_format_ingredient_uses_decimal_comma():
    assert format_ingredient(
        {"name": "Соль", "amount": 1.5, "unit": "г"}
    ) == "- Соль: 1,5 г"


def test_filter_by_servings_can_return_empty(recipes):
    assert filter_by_servings(recipes, 6, 8) == []
