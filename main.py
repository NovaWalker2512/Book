"""Точка входа в приложение «Книга рецептов»."""

import argparse

from user_interface import SETTINGS_PATH, run_app


def main():
    """Обработать аргументы командной строки и запустить интерфейс."""
    parser = argparse.ArgumentParser(description="Книга рецептов")
    parser.add_argument("--recipes", help="Путь к файлу рецептов")
    parser.add_argument(
        "--settings", default=SETTINGS_PATH, help="Путь к файлу настроек"
    )
    args = parser.parse_args()
    run_app(args.recipes, args.settings)


if __name__ == "__main__":
    main()
