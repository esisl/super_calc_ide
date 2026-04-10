# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
from engine import compile_basic_to_obj
from engine import load_obj_file, StackVM
import re

def run_obj_file(obj_path: str, display_callback, key_getter):
    """
    Заглушка: выполнение .obj на виртуальной машине.
    display_callback(text) — вывод на дисплей
    key_getter() — получение символа с клавиатуры
    """
    display_callback(f"Запуск {obj_path}...\n")
    display_callback("Привет из эмулятора!\n")
    # Здесь будет ваша VM
    print(f"[DEBUG] Запущен {obj_path}")

# ==============================
# ГЛАВНОЕ ОКНО
# ==============================

class Display:
    def __init__(self, canvas, buffer):
        self.canvas = canvas
        self.buffer = buffer  # 90x160

    def cls(self, color):
        """Очистка экрана"""
        # Меняем фон Canvas
        self.canvas.configure(bg=color)
        self.canvas.delete("all")
        self.buffer = [[color for _ in range(160)] for _ in range(90)]
        self.canvas.delete("all")

    def plot_pixel(self, x, y, color="#FFFFFF"):
        """
        Рисует цветной пиксель.
        :param x: 0..159
        :param y: 0..89
        :param color: строка цвета, например "#FF0000" или "red"
        """
        if 0 <= x < 160 and 0 <= y < 90:
            # Нормализуем цвет к #RRGGBB (Tkinter принимает и имена, и hex)
            self.buffer[y][x] = color
            self.canvas.create_rectangle(x, y, x+1, y+1, fill=color, outline=color)

    def line(self, x0,y0,x1,y1,color="#FFFFFF"):
        # Нормализуем цвет к #RRGGBB (Tkinter принимает и имена, и hex)
        self.canvas.create_line(x0,y0,x1,y1, fill = color)
    
    def rect(self, x,y,w,h,color):
        self.canvas.create_polygon(x, y, x+w, y, x+w, y+h, x, y+h, outline=color)

    def frect(self, x,y,w,h,color):
        self.canvas.create_polygon(x, y, x+w, y, x+w, y+h, x, y+h, fill=color)

    def circle(self, x,y,r,color):
        self.canvas.create_oval(x-r,y-r,x+r,y+r, outline=color)

    def fcircle(self, x,y,r,color):
        self.canvas.create_oval(x-r,y-r,x+r,y+r, fill=color)

    def triangle(self,x0,y0,x1,y1,x2,y2,color):
        self.canvas.create_polygon(x0, y0, x1, y1, x2, y2, x0, y0, outline=color)

    def ftriangle(self,x0,y0,x1,y1,x2,y2,color):
        self.canvas.create_polygon(x0, y0, x1, y1, x2, y2, x0, y0, fill=color)

    def display_output(self, text):
        """Вывод текста на дисплей"""
        self.display_text.config(state=tk.NORMAL)
        self.display_text.insert(tk.END, text)
        self.display_text.see(tk.END)
        self.display_text.config(state=tk.DISABLED)

    def draw_screen(self, screen_data):
        """Отрисовывает экран из 43200 байт RGB (160x90)"""
        if len(screen_data) != 160 * 90 * 3:
            raise ValueError("Неверный размер экрана")
        
        # Очистка холста
        self.canvas.delete("all")
        
        # Обновление буфера и отрисовка
        idx = 0
        for y in range(90):
            for x in range(160):
                r = screen_data[idx]
                g = screen_data[idx + 1]
                b = screen_data[idx + 2]
                idx += 3
                color = f"#{r:02x}{g:02x}{b:02x}"
                self.buffer[y][x] = color
                # Оптимизация: рисуем только если цвет изменился
                self.canvas.create_rectangle(x, y, x+1, y+1, fill=color, outline=color)

    def draw_sprite(self, x, y, sprite_data, mx, my, color, back_color):
        """
        Рисует спрайт 8x8 с масштабированием.
        :param x, y: позиция (левый верхний угол)
        :param sprite_data: 8 байт спрайта
        :param mx, my: масштаб (1, 2, 3, ...)
        :param color: цвет для пикселей со значением 1
        :param back_color: цвет для пикселей со значением 0 (None = прозрачность)
        """
        if len(sprite_data) != 8:
            raise ValueError("Спрайт должен быть 8 байт")
        
        # Рисуем 8 строк спрайта
        for row in range(8):
            byte = sprite_data[row]
            for col in range(8):
                # Проверяем бит (слева направо: бит 7 → бит 0)
                if byte & (1 << (7 - col)):
                    # Пиксель "включён" — рисуем основным цветом
                    self._draw_sprite_pixel(x + col * mx, y + row * my, mx, my, color)
                else:
                    # Пиксель "выключен"
                    if back_color is not None:
                        self._draw_sprite_pixel(x + col * mx, y + row * my, mx, my, back_color)
                    # Иначе — прозрачность (ничего не рисуем)

    def _draw_sprite_pixel(self, x, y, mx, my, color):
        """Рисует один масштабированный пиксель спрайта"""
        for dy in range(my):
            for dx in range(mx):
                px = x + dx
                py = y + dy
                if 0 <= px < 160 and 0 <= py < 90:
                    self.buffer[py][px] = color
                    self.canvas.create_rectangle(px, py, px+1, py+1, fill=color, outline=color)


