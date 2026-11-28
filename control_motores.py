"""NAZCA · Panel de control individual de dos motores (0–100 %).
Requiere el sketch controlDigitalMotorNAZCA1-2.ino (versión por porcentaje).
Windows: py -m pip install pyserial
Ejecutar: py control_motores.py
Cierra el Monitor Serie de Arduino antes de conectar.
"""
import re
import time
import tkinter as tk
from tkinter import ttk, messagebox

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror('Falta una dependencia',
                         'Ejecuta en una terminal:\n\npy -m pip install pyserial\n\nLuego abre este archivo de nuevo.')
    root.destroy()
    raise SystemExit(1)

# Paleta NAZCA
GREEN_DARK = '#003328'
GREEN = '#004f47'
GOLD = '#c9a34e'
SAND = '#b8ab7c'
INK = '#2c2c2c'
PAPER = '#f7faf7'
# Neutros derivados para bordes, pistas y texto secundario
MUTED = '#6a716b'
LINE = '#dde3dd'
TRACK = '#e4e9e4'
SOFT = '#ebefeb'
OFF = '#c9cfc9'

FONT = 'Segoe UI'
STATUS_RE = re.compile(r'M1:(\d{1,3})\|M2:(\d{1,3})')
PING_S = 0.5        # latido hacia Arduino
TIMEOUT_S = 2.0     # sin respuesta -> fallo
THROTTLE_S = 0.12   # envío máximo mientras se arrastra una barra


class Slider(tk.Canvas):
    """Barra 0–100 % dibujada a mano para que siga la paleta."""
    PAD = 16

    def __init__(self, parent, on_change, on_commit):
        super().__init__(parent, height=60, bg=PAPER, highlightthickness=0, bd=0, takefocus=1)
        self.on_change = on_change
        self.on_commit = on_commit
        self.value = 0
        self.enabled = False
        self.dragging = False
        self.focused = False
        self.bind('<Configure>', lambda e: self.draw())
        self.bind('<Button-1>', self.press)
        self.bind('<B1-Motion>', self.drag)
        self.bind('<ButtonRelease-1>', self.release)
        self.bind('<FocusIn>', lambda e: self.set_focus(True))
        self.bind('<FocusOut>', lambda e: self.set_focus(False))
        for key, step in (('<Left>', -1), ('<Right>', 1), ('<Shift-Left>', -10), ('<Shift-Right>', 10)):
            self.bind(key, lambda e, s=step: self.step(s))
        self.bind('<Home>', lambda e: self.step(-100))
        self.bind('<End>', lambda e: self.step(100))

    def set_focus(self, on):
        self.focused = on
        self.draw()

    def from_x(self, x):
        width = max(self.winfo_width() - 2 * self.PAD, 1)
        return max(0, min(100, round((x - self.PAD) / width * 100)))

    def press(self, event):
        if not self.enabled:
            return
        self.focus_set()
        self.dragging = True
        self.move(self.from_x(event.x))

    def drag(self, event):
        if self.enabled and self.dragging:
            self.move(self.from_x(event.x))

    def release(self, event):
        if self.enabled and self.dragging:
            self.dragging = False
            self.on_commit()

    def step(self, delta):
        if self.enabled:
            self.move(max(0, min(100, self.value + delta)))
            self.on_commit()

    def move(self, value):
        if value != self.value:
            self.value = value
            self.draw()
            self.on_change(value)

    def set(self, value):
        self.value = value
        self.draw()

    def set_enabled(self, on):
        self.enabled = on
        self.dragging = False
        self.configure(cursor='hand2' if on else 'arrow')
        self.draw()

    def draw(self):
        self.delete('all')
        width = self.winfo_width()
        if width < 40:
            return
        y, x0, x1 = 20, self.PAD, width - self.PAD
        x = x0 + (x1 - x0) * self.value / 100
        self.create_line(x0, y, x1, y, width=6, fill=TRACK, capstyle='round')
        if self.value > 0:
            self.create_line(x0, y, x, y, width=6, fill=GREEN if self.enabled else OFF, capstyle='round')
        for tick in (0, 25, 50, 75, 100):
            tx = x0 + (x1 - x0) * tick / 100
            self.create_text(tx, 48, text=str(tick), fill=MUTED, font=(FONT, 8))
        if self.focused and self.enabled:
            self.create_oval(x - 15, y - 15, x + 15, y + 15, outline=GREEN_DARK, width=1)
        self.create_oval(x - 11, y - 11, x + 11, y + 11,
                         fill=GOLD if self.enabled else OFF, outline=PAPER, width=3)


