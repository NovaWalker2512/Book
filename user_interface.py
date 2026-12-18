"""Графический интерфейс приложения «Книга рецептов» на Tkinter.
"""

import copy
import json
import math
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from calculations import (
    calculate_recipe_kbju, calculate_total_amount_by_unit, format_kbju,
    scale_ingredients,
)
from data_manager import (
    add_recipe, delete_recipe, edit_recipe, get_recipe_names, load_recipes,
    save_recipes, validate_ingredient, validate_recipe,
)
from search_display import (
    count_recipes, filter_by_servings, format_number, format_recipe,
    format_recipe_list, search_by_ingredient, search_recipes,
    sort_recipes_by_name,
)


NUTRIENT_FIELDS = ("calories", "protein", "fat", "carbs")
NUTRIENT_LABELS = {
    "calories": "Ккал",
    "protein": "Белки",
    "fat": "Жиры",
    "carbs": "Углеводы",
}


def parse_positive_int(value, field_name="Количество"):
    """Преобразовать текст из поля ввода в положительное целое число.

    Args:
        value: Текст из поля ввода.
        field_name: Название поля, которое будет указано в сообщении об
        ошибке.

    Returns:
        Положительное целое число.

    Raises:
        ValueError: Если значение не является целым числом или не больше
        нуля.
    """
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError) as error:
        raise ValueError(field_name + " должно быть целым числом.") from error
    if number <= 0:
        raise ValueError(field_name + " должно быть больше нуля.")
    return number


def parse_nonnegative_float(value, field_name="Значение"):
    """Преобразовать текст из поля ввода в неотрицательное число.

    Args:
        value: Текст из поля ввода.
        field_name: Название поля, которое будет указано в сообщении об
        ошибке.

    Returns:
        Неотрицательное число типа float.

    Raises:
        ValueError: Если значение не является числом, бесконечно, не
        является конечным числом или меньше нуля.
    """
    try:
        number = float(str(value).strip().replace(",", "."))
    except (TypeError, ValueError) as error:
        raise ValueError(field_name + " должно быть числом.") from error
    if not math.isfinite(number):
        raise ValueError(field_name + " должно быть конечным числом.")
    if number < 0:
        raise ValueError(field_name + " не может быть отрицательным.")
    return number


def create_ingredient(name, amount, unit, calories=0, protein=0, fat=0, carbs=0):
    """Создать словарь ингредиента из значений, введённых пользователем.

    Args:
        name: Название продукта.
        amount: Количество продукта в рецепте.
        unit: Единица измерения — г, мл или шт.
        calories: Калорийность продукта на 100 г/мл или на одну штуку.
        protein: Количество белков на 100 г/мл или на одну штуку.
        fat: Количество жиров на 100 г/мл или на одну штуку.
        carbs: Количество углеводов на 100 г/мл или на одну штуку.

    Returns:
        Словарь с проверенными данными ингредиента.

    Raises:
        ValueError: Если название, единица измерения, количество или
        показатели КБЖУ указаны неверно.
    """
    cleaned_name = str(name).strip()
    if not cleaned_name:
        raise ValueError("Введите название продукта.")
    cleaned_unit = str(unit).strip().lower()
    if cleaned_unit not in ("г", "мл", "шт"):
        raise ValueError("Выберите единицу измерения: г, мл или шт.")

    ingredient = {
        "name": cleaned_name,
        "amount": parse_nonnegative_float(amount, "Количество"),
        "unit": cleaned_unit,
        "calories": parse_nonnegative_float(calories, "Калории"),
        "protein": parse_nonnegative_float(protein, "Белки"),
        "fat": parse_nonnegative_float(fat, "Жиры"),
        "carbs": parse_nonnegative_float(carbs, "Углеводы"),
    }
    return validate_ingredient(ingredient)


def create_recipe(
    name, servings, ingredients, instructions="",
    calories_mode="ingredients", calories_per_100g=None
):
    """Создать словарь рецепта и проверить основные поля.

    Args:
        name: Название блюда.
        servings: Количество порций.
        ingredients: Список ингредиентов.
        instructions: Текст этапов приготовления.
        calories_mode: Режим расчёта калорийности.
        calories_per_100g: Калорийность готового блюда на 100 г.

    Returns:
        Словарь с названием блюда, количеством порций и копией списка
        ингредиентов.

    Raises:
        ValueError: Если название пустое, количество порций неверно или
        список ингредиентов пуст.
    """
    return validate_recipe({
        "name": str(name).strip(),
        "servings": parse_positive_int(servings, "Количество порций"),
        "ingredients": ingredients,
        "instructions": str(instructions).strip(),
        "calories_mode": calories_mode,
        "calories_per_100g": calories_per_100g,
    })


