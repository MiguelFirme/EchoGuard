"""Visor sonar do EchoGuard para Windows, usando Tkinter e pySerial."""

import math
import time
import tkinter as tk
from tkinter import messagebox, ttk

try:
    import serial
    from serial.tools import list_ports
except ModuleNotFoundError:
    serial = None
    list_ports = None

from protocol import Reading, parse_data_line


BACKGROUND = "#1b1b1b"
GRID = "#367a2d"
GREEN = (76, 255, 79)
RED = (255, 42, 42)
BAUD_RATE = 115200


def faded_color(rgb: tuple[int, int, int], strength: float) -> str:
    strength = max(0.0, min(1.0, strength))
    channels = [round(27 + (channel - 27) * strength) for channel in rgb]
    return "#{:02x}{:02x}{:02x}".format(*channels)


class SonarWindow:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("EchoGuard | Sonar")
        root.geometry("1100x650")
        root.minsize(900, 500)
        root.configure(bg=BACKGROUND)
        root.protocol("WM_DELETE_WINDOW", self.close)

        self.serial_port = None
        self.serial_buffer = bytearray()
        self.connected_at = 0.0
        self.received_data = False
        self.demo_active = False
        self.demo_job = None
        self.demo_angle = 15
        self.demo_direction = 1
        self.latest: Reading | None = None
        self.latest_at = 0.0
        self.sweeps: list[tuple[int, float]] = []
        self.echoes: list[tuple[int, float, float]] = []

        self.port_var = tk.StringVar()
        self.scale_var = tk.StringVar(value="100 cm")
        self.connection_var = tk.StringVar(value="Desconectado")
        self.readout_var = tk.StringVar(value="AGUARDANDO DADOS DO ARDUINO")

        toolbar = tk.Frame(root, bg=BACKGROUND, padx=10, pady=8)
        toolbar.pack(fill="x")
        tk.Label(toolbar, text="ECHOGUARD  SONAR", bg=BACKGROUND,
                 fg="#72ec62", font=("Consolas", 12, "bold")).pack(side="left", padx=(2, 18))
        tk.Label(toolbar, textvariable=self.connection_var, bg=BACKGROUND,
                 fg="#a4b4a1", font=("Consolas", 9)).pack(side="left", padx=(0, 15))

        self.port_box = ttk.Combobox(toolbar, textvariable=self.port_var,
                                     width=24, state="readonly")
        self.port_box.pack(side="left", padx=3)
        tk.Button(toolbar, text="Atualizar portas", command=self.refresh_ports).pack(side="left", padx=3)
        self.connect_button = tk.Button(toolbar, text="Conectar", command=self.connect)
        self.connect_button.pack(side="left", padx=3)
        self.disconnect_button = tk.Button(toolbar, text="Desconectar", command=self.disconnect,
                                           state="disabled")
        self.disconnect_button.pack(side="left", padx=3)
        self.demo_button = tk.Button(toolbar, text="Demonstração", command=self.toggle_demo)
        self.demo_button.pack(side="left", padx=3)
        tk.Label(toolbar, text="Escala", bg=BACKGROUND, fg="#a4b4a1").pack(side="left", padx=(12, 3))
        ttk.Combobox(toolbar, textvariable=self.scale_var, width=7,
                     values=("100 cm", "200 cm", "400 cm"), state="readonly").pack(side="left")

        self.canvas = tk.Canvas(root, bg=BACKGROUND, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        tk.Label(root, textvariable=self.readout_var, bg=BACKGROUND,
                 fg="#8fdb80", anchor="w", font=("Consolas", 10),
                 padx=12, pady=6).pack(fill="x")

        self.refresh_ports()
        self.root.after(30, self.poll_serial)
        self.root.after(50, self.draw)

    def refresh_ports(self) -> None:
        previous = self.port_var.get()
        ports = sorted(list_ports.comports())
        choices = [f"{port.device} — {port.description}" for port in ports]
        self.port_box["values"] = choices
        if previous in choices:
            self.port_var.set(previous)
        elif choices:
            arduino = next((item for item in choices if "arduino" in item.lower()), choices[0])
            self.port_var.set(arduino)
        else:
            self.port_var.set("")
            self.connection_var.set("Nenhuma porta COM encontrada")

    def connect(self) -> None:
        if self.serial_port is not None:
            return
        self.stop_demo()
        selected = self.port_var.get()
        if not selected:
            self.refresh_ports()
            messagebox.showwarning("Sem porta", "Conecte o Arduino por USB e clique em Atualizar portas.")
            return
        port_name = selected.split(" — ", 1)[0]
        try:
            self.serial_port = serial.Serial(port_name, BAUD_RATE, timeout=0,
                                             write_timeout=0.5)
        except (serial.SerialException, OSError) as error:
            self.connection_var.set(f"Falha ao abrir {port_name}")
            messagebox.showerror(
                "Porta COM indisponível",
                f"Não consegui abrir {port_name}.\n\n{error}\n\n"
                "Feche a Arduino IDE, o Monitor Serial e outros programas que usem a porta. "
                "Depois retire e recoloque o USB e atualize a lista de portas.",
            )
            return

        self.sweeps.clear()
        self.echoes.clear()
        self.serial_buffer.clear()
        self.latest = None
        self.connected_at = time.monotonic()
        self.received_data = False
        self.connection_var.set(f"{port_name} aberta — aguardando dados")
        self.readout_var.set("AGUARDANDO DADOS DO ARDUINO")
        self.connect_button.config(state="disabled")
        self.disconnect_button.config(state="normal")
        self.demo_button.config(state="disabled")
        self.root.after(1800, self.request_visual_mode)

    def request_visual_mode(self) -> None:
        if self.serial_port is None or self.received_data:
            return
        try:
            self.serial_port.write(b"V")
        except (serial.SerialException, OSError) as error:
            self.disconnect(f"Falha ao enviar comando: {error}")
            return
        self.root.after(1800, self.request_visual_mode)

    def poll_serial(self) -> None:
        if self.serial_port is not None:
            try:
                count = min(self.serial_port.in_waiting, 4096)
                if count:
                    self.serial_buffer.extend(self.serial_port.read(count))
                    while b"\n" in self.serial_buffer:
                        raw, _, remaining = self.serial_buffer.partition(b"\n")
                        self.serial_buffer = bytearray(remaining)
                        reading = parse_data_line(raw.decode("ascii", errors="replace"))
                        if reading is not None:
                            self.received_data = True
                            self.accept_reading(reading)
                    if len(self.serial_buffer) > 512:
                        self.serial_buffer.clear()
            except (serial.SerialException, OSError) as error:
                self.disconnect(f"Conexão interrompida: {error}")

            if self.serial_port is not None and not self.received_data:
                if time.monotonic() - self.connected_at > 6:
                    self.readout_var.set(
                        "PORTA ABERTA, SEM DADOS. CARREGUE O ECHOGUARD.INO ATUALIZADO."
                    )
        self.root.after(30, self.poll_serial)

    def disconnect(self, reason: str = "Desconectado") -> None:
        if self.serial_port is not None:
            try:
                self.serial_port.write(b"H")
            except (serial.SerialException, OSError):
                pass
            try:
                self.serial_port.close()
            except (serial.SerialException, OSError):
                pass
            self.serial_port = None
        self.connection_var.set(reason)
        self.connect_button.config(state="normal")
        self.disconnect_button.config(state="disabled")
        self.demo_button.config(state="normal")

    def accept_reading(self, reading: Reading) -> None:
        now = time.monotonic()
        self.latest = reading
        self.latest_at = now
        self.sweeps.append((reading.angle, now))
        self.sweeps = self.sweeps[-300:]
        if reading.distance_cm >= 0:
            self.echoes.append((reading.angle, reading.distance_cm, now))
            self.echoes = self.echoes[-500:]
        state = "DEMONSTRAÇÃO" if self.demo_active else (
            "RASTREANDO" if reading.mode == "TRACK" else "BUSCANDO"
        )
        distance = "SEM ECO" if reading.distance_cm < 0 else f"{reading.distance_cm:.1f} CM"
        self.readout_var.set(f"{state}  ·  {reading.angle}°  ·  {distance}")
        if self.serial_port is not None:
            self.connection_var.set(f"{self.serial_port.port} conectada")

    def toggle_demo(self) -> None:
        if self.demo_active:
            self.stop_demo()
            self.connection_var.set("Desconectado")
            self.readout_var.set("AGUARDANDO DADOS DO ARDUINO")
            return
        self.sweeps.clear()
        self.echoes.clear()
        self.demo_active = True
        self.demo_button.config(text="Parar demo")
        self.connection_var.set("Demonstração")
        self.demo_tick()

    def demo_tick(self) -> None:
        if not self.demo_active:
            return
        moving_target = 75 + 17 * math.sin(time.monotonic() / 2.3)
        near_target = abs(self.demo_angle - moving_target) < 7
        farther_object = 132 < self.demo_angle < 147
        distance = 36.0 if near_target else 83.0 if farther_object else -1.0
        self.accept_reading(Reading(self.demo_angle, distance, "SCAN", -1))
        self.demo_angle += self.demo_direction * 3
        if self.demo_angle >= 165 or self.demo_angle <= 15:
            self.demo_direction *= -1
        self.demo_job = self.root.after(50, self.demo_tick)

    def stop_demo(self) -> None:
        self.demo_active = False
        if self.demo_job is not None:
            self.root.after_cancel(self.demo_job)
            self.demo_job = None
        self.demo_button.config(text="Demonstração")

    def draw(self) -> None:
        canvas = self.canvas
        canvas.delete("all")
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        if width < 100 or height < 100:
            self.root.after(50, self.draw)
            return
        cx, cy = width / 2, height - 15
        radius = min(width * 0.49, height - 35)
        max_range = int(self.scale_var.get().split()[0])

        def point(angle: int, distance: float) -> tuple[float, float]:
            radians = math.radians(angle)
            r = radius * distance / max_range
            return cx + math.cos(radians) * r, cy - math.sin(radians) * r

        for step in range(1, 5):
            r = radius * step / 4
            canvas.create_arc(cx - r, cy - r, cx + r, cy + r, start=0,
                              extent=180, style=tk.ARC, outline=GRID)
            canvas.create_text(cx + 18, cy - r - 5,
                               text=str(round(max_range * step / 4)),
                               fill="#6dbd57", font=("Consolas", 9))
        for angle in range(0, 181, 30):
            x, y = point(angle, max_range)
            canvas.create_line(cx, cy, x, y, fill=GRID)
            if angle not in (0, 180):
                lx, ly = point(angle, max_range * 0.97)
                canvas.create_text(lx, ly - 5, text=f"{angle}°",
                                   fill="#6dbd57", font=("Consolas", 9))

        now = time.monotonic()
        self.sweeps = [(angle, seen) for angle, seen in self.sweeps if now - seen < 0.95]
        self.echoes = [(angle, distance, seen) for angle, distance, seen in self.echoes
                       if now - seen < 5.0]
        for angle, seen in self.sweeps:
            strength = (1 - (now - seen) / 0.95) * 0.55
            x, y = point(angle, max_range)
            canvas.create_line(cx, cy, x, y, fill=faded_color(GREEN, strength))
        for angle, distance, seen in self.echoes:
            if distance > max_range:
                continue
            strength = (1 - (now - seen) / 5.0) * 0.85
            x, y = point(angle, distance)
            color = faded_color(RED, strength)
            canvas.create_line(cx, cy, x, y, fill=color, width=3 if distance <= 50 else 2)
            canvas.create_oval(x - 2, y - 2, x + 2, y + 2, fill=color, outline="")
        if self.latest is not None and now - self.latest_at < 3.0:
            x, y = point(self.latest.angle, max_range)
            canvas.create_line(cx, cy, x, y, fill="#4cff4f", width=3)
        canvas.create_oval(cx - 4, cy - 4, cx + 4, cy + 4,
                           fill="#64ff55", outline="")
        self.root.after(50, self.draw)

    def close(self) -> None:
        self.stop_demo()
        self.disconnect()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    if serial is None:
        root.withdraw()
        messagebox.showerror(
            "pyserial não instalado",
            "Instale a dependência com:\n\npy -3 -m pip install -r desktop\\requirements.txt",
        )
        root.destroy()
        return
    SonarWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()