class MotorCard:
    def __init__(self, parent, index, title, pin, panel):
        self.index = index
        self.frame = tk.Frame(parent, bg=PAPER, highlightbackground=LINE, highlightcolor=LINE, highlightthickness=1)
        inner = tk.Frame(self.frame, bg=PAPER)
        inner.pack(fill='both', expand=True, padx=20, pady=16)

        top = tk.Frame(inner, bg=PAPER)
        top.pack(fill='x')
        tk.Label(top, text=title, font=(FONT, 9, 'bold'), fg=GREEN, bg=PAPER).pack(side='left')
        tk.Label(top, text=f'PIN {pin}', font=(FONT, 9), fg=MUTED, bg=PAPER).pack(side='right')

        value_row = tk.Frame(inner, bg=PAPER)
        value_row.pack(anchor='w', pady=(4, 0))
        self.value = tk.StringVar(value='—')
        tk.Label(value_row, textvariable=self.value, font=(FONT, 42, 'bold'), fg=INK, bg=PAPER).pack(side='left')
        tk.Label(value_row, text='%', font=(FONT, 18), fg=MUTED, bg=PAPER).pack(side='left', anchor='s', pady=(0, 12))

        state_row = tk.Frame(inner, bg=PAPER)
        state_row.pack(fill='x', pady=(0, 8))
        self.dot = tk.Canvas(state_row, width=10, height=10, bg=PAPER, highlightthickness=0)
        self.dot.pack(side='left', padx=(0, 6))
        self.dot_item = self.dot.create_oval(1, 1, 9, 9, fill=OFF, outline='')
        self.state = tk.StringVar(value='Sin conexión')
        tk.Label(state_row, textvariable=self.state, font=(FONT, 10), fg=MUTED, bg=PAPER).pack(side='left')

        self.slider = Slider(inner, lambda v: panel.on_slider(index, v), lambda: panel.commit(index))
        self.slider.pack(fill='x')

        quick = tk.Frame(inner, bg=PAPER)
        quick.pack(fill='x', pady=(6, 0))
        self.buttons = []
        for v in (0, 25, 50, 75, 100):
            b = tk.Button(quick, text=f'{v}', command=lambda v=v: panel.set_target(index, v),
                          bg=SOFT, fg=INK, activebackground=LINE, activeforeground=INK,
                          disabledforeground=OFF, relief='flat', bd=0, pady=5,
                          font=(FONT, 9, 'bold'), cursor='hand2')
            b.pack(side='left', fill='x', expand=True, padx=2)
            self.buttons.append(b)

    def enable(self, on):
        self.slider.set_enabled(on)
        for b in self.buttons:
            b.configure(state='normal' if on else 'disabled')

    def show(self, connected, target, confirmed, pending):
        if not connected:
            self.value.set('—')
            self.state.set('Sin conexión')
            self.dot.itemconfigure(self.dot_item, fill=OFF)
            return
        self.value.set(str(target))
        if not pending and confirmed == target:
            self.state.set(f'Confirmado por Arduino · {confirmed} %')
            self.dot.itemconfigure(self.dot_item, fill=GREEN)
        else:
            shown = '—' if confirmed is None else f'{confirmed} %'
            self.state.set(f'Aplicando…  Arduino: {shown}')
            self.dot.itemconfigure(self.dot_item, fill=GOLD)