def filter_recipe_list(recipes, query, mode="По названию"):
    """Найти рецепты по названию или названию ингредиента.

        Если поисковая строка пустая, функция возвращает все рецепты,
        отсортированные по названию.

    Args:
        recipes: Список сохранённых рецептов.
        query: Поисковая строка.
        mode: Режим поиска — по названию или по ингредиенту.

    Returns:
        Список найденных рецептов.

    Raises:
        ValueError: Если список рецептов имеет неверный формат или
        поисковый запрос некорректен.
    """
    if not str(query).strip():
        return sort_recipes_by_name(recipes)
    if mode == "По ингредиенту":
        return search_by_ingredient(recipes, query)
    return search_recipes(recipes, query)


def format_recipe_details(recipe, ingredients=None, servings=None):
    """Сформировать подробное описание рецепта для окна приложения.

    Args:
        recipe: Словарь с данными рецепта.
        ingredients: Список ингредиентов для отображения. Если значение
        не задано, используются исходные ингредиенты рецепта.
        servings: Количество порций для заголовка и расчёта КБЖУ. Если
        значение не задано, используется исходное количество порций.

    Returns:
        Многострочный текст с ингредиентами и КБЖУ всего блюда и одной
        порции.
    """
    shown = recipe.copy()
    if ingredients is not None:
        shown["ingredients"] = ingredients
    if servings is not None:
        shown["servings"] = servings
    lines = [format_recipe(shown)]
    totals = calculate_total_amount_by_unit(shown["ingredients"])
    amounts = [
        format_number(amount) + " " + unit
        for unit, amount in totals.items() if amount > 0
    ]
    lines.extend(["", "Всего ингредиентов: " + ", ".join(amounts)])
    nutrition = calculate_recipe_kbju(shown)
    if nutrition["mode"] == "none":
        lines.extend(["", "Расчёт калорийности отключён для этого рецепта."])
    elif nutrition["mode"] == "per_100g":
        lines.extend([
            "",
            "Калорийность готового блюда: "
            + format_number(nutrition["calories_per_100g"])
            + " ккал на 100 г",
        ])
    else:
        lines.extend([
            "", "КБЖУ всего блюда:", format_kbju(nutrition["total"]),
            "", "КБЖУ на одну порцию:",
            format_kbju(nutrition["per_serving"]),
        ])
    return "\n".join(lines)


def set_text(widget, value):
    """Заменить содержимое текстового поля Tkinter.

    Args:
        widget: Текстовое поле tkinter.Text.
        value: Новый текст для отображения.

    Returns:
        None. Функция изменяет содержимое переданного виджета.
    """
    widget.configure(state="normal")
    widget.delete("1.0", tk.END)
    widget.insert("1.0", value)
    widget.configure(state="disabled")


def save_data(app, show_message=True):
    """Сохранить текущий список рецептов в выбранный файл JSON.

    Args:
        app: Словарь с данными главного окна и состоянием приложения.
        show_message: Нужно ли показывать сообщение об успешном
        сохранении.

    Returns:
        True, если сохранение прошло успешно; иначе False. При ошибке
        функция показывает сообщение пользователю.
    """
    try:
        save_recipes(app["recipes"], app["file_path"])
        app["file_label"].configure(text="Файл: " + str(app["file_path"]))
        if show_message:
            messagebox.showinfo("Сохранено", "Книга рецептов сохранена.")
        return True
    except (OSError, ValueError) as error:
        messagebox.showerror("Ошибка сохранения", str(error))
        return False


def clear_details(app):
    """Очистить правую панель, если рецепт не выбран.

    Args:
        app: Словарь с данными главного окна и виджетами приложения.

    Returns:
        None. Функция сбрасывает выбранный рецепт и очищает поле с
        подробной информацией.
    """
    app["selected_recipe"] = None
    app["servings_var"].set("")
    set_text(app["details_text"], "Выберите рецепт слева, чтобы посмотреть его состав и КБЖУ.")


def show_selected_recipe(app, event=None):
    """Показать подробную информацию о выбранном рецепте.

    Args:
        app: Словарь с данными главного окна и виджетами приложения.
        event: Событие выбора элемента списка, которое передаёт Tkinter.
        Параметр может отсутствовать.

    Returns:
        None. Информация о рецепте выводится в правой панели приложения.
    """
    selection = app["recipe_list"].curselection()
    if not selection:
        clear_details(app)
        return
    recipe = app["filtered_recipes"][selection[0]]
    app["selected_recipe"] = recipe
    app["servings_var"].set(str(recipe["servings"]))
    try:
        details = format_recipe_details(recipe)
    except (ValueError, KeyError, TypeError) as error:
        details = "Не удалось показать рецепт: " + str(error)
    set_text(app["details_text"], details)


