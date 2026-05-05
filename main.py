import tkinter as tk
from tkinter import ttk, messagebox
import json
import random
import string
from pathlib import Path
from datetime import datetime

HISTORY_FILE = Path("history.json")

LETTERS_LOWER = string.ascii_lowercase
LETTERS_UPPER = string.ascii_uppercase
DIGITS = string.digits
SPECIAL = "!@#$%^&*()-_=+[]{}|;:,.<>?/~"


class PasswordGenerator:
    def __init__(self, root):
        self.root = root
        self.root.title("Random Password Generator")
        self.root.geometry("650x650")
        self.root.resizable(True, True)

        self.history = self.load_history()
        self.current_password = ""

        self._create_widgets()
        self._refresh_history()

    def _create_widgets(self):
        # Заголовок
        title_frame = ttk.Frame(self.root)
        title_frame.pack(fill=tk.X, padx=10, pady=10)
        ttk.Label(
            title_frame, text="Генератор паролей",
            font=("Arial", 16, "bold")
        ).pack()

        # Поле для отображения пароля
        password_frame = ttk.LabelFrame(self.root, text="Сгенерированный пароль", padding="10")
        password_frame.pack(fill=tk.X, padx=10, pady=5)

        self.password_var = tk.StringVar()
        self.password_display = ttk.Entry(
            password_frame, textvariable=self.password_var,
            font=("Consolas", 14), state="readonly", justify=tk.CENTER
        )
        self.password_display.pack(fill=tk.X, pady=5)

        # Кнопка копирования
        copy_btn = ttk.Button(
            password_frame, text="📋 Копировать в буфер",
            command=self.copy_to_clipboard
        )
        copy_btn.pack(pady=5)

        # Настройки пароля
        settings_frame = ttk.LabelFrame(self.root, text="Настройки", padding="10")
        settings_frame.pack(fill=tk.X, padx=10, pady=5)

        # Длина пароля
        length_frame = ttk.Frame(settings_frame)
        length_frame.pack(fill=tk.X, pady=5)

        ttk.Label(length_frame, text="Длина пароля:").pack(side=tk.LEFT, padx=5)

        self.length_var = tk.IntVar(value=12)
        self.length_scale = ttk.Scale(
            length_frame, from_=4, to=64,
            variable=self.length_var, orient=tk.HORIZONTAL,
            length=300, command=self._on_scale_change
        )
        self.length_scale.pack(side=tk.LEFT, padx=5)

        self.length_label = ttk.Label(length_frame, text="12", width=3, font=("Arial", 12, "bold"))
        self.length_label.pack(side=tk.LEFT, padx=5)

        # Чекбоксы символов
        check_frame = ttk.LabelFrame(settings_frame, text="Используемые символы", padding="10")
        check_frame.pack(fill=tk.X, pady=10)

        self.lower_var = tk.BooleanVar(value=True)
        self.upper_var = tk.BooleanVar(value=True)
        self.digits_var = tk.BooleanVar(value=True)
        self.special_var = tk.BooleanVar(value=False)

        ttk.Checkbutton(check_frame, text="Строчные буквы (a-z)", variable=self.lower_var).pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(check_frame, text="Прописные буквы (A-Z)", variable=self.upper_var).pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(check_frame, text="Цифры (0-9)", variable=self.digits_var).pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(check_frame, text="Спецсимволы (!@#$%^&*)", variable=self.special_var).pack(anchor=tk.W, pady=2)

        # Кнопка генерации
        generate_btn = ttk.Button(
            settings_frame, text="🎲 Сгенерировать пароль",
            command=self.generate_password, style="Generate.TButton"
        )
        generate_btn.pack(pady=10)

        # Индикатор сложности
        strength_frame = ttk.Frame(settings_frame)
        strength_frame.pack(fill=tk.X, pady=5)

        ttk.Label(strength_frame, text="Сложность:").pack(side=tk.LEFT, padx=5)

        self.strength_var = tk.StringVar(value="—")
        self.strength_label = ttk.Label(strength_frame, textvariable=self.strength_var, font=("Arial", 11, "bold"))
        self.strength_label.pack(side=tk.LEFT, padx=5)

        self.strength_bar = ttk.Progressbar(strength_frame, length=150, mode="determinate")
        self.strength_bar.pack(side=tk.LEFT, padx=5)

        # История паролей
        history_frame = ttk.LabelFrame(self.root, text="История паролей", padding="10")
        history_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        columns = ("date", "time", "password")
        self.tree = ttk.Treeview(history_frame, columns=columns, show="headings", height=8)

        self.tree.heading("date", text="Дата")
        self.tree.heading("time", text="Время")
        self.tree.heading("password", text="Пароль")

        self.tree.column("date", width=120, anchor=tk.CENTER)
        self.tree.column("time", width=100, anchor=tk.CENTER)
        self.tree.column("password", width=350, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(history_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Кнопки управления историей
        history_btn_frame = ttk.Frame(history_frame)
        history_btn_frame.pack(fill=tk.X, pady=5)

        use_btn = ttk.Button(
            history_btn_frame, text="📌 Использовать выбранный",
            command=self.use_from_history
        )
        use_btn.pack(side=tk.LEFT, padx=5)

        clear_btn = ttk.Button(
            history_btn_frame, text="🗑 Очистить историю",
            command=self.clear_history
        )
        clear_btn.pack(side=tk.RIGHT, padx=5)

        # Статус-бар
        self.status_var = tk.StringVar(value="Готов к работе")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    def _on_scale_change(self, value):
        length = int(float(value))
        self.length_label.config(text=str(length))

    def load_history(self):
        try:
            if HISTORY_FILE.exists():
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
        except (json.JSONDecodeError, IOError):
            messagebox.showwarning("Ошибка", "Не удалось загрузить историю.")
        return []

    def save_history(self):
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(self.history, f, indent=2, ensure_ascii=False)

    def generate_password(self):
        length = self.length_var.get()

        if length < 4:
            messagebox.showwarning("Ошибка", "Минимальная длина пароля — 4 символа.")
            return
        if length > 64:
            messagebox.showwarning("Ошибка", "Максимальная длина пароля — 64 символа.")
            return

        # Сбор символов
        chars = ""
        if self.lower_var.get():
            chars += LETTERS_LOWER
        if self.upper_var.get():
            chars += LETTERS_UPPER
        if self.digits_var.get():
            chars += DIGITS
        if self.special_var.get():
            chars += SPECIAL

        if not chars:
            messagebox.showwarning("Ошибка", "Выберите хотя бы один тип символов.")
            return

        # Генерация пароля
        password = "".join(random.choice(chars) for _ in range(length))
        self.current_password = password
        self.password_var.set(password)

        # Оценка сложности
        strength, percent = self._evaluate_strength(password)
        self.strength_var.set(strength)
        self.strength_bar["value"] = percent

        if percent <= 33:
            self.strength_label.config(foreground="red")
        elif percent <= 66:
            self.strength_label.config(foreground="orange")
        else:
            self.strength_label.config(foreground="green")

        # Сохранение в историю
        now = datetime.now()
        history_entry = {
            "date": now.strftime("%d.%m.%Y"),
            "time": now.strftime("%H:%M:%S"),
            "password": password
        }
        self.history.append(history_entry)
        self.save_history()
        self._refresh_history()

        self.status_var.set(f"Пароль сгенерирован: длина {length}, сложность: {strength}")

    def _evaluate_strength(self, password):
        score = 0
        length = len(password)

        # Критерии оценки
        criteria = [
            length >= 8,
            length >= 12,
            length >= 16,
            any(c in LETTERS_LOWER for c in password),
            any(c in LETTERS_UPPER for c in password),
            any(c in DIGITS for c in password),
            any(c in SPECIAL for c in password),
            len(set(password)) > length * 0.7,
        ]

        score = sum(criteria)
        percent = int(score / len(criteria) * 100)

        if score <= 3:
            return "Слабый 🔴", percent
        elif score <= 5:
            return "Средний 🟡", percent
        elif score <= 7:
            return "Надёжный 🟢", percent
        else:
            return "Отличный 🟣", percent

    def copy_to_clipboard(self):
        password = self.password_var.get()
        if password:
            self.root.clipboard_clear()
            self.root.clipboard_append(password)
            self.status_var.set("Пароль скопирован в буфер обмена")
        else:
            messagebox.showinfo("Информация", "Сначала сгенерируйте пароль.")

    def _refresh_history(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        for entry in reversed(self.history[-20:]):  # Показываем последние 20
            self.tree.insert("", tk.END, values=(
                entry["date"],
                entry["time"],
                entry["password"]
            ))

    def use_from_history(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Выбор", "Выберите пароль из истории.")
            return

        item = self.tree.item(selected[0])
        password = item["values"][2]
        self.current_password = password
        self.password_var.set(password)
        self.status_var.set("Пароль выбран из истории")

    def clear_history(self):
        if not self.history:
            messagebox.showinfo("История", "История уже пуста.")
            return

        if messagebox.askyesno("Очистка", "Удалить всю историю паролей?"):
            self.history = []
            self.save_history()
            self._refresh_history()
            self.status_var.set("История очищена")


if __name__ == "__main__":
    root = tk.Tk()
    app = PasswordGenerator(root)
    root.mainloop()