class Panel:
    def __init__(self, root):
        self.root = root
        self.alive = True
        self.link = None
        self.ports = {}
        self.reset_state()

        root.title('NAZCA · Control de motores')
        root.geometry('780x600')
        root.minsize(720, 590)
        root.configure(bg=PAPER)
        root.protocol('WM_DELETE_WINDOW', self.exit)

        style = ttk.Style()
        style.theme_use('clam')
        style.configure('Nazca.TCombobox', padding=7, fieldbackground=PAPER, background=SOFT,
                        foreground=INK, bordercolor=LINE, lightcolor=PAPER, darkcolor=PAPER, arrowcolor=GREEN)
        style.map('Nazca.TCombobox', fieldbackground=[('readonly', PAPER), ('disabled', SOFT)],
                  foreground=[('disabled', MUTED)])

        header = tk.Frame(root, bg=GREEN_DARK)
        header.pack(fill='x')
        head = tk.Frame(header, bg=GREEN_DARK)
        head.pack(fill='x', padx=30, pady=(18, 16))
        tk.Label(head, text='NAZCA  ·  SISTEMA DE POTENCIA', font=(FONT, 9, 'bold'),
                 fg=GOLD, bg=GREEN_DARK).pack(anchor='w')
        tk.Label(head, text='Control de motores', font=(FONT, 20, 'bold'),
                 fg=PAPER, bg=GREEN_DARK).pack(anchor='w', pady=(2, 0))
        tk.Frame(root, bg=GOLD, height=3).pack(fill='x')

        main = tk.Frame(root, bg=PAPER)
        main.pack(fill='both', expand=True, padx=30, pady=18)

        row = tk.Frame(main, bg=PAPER)
        row.pack(fill='x')
        self.combo = ttk.Combobox(row, state='readonly', width=30, style='Nazca.TCombobox')
        self.combo.pack(side='left', fill='x', expand=True)
        self.refresh_button = self.button(row, 'Actualizar', self.refresh, SOFT, INK)
        self.refresh_button.pack(side='left', padx=8)
        self.connect_button = self.button(row, 'Conectar', self.connect, GREEN, PAPER)
        self.connect_button.pack(side='left')

        self.status = tk.StringVar(value='Conecta Arduino por USB para comenzar')
        tk.Label(main, textvariable=self.status, bg=PAPER, fg=MUTED, font=(FONT, 10),
                 wraplength=700, justify='left', anchor='w', height=2).pack(fill='x', pady=(8, 10))

        cards = tk.Frame(main, bg=PAPER)
        cards.pack(fill='x')
        cards.columnconfigure(0, weight=1, uniform='c')
        cards.columnconfigure(1, weight=1, uniform='c')
        self.cards = [MotorCard(cards, 0, 'MOTOR 1', 6, self), MotorCard(cards, 1, 'MOTOR 2', 9, self)]
        self.cards[0].frame.grid(row=0, column=0, sticky='nsew', padx=(0, 8))
        self.cards[1].frame.grid(row=0, column=1, sticky='nsew', padx=(8, 0))

        self.stop_button = self.button(main, '■   APAGAR AMBOS MOTORES', self.stop_all, GREEN_DARK, GOLD)
        self.stop_button.configure(font=(FONT, 11, 'bold'), pady=13, activebackground=GREEN)
        self.stop_button.pack(fill='x', pady=(16, 8))
        tk.Label(main, text='Si el panel deja de comunicarse 1,5 s, Arduino apaga ambos motores por sí solo.',
                 font=(FONT, 9), fg=MUTED, bg=PAPER).pack()

        self.enable(False)
        self.refresh_cards()
        self.refresh()
        root.after(40, self.poll)

    # ---------- utilidades de interfaz ----------
    def button(self, parent, text, command, color, fg):
        return tk.Button(parent, text=text, command=command, bg=color, fg=fg,
                         activebackground=color, activeforeground=fg,
                         relief='flat', bd=0, padx=16, pady=8, cursor='hand2',
                         font=(FONT, 10, 'bold'), disabledforeground=OFF)

    def enable(self, on):
        for card in self.cards:
            card.enable(on)
        self.stop_button.configure(state='normal' if on else 'disabled')

    def refresh_cards(self):
        for i, card in enumerate(self.cards):
            pending = self.dirty[i] or (time.monotonic() - self.sent_at[i] < 1.0 and self.confirmed[i] != self.target[i])
            card.show(self.connected, self.target[i], self.confirmed[i], pending)

    def reset_state(self):
        self.ready_at = 0
        self.connected = False
        self.closing = False
        self.exiting = False
        self.buffer = b''
        self.target = [0, 0]
        self.confirmed = [None, None]
        self.dirty = [False, False]
        self.sent_at = [0.0, 0.0]
        self.next_send = [0.0, 0.0]
        self.last_rx = 0.0
        self.last_ping = 0.0

    # ---------- acciones del usuario ----------
    def refresh(self):
        self.ports = {f'{p.device} — {p.description}': p.device for p in list_ports.comports()}
        self.combo['values'] = list(self.ports)
        if self.ports:
            self.combo.current(0)
        else:
            self.combo.set('')
            self.status.set('No se detectan puertos. Conecta el cable USB y pulsa Actualizar.')

    def connect(self):
        if self.link:
            self.disconnect()
            return
        port = self.ports.get(self.combo.get())
        if not port:
            self.status.set('Selecciona el puerto de tu Arduino.')
            return
        try:
            self.link = serial.Serial(port, 9600, timeout=0, write_timeout=0.3)
        except (serial.SerialException, OSError) as exc:
            messagebox.showerror('No se pudo conectar', f'Cierra el Monitor Serie y verifica el puerto.\n\n{exc}')
            return
        self.reset_state()
        self.ready_at = time.monotonic() + 2.5   # Arduino se reinicia al abrir el puerto
        self.status.set('Conectando… esperando a que Arduino inicie.')
        self.combo.configure(state='disabled')
        self.refresh_button.configure(state='disabled')
        self.connect_button.configure(text='Desconectar', state='disabled')

    def on_slider(self, i, value):
        self.target[i] = value
        self.dirty[i] = True
        self.refresh_cards()

    def commit(self, i):
        self.next_send[i] = 0.0   # envía el valor final sin esperar

    def set_target(self, i, value):
        if not self.connected or self.closing:
            return
        self.target[i] = value
        self.cards[i].slider.set(value)
        self.dirty[i] = True
        self.next_send[i] = 0.0
        self.refresh_cards()

    def stop_all(self):
        if not self.link or not self.connected:
            return
        now = time.monotonic()
        self.target = [0, 0]
        self.dirty = [False, False]
        self.sent_at = [now, now]
        for card in self.cards:
            card.slider.set(0)
        try:
            self.write('S')
        except (serial.SerialException, OSError) as exc:
            self.fail(str(exc))
            return
        self.refresh_cards()

    def disconnect(self):
        if not self.connected:
            self.release()
            return
        self.closing = True
        self.enable(False)
        self.connect_button.configure(state='disabled')
        self.status.set('Apagando ambos motores antes de desconectar…')
        self.stop_all()

    def exit(self):
        if self.link and self.connected:
            self.exiting = True
            self.disconnect()
        else:
            self.release()
            self.alive = False
            self.root.destroy()

    # ---------- comunicación ----------
    def write(self, command):
        self.link.write(f'{command}\n'.encode('ascii'))

    def poll(self):
        if self.link:
            try:
                self.read_lines()
                if self.link:
                    self.tick()
            except (serial.SerialException, OSError) as exc:
                self.fail(str(exc))
        if self.alive:
            self.root.after(40, self.poll)

    def read_lines(self):
        self.buffer += self.link.read(self.link.in_waiting)
        if len(self.buffer) > 4096:
            self.buffer = self.buffer[-512:]
        while b'\n' in self.buffer:
            raw, self.buffer = self.buffer.split(b'\n', 1)
            text = raw.decode('ascii', errors='replace').strip()
            match = STATUS_RE.fullmatch(text)
            if match:
                self.on_status(int(match[1]), int(match[2]))
                if not self.link:
                    return
            elif text.startswith('Apagado automatico'):
                self.status.set('Arduino apagó los motores: dejó de recibir el latido del panel.')

    def on_status(self, m1, m2):
        now = time.monotonic()
        self.last_rx = now
        self.confirmed = [m1, m2]
        if self.closing:
            if m1 == 0 and m2 == 0:
                exiting = self.exiting
                self.release()
                self.status.set('Desconectado · ambos motores confirmados en 0 %')
                if exiting:
                    self.alive = False
                    self.root.destroy()
            return
        if not self.connected:
            self.connected = True
            self.target = [m1, m2]
            for card, v in zip(self.cards, self.target):
                card.slider.set(v)
            self.enable(True)
            self.status.set('Conectado · Arduino responde. Mueve cada barra para controlar su motor.')
        # Arduino manda: si su valor difiere y no hay un cambio en curso, la barra se ajusta a él.
        for i in range(2):
            if not self.dirty[i] and now - self.sent_at[i] > 1.0 and self.target[i] != self.confirmed[i]:
                self.target[i] = self.confirmed[i]
                if not self.cards[i].slider.dragging:
                    self.cards[i].slider.set(self.target[i])
        self.refresh_cards()

    def tick(self):
        now = time.monotonic()
        if self.ready_at:
            if now < self.ready_at:
                return
            self.ready_at = 0
            self.last_rx = self.last_ping = now
            self.sent_at = [now, now]
            self.write('S')
            self.connect_button.configure(state='normal')
            self.status.set('Verificando que Arduino tenga el código por porcentaje…')
            return
        if not self.closing:
            for i in range(2):
                if self.dirty[i] and now >= self.next_send[i]:
                    self.write(f'{"AB"[i]}{self.target[i]}')
                    self.dirty[i] = False
                    self.sent_at[i] = now
                    self.next_send[i] = now + THROTTLE_S
        if now - self.last_ping >= PING_S:
            self.write('P')
            self.last_ping = now
        if now - self.last_rx > TIMEOUT_S:
            self.fail('Arduino dejó de responder.' if self.connected else
                      'Arduino no respondió. Verifica que tenga cargado el nuevo código (control por porcentaje).')

    def release(self):
        if self.link:
            try:
                self.link.close()
            except OSError:
                pass
        self.link = None
        self.reset_state()
        self.enable(False)
        for card in self.cards:
            card.slider.set(0)
        self.refresh_cards()
        self.status.set('Desconectado')
        self.combo.configure(state='readonly')
        self.refresh_button.configure(state='normal')
        self.connect_button.configure(text='Conectar', state='normal')

    def fail(self, reason):
        self.release()
        self.status.set('Conexión perdida o sin respuesta · estado de los motores desconocido')
        messagebox.showerror('No se pudo confirmar el control',
                             f'{reason}\n\nCon el nuevo código, Arduino apaga ambos motores a los 1,5 s de perder '
                             'el latido del panel. Si aun así siguen girando, corta su alimentación.')


if __name__ == '__main__':
    window = tk.Tk()
    Panel(window)
    window.mainloop()