def refresh_recipe_list(app, select_name=None):
    """Обновить список рецептов с учётом поискового запроса и режима поиска.

    Args:
        app: Словарь с данными главного окна и виджетами приложения.
        select_name: Название рецепта, который нужно выбрать после
        обновления списка. По умолчанию не задано.

    Returns:
        None. Функция обновляет список на экране и показывает выбранный
        рецепт.
    """
    query = app["search_var"].get().strip()
    mode = app["search_mode_var"].get()
    try:
        found = filter_recipe_list(app["recipes"], query, mode)
        if app.get("servings_range") is not None:
            found = filter_by_servings(found, *app["servings_range"])
    except ValueError as error:
        messagebox.showerror("Ошибка поиска", str(error), parent=app["root"])
        return
    app["filtered_recipes"] = found
    app["recipe_list"].delete(0, tk.END)
    for name in get_recipe_names(found):
        app["recipe_list"].insert(tk.END, name)
    app["count_label"].configure(
        text=f"Найдено: {count_recipes(found)} / {count_recipes(app['recipes'])}"
    )

    if not found:
        clear_details(app)
        return

    selected_index = 0
    if select_name:
        for index, recipe in enumerate(found):
            if recipe["name"].lower() == select_name.lower():
                selected_index = index
                break
    app["recipe_list"].selection_set(selected_index)
    app["recipe_list"].activate(selected_index)
    show_selected_recipe(app)


def apply_servings_filter(app):
    """Применить или снять фильтр по количеству порций.

    Args:
        app: Состояние приложения и виджеты.
    """
    try:
        minimum = app["min_servings_var"].get().strip()
        maximum = app["max_servings_var"].get().strip()
        if not minimum and not maximum:
            app["servings_range"] = None
        else:
            low = parse_positive_int(minimum, "Минимум порций")
            high = parse_positive_int(maximum, "Максимум порций")
            filter_by_servings([], low, high)
            app["servings_range"] = (low, high)
        refresh_recipe_list(app)
    except ValueError as error:
        messagebox.showerror("Ошибка фильтра", str(error), parent=app["root"])


def export_recipe_list(app):
    """Сохранить отображаемый список названий в текстовый файл.

    Args:
        app: Состояние приложения и виджеты.
    """
    path = filedialog.asksaveasfilename(
        parent=app["root"],
        title="Экспорт списка рецептов",
        defaultextension=".txt",
        filetypes=(("Текстовые файлы", "*.txt"),),
    )
    if not path:
        return
    try:
        destination = Path(path)
        if destination.suffix.lower() != ".txt":
            raise ValueError("Выберите файл с расширением .txt.")
        if destination.resolve() in (
            app["file_path"].resolve(), app["settings_path"].resolve()
        ):
            raise ValueError("Нельзя перезаписывать файл книги или настроек.")
        destination.write_text(
            format_recipe_list(app["filtered_recipes"]), encoding="utf-8"
        )
        messagebox.showinfo("Экспорт", "Список сохранён.", parent=app["root"])
    except (OSError, ValueError) as error:
        messagebox.showerror("Ошибка экспорта", str(error), parent=app["root"])


def add_form_ingredient(form):
    """Проверить поля формы и добавить ингредиент в таблицу окна рецепта.

    Args:
        form: Словарь с полями окна добавления или редактирования
        рецепта.

    Returns:
        None. При неверных данных функция показывает сообщение об
        ошибке.
    """
    try:
        values = form["ingredient_vars"]
        nutrition_enabled = (
            form["calories_mode_labels"][form["calories_mode_var"].get()]
            == "ingredients"
        )
        ingredient = create_ingredient(
            values["name"].get(),
            values["amount"].get(),
            values["unit"].get(),
            values["calories"].get() if nutrition_enabled else 0,
            values["protein"].get() if nutrition_enabled else 0,
            values["fat"].get() if nutrition_enabled else 0,
            values["carbs"].get() if nutrition_enabled else 0,
        )
        form["ingredients"].append(ingredient)
        form["ingredient_tree"].insert(
            "", tk.END,
            values=(
                ingredient["name"],
                format_number(ingredient["amount"]),
                ingredient["unit"],
                format_number(ingredient["calories"]),
                format_number(ingredient["protein"]),
                format_number(ingredient["fat"]),
                format_number(ingredient["carbs"]),
            ),
        )
        for key, variable in values.items():
            if key != "unit":
                variable.set("")
    except (ValueError, TypeError) as error:
        messagebox.showerror("Проверьте ингредиент", str(error), parent=form["window"])


def remove_form_ingredient(form):
    """Удалить выделенный ингредиент из формы рецепта.

    Args:
        form: Словарь с полями окна добавления или редактирования
        рецепта.

    Returns:
        None. Если ингредиент не выбран, функция показывает
        предупреждение.
    """
    selected = form["ingredient_tree"].selection()
    if not selected:
        messagebox.showwarning(
            "Ингредиент не выбран", "Сначала выберите ингредиент в таблице.",
            parent=form["window"],
        )
        return
    row_id = selected[0]
    index = form["ingredient_tree"].index(row_id)
    form["ingredient_tree"].delete(row_id)
    form["ingredients"].pop(index)


