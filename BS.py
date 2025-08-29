import time
import threading
import qrcode
from PIL import Image, ImageTk
import tkinter as tk
import os

POINTS_PER_BOTTLE = 10
TIMEOUT_SECONDS = 20
SPLASH_IMAGE = "ECOBS.jpg"

class BottleCounterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Фандомат - Счётчик бутылок")
        self.root.attributes('-fullscreen', True)
        self.root.configure(bg='white')

        self.total_bottles = 0
        self.total_points = 0
        self.bottle_count = 0
        self.last_event_time = None
        self.timer_running = False
        self.running = True

        # Проверка наличия изображения
        if not os.path.exists(SPLASH_IMAGE):
            print(f"Ошибка: файл {SPLASH_IMAGE} не найден.")
            self.original_img = Image.new("RGB", (900, 900), color="white")
        else:
            self.original_img = Image.open(SPLASH_IMAGE).convert("RGB")

        try:
            resample_filter = Image.Resampling.LANCZOS
        except AttributeError:
            resample_filter = Image.LANCZOS

        self.display_img = self.original_img.resize((900, 900), resample_filter)
        self.photo = ImageTk.PhotoImage(self.display_img)

        self.build_interface()

        # Запуск фонового потока
        threading.Thread(target=self.timeout_watcher, daemon=True).start()

        # Обновление таймера каждые 500 мс
        self.update_timer_label()

        # Обработчик закрытия окна
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def build_interface(self):
        self.root.grid_columnconfigure(0, weight=1, uniform="group1")
        self.root.grid_columnconfigure(1, weight=1, uniform="group1")
        self.root.grid_rowconfigure(0, weight=1)

        # Левая часть
        self.frame_left = tk.Frame(self.root, bg="white")
        self.frame_left.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        self.frame_left.grid_rowconfigure(0, weight=8)
        self.frame_left.grid_rowconfigure(1, weight=1)
        self.frame_left.grid_rowconfigure(2, weight=1)
        self.frame_left.grid_columnconfigure(0, weight=1)

        self.image_label = tk.Label(self.frame_left, image=self.photo, bg="white")
        self.image_label.grid(row=0, column=0, sticky="nsew")

        self.bottle_count_label = tk.Label(
            self.frame_left, text="Бутылок: 0", font=("Arial", 48),
            fg="green", bg="white"
        )
        self.bottle_count_label.grid(row=1, column=0, pady=10)

        self.add_bottle_button = tk.Button(
            self.frame_left, text="Добавить бутылку",
            font=("Arial", 20), command=self.add_bottle
        )
        self.add_bottle_button.grid(row=2, column=0, pady=10)

        # Правая часть
        self.frame_right = tk.Frame(self.root, bg="white")
        self.frame_right.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        for i in range(6):
            self.frame_right.grid_rowconfigure(i, weight=1)
        self.frame_right.grid_columnconfigure(0, weight=1)

        self.stats_total_label = tk.Label(
            self.frame_right, text="Всего бутылок: 0\nВсего баллов: 0",
            font=("Arial", 24), fg="black", bg="white"
        )
        self.stats_total_label.grid(row=0, column=0, pady=(0, 10))

        self.message_label = tk.Label(
            self.frame_right, text="Спасибо за заботу об экологии!",
            font=("Arial", 22), fg="darkgreen", bg="white"
        )
        self.message_label.grid(row=1, column=0, pady=(10, 0))

        self.timer_label = tk.Label(
            self.frame_right, text="", font=("Arial", 28),
            fg="red", bg="white"
        )
        self.timer_label.grid(row=2, column=0, pady=(10, 0))

        self.qr_frame = tk.Frame(self.frame_right, width=320, height=350, bg="white", relief=tk.SUNKEN, borderwidth=1)
        self.qr_frame.grid(row=3, column=0, pady=20)
        self.qr_frame.grid_propagate(False)

        self.qr_label = tk.Label(
            self.qr_frame, text="Здесь выйдет ваш QR-код",
            font=("Arial", 16), fg="black", bg="white"
        )
        self.qr_label.pack(expand=True)

    def add_bottle(self):
        self.bottle_count += 1
        self.last_event_time = time.time()
        if not self.timer_running:
            self.timer_running = True
        self.bottle_count_label.config(text=f"Бутылок: {self.bottle_count}")
        self.qr_label.config(image='', text="Здесь выйдет ваш QR-код")

    def reset_count(self):
        self.bottle_count = 0
        self.timer_running = False
        self.last_event_time = None
        self.bottle_count_label.config(text="Бутылок: 0")

    def timeout_watcher(self):
        while self.running:
            if self.timer_running and self.last_event_time:
                elapsed = time.time() - self.last_event_time
                if elapsed > TIMEOUT_SECONDS and self.bottle_count > 0:
                    points = self.bottle_count * POINTS_PER_BOTTLE
                    self.show_qr(points, self.bottle_count)
                    self.total_bottles += self.bottle_count
                    self.total_points += points
                    self.stats_total_label.config(
                        text=f"Всего бутылок: {self.total_bottles}\nВсего баллов: {self.total_points}"
                    )
                    self.reset_count()
            time.sleep(1)

    def update_timer_label(self):
        if self.timer_running and self.last_event_time:
            elapsed = time.time() - self.last_event_time
            remaining = TIMEOUT_SECONDS - int(elapsed)
            if remaining < 0:
                remaining = 0
            self.timer_label.config(text=f"До окончания: {remaining} сек")
        else:
            self.timer_label.config(text="")
        self.root.after(500, self.update_timer_label)

    def show_qr(self, points, count):
        data = f"Вы сдали {count} бутылок и получили {points} баллов!"
        qr_img = qrcode.make(data)

        # Преобразуем в PIL Image если нужно
        if not isinstance(qr_img, Image.Image):
            qr_img = qr_img.get_image()

        qr_img = qr_img.resize((300, 300))
        qr_photo = ImageTk.PhotoImage(qr_img)

        self.qr_label.config(image=qr_photo, text='')
        self.qr_label.image = qr_photo

    def on_close(self):
        self.running = False
        self.root.destroy()

def main():
    root = tk.Tk()
    app = BottleCounterApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