class BasicIDE:
    def __init__(self, root):
        self.root = root
        self.root.title("BASIC IDE")
        self.root.geometry("800x600")

        # Создаём вкладки
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # Вкладка 1: Редактор
        self.editor_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.editor_frame, text="Редактор")

        # Вкладка 2: Эмулятор
        self.emulator_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.emulator_frame, text="Эмулятор")

        self.current_key = None  # одна клавиша

        self.setup_editor()
        self.setup_emulator()

    def setup_editor(self):
        # Текстовый редактор
        self.text_editor = tk.Text(self.editor_frame, wrap=tk.NONE, font=("Courier", 10))
        self.text_editor.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        # После создания self.text_editor
        self.text_editor.bind('<KeyRelease>', self.highlight_syntax)
        self.text_editor.bind('<Button-1>', self.highlight_syntax)  # клик мыши

        # Кнопки
        btn_frame = ttk.Frame(self.editor_frame)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)

        self.btn_open = ttk.Button(btn_frame, text="Открыть (.bas)", command=self.open_bas)
        self.btn_open.pack(side=tk.LEFT, padx=5)

        self.btn_save = ttk.Button(btn_frame, text="Сохранить (.bas)", command=self.save_bas)
        self.btn_save.pack(side=tk.LEFT, padx=5)

        self.btn_compile = ttk.Button(btn_frame, text="Транслятор → .obj", command=self.compile_to_obj)
        self.btn_compile.pack(side=tk.LEFT, padx=5)

        # В setup_editor, в btn_frame:
        self.btn_renumber = ttk.Button(btn_frame, text="Перенумеровать", command=self.renumber_lines)
        self.btn_renumber.pack(side=tk.LEFT, padx=5)

        self.current_file = None
    
    def renumber_lines(self):
        """Перенумеровывает строки с шагом 10 и обновляет GOTO/GOSUB"""
        content = self.text_editor.get("1.0", tk.END).strip()
        if not content:
            return

        # Шаг 1: Разбор строк
        lines = []
        for line in content.split('\n'):
            line = line.strip()
            if not line:
                continue
            match = re.match(r'^(\d+)\s+(.+)$', line)
            if match:
                old_num = int(match.group(1))
                body = match.group(2)
                lines.append((old_num, body))
            else:
                # Строка без номера — пропускаем или оставляем как есть
                lines.append((None, line))

        if not lines:
            return

        # Шаг 2: Новая нумерация
        new_lines = []
        new_number = 10
        old_to_new = {}
        
        for old_num, body in lines:
            if old_num is not None:
                old_to_new[old_num] = new_number
                new_lines.append((new_number, body))
                new_number += 10
            else:
                # Сохраняем строки без номера как есть
                new_lines.append((None, body))

        # Шаг 3: Обновление GOTO и GOSUB
        updated_lines = []
        for new_num, body in new_lines:
            if new_num is not None:
                # Обновляем GOTO и GOSUB в теле строки
                updated_body = self._update_goto_gosub(body, old_to_new)
                updated_lines.append(f"{new_num} {updated_body}")
            else:
                updated_lines.append(body)

        # Шаг 4: Обновление редактора
        self.text_editor.delete("1.0", tk.END)
        self.text_editor.insert("1.0", "\n".join(updated_lines))
        self.highlight_syntax()

    def _update_goto_gosub(self, body, old_to_new):
        """Обновляет номера в GOTO и GOSUB"""
        # Регулярные выражения для поиска GOTO и GOSUB
        def replace_goto(match):
            old_num = int(match.group(1))
            new_num = old_to_new.get(old_num, old_num)  # если нет в карте — оставляем старый
            return f"GOTO {new_num}"
        
        def replace_gosub(match):
            old_num = int(match.group(1))
            new_num = old_to_new.get(old_num, old_num)
            return f"GOSUB {new_num}"
        
        # Заменяем GOTO <число>
        body = re.sub(r'\bGOTO\s+(\d+)', replace_goto, body, flags=re.IGNORECASE)
        # Заменяем GOSUB <число>
        body = re.sub(r'\bGOSUB\s+(\d+)', replace_gosub, body, flags=re.IGNORECASE)
        
        return body

    def highlight_syntax(self, event=None):
        """Синтаксическая подсветка кода"""
        # Удаляем все теги
        self.text_editor.tag_remove("keyword", "1.0", tk.END)
        self.text_editor.tag_remove("number", "1.0", tk.END)
        self.text_editor.tag_remove("string", "1.0", tk.END)
        self.text_editor.tag_remove("operator", "1.0", tk.END)
        
        # Настройка тегов
        self.text_editor.tag_configure("keyword", foreground="#0000FF")
        self.text_editor.tag_configure("number", foreground="#FF0000")
        self.text_editor.tag_configure("string", foreground="#008000")
        self.text_editor.tag_configure("operator", foreground="#800080")
        
        # Получаем весь текст
        content = self.text_editor.get("1.0", tk.END)
        
        # Ключевые слова BASIC
        keywords = {
            'LET', 'PRINT', 'IF', 'THEN', 'GOTO', 'GOSUB', 'RETURN',
            'INPUT', 'INKEY', 'CUR', 'SIN', 'COS', 'CLS', 'IMAGE', 'SHOW',
            'LOAD_MAP', 'GET_CELL', 'PUT_CELL', 'AND', 'OR', 'NOT', 'BITR', 'BITL'
        }
        
        # Позиция в тексте
        line_num = 1
        for line in content.split('\n'):
            col_num = 0
            i = 0
            while i < len(line):
                char = line[i]
                
                # Строки в кавычках
                if char == '"':
                    start = f"{line_num}.{col_num}"
                    j = i + 1
                    while j < len(line) and line[j] != '"':
                        j += 1
                    end = f"{line_num}.{col_num + (j - i + 1)}"
                    self.text_editor.tag_add("string", start, end)
                    i = j + 1
                    col_num = j + 1
                    continue
                
                # Числа
                if char.isdigit():
                    start = f"{line_num}.{col_num}"
                    j = i
                    while j < len(line) and (line[j].isdigit() or line[j] == '.'):
                        j += 1
                    end = f"{line_num}.{col_num + (j - i)}"
                    self.text_editor.tag_add("number", start, end)
                    i = j
                    col_num = j
                    continue
                
                # Ключевые слова и идентификаторы
                if char.isalpha():
                    start = f"{line_num}.{col_num}"
                    j = i
                    while j < len(line) and (line[j].isalnum() or line[j] == '_'):
                        j += 1
                    word = line[i:j].upper()
                    end = f"{line_num}.{col_num + (j - i)}"
                    if word in keywords:
                        self.text_editor.tag_add("keyword", start, end)
                    i = j
                    col_num = j
                    continue
                
                # Операторы
                if char in '=<>#+-*/(),:;':
                    start = f"{line_num}.{col_num}"
                    end = f"{line_num}.{col_num + 1}"
                    self.text_editor.tag_add("operator", start, end)
                    i += 1
                    col_num += 1
                    continue
                
                # Обычные символы
                i += 1
                col_num += 1
            
            line_num += 1

    def setup_emulator(self):
        main_frame = ttk.Frame(self.emulator_frame)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # === ЦВЕТНОЙ ДИСПЛЕЙ 160x90 ===
        self.display_canvas = tk.Canvas(
            main_frame,
            width=160,
            height=90,
            bg="black",
            highlightthickness=1,
            highlightbackground="gray"
        )
        self.display_canvas.pack(pady=(0, 10))

        # Буфер: 160x90, каждый пиксель — цвет в формате "#RRGGBB"
        self.display_buffer = [["#000000" for _ in range(160)] for _ in range(90)]

        # === КЛАВИАТУРА ===
        keyboard_frame = ttk.Frame(main_frame)
        keyboard_frame.pack()

        keys = [
            '7', '8', '9', '/', 'b',
            '4', '5', '6', '*', 'c',
            '1', '2', '3', '-', 'm',
            '0', '.', '=', '+', 'i'
        ]

        self.keyboard_buttons = []
        for i, key in enumerate(keys):
            btn = tk.Button(
                keyboard_frame,
                text=key,
                width=4,
                height=2,
                font=("Arial", 10, "bold"),
                command=lambda k=key: self.press_key(k)
            )
            btn.grid(row=i // 5, column=i % 5, padx=2, pady=2)
            self.keyboard_buttons.append(btn)

        # === КНОПКИ ===
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(pady=10)

        self.btn_load_obj = ttk.Button(control_frame, text="Загрузить .obj", command=self.load_obj)
        self.btn_load_obj.pack(side=tk.LEFT, padx=5)

        self.btn_clear_display = ttk.Button(control_frame, text="Очистить дисплей", command=self.clear_display)
        self.btn_clear_display.pack(side=tk.LEFT, padx=5)
        
        # В control_frame:
        self.btn_build_app = ttk.Button(control_frame, text="Компоновщик APP", command=self.build_app)
        self.btn_build_app.pack(side=tk.LEFT, padx=5)

        self.current_obj = None
        self.key_pressed = None
        self.display = Display(self.display_canvas, self.display_buffer)

    def _analyze_obj_for_app(self, obj_path):
        """Первый проход: строим карту инструкция → смещение"""
        with open(obj_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # Пропускаем заголовок
        bytecode_lines = []
        for line in lines[1:]:
            line = line.strip()
            if line:
                bytecode_lines.append(line)
        
        # Смещение каждой инструкции (от начала байт-кода)
        instruction_offsets = {}
        current_offset = 0
        
        for i, line in enumerate(bytecode_lines):
            instruction_offsets[i] = current_offset
            current_offset += 5  # 1 байт opcode + 4 байта operand
        
        return bytecode_lines, instruction_offsets

    def _write_app_with_relocations(self, app_path, num_vars, bytecode_lines, instruction_offsets, sprites, screens, maps):
        """Второй проход: записываем .app с пересчитанными адресами"""
        import struct
        
        header_size = 32
        code_size = len(bytecode_lines) * 5
        sprites_offset = header_size + code_size
        screens_offset = sprites_offset + len(sprites)
        maps_offset = screens_offset + len(screens)
        
        with open(app_path, 'wb') as f:
            # Заголовок
            f.write(b'BASC')
            f.write(struct.pack('<I', num_vars))
            f.write(struct.pack('<I', header_size))
            f.write(struct.pack('<I', sprites_offset))
            f.write(struct.pack('<I', screens_offset))
            f.write(struct.pack('<I', maps_offset))
            f.write(b'\x00' * 8)
            
            # Байт-код с пересчитанными адресами
            for i, line in enumerate(bytecode_lines):
                parts = line.split(' ', 1)
                op = int(parts[0])
                arg_str = parts[1] if len(parts) > 1 and parts[1] != "" else None
                
                # Обработка аргумента
                if arg_str is None:
                    arg_bytes = b'\x00\x00\x00\x00'
                elif op in (14, 15):  # JUMP, CALL
                    # Это адрес перехода — пересчитываем
                    target_instr = int(arg_str)
                    if target_instr in instruction_offsets:
                        target_offset = header_size + instruction_offsets[target_instr]
                        arg_bytes = struct.pack('<I', target_offset)
                    else:
                        arg_bytes = b'\x00\x00\x00\x00'  # ошибка
                else:
                    # Обычный аргумент (число, строка, индекс)
                    arg_bytes = self._encode_operand(arg_str)
                
                f.write(bytes([op]))
                f.write(arg_bytes)
            
            # Ресурсы
            f.write(sprites)
            f.write(screens)
            f.write(maps)

    def build_app(self):
        """Создаёт единый .app файл из .obj + ресурсов (двухпроходный)"""
        base_path = filedialog.askopenfilename(
            title="Выберите .obj файл для компоновки",
            filetypes=[("Object files", "*.obj")]
        )
        if not base_path:
            return

        try:
            # Загружаем ресурсы
            sprites = self._load_binary_resource(base_path.replace('.obj', '.spr'))
            screens = self._load_binary_resource(base_path.replace('.obj', '.scr'))
            maps = self._load_binary_resource(base_path.replace('.obj', '.map'))
            
            # Двухпроходная компоновка
            app_path = base_path.replace('.obj', '.app')
            self._build_app_two_pass(base_path, app_path, sprites, screens, maps)
            
            messagebox.showinfo("Успех", f"Файл создан:\n{app_path}")
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Компоновка не удалась:\n{e}")

    def _build_app_two_pass(self, obj_path, app_path, sprites, screens, maps):
        """Двухпроходная компоновка .app файла"""
        import struct
        
        # === ПРОХОД 1: Анализ .obj ===
        with open(obj_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        if not lines or not lines[0].startswith("NUM_VARS:"):
            raise Exception("Неверный формат .obj")
        
        num_vars = int(lines[0].split(':')[1].strip())
        bytecode_lines = []
        
        # Собираем только строки байт-кода
        for line in lines[1:]:
            line = line.strip()
            if line:
                bytecode_lines.append(line)
        
        # Строим карту: индекс инструкции → смещение в байт-коде
        instruction_offsets = {}
        for i in range(len(bytecode_lines)):
            instruction_offsets[i] = i * 5  # каждая инструкция = 5 байт
        
        # === ПРОХОД 2: Запись .app ===
        header_size = 32
        code_size = len(bytecode_lines) * 5
        sprites_offset = header_size + code_size
        screens_offset = sprites_offset + len(sprites)
        maps_offset = screens_offset + len(screens)
        
        with open(app_path, 'wb') as f:
            # Заголовок (32 байта)
            f.write(b'BASC')                          # magic (4)
            f.write(struct.pack('<I', num_vars))      # num_vars (4)
            f.write(struct.pack('<I', header_size))   # code_offset (4)
            f.write(struct.pack('<I', sprites_offset)) # sprites_offset (4)
            f.write(struct.pack('<I', screens_offset)) # screens_offset (4)
            f.write(struct.pack('<I', maps_offset))    # maps_offset (4)
            f.write(b'\x00' * 8)                      # reserved (8)
            
            # Байт-код с пересчитанными адресами
            for i, line in enumerate(bytecode_lines):
                parts = line.split(' ', 1)
                op = int(parts[0])
                arg_str = parts[1] if len(parts) > 1 and parts[1].strip() != "" else None
                
                # Кодируем операнд
                if arg_str is None:
                    arg_bytes = b'\x00\x00\x00\x00'
                else:
                    arg_bytes = self._encode_app_operand(op, arg_str, instruction_offsets, header_size)
                
                f.write(bytes([op]))
                f.write(arg_bytes)
            
            # Ресурсы
            f.write(sprites)
            f.write(screens)
            f.write(maps)

    def _encode_app_operand(self, op, arg_str, instruction_offsets, header_size):
        """Кодирует операнд для .app файла"""
        import struct
        
        # Opcodes для переходов
        JUMP_OPCODE = 14
        CALL_OPCODE = 15
        
        if op in (JUMP_OPCODE, CALL_OPCODE):
            # Это адрес перехода — пересчитываем в абсолютное смещение
            try:
                target_instr = int(arg_str)
                if target_instr in instruction_offsets:
                    target_offset = header_size + instruction_offsets[target_instr]
                    return struct.pack('<I', target_offset)
                else:
                    return b'\x00\x00\x00\x00'  # неверный адрес
            except ValueError:
                return b'\x00\x00\x00\x00'
        
        # Обработка строк
        if arg_str.startswith('"') and arg_str.endswith('"'):
            str_content = arg_str[1:-1]
            str_len = min(len(str_content), 3)  # максимум 3 символа
            str_bytes = bytes([str_len]) + str_content[:str_len].encode('utf-8')
            # Дополняем до 4 байт
            while len(str_bytes) < 4:
                str_bytes += b'\x00'
            return str_bytes[:4]
        
        # Обработка чисел
        try:
            if '.' in arg_str:
                # float32
                return struct.pack('<f', float(arg_str))
            else:
                # int32 (для индексов спрайтов, экранов и т.д.)
                return struct.pack('<i', int(arg_str))
        except ValueError:
            # Если не число — сохраняем как строку
            str_content = arg_str
            str_len = min(len(str_content), 3)
            str_bytes = bytes([str_len]) + str_content[:str_len].encode('utf-8')
            while len(str_bytes) < 4:
                str_bytes += b'\x00'
            return str_bytes[:4]

    def _load_binary_resource(self, path):
        """Загружает бинарный файл или возвращает пустой bytes"""
        if os.path.exists(path):
            with open(path, 'rb') as f:
                return f.read()
        return b''

    def clear_display(self, color = 0):
        """Очистка дисплея (все пиксели — чёрные)"""
        self.display_buffer = [[color for _ in range(160)] for _ in range(90)]
        self.display_canvas.delete("all")

    def press_key(self, key):
        """Устанавливает текущую клавишу"""
        self.current_key = key
        print(f"[DEBUG] Нажата клавиша: {key}")

    def wait_for_key(self):
        """Ждёт нажатия клавиши (для INPUT)"""
        self.current_key = None  # сброс перед ожиданием
        while self.current_key is None:
            self.root.update()
            self.root.after(10)
        key = self.current_key
        self.current_key = None  # сбрасываем после чтения
        return key

    def get_key(self):
        """Возвращает текущую клавишу или None (для INKEY)"""
        key = self.current_key
        self.current_key = None  # однократное чтение!
        return key

    # ===== Редактор: файловые операции =====

    def open_bas(self):
        path = filedialog.askopenfilename(
            title="Открыть BASIC-файл",
            filetypes=[("BASIC files", "*.bas"), ("All files", "*.*")]
        )
        if path:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            self.text_editor.delete(1.0, tk.END)
            self.text_editor.insert(1.0, content)
            self.current_file = path
            self.text_editor.delete(1.0, tk.END)
            self.text_editor.insert(1.0, content)
            self.current_file = path
            self.highlight_syntax()

    def save_bas(self):
        path = self.current_file
        if not path:
            path = filedialog.asksaveasfilename(
                title="Сохранить BASIC-файл",
                defaultextension=".bas",
                filetypes=[("BASIC files", "*.bas"), ("All files", "*.*")]
            )
        if path:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(self.text_editor.get(1.0, tk.END))
            self.current_file = path
            #messagebox.showinfo("Сохранено", f"Файл сохранён: {os.path.basename(path)}")

    def compile_to_obj(self):
        basic_code = self.text_editor.get(1.0, tk.END).strip()
        if not basic_code:
            messagebox.showwarning("Пусто", "Нет кода для трансляции!")
            return

        obj_path = filedialog.asksaveasfilename(
            title="Сохранить объектный файл",
            defaultextension=".obj",
            filetypes=[("Object files", "*.obj"), ("All files", "*.*")]
        )
        if obj_path:
            try:
                # В обработчике кнопки "Транслятор"
                compile_basic_to_obj(basic_code, obj_path)
                #messagebox.showinfo("Успех", f"Трансляция завершена!\nФайл: {obj_path}")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Трансляция не удалась:\n{e}")

    # ===== Эмулятор: загрузка и запуск =====

    def load_obj(self):
        path = filedialog.askopenfilename(
            title="Загрузить объектный файл",
            filetypes=[("Object files", "*.obj"), ("All files", "*.*")]
        )
        if not path:
            return

        try:
            # Загружаем байт-код
            num_vars, bytecode = load_obj_file(path)

            # Загружаем спрайты
            spr_path = path.replace('.obj', '.spr')
            sprites = []
            if os.path.exists(spr_path):
                with open(spr_path, 'rb') as f:
                    data = f.read()
                    # 8 байт на спрайт
                    sprites = [data[i:i+8] for i in range(0, len(data), 8)]

            # Загружаем экраны
            scr_path = path.replace('.obj', '.scr')
            screens = []
            if os.path.exists(scr_path):
                with open(scr_path, 'rb') as f:
                    data = f.read()
                    # 43200 байт на экран (160*90*3)
                    screen_size = 160 * 90 * 3
                    screens = [data[i:i+screen_size] for i in range(0, len(data), screen_size)]

            # Загружаем карты
            map_path = path.replace('.obj', '.map')
            maps = []
            if os.path.exists(map_path):
                with open(map_path, 'rb') as f:
                    data = f.read()
                    # 220 байт на карту
                    maps = [data[i:i+220] for i in range(0, len(data), 220)]

            # Создаём VM с коллбэками
            vm = StackVM(
                num_vars,
                display=self.display,      # ← один объект вместо трёх коллбэков
                input_callback = self.wait_for_key,
                key_getter=self.get_key,             # клавиатура
                yield_callback=self.root.update
            )
            vm.sprites = sprites
            vm.screens = screens
            # Передаём в VM
            vm.maps = maps
            # Выполняем
            vm.run(bytecode)
            #messagebox.showinfo("Успех", f"Программа завершена!")

        except Exception as e:
            messagebox.showerror("Ошибка", f"Выполнение не удалось:\n{e}")

# ==============================
# ЗАПУСК
# ==============================

if __name__ == '__main__':
    root = tk.Tk()
    app = BasicIDE(root)
    root.mainloop()