def save_recipe_form(form):
    """Проверить и сохранить рецепт из отдельного окна.

    Args:
        form: Словарь с полями окна рецепта и ссылкой на главное окно
        приложения.

    Returns:
        None. Функция добавляет новый рецепт или сохраняет изменения
        существующего, а затем обновляет список.
    """
    try:
        recipe = create_recipe(
            form["name_var"].get(),
            form["servings_var"].get(),
            form["ingredients"],
            form["instructions_text"].get("1.0", tk.END),
            form["calories_mode_labels"][form["calories_mode_var"].get()],
            parse_nonnegative_float(form["calories_per_100g_var"].get(), "Калорийность на 100 г")
            if form["calories_mode_labels"][form["calories_mode_var"].get()] == "per_100g" else None,
        )
        app = form["app"]
        old_name = form["old_name"]
        previous_recipes = copy.deepcopy(app["recipes"])
        if old_name:
            edit_recipe(app["recipes"], old_name, recipe)
        else:
            add_recipe(app["recipes"], recipe)
        if not save_data(app, show_message=False):
            app["recipes"] = previous_recipes
            return
        form["window"].destroy()
        app["search_var"].set("")
        app["min_servings_var"].set("")
        app["max_servings_var"].set("")
        app["servings_range"] = None
        refresh_recipe_list(app, recipe["name"])
        messagebox.showinfo("Готово", "Рецепт сохранён.")
    except (ValueError, TypeError) as error:
        messagebox.showerror("Не удалось сохранить рецепт", str(error), parent=form["window"])


def open_recipe_form(app, recipe=None):
    """Открыть окно создания нового рецепта или редактирования существующего.

    Args:
        app: Словарь с данными главного окна.
        recipe: Существующий рецепт для редактирования. Если значение
        равно None, открывается пустая форма.

    Returns:
        None. Функция создаёт отдельное окно с полями рецепта.
    """
    editing = recipe is not None
    window = tk.Toplevel(app["root"])
    window.title("Редактировать рецепт" if editing else "Новый рецепт")
    window.geometry("1120x760")
    window.minsize(980, 680)
    window.transient(app["root"])
    window.grab_set()

    body = ttk.Frame(window, padding=14)
    body.pack(fill="both", expand=True)
    ttk.Label(body, text="Название блюда").grid(row=0, column=0, sticky="w", pady=4)
    name_var = tk.StringVar(value=recipe["name"] if editing else "")
    ttk.Entry(body, textvariable=name_var, width=45).grid(
        row=0, column=1, sticky="ew", padx=8, pady=4
    )
    ttk.Label(body, text="Количество порций").grid(row=1, column=0, sticky="w", pady=4)
    servings_var = tk.StringVar(value=str(recipe["servings"]) if editing else "2")
    ttk.Entry(body, textvariable=servings_var, width=12).grid(
        row=1, column=1, sticky="w", padx=8, pady=4
    )

    mode_frame = ttk.LabelFrame(body, text="Расчёт калорийности", padding=8)
    mode_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 4))
    mode_labels = {
        "ingredients": "Вводить КБЖУ каждого продукта",
        "per_100g": "Указать калорийность готового блюда на 100 г",
        "none": "Не рассчитывать калорийность",
    }
    reverse_mode_labels = {label: key for key, label in mode_labels.items()}
    calories_mode_var = tk.StringVar(
        value=mode_labels.get(recipe.get("calories_mode", "ingredients"), mode_labels["ingredients"])
        if editing else mode_labels["ingredients"]
    )
    mode_buttons = []
    for mode_label in mode_labels.values():
        mode_button = ttk.Radiobutton(
            mode_frame,
            text=mode_label,
            variable=calories_mode_var,
            value=mode_label,
        )
        mode_button.pack(side="left", padx=(0, 12))
        mode_buttons.append(mode_button)

    calories_per_100g_var = tk.StringVar(
        value=str(recipe.get("calories_per_100g", ""))
        if editing and recipe.get("calories_mode") == "per_100g" else ""
    )
    per_100g_frame = ttk.Frame(mode_frame)
    ttk.Label(per_100g_frame, text="Ккал на 100 г готового блюда:").pack(side="left")
    calories_per_100g_entry = ttk.Entry(
        per_100g_frame, textvariable=calories_per_100g_var, width=10
    )
    calories_per_100g_entry.pack(side="left", padx=6)

    ingredient_box = ttk.LabelFrame(body, text="Добавление ингредиента", padding=10)
    ingredient_box.grid(row=4, column=0, columnspan=2, sticky="ew", pady=8)
    field_names = [
        ("name", "Продукт", 17),
        ("amount", "Кол-во", 9),
        ("unit", "Ед.", 6),
        ("calories", "Ккал/100 г*", 9),
        ("protein", "Б/100 г*", 8),
        ("fat", "Ж/100 г*", 8),
        ("carbs", "У/100 г*", 8),
    ]
    ingredient_vars = {}
    ingredient_entries = {}
    ingredient_labels = {}
    for column, (key, label, width) in enumerate(field_names):
        label_widget = ttk.Label(ingredient_box, text=label)
        label_widget.grid(row=0, column=column, sticky="w", padx=2)
        ingredient_labels[key] = label_widget
        if key == "unit":
            variable = tk.StringVar(value="г")
            field = ttk.Combobox(
                ingredient_box, textvariable=variable, values=("г", "мл", "шт"),
                width=width, state="readonly",
            )
        else:
            variable = tk.StringVar()
            field = ttk.Entry(ingredient_box, textvariable=variable, width=width)
        field.grid(row=1, column=column, sticky="ew", padx=2, pady=4)
        ingredient_vars[key] = variable
        ingredient_entries[key] = field
    def update_piece_labels(event=None):
        """Обновить подписи КБЖУ в соответствии с единицей измерения.

        Args:
            event: Необязательное событие Tkinter.
        """
        unit = ingredient_vars["unit"].get()
        suffix = "/шт" if unit == "шт" else "/100 " + unit
        for key in NUTRIENT_FIELDS:
            ingredient_labels[key].configure(
                text=NUTRIENT_LABELS[key] + suffix
            )

    ingredient_entries["unit"].bind("<<ComboboxSelected>>", update_piece_labels)
    update_piece_labels()

    ingredient_table = ttk.Treeview(
        body,
        columns=("name", "amount", "unit", "calories", "protein", "fat", "carbs"),
        show="headings",
        height=8,
    )
    headings = [
        ("name", "Продукт", 180),
        ("amount", "Кол-во", 75),
        ("unit", "Ед.", 50),
        ("calories", "Ккал", 75),
        ("protein", "Белки", 75),
        ("fat", "Жиры", 75),
        ("carbs", "Углеводы", 85),
    ]
    for key, title, width in headings:
        ingredient_table.heading(key, text=title)
        ingredient_table.column(key, width=width, anchor="center")
    ingredient_table.grid(row=5, column=0, columnspan=2, sticky="nsew")

    instructions_box = ttk.LabelFrame(body, text="Этапы приготовления", padding=8)
    instructions_box.grid(row=6, column=0, columnspan=2, sticky="nsew", pady=(8, 0))
    instructions_text = tk.Text(instructions_box, height=6, wrap="word")
    instructions_text.pack(side="left", fill="both", expand=True)
    instructions_scroll = ttk.Scrollbar(
        instructions_box, orient="vertical", command=instructions_text.yview
    )
    instructions_text.configure(yscrollcommand=instructions_scroll.set)
    instructions_scroll.pack(side="right", fill="y")
    if editing:
        instructions_text.insert("1.0", recipe.get("instructions", ""))

    form = {
        "app": app,
        "window": window,
        "name_var": name_var,
        "servings_var": servings_var,
        "instructions_text": instructions_text,
        "ingredient_vars": ingredient_vars,
        "ingredient_entries": ingredient_entries,
        "calories_mode_var": calories_mode_var,
        "calories_mode_labels": reverse_mode_labels,
        "calories_per_100g_var": calories_per_100g_var,
        "calories_per_100g_entry": calories_per_100g_entry,
        "per_100g_frame": per_100g_frame,
        "ingredient_tree": ingredient_table,
        "ingredients": [],
        "old_name": recipe["name"] if editing else None,
    }

    def update_calorie_mode():
        """Переключить поля ввода в соответствии с режимом КБЖУ."""
        selected_mode = form["calories_mode_labels"][form["calories_mode_var"].get()]
        if selected_mode == "per_100g":
            form["per_100g_frame"].pack(side="left")
            form["calories_per_100g_entry"].configure(state="normal")
        else:
            form["per_100g_frame"].pack_forget()
            form["calories_per_100g_entry"].configure(state="disabled")

        nutrient_state = "normal" if selected_mode == "ingredients" else "disabled"
        for field_name in ("calories", "protein", "fat", "carbs"):
            form["ingredient_entries"][field_name].configure(state=nutrient_state)

        if selected_mode == "ingredients":
            form["ingredient_tree"].configure(
                displaycolumns=("name", "amount", "unit", "calories", "protein", "fat", "carbs")
            )
        else:
            form["ingredient_tree"].configure(
                displaycolumns=("name", "amount", "unit")
            )

    for mode_button in mode_buttons:
        mode_button.configure(command=update_calorie_mode)
    update_calorie_mode()

    button_row = ttk.Frame(body)
    button_row.grid(row=7, column=0, columnspan=2, sticky="w", pady=8)
    ttk.Button(
        button_row, text="Добавить ингредиент",
        command=lambda: add_form_ingredient(form),
    ).pack(side="left", padx=(0, 8))
    ttk.Button(
        button_row, text="Удалить выбранный ингредиент",
        command=lambda: remove_form_ingredient(form),
    ).pack(side="left")

    if editing:
        for ingredient in recipe["ingredients"]:
            form["ingredients"].append(ingredient.copy())
            ingredient_table.insert(
                "", tk.END,
                values=tuple(
                    ingredient.get(key, "")
                    for key in ("name", "amount", "unit", "calories", "protein", "fat", "carbs")
                ),
            )

    bottom = ttk.Frame(body)
    bottom.grid(row=8, column=0, columnspan=2, sticky="e", pady=(12, 0))
    ttk.Button(
        bottom, text="Сохранить рецепт",
        command=lambda: save_recipe_form(form),
    ).pack(side="left", padx=5)
    ttk.Button(bottom, text="Отмена", command=window.destroy).pack(side="left", padx=5)
    body.columnconfigure(1, weight=1)
    body.rowconfigure(5, weight=1)
    body.rowconfigure(6, weight=1)


def add_new_recipe(app):
    """Открыть пустую форму для создания нового рецепта.

    Args:
        app: Словарь с данными главного окна приложения.

    Returns:
        None. Функция открывает окно добавления рецепта.
    """
    open_recipe_form(app)


def edit_selected_recipe(app):
    """Открыть форму редактирования выбранного рецепта.

    Args:
        app: Словарь с данными главного окна приложения.

    Returns:
        None. Если рецепт не выбран, функция показывает предупреждение.
    """
    recipe = app.get("selected_recipe")
    if recipe is None:
        messagebox.showwarning("Рецепт не выбран", "Выберите рецепт для редактирования.")
        return
    open_recipe_form(app, recipe)


def delete_selected_recipe(app):
    """Удалить выбранный рецепт после подтверждения пользователя.

    Args:
        app: Словарь с данными главного окна приложения.

    Returns:
        None. После удаления функция сохраняет изменения и обновляет
        список рецептов.
    """
    recipe = app.get("selected_recipe")
    if recipe is None:
        messagebox.showwarning("Рецепт не выбран", "Выберите рецепт для удаления.")
        return
    answer = messagebox.askyesno(
        "Удаление рецепта",
        "Удалить рецепт «" + recipe["name"] + "»?",
        parent=app["root"],
    )
    if not answer:
        return
    previous_recipes = copy.deepcopy(app["recipes"])
    try:
        delete_recipe(app["recipes"], recipe["name"])
        if not save_data(app, show_message=False):
            app["recipes"] = previous_recipes
            refresh_recipe_list(app, recipe["name"])
            return
        refresh_recipe_list(app)
    except (ValueError, OSError) as error:
        messagebox.showerror("Ошибка", str(error), parent=app["root"])


def recalculate_selected_recipe(app):
    """Пересчитать количество ингредиентов для выбранного числа порций.

    Args:
        app: Словарь с данными главного окна приложения.

    Returns:
        None. Результат пересчёта отображается в правой панели. Исходный
        сохранённый рецепт не изменяется.
    """
    recipe = app.get("selected_recipe")
    if recipe is None:
        messagebox.showwarning("Рецепт не выбран", "Сначала выберите рецепт.")
        return
    try:
        new_servings = parse_positive_int(
            app["servings_var"].get(), "Количество порций"
        )
        ingredients = scale_ingredients(
            recipe["ingredients"], recipe["servings"], new_servings
        )
        details = format_recipe_details(recipe, ingredients, new_servings)
        set_text(app["details_text"], details)
    except (ValueError, TypeError, KeyError) as error:
        messagebox.showerror("Ошибка расчёта", str(error), parent=app["root"])


SETTINGS_PATH = Path.home() / ".recipe_book_gui" / "settings.json"


def load_app_settings(settings_path=SETTINGS_PATH):
    """Загрузить настройки приложения.

    Args:
        settings_path: Путь к файлу настроек.

    Returns:
        Словарь настроек или пустой словарь при ошибке.
    """
    path = Path(settings_path).expanduser()
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as file:
            settings = json.load(file)
        return settings if isinstance(settings, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_app_settings(settings, settings_path=SETTINGS_PATH):
    """Сохранить настройки приложения в отдельный JSON-файл.

    Args:
        settings: Словарь настроек.
        settings_path: Путь к файлу настроек.

    Raises:
        OSError: Если не удалось записать файл.
    """
    path = Path(settings_path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    with temporary_path.open("w", encoding="utf-8") as file:
        json.dump(settings, file, ensure_ascii=False, indent=4)
    temporary_path.replace(path)


def ask_recipe_file(parent, initial_dir=None):
    """Предложить открыть существующую книгу или создать новую.

    Args:
        parent: Родительское окно.
        initial_dir: Начальная папка диалога.

    Returns:
        Путь к выбранной книге или None при отмене.
    """
    selected_path = filedialog.askopenfilename(
        parent=parent,
        title="Открыть книгу рецептов",
        initialdir=initial_dir,
        filetypes=(("Файлы JSON", "*.json"), ("Все файлы", "*.*")),
    )
    if not selected_path:
        selected_path = filedialog.asksaveasfilename(
            parent=parent,
            title="Создать книгу рецептов",
            defaultextension=".json",
            initialdir=initial_dir,
            initialfile="recipes.json",
            filetypes=(("Файлы JSON", "*.json"),),
        )
    return Path(selected_path).expanduser().resolve() if selected_path else None


def choose_recipe_file(app):
    """Изменить файл книги рецептов через меню настроек.

    Args:
        app: Состояние приложения и виджеты.
    """
    selected_path = ask_recipe_file(app["root"], app["file_path"].parent)
    if selected_path is None:
        return

    if not save_data(app, show_message=False):
        return

    try:
        if selected_path == app["settings_path"].resolve():
            raise ValueError("Нельзя использовать настройки как книгу.")
        recipes = load_recipes(selected_path)
        save_app_settings(
            {"recipe_file": str(selected_path)},
            app.get("settings_path", SETTINGS_PATH),
        )
        app["recipes"] = recipes
        app["file_path"] = selected_path
        app["selected_recipe"] = None
        app["file_label"].configure(text="Файл: " + str(selected_path))
        refresh_recipe_list(app)
        messagebox.showinfo(
            "Файл изменён",
            "Теперь используется книга рецептов:\n" + str(selected_path),
            parent=app["root"],
        )
    except (OSError, ValueError) as error:
        messagebox.showerror(
            "Не удалось открыть файл", str(error), parent=app["root"]
        )


def close_application(app):
    """Сохранить книгу рецептов и закрыть главное окно приложения.

    Args:
        app: Словарь с данными главного окна приложения.

    Returns:
        None. Если сохранить данные не удалось, пользователю
        предлагается закрыть приложение без сохранения.
    """
    if save_data(app, show_message=False):
        app["root"].destroy()
    else:
        answer = messagebox.askyesno(
            "Закрыть без сохранения?",
            "Не удалось сохранить изменения. Всё равно закрыть приложение?",
            parent=app["root"],
        )
        if answer:
            app["root"].destroy()


def create_app(root, recipes=None, file_path="recipes.json"):
    """Создать главное окно приложения и разместить все элементы интерфейса.

    Args:
        root: Главное окно tkinter.
        recipes: Список ранее загруженных рецептов. Если значение не
        задано, создаётся пустой список.
        file_path: Путь к файлу JSON, в котором хранятся рецепты.

    Returns:
        Словарь с состоянием приложения, списком рецептов и основными
        виджетами.
    """
    root.title("Книга рецептов")
    root.geometry("1050x700")
    root.minsize(900, 600)
    root.configure(background="#f4f5f7")

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("Title.TLabel", font=("Arial", 22, "bold"))
    style.configure("Subtitle.TLabel", font=("Arial", 10))
    style.configure("Action.TButton", padding=7)
    style.configure("Treeview", rowheight=26)
    style.configure("Treeview.Heading", font=("Arial", 9, "bold"))

    app = {
        "root": root,
        "recipes": recipes if recipes is not None else [],
        "file_path": Path(file_path),
        "settings_path": SETTINGS_PATH,
        "filtered_recipes": [],
        "selected_recipe": None,
        "search_var": tk.StringVar(),
        "search_mode_var": tk.StringVar(value="По названию"),
        "servings_var": tk.StringVar(),
        "min_servings_var": tk.StringVar(),
        "max_servings_var": tk.StringVar(),
        "servings_range": None,
    }

    menu_bar = tk.Menu(root)
    settings_menu = tk.Menu(menu_bar, tearoff=0)
    settings_menu.add_command(
        label="Изменить файл рецептов…",
        command=lambda: choose_recipe_file(app),
    )
    settings_menu.add_separator()
    settings_menu.add_command(
        label="О программе",
        command=lambda: messagebox.showinfo(
            "О программе",
            "Книга рецептов\nНастольное приложение для хранения рецептов и расчёта КБЖУ.",
            parent=root,
        ),
    )
    menu_bar.add_cascade(label="Настройки", menu=settings_menu)
    root.configure(menu=menu_bar)
    app["settings_menu"] = settings_menu

    header = ttk.Frame(root, padding=(18, 15, 18, 8))
    header.pack(fill="x")
    ttk.Label(header, text="Книга рецептов", style="Title.TLabel").pack(anchor="w")
    ttk.Label(
        header,
        text="Сохраняйте любимые блюда, пересчитывайте порции и следите за КБЖУ.",
        style="Subtitle.TLabel",
    ).pack(anchor="w", pady=(3, 0))

    file_bar = ttk.Frame(root, padding=(18, 0, 18, 10))
    file_bar.pack(fill="x")
    app["file_label"] = ttk.Label(file_bar, text="Файл: " + str(app["file_path"]))
    app["file_label"].pack(side="left")

    content = ttk.Frame(root, padding=(18, 0, 18, 18))
    content.pack(fill="both", expand=True)
    left = ttk.Frame(content, padding=12, relief="solid")
    left.pack(side="left", fill="y", padx=(0, 12))
    right = ttk.Frame(content, padding=14, relief="solid")
    right.pack(side="left", fill="both", expand=True)

    ttk.Label(left, text="Мои рецепты", font=("Arial", 14, "bold")).pack(anchor="w")
    search_row = ttk.Frame(left)
    search_row.pack(fill="x", pady=(10, 5))
    search_entry = ttk.Entry(search_row, textvariable=app["search_var"], width=24)
    search_entry.pack(fill="x", expand=True)
    search_entry.bind("<KeyRelease>", lambda event: refresh_recipe_list(app))
    search_mode = ttk.Combobox(
        left,
        textvariable=app["search_mode_var"],
        values=("По названию", "По ингредиенту"),
        state="readonly",
        width=22,
    )
    search_mode.pack(fill="x", pady=(3, 8))
    search_mode.bind(
        "<<ComboboxSelected>>", lambda event: refresh_recipe_list(app)
    )
    range_row = ttk.Frame(left)
    range_row.pack(fill="x")
    ttk.Label(range_row, text="Порций от").pack(side="left")
    ttk.Entry(
        range_row, width=4, textvariable=app["min_servings_var"]
    ).pack(side="left")
    ttk.Label(range_row, text="до").pack(side="left", padx=2)
    ttk.Entry(
        range_row, width=4, textvariable=app["max_servings_var"]
    ).pack(side="left")
    ttk.Button(
        range_row, text="OK", command=lambda: apply_servings_filter(app)
    ).pack(side="left", padx=2)
    app["count_label"] = ttk.Label(left)
    app["count_label"].pack(anchor="w", pady=4)
    app["recipe_list"] = tk.Listbox(
        left,
        width=31,
        height=14,
        font=("Arial", 10),
        activestyle="dotbox",
        selectbackground="#547aa5",
        selectforeground="white",
        exportselection=False,
    )
    app["recipe_list"].pack(fill="both", expand=True)
    app["recipe_list"].bind("<<ListboxSelect>>", lambda event: show_selected_recipe(app, event))

    left_buttons = ttk.Frame(left)
    left_buttons.pack(fill="x", pady=(10, 0))
    ttk.Button(
        left_buttons, text="Добавить", style="Action.TButton",
        command=lambda: add_new_recipe(app),
    ).pack(fill="x", pady=2)
    ttk.Button(
        left_buttons, text="Редактировать", style="Action.TButton",
        command=lambda: edit_selected_recipe(app),
    ).pack(fill="x", pady=2)
    ttk.Button(
        left_buttons, text="Удалить", style="Action.TButton",
        command=lambda: delete_selected_recipe(app),
    ).pack(fill="x", pady=2)

    ttk.Button(
        left_buttons, text="Экспорт списка (.txt)",
        command=lambda: export_recipe_list(app),
    ).pack(fill="x", pady=2)

    ttk.Label(right, text="Информация о блюде", font=("Arial", 14, "bold")).pack(anchor="w")
    servings_row = ttk.Frame(right)
    servings_row.pack(fill="x", pady=(12, 8))
    ttk.Label(servings_row, text="Количество порций:").pack(side="left")
    ttk.Entry(servings_row, textvariable=app["servings_var"], width=8).pack(side="left", padx=8)
    ttk.Button(
        servings_row, text="Пересчитать ингредиенты",
        command=lambda: recalculate_selected_recipe(app),
    ).pack(side="left")

    details_frame = ttk.Frame(right)
    details_frame.pack(fill="both", expand=True)
    app["details_text"] = tk.Text(
        details_frame,
        wrap="word",
        font=("Arial", 11),
        padx=12,
        pady=12,
        background="white",
        relief="flat",
        spacing1=3,
        spacing3=3,
    )
    scroll = ttk.Scrollbar(details_frame, orient="vertical", command=app["details_text"].yview)
    app["details_text"].configure(yscrollcommand=scroll.set)
    app["details_text"].pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    set_text(app["details_text"], "Выберите рецепт слева, чтобы посмотреть его состав и КБЖУ.")

    footer = ttk.Frame(root, padding=(18, 0, 18, 12))
    footer.pack(fill="x")
    ttk.Label(
        footer,
        text="Для продуктов в граммах/мл показатели указываются на 100 г/мл, для «шт» — на одну штуку.",
    ).pack(side="left")
    ttk.Button(
        footer, text="Сохранить", command=lambda: save_data(app)
    ).pack(side="right")

    root.protocol("WM_DELETE_WINDOW", lambda: close_application(app))
    refresh_recipe_list(app)
    return app


def run_app(recipe_path=None, settings_path=SETTINGS_PATH):
    """Запустить графическое приложение.

    Args:
        recipe_path: Необязательный путь к книге рецептов.
        settings_path: Путь к JSON-файлу настроек.
    """
    root = tk.Tk()
    root.withdraw()
    settings_path = Path(settings_path).expanduser().resolve()
    settings = load_app_settings(settings_path)
    saved_path = settings.get("recipe_file")
    if recipe_path is not None:
        file_path = Path(recipe_path).expanduser().resolve()
    elif isinstance(saved_path, str) and saved_path:
        file_path = Path(saved_path).expanduser().resolve()
    else:
        file_path = ask_recipe_file(root)
        if file_path is None:
            file_path = Path.home() / "RecipeBook" / "recipes.json"

    while True:
        try:
            if file_path == settings_path:
                raise ValueError("Файл книги и файл настроек должны различаться.")
            recipes = load_recipes(file_path)
            break
        except (OSError, ValueError) as error:
            messagebox.showerror(
                "Не удалось загрузить рецепты",
                str(error) + "\nВыберите другой файл.",
                parent=root,
            )
            file_path = ask_recipe_file(root)
            if file_path is None:
                root.destroy()
                return

    try:
        save_app_settings({"recipe_file": str(file_path)}, settings_path)
    except OSError as error:
        messagebox.showwarning(
            "Настройки не сохранены", str(error), parent=root
        )
    app = create_app(root, recipes, file_path)
    app["settings_path"] = settings_path
    root.deiconify()
    root.mainloop()
