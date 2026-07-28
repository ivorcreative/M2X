import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, simpledialog, filedialog
import threading
import time
import mido
import vgamepad as vg
import os
import sys
import webbrowser
import json
import winreg

from pynput.keyboard import Key, Controller as KeyboardController
from pynput.mouse import Controller as MouseController, Button as MouseButton
import pystray
from PIL import Image, ImageDraw

# --- Try importing the brightness control library ---
try:
    import screen_brightness_control as sbc
except ImportError:
    sbc = None

def get_base_path():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

def get_resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

XBOX_BUTTONS = {
    "A": vg.XUSB_BUTTON.XUSB_GAMEPAD_A, "B": vg.XUSB_BUTTON.XUSB_GAMEPAD_B,
    "X": vg.XUSB_BUTTON.XUSB_GAMEPAD_X, "Y": vg.XUSB_BUTTON.XUSB_GAMEPAD_Y,
    "DPAD_UP": vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_UP, "DPAD_DOWN": vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_DOWN,
    "DPAD_LEFT": vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_LEFT, "DPAD_RIGHT": vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_RIGHT,
    "START": vg.XUSB_BUTTON.XUSB_GAMEPAD_START, "BACK": vg.XUSB_BUTTON.XUSB_GAMEPAD_BACK,
    "GUIDE": vg.XUSB_BUTTON.XUSB_GAMEPAD_GUIDE,
    "LEFT_SHOULDER": vg.XUSB_BUTTON.XUSB_GAMEPAD_LEFT_SHOULDER, "RIGHT_SHOULDER": vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_SHOULDER,
    "LEFT_THUMB": vg.XUSB_BUTTON.XUSB_GAMEPAD_LEFT_THUMB, "RIGHT_THUMB": vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_THUMB,
    "L1": vg.XUSB_BUTTON.XUSB_GAMEPAD_LEFT_SHOULDER, "R1": vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_SHOULDER,
    "L3": vg.XUSB_BUTTON.XUSB_GAMEPAD_LEFT_THUMB, "R3": vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_THUMB
}

ANALOG_ACTIONS = [
    "LEFT_TRIGGER", "RIGHT_TRIGGER", "L2", "R2",
    "LEFT_JOYSTICK_UP", "LEFT_JOYSTICK_DOWN", "LEFT_JOYSTICK_LEFT", "LEFT_JOYSTICK_RIGHT",
    "RIGHT_JOYSTICK_UP", "RIGHT_JOYSTICK_DOWN", "RIGHT_JOYSTICK_LEFT", "RIGHT_JOYSTICK_RIGHT",
    "LEFT_JOYSTICK_X", "LEFT_JOYSTICK_Y", "RIGHT_JOYSTICK_X", "RIGHT_JOYSTICK_Y"
]

KEYBOARD_SPECIALS = {
    # Standard Controls
    "space": Key.space, "enter": Key.enter, "tab": Key.tab, "esc": Key.esc, "backspace": Key.backspace,
    "up": Key.up, "down": Key.down, "left": Key.left, "right": Key.right, 
    "f1": Key.f1, "f2": Key.f2, "f3": Key.f3, "f4": Key.f4,
    "f5": Key.f5, "f6": Key.f6, "f7": Key.f7, "f8": Key.f8, 
    "f9": Key.f9, "f10": Key.f10, "f11": Key.f11, "f12": Key.f12,
    "pageup": Key.page_up, "pagedown": Key.page_down, "printscreen": Key.print_screen, 
    "home": Key.home, "end": Key.end, "insert": Key.insert, "delete": Key.delete,
    "capslock": Key.caps_lock, "scrolllock": Key.scroll_lock, "pause": Key.pause, "menu": Key.menu,
    
    # Modifiers
    "shift": Key.shift, "shift_l": Key.shift_l, "shift_r": Key.shift_r, 
    "ctrl": Key.ctrl, "ctrl_l": Key.ctrl_l, "ctrl_r": Key.ctrl_r, 
    "alt": Key.alt, "alt_l": Key.alt_l, "alt_r": Key.alt_r, 
    "win": Key.cmd, "windows": Key.cmd, "win_l": Key.cmd_l, "win_r": Key.cmd_r,
    
    # Symbols
    "minus": "-", "dash": "-", "equal": "=", "equals": "=", "plus": "+",
    "bracketleft": "[", "leftbracket": "[", "bracketright": "]", "rightbracket": "]",
    "backslash": "\\", "semicolon": ";", "quote": "'", "apostrophe": "'",
    "comma": ",", "period": ".", "dot": ".", "slash": "/", "forwardslash": "/",
    "grave": "`", "backtick": "`", "tilde": "~"
}

MOUSE_BTNS = {
    "MOUSE_LEFT": MouseButton.left, 
    "MOUSE_RIGHT": MouseButton.right, 
    "MOUSE_MIDDLE": MouseButton.middle
}
MOUSE_AXES = ["MOUSE_X", "MOUSE_Y", "MOUSE_SCROLL"]
MOUSE_DIRS = ["MOUSE_UP", "MOUSE_DOWN", "MOUSE_LEFT", "MOUSE_RIGHT", "MOUSE_SCROLL_UP", "MOUSE_SCROLL_DOWN"]

SYS_ACTIONS_DIGITAL = [
    "SYS_VOL_UP", "SYS_VOL_DOWN", "SYS_VOL_MUTE",
    "SYS_MEDIA_PLAY", "SYS_MEDIA_NEXT", "SYS_MEDIA_PREV",
    "SYS_BRIGHT_UP", "SYS_BRIGHT_DOWN"
]

SYS_ACTIONS_ANALOG = ["SYS_BRIGHT_SET"]
DIAL_ACTIONS = ["SYS_VOL_DIAL", "MOUSE_SCROLL_DIAL", "SYS_BRIGHT_DIAL"]


class MidiMapperApp:
    def __init__(self, root):
        self.root = root
        self.root.title("MIDI to X")
        self.root.geometry("480x660")  
        self.root.minsize(450, 660) 
        
        icon_path = get_resource_path("M2X.ico")
        if os.path.exists(icon_path):
            self.root.iconbitmap(icon_path)
            
        self.settings_file = os.path.join(get_base_path(), "settings.json")
        self.settings = self.load_settings()

        self.is_running = False
        self.midi_thread = None
        self.selected_port = None
        self.tray_icon = None
        
        self.tester_win = None  
        self.editor_win = None  
        
        try:
            self.gamepad = vg.VX360Gamepad()
        except Exception:
            response = messagebox.askyesno(
                "Missing Driver Detected",
                "The ViGEmBus driver is required to emulate an Xbox controller, but it was not found.\n\n"
                "Would you like to open the GitHub page to download and install the driver now?"
            )
            if response:
                webbrowser.open("https://github.com/nefarius/ViGEmBus/releases/latest")
            self.root.destroy()
            sys.exit()
        
        self.kb = KeyboardController()
        self.mouse = MouseController()
        
        self.active_mapping = {}  
        self.deadzone = 0.0
        self.mouse_speed = 15.0
        self.mouse_scroll_speed = 2.0
        
        self.axis_state = {"LX": 0.0, "LY": 0.0, "RX": 0.0, "RY": 0.0}
        self.mouse_state = {"X": 0.0, "Y": 0.0, "SCROLL": 0.0}
        self.mouse_remainders = {"X": 0.0, "Y": 0.0, "SCROLL": 0.0}
        
        self.btn_state_visual = {} 
        self.pressed_keys = set() 
        self.active_runs = set()  
        self.active_turbos = {}  
        self.last_cc_values = {} 
        
        self.root.bind("<Unmap>", self.on_minimize)
        
        # --- GUI Elements ---
        main_frame = tk.Frame(root, padx=20, pady=15)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        tk.Label(main_frame, text="Select MIDI Device:", anchor="w").pack(fill=tk.X)
        device_frame = tk.Frame(main_frame)
        device_frame.pack(fill=tk.X, pady=(2, 10))
        
        self.device_var = tk.StringVar(value=self.settings.get("last_device", ""))
        self.device_dropdown = ttk.Combobox(device_frame, textvariable=self.device_var, state="readonly")
        self.device_dropdown.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.refresh_dev_btn = tk.Button(device_frame, text="Refresh", command=self.refresh_devices, width=10)
        self.refresh_dev_btn.pack(side=tk.RIGHT, padx=(10, 0))
        
        tk.Label(main_frame, text="Select Mapping Profile (.m2x):", anchor="w").pack(fill=tk.X)
        config_frame = tk.Frame(main_frame)
        config_frame.pack(fill=tk.X, pady=(2, 10))
        
        list_frame = tk.Frame(config_frame)
        list_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.config_listbox = tk.Listbox(list_frame, height=4, exportselection=False)
        self.config_listbox.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        scrollbar = tk.Scrollbar(list_frame, orient="vertical")
        scrollbar.config(command=self.config_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.config_listbox.config(yscrollcommand=scrollbar.set)
        
        btn_frame = tk.Frame(config_frame)
        btn_frame.pack(side=tk.RIGHT, padx=(10, 0))
        
        self.refresh_cfg_btn = tk.Button(btn_frame, text="Refresh", width=10, command=self.refresh_configs)
        self.refresh_cfg_btn.pack(pady=(0, 5))
        
        self.edit_cfg_btn = tk.Button(btn_frame, text="Edit", width=10, command=self.open_editor)
        self.edit_cfg_btn.pack()

        # --- Settings Checkboxes ---
        chk_frame = tk.Frame(main_frame)
        chk_frame.pack(fill=tk.X, pady=5)
        
        self.tray_var = tk.BooleanVar(value=self.settings.get("minimize_to_tray", True))
        tk.Checkbutton(chk_frame, text="Minimize to Tray", variable=self.tray_var, command=self.save_settings).pack(side=tk.LEFT, padx=(0, 10))
        
        self.autolisten_var = tk.BooleanVar(value=self.settings.get("auto_listen", False))
        tk.Checkbutton(chk_frame, text="Auto-Listen on Launch", variable=self.autolisten_var, command=self.save_settings).pack(side=tk.LEFT, padx=(0, 10))
        
        self.autostart_var = tk.BooleanVar(value=self.check_autostart_registry())
        tk.Checkbutton(chk_frame, text="Launch with Windows", variable=self.autostart_var, command=self.toggle_autostart_registry).pack(side=tk.LEFT)

        # --- Controls ---
        control_frame = tk.Frame(main_frame)
        control_frame.pack(pady=10)
        
        self.tester_btn = tk.Button(control_frame, text="Gamepad Tester", command=self.open_tester, width=15)
        self.tester_btn.pack(side=tk.LEFT, padx=10)
        
        self.toggle_btn = tk.Button(control_frame, text="Start Listening", command=self.toggle_listening, width=15, font=("Arial", 10, "bold"), fg="white", bg="#2563EB")
        self.toggle_btn.pack(side=tk.LEFT, padx=10)

        self.status_label = tk.Label(main_frame, text="Status: Stopped", fg="red", font=("Arial", 11, "bold"))
        self.status_label.pack(pady=(0, 5))

        self.log_text = scrolledtext.ScrolledText(main_frame, height=7, bg="black", fg="lime green", font=("Consolas", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.insert(tk.END, "System ready.\n")
        self.log_text.configure(state="disabled") 

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        self.refresh_devices()
        self.refresh_configs()
        
        if self.autolisten_var.get() and self.device_var.get():
            self.root.after(500, self.start_listening)

    # --- Syntax Validation for Editor ---
    def validate_config(self, text):
        errors = []
        lines = text.split('\n')
        for i, line in enumerate(lines, start=1):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
                
            if line.startswith("DEADZONE") or line.startswith("MOUSE_SPEED") or line.startswith("MOUSE_SCROLL_SPEED"):
                if '=' not in line:
                    errors.append(f"Line {i}: Missing '=' -> {line}")
                    continue
                try:
                    float(line.split('=', 1)[1].strip())
                except ValueError:
                    errors.append(f"Line {i}: Value must be a number -> {line}")
                continue
                
            if '=' in line:
                parts = line.split('=', 1)
                input_id = parts[0].strip()
                if not input_id:
                    errors.append(f"Line {i}: Missing input ID -> {line}")
                    continue
                    
                actions = [a.strip() for a in parts[1].split('+')]
                if not any(actions):
                    errors.append(f"Line {i}: Missing output action -> {line}")
                    continue
                    
                for a in actions:
                    base_a = a
                    if a.startswith("TURBO:"):
                        t_parts = a.split(":", 2)
                        if len(t_parts) != 3:
                            errors.append(f"Line {i}: Invalid TURBO format -> '{a}'")
                            continue
                        try:
                            float(t_parts[1])
                        except ValueError:
                            errors.append(f"Line {i}: TURBO KPS must be a number -> '{a}'")
                            continue
                        base_a = t_parts[2]
                        
                    is_valid = (
                        base_a in XBOX_BUTTONS or 
                        base_a in ANALOG_ACTIONS or 
                        base_a.startswith("KEY_") or 
                        base_a.startswith("RUN_") or
                        base_a in MOUSE_BTNS or
                        base_a in MOUSE_AXES or
                        base_a in MOUSE_DIRS or
                        base_a in SYS_ACTIONS_DIGITAL or
                        base_a in SYS_ACTIONS_ANALOG or
                        base_a in DIAL_ACTIONS
                    )
                    if not is_valid:
                        errors.append(f"Line {i}: Unknown output action '{base_a}' -> {line}")
            else:
                errors.append(f"Line {i}: Invalid format (missing '=') -> {line}")
                
        return errors

    # --- Settings & AutoStart ---
    def load_settings(self):
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, 'r') as f: return json.load(f)
            except: pass
        return {}

    def save_settings(self):
        self.settings["minimize_to_tray"] = self.tray_var.get()
        self.settings["auto_listen"] = self.autolisten_var.get()
        self.settings["last_device"] = self.device_var.get()
        try:
            selection = self.config_listbox.curselection()
            if selection: self.settings["last_profile"] = self.config_listbox.get(selection[0])
        except: pass
        with open(self.settings_file, 'w') as f:
            json.dump(self.settings, f)

    def check_autostart_registry(self):
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_READ)
            winreg.QueryValueEx(key, "M2X")
            winreg.CloseKey(key)
            return True
        except:
            return False

    def toggle_autostart_registry(self):
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE)
            if self.autostart_var.get():
                winreg.SetValueEx(key, "M2X", 0, winreg.REG_SZ, sys.argv[0])
            else:
                winreg.DeleteValue(key, "M2X")
            winreg.CloseKey(key)
        except Exception as e:
            messagebox.showerror("Registry Error", f"Could not change startup settings.\n{e}")

    # --- Gamepad Tester ---
    def open_tester(self):
        if self.tester_win and self.tester_win.winfo_exists():
            self.tester_win.destroy()
            self.tester_win = None
            self.tester_btn.config(text="Gamepad Tester")
            return

        self.tester_win = tk.Toplevel(self.root)
        
        icon_path = get_resource_path("M2X.ico")
        if os.path.exists(icon_path):
            self.tester_win.iconbitmap(icon_path)
            
        self.tester_win.title("Gamepad Tester")
        self.tester_win.geometry("400x300")
        self.tester_btn.config(text="Close Tester")
        
        def on_tester_close():
            if self.tester_win:
                self.tester_win.destroy()
                self.tester_win = None
                self.tester_btn.config(text="Gamepad Tester")
                
        self.tester_win.protocol("WM_DELETE_WINDOW", on_tester_close)
        
        canvas = tk.Canvas(self.tester_win, width=400, height=300, bg="#2C2F33")
        canvas.pack(fill=tk.BOTH, expand=True)
        
        def draw_state():
            if not self.tester_win or not self.tester_win.winfo_exists():
                return
                
            canvas.delete("all")
            l2_val = self.btn_state_visual.get("L2", 0.0)
            r2_val = self.btn_state_visual.get("R2", 0.0)
            canvas.create_rectangle(50, 50, 80, 50 - (l2_val * 40), fill="cyan")
            canvas.create_rectangle(320, 50, 350, 50 - (r2_val * 40), fill="cyan")
            canvas.create_text(65, 60, text="L2", fill="white")
            canvas.create_text(335, 60, text="R2", fill="white")
            
            canvas.create_rectangle(50, 70, 100, 90, fill="lime" if self.btn_state_visual.get("L1") else "gray")
            canvas.create_rectangle(300, 70, 350, 90, fill="lime" if self.btn_state_visual.get("R1") else "gray")
            
            lx, ly = self.axis_state["LX"], self.axis_state["LY"]
            canvas.create_oval(70, 120, 130, 180, outline="gray", width=2)
            cx, cy = 100 + (lx * 20), 150 - (ly * 20)
            canvas.create_oval(cx-10, cy-10, cx+10, cy+10, fill="lime" if self.btn_state_visual.get("L3") else "white")
            
            dx, dy = 170, 200
            canvas.create_rectangle(dx-10, dy-30, dx+10, dy-10, fill="lime" if self.btn_state_visual.get("UP") else "gray")
            canvas.create_rectangle(dx-10, dy+10, dx+10, dy+30, fill="lime" if self.btn_state_visual.get("DOWN") else "gray")
            canvas.create_rectangle(dx-30, dy-10, dx-10, dy+10, fill="lime" if self.btn_state_visual.get("LEFT") else "gray")
            canvas.create_rectangle(dx+10, dy-10, dx+30, dy+10, fill="lime" if self.btn_state_visual.get("RIGHT") else "gray")
            
            rx, ry = self.axis_state["RX"], self.axis_state["RY"]
            canvas.create_oval(220, 180, 280, 240, outline="gray", width=2)
            cx, cy = 250 + (rx * 20), 210 - (ry * 20)
            canvas.create_oval(cx-10, cy-10, cx+10, cy+10, fill="lime" if self.btn_state_visual.get("R3") else "white")
            
            bx, by = 300, 150
            canvas.create_oval(bx-15, by-40, bx+15, by-10, fill="yellow" if self.btn_state_visual.get("Y") else "gray") 
            canvas.create_oval(bx-15, by+10, bx+15, by+40, fill="green" if self.btn_state_visual.get("A") else "gray")  
            canvas.create_oval(bx-40, by-15, bx-10, by+15, fill="blue" if self.btn_state_visual.get("X") else "gray")   
            canvas.create_oval(bx+10, by-15, bx+40, by+15, fill="red" if self.btn_state_visual.get("B") else "gray")    
            
            self.tester_win.after(50, draw_state)

        draw_state()

    # --- System Tray Functions ---
    def on_minimize(self, event):
        if event.widget == self.root and self.root.state() == 'iconic':
            if self.tray_var.get():
                self.hide_to_tray()

    def hide_to_tray(self):
        self.root.withdraw() 
        menu = pystray.Menu(
            pystray.MenuItem('Restore M2X', self.restore_from_tray, default=True),
            pystray.MenuItem('Quit', self.quit_from_tray)
        )
        icon_path = get_resource_path("M2X.ico")
        if os.path.exists(icon_path):
            image = Image.open(icon_path)
        else:
            image = Image.new('RGBA', (64, 64), color=(37, 99, 235, 255))
            draw = ImageDraw.Draw(image)
            draw.text((12, 24), "M2X", fill="white")
            
        self.tray_icon = pystray.Icon("M2X", image, f"M2X - {'Running' if self.is_running else 'Idle'}", menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def restore_from_tray(self, icon, item):
        self.tray_icon.stop()
        self.root.after(0, self._restore_window)
        
    def _restore_window(self):
        self.root.deiconify()
        self.root.state('normal')

    def quit_from_tray(self, icon, item):
        self.tray_icon.stop()
        self.is_running = False
        self.root.after(0, self.root.destroy)

    # --- Config & Editor ---
    def open_editor(self):
        if self.editor_win and self.editor_win.winfo_exists():
            self.editor_win.lift()  
            return
            
        selection = self.config_listbox.curselection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a mapping profile first.")
            return

        filename = self.config_listbox.get(selection[0])
        base_path = get_base_path()

        if filename == "< Create New Preset >":
            new_name = simpledialog.askstring("New Preset", "Enter a name for your new preset:")
            if not new_name: return 
            if not new_name.endswith('.m2x'): new_name += '.m2x'
            filepath = os.path.join(base_path, new_name)
            if not os.path.exists(filepath): self.create_default_config(filepath)
            self.refresh_configs()
            filename = new_name
        else:
            filepath = os.path.join(base_path, filename)

        self.editor_win = tk.Toplevel(self.root)
        icon_path = get_resource_path("M2X.ico")
        if os.path.exists(icon_path): self.editor_win.iconbitmap(icon_path)
        self.editor_win.title(f"Editing: {filename}")
        self.editor_win.geometry("550x620")

        file_state = {"path": filepath, "name": filename}

        menubar = tk.Menu(self.editor_win)
        self.editor_win.config(menu=menubar)

        text_area = scrolledtext.ScrolledText(self.editor_win, wrap=tk.WORD, font=("Consolas", 10), undo=True)

        def save_file(event=None):
            text_content = text_area.get(1.0, tk.END).strip()
            
            errors = self.validate_config(text_content)
            if errors:
                msg = "The following errors were found in your configuration:\n\n"
                msg += "\n".join(errors[:10])
                if len(errors) > 10:
                    msg += f"\n...and {len(errors)-10} more."
                msg += "\n\nDo you want to save anyway?"
                
                if not messagebox.askyesno("Syntax Errors Detected", msg):
                    return "break"
                    
            try:
                with open(file_state["path"], 'w') as f: f.write(text_content + "\n")
                messagebox.showinfo("Success", f"Saved {file_state['name']}")
                self.refresh_configs()
            except Exception as e:
                messagebox.showerror("Error", f"Could not save file:\n{e}")
            return "break"

        def save_as_file():
            text_content = text_area.get(1.0, tk.END).strip()
            
            errors = self.validate_config(text_content)
            if errors:
                msg = "The following errors were found in your configuration:\n\n"
                msg += "\n".join(errors[:10])
                if len(errors) > 10:
                    msg += f"\n...and {len(errors)-10} more."
                msg += "\n\nDo you want to save anyway?"
                
                if not messagebox.askyesno("Syntax Errors Detected", msg):
                    return
                    
            new_path = filedialog.asksaveasfilename(
                initialdir=base_path,
                defaultextension=".m2x",
                filetypes=[("M2X Profiles", "*.m2x"), ("All Files", "*.*")],
                title="Save As"
            )
            if new_path:
                try:
                    with open(new_path, 'w') as f: f.write(text_content + "\n")
                    file_state["path"] = new_path
                    file_state["name"] = os.path.basename(new_path)
                    self.editor_win.title(f"Editing: {file_state['name']}")
                    messagebox.showinfo("Success", f"Saved as {file_state['name']}")
                    self.refresh_configs()
                except Exception as e:
                    messagebox.showerror("Error", f"Could not save file:\n{e}")

        def exit_editor():
            self.editor_win.destroy()
            self.editor_win = None
            
        self.editor_win.protocol("WM_DELETE_WINDOW", exit_editor)
            
        def save_and_close():
            save_file()
            exit_editor()

        def do_undo(event=None): text_area.event_generate("<<Undo>>")
        def do_redo(event=None): text_area.event_generate("<<Redo>>")
        def do_copy(event=None): text_area.event_generate("<<Copy>>")
        def do_cut(event=None): text_area.event_generate("<<Cut>>")
        def do_paste(event=None): text_area.event_generate("<<Paste>>")

        def midi_learn():
            port_name = self.device_var.get()
            if not port_name:
                messagebox.showerror("Error", "Select a MIDI device in the main window first.")
                return
            if self.is_running:
                messagebox.showerror("Error", "Please stop listening in the main window before using MIDI Learn.")
                return
                
            learn_btn.config(text="Waiting for MIDI input...", bg="yellow", state=tk.DISABLED)
            
            def listen_for_one():
                try:
                    with mido.open_input(port_name) as port:
                        for msg in port:
                            ch = msg.channel + 1 if hasattr(msg, 'channel') else 1
                            if msg.type in ['note_on', 'note_off']:
                                code = f"CH{ch}_{msg.note}"
                                break
                            elif msg.type == 'control_change':
                                code = f"CH{ch}_CC{msg.control}"
                                break
                            elif msg.type == 'pitchwheel':
                                code = f"CH{ch}_PITCHWHEEL"
                                break
                    
                    def append_text():
                        text_area.insert(tk.INSERT, code + " = ")
                        learn_btn.config(text="🟢 MIDI Learn (Click & Press Key)", bg="SystemButtonFace", state=tk.NORMAL)
                        self.editor_win.lift()
                    self.editor_win.after(0, append_text)
                except Exception as e:
                    print(e)
                    self.editor_win.after(0, lambda: learn_btn.config(text="Error. Try again.", state=tk.NORMAL))

            threading.Thread(target=listen_for_one, daemon=True).start()

        def open_help():
            help_path = os.path.join(base_path, "M2X_Manual.txt")
            manual_text = """==================================================
        M2X (MIDI to X) - OFFICIAL USER MANUAL
==================================================
M2X translates MIDI hardware signals into virtual Xbox 
controllers, keyboard strokes, mouse movements, and 
system commands.

--- 1. HOW TO MAP ---
Profiles are text files. The format is always:
[INPUT MIDI] = [OUTPUT ACTION]
Example: 36 = A
Example: CH10_CC22 = LEFT_TRIGGER

--- 2. OUTPUT ACTIONS ---
[XBOX CONTROLLER]
Digital: A, B, X, Y, DPAD_UP, DPAD_DOWN, DPAD_LEFT, DPAD_RIGHT
         START, BACK, GUIDE, L1, R1, L3, R3
Analog:  LEFT_TRIGGER (L2), RIGHT_TRIGGER (R2)
         LEFT_JOYSTICK_X, LEFT_JOYSTICK_Y
         RIGHT_JOYSTICK_X, RIGHT_JOYSTICK_Y

[KEYBOARD]
Prefix with 'KEY_' (e.g., KEY_w, KEY_1, KEY_a)
Modifiers: KEY_shift (or _l/_r), KEY_ctrl (or _l/_r), 
           KEY_alt (or _l/_r), KEY_win (or _l/_r)
Special: KEY_space, KEY_enter, KEY_tab, KEY_esc, KEY_backspace, 
         KEY_insert, KEY_delete, KEY_home, KEY_end, KEY_pageup, 
         KEY_pagedown, KEY_up, KEY_down, KEY_left, KEY_right, 
         KEY_printscreen, KEY_scrolllock, KEY_pause, KEY_menu, 
         KEY_capslock, KEY_f1 to KEY_f12
Symbols: KEY_minus, KEY_plus, KEY_equal, KEY_bracketleft, 
         KEY_bracketright, KEY_backslash, KEY_semicolon, 
         KEY_quote, KEY_comma, KEY_period, KEY_slash, 
         KEY_tilde, KEY_backtick

[MOUSE]
Buttons: MOUSE_LEFT, MOUSE_RIGHT, MOUSE_MIDDLE
Analog Axes: MOUSE_X, MOUSE_Y, MOUSE_SCROLL
Digital Taps: MOUSE_UP, MOUSE_DOWN, MOUSE_LEFT, MOUSE_RIGHT
              MOUSE_SCROLL_UP, MOUSE_SCROLL_DOWN
Rotary Dial: MOUSE_SCROLL_DIAL (Spin knob to scroll page)

[SYSTEM]
Volume: SYS_VOL_UP, SYS_VOL_DOWN, SYS_VOL_MUTE
Vol Dial: SYS_VOL_DIAL (Spin knob to turn volume up/down)
Media:  SYS_MEDIA_PLAY, SYS_MEDIA_NEXT, SYS_MEDIA_PREV
Screen: SYS_BRIGHT_UP, SYS_BRIGHT_DOWN, SYS_BRIGHT_SET

--- 3. ADVANCED FEATURES ---
[MACROS]
Map multiple actions simultaneously using '+' 
Example: 36 = A + X + RIGHT_TRIGGER

[TURBO (RAPID FIRE)]
Add rapid-fire to any key with TURBO:keys_per_second:ACTION
Example: 37 = TURBO:15:A  (Presses 'A' 15 times a second)

[LAUNCH APP]
Launch an external application using the RUN_ prefix.
Quotes are NOT needed around paths with spaces.
Example: 38 = RUN_C:\\Games\\Cool Game\\game.exe

--- 4. SETTINGS ---
You can define global settings at the top of your profile:
DEADZONE = 0.05          (Stops joystick drift)
MOUSE_SPEED = 15.0       (Cursor tracking speed)
MOUSE_SCROLL_SPEED = 2.0 (Scroll wheel sensitivity)
"""
            try:
                with open(help_path, "w", encoding="utf-8") as f:
                    f.write(manual_text)
                os.startfile(help_path)
            except Exception as e:
                messagebox.showerror("Error", f"Could not open help file:\n{e}")
                
        def show_about():
            messagebox.showinfo("About MIDI to X", "MIDI to X\nDeveloped by IvorCreative\nivor@ivorcreative.com\n\nTranslates MIDI hardware signals into virtual Xbox controllers, keyboard inputs, mouse movements, and system commands.")

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Save", command=save_file, accelerator="Ctrl+S")
        file_menu.add_command(label="Save As...", command=save_as_file)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=exit_editor)
        menubar.add_cascade(label="File", menu=file_menu)

        edit_menu = tk.Menu(menubar, tearoff=0)
        edit_menu.add_command(label="Undo", command=do_undo, accelerator="Ctrl+Z")
        edit_menu.add_command(label="Redo", command=do_redo, accelerator="Ctrl+Y")
        edit_menu.add_separator()
        edit_menu.add_command(label="Copy", command=do_copy, accelerator="Ctrl+C")
        edit_menu.add_command(label="Cut", command=do_cut, accelerator="Ctrl+X")
        edit_menu.add_command(label="Paste", command=do_paste, accelerator="Ctrl+V")
        edit_menu.add_separator()
        edit_menu.add_command(label="Midi Learn", command=midi_learn)
        menubar.add_cascade(label="Edit", menu=edit_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Help File", command=open_help)
        help_menu.add_command(label="About", command=show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

        self.editor_win.bind("<Control-s>", save_file)
        self.editor_win.bind("<Control-S>", save_file) 

        top_bar = tk.Frame(self.editor_win)
        top_bar.pack(fill=tk.X, padx=10, pady=5)
        
        learn_btn = tk.Button(top_bar, text="🟢 MIDI Learn (Click & Press Key)", font=("Arial", 9, "bold"), command=midi_learn)
        learn_btn.pack(side=tk.LEFT)

        text_area.pack(expand=True, fill='both', padx=10, pady=5)

        try:
            with open(file_state["path"], 'r') as f: text_area.insert(tk.END, f.read())
        except Exception as e:
            messagebox.showerror("Error", f"Could not read {file_state['name']}:\n{e}")
            self.editor_win.destroy()
            self.editor_win = None
            return

        tk.Button(self.editor_win, text="Save & Close", command=save_and_close, width=15, font=("Arial", 10, "bold"), bg="#2563EB", fg="white").pack(pady=(0, 10))

    def log_message(self, message):
        def update_log():
            self.log_text.configure(state="normal")
            self.log_text.insert(tk.END, message + "\n")
            self.log_text.see(tk.END)
            self.log_text.configure(state="disabled")
        self.root.after(0, update_log)

    def create_default_config(self, filepath):
        default_content = r"""# MIDI to X by IvorCreative
# ivor@ivorcreative.com
# 
# CONFIG FORMAT: [INPUT MIDI] = [OUTPUT ACTION]
#
# --------------------------------------------------
# 1. SETTINGS
# --------------------------------------------------
# DEADZONE: Set a joystick deadzone to stop drift from hardware jitter (e.g. 0.05 = 5%).
DEADZONE = 0.05
# MOUSE_SPEED: Controls tracking speed when mapping MIDI to mouse movement.
MOUSE_SPEED = 15.0
# MOUSE_SCROLL_SPEED: Controls scroll wheel sensitivity.
MOUSE_SCROLL_SPEED = 2.0
#
# --------------------------------------------------
# 2. INPUT MIDI (KEYS/PADS/KNOBS/SLIDER/PEDAL)
# --------------------------------------------------
# By default, mapping a key applies to ALL channels.
# To map a specific channel (like Pads on CH10), prefix it with CH:
#   CH10_1 = A
#   CH2_CC1 = L2
#
# SPECIAL INPUTS:
#   PITCHWHEEL (The spring-loaded pitch bend slider)
#   CC64 (SUSTAIN PEDAL - values are automatically reversed)
#
# --------------------------------------------------
# 3. OUTPUT ACTIONS (XBOX/KEYBOARD/MOUSE/SYSTEM)
# --------------------------------------------------
# X-INPUT DIGITAL OUTPUT:
#   DPAD_UP, DPAD_DOWN, DPAD_LEFT, DPAD_RIGHT
#   A, B, X, Y, START, BACK, GUIDE
#   LEFT_SHOULDER (or L1), RIGHT_SHOULDER (or R1)
#   LEFT_THUMB (or L3), RIGHT_THUMB (or R3)
#
# X-INPUT ANALOG OUTPUT:
#   LEFT_JOYSTICK_X, LEFT_JOYSTICK_Y, RIGHT_JOYSTICK_X, RIGHT_JOYSTICK_Y
#   LEFT_TRIGGER (or L2), RIGHT_TRIGGER (or R2)
#
# KEYBOARD OUTPUT:
#   Prefix with 'KEY_' (e.g., KEY_w, KEY_1, KEY_a)
#   Modifiers: KEY_shift (or _l/_r), KEY_ctrl (or _l/_r), 
#              KEY_alt (or _l/_r), KEY_win (or _l/_r)
#   Special: KEY_space, KEY_enter, KEY_tab, KEY_esc, KEY_backspace, 
#            KEY_insert, KEY_delete, KEY_home, KEY_end, KEY_pageup, 
#            KEY_pagedown, KEY_up, KEY_down, KEY_left, KEY_right, 
#            KEY_printscreen, KEY_scrolllock, KEY_pause, KEY_menu, 
#            KEY_capslock, KEY_f1 to KEY_f12
#   Symbols: KEY_minus, KEY_plus, KEY_equal, KEY_bracketleft, 
#            KEY_bracketright, KEY_backslash, KEY_semicolon, 
#            KEY_quote, KEY_comma, KEY_period, KEY_slash, 
#            KEY_tilde, KEY_backtick
#
# MOUSE EMULATION:
#   Buttons: MOUSE_LEFT, MOUSE_RIGHT, MOUSE_MIDDLE
#   Analog Knobs: MOUSE_X, MOUSE_Y, MOUSE_SCROLL (Joystick Style)
#   Rotary Dials: MOUSE_SCROLL_DIAL (Spin knob to scroll)
#
# WINDOWS SYSTEM:
#   Volume: SYS_VOL_UP, SYS_VOL_DOWN, SYS_VOL_MUTE
#   Volume Dial: SYS_VOL_DIAL (Spin knob to turn volume up/down)
#   Media:  SYS_MEDIA_PLAY, SYS_MEDIA_NEXT, SYS_MEDIA_PREV
#   Screen: SYS_BRIGHT_UP, SYS_BRIGHT_DOWN, SYS_BRIGHT_SET
#
# --------------------------------------------------
# 4. ADVANCED FEATURES
# --------------------------------------------------
# MACROS: Map multiple actions simultaneously using '+' 
#   Example: 36 = A + X + RIGHT_TRIGGER
#
# TURBO (Rapid Fire): Add rapid-fire to any key with TURBO:keys_per_second:ACTION
#   Example: 37 = TURBO:15:A  (Presses 'A' 15 times a second while held)
#
# LAUNCH APP: Launch an external application or file using the RUN_ prefix
#   Quotes are NOT needed around the file path, even if it has spaces!
#   Example: 38 = RUN_C:\Games\Cool Game\game.exe
#
# --------------------------------------------------

# Default Mapping AKAI MPK mini III for POP'N MUSIC

#JOYSTICK
PITCHWHEEL = LEFT_JOYSTICK_X
CC1 = LEFT_JOYSTICK_Y

#PADS
CH10_CC20 = X
CH10_CC21 = Y
CH10_CC16 = A
CH10_CC17 = B
CH10_CC22 = L2
CH10_CC23 = R2
CH10_CC18 = L1
CH10_CC19 = R1

# POP'N LAYOUT
53 = L2
55 = L1
57 = Y
59 = DPAD_UP
60 = A 
62 = B
64 = X
65 = R1
67 = R2

71 = BACK
72 = START

CC64 = KEY_esc
"""
        with open(filepath, 'w') as f: f.write(default_content.strip() + "\n")

    def refresh_configs(self):
        self.config_listbox.delete(0, tk.END)
        base_path = get_base_path()
        files = [f for f in os.listdir(base_path) if f.endswith('.m2x')]
        
        if "default.m2x" not in files:
            default_path = os.path.join(base_path, "default.m2x")
            self.create_default_config(default_path)
            files.append("default.m2x")
            
        files.sort() 

        for f in files: self.config_listbox.insert(tk.END, f)
        self.config_listbox.insert(tk.END, "< Create New Preset >")
            
        last_prof = self.settings.get("last_profile")
        if last_prof in files:
            self.config_listbox.selection_set(files.index(last_prof))
        elif files:
            self.config_listbox.selection_set(0)

    def load_mappings(self):
        base_path = get_base_path()
        selection = self.config_listbox.curselection()
        if not selection:
            messagebox.showerror("Error", "Please select a mapping profile first.")
            return False
            
        filename = self.config_listbox.get(selection[0])
        if filename == "< Create New Preset >":
            messagebox.showerror("Error", "Please select a valid preset or click 'Edit' to create a new one.")
            return False
            
        config_file = os.path.join(base_path, filename)
        self.deadzone = 0.0
        self.mouse_speed = 15.0
        self.mouse_scroll_speed = 2.0
            
        try:
            self.active_mapping = {}
            with open(config_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'): continue
                    
                    if line.startswith("DEADZONE"):
                        try:
                            self.deadzone = float(line.split('=')[1].strip())
                            self.log_message(f"Deadzone applied: {self.deadzone}")
                        except: pass
                        continue

                    if line.startswith("MOUSE_SPEED"):
                        try:
                            self.mouse_speed = float(line.split('=')[1].strip())
                            self.log_message(f"Mouse Speed applied: {self.mouse_speed}")
                        except: pass
                        continue

                    if line.startswith("MOUSE_SCROLL_SPEED"):
                        try:
                            self.mouse_scroll_speed = float(line.split('=')[1].strip())
                            self.log_message(f"Mouse Scroll Speed applied: {self.mouse_scroll_speed}")
                        except: pass
                        continue
                        
                    if '=' in line:
                        parts = line.split('=', 1)
                        input_id = parts[0].strip()
                        raw_actions = [a.strip() for a in parts[1].split('+')]
                        
                        valid_actions = []
                        for a in raw_actions:
                            base_a = a
                            if a.startswith("TURBO:"):
                                t_parts = a.split(":", 2)
                                if len(t_parts) == 3: base_a = t_parts[2]
                                else:
                                    self.log_message(f"WARNING: Invalid TURBO format -> '{a}'")
                                    continue
                                    
                            is_valid = (
                                base_a in XBOX_BUTTONS or 
                                base_a in ANALOG_ACTIONS or 
                                base_a.startswith("KEY_") or 
                                base_a.startswith("RUN_") or
                                base_a in MOUSE_BTNS or
                                base_a in MOUSE_AXES or
                                base_a in MOUSE_DIRS or
                                base_a in SYS_ACTIONS_DIGITAL or
                                base_a in SYS_ACTIONS_ANALOG or
                                base_a in DIAL_ACTIONS
                            )
                            
                            if "BRIGHT" in base_a and sbc is None:
                                self.log_message(f"WARNING: '{base_a}' requires 'screen-brightness-control' library.")
                                
                            if is_valid:
                                valid_actions.append(a) 
                            else:
                                self.log_message(f"WARNING: '{base_a}' is not a valid input.")
                                
                        if valid_actions:
                            self.active_mapping[input_id] = valid_actions
            
            self.log_message(f"Loaded Profile: {filename}")
            return True
        except Exception as e:
            messagebox.showerror("Config Error", f"Failed to load {filename}:\n{e}")
            return False

    def apply_deadzone(self, val):
        if abs(val) < self.deadzone: return 0.0
        return (val - (self.deadzone * (1 if val > 0 else -1))) / (1.0 - self.deadzone)

    def trigger_sys_digital(self, action):
        if action == "SYS_VOL_UP": self.kb.tap(Key.media_volume_up)
        elif action == "SYS_VOL_DOWN": self.kb.tap(Key.media_volume_down)
        elif action == "SYS_VOL_MUTE": self.kb.tap(Key.media_volume_mute)
        elif action == "SYS_MEDIA_PLAY": self.kb.tap(Key.media_play_pause)
        elif action == "SYS_MEDIA_NEXT": self.kb.tap(Key.media_next)
        elif action == "SYS_MEDIA_PREV": self.kb.tap(Key.media_previous)
        elif action == "SYS_BRIGHT_UP" and sbc:
            try: sbc.set_brightness('+10')
            except: pass
        elif action == "SYS_BRIGHT_DOWN" and sbc:
            try: sbc.set_brightness('-10')
            except: pass

    def route_message(self, input_id, actions, raw_val, source_type):
        normal_actions = []
        is_pressed = False
        delta = 0
        
        # Calculate State and Delta (For Rotary Dials)
        if source_type == "digital": 
            is_pressed = raw_val > 0
        elif source_type == "analog": 
            is_pressed = raw_val > 63
            delta = raw_val - self.last_cc_values.get(input_id, raw_val)
            self.last_cc_values[input_id] = raw_val
        elif source_type == "pitchwheel": 
            is_pressed = raw_val > 4096
            delta = raw_val - self.last_cc_values.get(input_id, raw_val)
            self.last_cc_values[input_id] = raw_val

        for a in actions:
            if a.startswith("TURBO:"):
                parts = a.split(":", 2)
                try: kps = float(parts[1])
                except: kps = 10.0
                base_action = parts[2]
                
                turbo_key = f"{input_id}_{base_action}"
                
                if is_pressed:
                    self.active_turbos[turbo_key] = {
                        "action": base_action,
                        "kps": kps,
                        "state": True,
                        "last_time": time.time(),
                        "velocity": raw_val,
                        "source": source_type
                    }
                    normal_actions.append(base_action) 
                else:
                    if turbo_key in self.active_turbos:
                        del self.active_turbos[turbo_key]
                    normal_actions.append(base_action) 
            else:
                normal_actions.append(a)

        if normal_actions:
            if source_type == "digital": self.process_digital_input(normal_actions, raw_val)
            elif source_type == "analog": self.process_analog_input(normal_actions, raw_val, delta)
            elif source_type == "pitchwheel": self.process_pitchwheel_input(normal_actions, raw_val, delta)

    def process_digital_input(self, actions_list, velocity):
        is_pressed = velocity > 0
        for action in actions_list:
            
            # Treat dials as single taps if mapped to a digital button
            if action == "SYS_VOL_DIAL" and is_pressed:
                self.kb.tap(Key.media_volume_up)
                continue
            if action == "MOUSE_SCROLL_DIAL" and is_pressed:
                self.mouse.scroll(0, int(self.mouse_scroll_speed))
                continue
                
            if action in SYS_ACTIONS_DIGITAL:
                if is_pressed: self.trigger_sys_digital(action)
                continue
                
            if action == "SYS_BRIGHT_SET" and sbc:
                level = 100 if is_pressed else 0
                try: sbc.set_brightness(level)
                except: pass
                continue

            if action.startswith("RUN_"):
                if is_pressed:
                    if action not in self.active_runs:
                        try:
                            target = os.path.expandvars(action[4:].strip('\"\''))
                            os.startfile(target)
                            self.log_message(f"Launched: {target}")
                        except Exception as e:
                            self.log_message(f"Failed to launch {action[4:]}: {e}")
                        self.active_runs.add(action)
                else:
                    if action in self.active_runs: self.active_runs.remove(action)
                continue

            if action.startswith("KEY_"):
                k_name = action[4:].lower()
                
                # Check symbols dictionary first, otherwise default to Key
                if k_name in KEYBOARD_SPECIALS:
                    key_obj = KEYBOARD_SPECIALS[k_name]
                    if is_pressed:
                        self.kb.press(key_obj)
                        self.pressed_keys.add(key_obj)
                    else:
                        self.kb.release(key_obj)
                        if key_obj in self.pressed_keys: self.pressed_keys.remove(key_obj)
                else:
                    # Single character keys like KEY_a or KEY_1
                    if is_pressed:
                        self.kb.press(k_name)
                        self.pressed_keys.add(k_name)
                    else:
                        self.kb.release(k_name)
                        if k_name in self.pressed_keys: self.pressed_keys.remove(k_name)
                continue
                
            if action in MOUSE_BTNS:
                if is_pressed: self.mouse.press(MOUSE_BTNS[action])
                else: self.mouse.release(MOUSE_BTNS[action])
                continue

            if action == "MOUSE_SCROLL_UP" and is_pressed:
                self.mouse.scroll(0, int(self.mouse_scroll_speed))
                continue
                
            if action == "MOUSE_SCROLL_DOWN" and is_pressed:
                self.mouse.scroll(0, -int(self.mouse_scroll_speed))
                continue
                
            if action in MOUSE_DIRS:
                val = 1.0 if is_pressed else -1.0
                if action == "MOUSE_UP": self.mouse_state["Y"] -= val
                elif action == "MOUSE_DOWN": self.mouse_state["Y"] += val
                elif action == "MOUSE_LEFT": self.mouse_state["X"] -= val
                elif action == "MOUSE_RIGHT": self.mouse_state["X"] += val
                
                self.mouse_state["X"] = max(-1.0, min(1.0, self.mouse_state["X"]))
                self.mouse_state["Y"] = max(-1.0, min(1.0, self.mouse_state["Y"]))
                continue

            if action in XBOX_BUTTONS:
                if is_pressed: self.gamepad.press_button(button=XBOX_BUTTONS[action])
                else: self.gamepad.release_button(button=XBOX_BUTTONS[action])
                
                if action == "DPAD_UP": self.btn_state_visual["UP"] = is_pressed
                elif action == "DPAD_DOWN": self.btn_state_visual["DOWN"] = is_pressed
                elif action == "DPAD_LEFT": self.btn_state_visual["LEFT"] = is_pressed
                elif action == "DPAD_RIGHT": self.btn_state_visual["RIGHT"] = is_pressed
                elif action in ["LEFT_SHOULDER", "L1"]: self.btn_state_visual["L1"] = is_pressed
                elif action in ["RIGHT_SHOULDER", "R1"]: self.btn_state_visual["R1"] = is_pressed
                elif action in ["LEFT_THUMB", "L3"]: self.btn_state_visual["L3"] = is_pressed
                elif action in ["RIGHT_THUMB", "R3"]: self.btn_state_visual["R3"] = is_pressed
                else: self.btn_state_visual[action] = is_pressed
                    
            elif action in ["LEFT_TRIGGER", "L2"]:
                val = (velocity / 127.0) if is_pressed else 0.0
                self.gamepad.left_trigger_float(value_float=val)
                self.btn_state_visual["L2"] = val
            elif action in ["RIGHT_TRIGGER", "R2"]:
                val = (velocity / 127.0) if is_pressed else 0.0
                self.gamepad.right_trigger_float(value_float=val)
                self.btn_state_visual["R2"] = val
                
            elif action.startswith("LEFT_JOYSTICK") or action.startswith("RIGHT_JOYSTICK"):
                val = (velocity / 127.0) if is_pressed else -1.0
                if not is_pressed: val = -1.0  
                
                if action == "LEFT_JOYSTICK_UP": self.axis_state["LY"] += val
                elif action == "LEFT_JOYSTICK_DOWN": self.axis_state["LY"] -= val
                elif action == "RIGHT_JOYSTICK_UP": self.axis_state["RY"] += val
                elif action == "RIGHT_JOYSTICK_DOWN": self.axis_state["RY"] -= val
                elif action == "LEFT_JOYSTICK_RIGHT": self.axis_state["LX"] += val
                elif action == "LEFT_JOYSTICK_LEFT": self.axis_state["LX"] -= val
                elif action == "RIGHT_JOYSTICK_RIGHT": self.axis_state["RX"] += val
                elif action == "RIGHT_JOYSTICK_LEFT": self.axis_state["RX"] -= val
                
                lx = max(-1.0, min(1.0, self.axis_state["LX"]))
                ly = max(-1.0, min(1.0, self.axis_state["LY"]))
                rx = max(-1.0, min(1.0, self.axis_state["RX"]))
                ry = max(-1.0, min(1.0, self.axis_state["RY"]))
                
                self.gamepad.left_joystick_float(x_value_float=self.apply_deadzone(lx), y_value_float=self.apply_deadzone(ly))
                self.gamepad.right_joystick_float(x_value_float=self.apply_deadzone(rx), y_value_float=self.apply_deadzone(ry))
                
        self.gamepad.update()

    def process_analog_input(self, actions_list, midi_value, delta):
        for action in actions_list:
            
            # --- NEW DIAL ACTIONS ---
            if action == "SYS_VOL_DIAL":
                if delta > 0:
                    for _ in range(delta): self.kb.tap(Key.media_volume_up)
                elif delta < 0:
                    for _ in range(abs(delta)): self.kb.tap(Key.media_volume_down)
                continue
                
            if action == "MOUSE_SCROLL_DIAL":
                if delta != 0:
                    self.mouse.scroll(0, delta * self.mouse_scroll_speed)
                continue
                
            if action == "SYS_BRIGHT_DIAL" and sbc:
                if delta != 0:
                    try: sbc.set_brightness(f"{'+' if delta > 0 else '-'}{abs(delta)}")
                    except: pass
                continue
            
            if action in SYS_ACTIONS_DIGITAL:
                if midi_value > 63: self.trigger_sys_digital(action)
                continue
                
            if action == "SYS_BRIGHT_SET" and sbc:
                level = int((midi_value / 127.0) * 100)
                try: sbc.set_brightness(level)
                except: pass
                continue

            if action.startswith("RUN_"):
                if midi_value > 63:
                    if action not in self.active_runs:
                        try:
                            target = os.path.expandvars(action[4:].strip('\"\''))
                            os.startfile(target)
                            self.log_message(f"Launched: {target}")
                        except Exception as e:
                            self.log_message(f"Failed to launch {action[4:]}: {e}")
                        self.active_runs.add(action)
                else:
                    if action in self.active_runs: self.active_runs.remove(action)
                continue

            if action.startswith("KEY_"):
                k_name = action[4:].lower()
                if k_name in KEYBOARD_SPECIALS:
                    key_obj = KEYBOARD_SPECIALS[k_name]
                    if midi_value > 63:
                        self.kb.press(key_obj)
                        self.pressed_keys.add(key_obj)
                    else:
                        self.kb.release(key_obj)
                        if key_obj in self.pressed_keys: self.pressed_keys.remove(key_obj)
                else:
                    if midi_value > 63:
                        self.kb.press(k_name)
                        self.pressed_keys.add(k_name)
                    else:
                        self.kb.release(k_name)
                        if k_name in self.pressed_keys: self.pressed_keys.remove(k_name)
                continue
                
            if action in MOUSE_BTNS:
                if midi_value > 63: self.mouse.press(MOUSE_BTNS[action])
                else: self.mouse.release(MOUSE_BTNS[action])
                continue

            if action in MOUSE_AXES:
                axis_value = (midi_value / 63.5) - 1.0
                if action == "MOUSE_X": self.mouse_state["X"] = axis_value
                elif action == "MOUSE_Y": self.mouse_state["Y"] = -axis_value 
                elif action == "MOUSE_SCROLL": self.mouse_state["SCROLL"] = axis_value
                continue

            if action in XBOX_BUTTONS:
                if midi_value > 63: self.gamepad.press_button(button=XBOX_BUTTONS[action])
                else: self.gamepad.release_button(button=XBOX_BUTTONS[action])
                    
            elif action in ["LEFT_TRIGGER", "L2"]:
                val = midi_value / 127.0
                self.gamepad.left_trigger_float(value_float=val)
                self.btn_state_visual["L2"] = val
            elif action in ["RIGHT_TRIGGER", "R2"]:
                val = midi_value / 127.0
                self.gamepad.right_trigger_float(value_float=val)
                self.btn_state_visual["R2"] = val
                
            elif action in ["LEFT_JOYSTICK_X", "LEFT_JOYSTICK_Y", "RIGHT_JOYSTICK_X", "RIGHT_JOYSTICK_Y"]:
                axis_value = (midi_value / 63.5) - 1.0
                
                if action == "LEFT_JOYSTICK_X": self.axis_state["LX"] = axis_value
                elif action == "LEFT_JOYSTICK_Y": self.axis_state["LY"] = axis_value
                elif action == "RIGHT_JOYSTICK_X": self.axis_state["RX"] = axis_value
                elif action == "RIGHT_JOYSTICK_Y": self.axis_state["RY"] = axis_value
                
                self.gamepad.left_joystick_float(x_value_float=self.apply_deadzone(self.axis_state["LX"]), y_value_float=self.apply_deadzone(self.axis_state["LY"]))
                self.gamepad.right_joystick_float(x_value_float=self.apply_deadzone(self.axis_state["RX"]), y_value_float=self.apply_deadzone(self.axis_state["RY"]))
                
            elif action in ["LEFT_JOYSTICK_UP", "LEFT_JOYSTICK_DOWN", "LEFT_JOYSTICK_LEFT", "LEFT_JOYSTICK_RIGHT",
                            "RIGHT_JOYSTICK_UP", "RIGHT_JOYSTICK_DOWN", "RIGHT_JOYSTICK_LEFT", "RIGHT_JOYSTICK_RIGHT"]:
                val = midi_value / 127.0
                
                if action == "LEFT_JOYSTICK_UP": self.axis_state["LY"] = val
                elif action == "LEFT_JOYSTICK_DOWN": self.axis_state["LY"] = -val
                elif action == "LEFT_JOYSTICK_RIGHT": self.axis_state["LX"] = val
                elif action == "LEFT_JOYSTICK_LEFT": self.axis_state["LX"] = -val
                elif action == "RIGHT_JOYSTICK_UP": self.axis_state["RY"] = val
                elif action == "RIGHT_JOYSTICK_DOWN": self.axis_state["RY"] = -val
                elif action == "RIGHT_JOYSTICK_RIGHT": self.axis_state["RX"] = val
                elif action == "RIGHT_JOYSTICK_LEFT": self.axis_state["RX"] = -val
                
                self.gamepad.left_joystick_float(x_value_float=self.apply_deadzone(self.axis_state["LX"]), y_value_float=self.apply_deadzone(self.axis_state["LY"]))
                self.gamepad.right_joystick_float(x_value_float=self.apply_deadzone(self.axis_state["RX"]), y_value_float=self.apply_deadzone(self.axis_state["RY"]))

        self.gamepad.update()

    def process_pitchwheel_input(self, actions_list, pitch_value, delta):
        for action in actions_list:
            
            scaled_delta = int(delta / 128)
            
            if action == "SYS_VOL_DIAL":
                if scaled_delta > 0:
                    for _ in range(scaled_delta): self.kb.tap(Key.media_volume_up)
                elif scaled_delta < 0:
                    for _ in range(abs(scaled_delta)): self.kb.tap(Key.media_volume_down)
                continue
                
            if action == "MOUSE_SCROLL_DIAL":
                if scaled_delta != 0:
                    self.mouse.scroll(0, scaled_delta * self.mouse_scroll_speed)
                continue
                
            if action == "SYS_BRIGHT_DIAL" and sbc:
                if scaled_delta != 0:
                    try: sbc.set_brightness(f"{'+' if scaled_delta > 0 else '-'}{abs(scaled_delta)}")
                    except: pass
                continue
            
            if action in SYS_ACTIONS_DIGITAL:
                if pitch_value > 4096: self.trigger_sys_digital(action)
                continue
                
            if action == "SYS_BRIGHT_SET" and sbc:
                level = int(((pitch_value + 8192) / 16383.0) * 100)
                try: sbc.set_brightness(level)
                except: pass
                continue

            if action.startswith("RUN_"):
                if pitch_value > 4096:
                    if action not in self.active_runs:
                        try:
                            target = os.path.expandvars(action[4:].strip('\"\''))
                            os.startfile(target)
                            self.log_message(f"Launched: {target}")
                        except Exception as e:
                            self.log_message(f"Failed to launch {action[4:]}: {e}")
                        self.active_runs.add(action)
                else:
                    if action in self.active_runs: self.active_runs.remove(action)
                continue

            if action.startswith("KEY_"):
                k_name = action[4:].lower()
                if k_name in KEYBOARD_SPECIALS:
                    key_obj = KEYBOARD_SPECIALS[k_name]
                    if pitch_value > 4096:
                        self.kb.press(key_obj)
                        self.pressed_keys.add(key_obj)
                    else:
                        self.kb.release(key_obj)
                        if key_obj in self.pressed_keys: self.pressed_keys.remove(key_obj)
                else:
                    if pitch_value > 4096:
                        self.kb.press(k_name)
                        self.pressed_keys.add(k_name)
                    else:
                        self.kb.release(k_name)
                        if k_name in self.pressed_keys: self.pressed_keys.remove(k_name)
                continue

            if action in MOUSE_BTNS:
                if pitch_value > 4096: self.mouse.press(MOUSE_BTNS[action])
                else: self.mouse.release(MOUSE_BTNS[action])
                continue

            if action in MOUSE_AXES:
                axis_value = pitch_value / 8192.0
                if action == "MOUSE_X": self.mouse_state["X"] = axis_value
                elif action == "MOUSE_Y": self.mouse_state["Y"] = -axis_value 
                elif action == "MOUSE_SCROLL": self.mouse_state["SCROLL"] = axis_value
                continue

            if action in XBOX_BUTTONS:
                if pitch_value > 4096: self.gamepad.press_button(button=XBOX_BUTTONS[action])
                else: self.gamepad.release_button(button=XBOX_BUTTONS[action])
                    
            elif action in ["LEFT_TRIGGER", "L2"]:
                val = (pitch_value + 8192) / 16383.0
                self.gamepad.left_trigger_float(value_float=val)
                self.btn_state_visual["L2"] = val
            elif action in ["RIGHT_TRIGGER", "R2"]:
                val = (pitch_value + 8192) / 16383.0
                self.gamepad.right_trigger_float(value_float=val)
                self.btn_state_visual["R2"] = val
                
            elif action in ["LEFT_JOYSTICK_X", "LEFT_JOYSTICK_Y", "RIGHT_JOYSTICK_X", "RIGHT_JOYSTICK_Y"]:
                axis_value = pitch_value / 8192.0
                
                if action == "LEFT_JOYSTICK_X": self.axis_state["LX"] = axis_value
                elif action == "LEFT_JOYSTICK_Y": self.axis_state["LY"] = axis_value
                elif action == "RIGHT_JOYSTICK_X": self.axis_state["RX"] = axis_value
                elif action == "RIGHT_JOYSTICK_Y": self.axis_state["RY"] = axis_value
                
                self.gamepad.left_joystick_float(x_value_float=self.apply_deadzone(self.axis_state["LX"]), y_value_float=self.apply_deadzone(self.axis_state["LY"]))
                self.gamepad.right_joystick_float(x_value_float=self.apply_deadzone(self.axis_state["RX"]), y_value_float=self.apply_deadzone(self.axis_state["RY"]))

        self.gamepad.update()

    def refresh_devices(self):
        devices = mido.get_input_names()
        unique_devices = list(dict.fromkeys(devices))
        
        if unique_devices:
            self.device_dropdown['values'] = unique_devices
            if self.device_var.get() not in unique_devices:
                self.device_dropdown.current(0)
        else:
            self.device_dropdown['values'] = ["No devices found"]
            self.device_dropdown.current(0)

    def toggle_listening(self):
        if not self.is_running:
            if self.load_mappings():
                self.start_listening()
        else:
            self.stop_listening()

    def start_listening(self):
        selected = self.device_var.get()
        if selected == "No devices found" or not selected:
            messagebox.showerror("Error", "No valid MIDI device selected.")
            return
            
        self.is_running = True
        self.selected_port = selected
        self.save_settings()
        
        self.status_label.config(text="Status: Running", fg="green")
        self.toggle_btn.config(text="Stop Listening", bg="red")
        
        self.device_dropdown.config(state="disabled")
        self.refresh_dev_btn.config(state="disabled")
        self.config_listbox.config(state="disabled")
        self.refresh_cfg_btn.config(state="disabled")
        self.edit_cfg_btn.config(state="disabled")
        
        self.log_message(f"--- Connected to {selected} ---")
        
        self.midi_thread = threading.Thread(target=self.midi_worker, daemon=True)
        self.midi_thread.start()

    def stop_listening(self):
        self.is_running = False
        self.status_label.config(text="Status: Stopped", fg="red")
        self.toggle_btn.config(text="Start Listening", bg="#2563EB")
        
        self.device_dropdown.config(state="readonly")
        self.refresh_dev_btn.config(state="normal")
        self.config_listbox.config(state="normal")
        self.refresh_cfg_btn.config(state="normal")
        self.edit_cfg_btn.config(state="normal")
        
        self.log_message("--- Disconnected ---")

    def midi_worker(self):
        try:
            self.active_turbos.clear()
            self.last_cc_values.clear()
            
            with mido.open_input(self.selected_port) as port:
                while self.is_running:
                    for msg in port.iter_pending():
                        
                        ch = msg.channel + 1 if hasattr(msg, 'channel') else 1
                        
                        if msg.type in ['note_on', 'note_off']:
                            base_id = str(msg.note)
                            ch_id = f"CH{ch}_{base_id}"
                            
                            actions = self.active_mapping.get(ch_id) or self.active_mapping.get(base_id)
                            
                            is_pressed = (msg.type == 'note_on' and msg.velocity > 0)
                            state_str = "down" if is_pressed else "up"
                            
                            if actions:
                                self.log_message(f"[CH{ch}] Key {base_id} vel {msg.velocity} -> {' + '.join(actions)}")
                                self.route_message(ch_id, actions, msg.velocity, "digital")

                        elif msg.type == 'control_change':
                            base_id = f"CC{msg.control}"
                            ch_id = f"CH{ch}_{base_id}"
                            actions = self.active_mapping.get(ch_id) or self.active_mapping.get(base_id)
                            
                            cc_value = msg.value
                            if msg.control == 64: cc_value = 127 - cc_value

                            if actions:
                                self.log_message(f"[CH{ch}] {base_id} val {cc_value} -> {' + '.join(actions)}")
                                self.route_message(ch_id, actions, cc_value, "analog")

                        elif msg.type == 'pitchwheel':
                            base_id = "PITCHWHEEL"
                            ch_id = f"CH{ch}_{base_id}"
                            actions = self.active_mapping.get(ch_id) or self.active_mapping.get(base_id)
                            
                            if actions:
                                self.log_message(f"[CH{ch}] Pitchwheel val {msg.pitch} -> {' + '.join(actions)}")
                                self.route_message(ch_id, actions, msg.pitch, "pitchwheel")
                                
                    current_time = time.time()
                    for t_key, t_data in list(self.active_turbos.items()):
                        interval = 1.0 / (t_data["kps"] * 2.0)
                        if current_time - t_data["last_time"] >= interval:
                            t_data["state"] = not t_data["state"]
                            t_data["last_time"] = current_time
                            
                            val = t_data["velocity"] if t_data["state"] else 0
                            
                            if t_data["source"] == "digital": self.process_digital_input([t_data["action"]], val)
                            elif t_data["source"] == "analog": self.process_analog_input([t_data["action"]], val, 0)
                            elif t_data["source"] == "pitchwheel": self.process_pitchwheel_input([t_data["action"]], val, 0)
                                
                    # --- Sub-Pixel Mouse Movement & Scroll Tracking ---
                    dx = (self.apply_deadzone(self.mouse_state["X"]) * self.mouse_speed) + self.mouse_remainders["X"]
                    dy = (self.apply_deadzone(self.mouse_state["Y"]) * self.mouse_speed) + self.mouse_remainders["Y"]
                    ds = (self.apply_deadzone(self.mouse_state["SCROLL"]) * self.mouse_scroll_speed) + self.mouse_remainders["SCROLL"]
                    
                    move_x, move_y = int(dx), int(dy)
                    scroll_y = int(ds)
                    
                    self.mouse_remainders["X"] = dx - move_x
                    self.mouse_remainders["Y"] = dy - move_y
                    self.mouse_remainders["SCROLL"] = ds - scroll_y
                    
                    if move_x != 0 or move_y != 0:
                        self.mouse.move(move_x, move_y)
                        
                    if scroll_y != 0:
                        self.mouse.scroll(0, scroll_y)
                                
                    time.sleep(0.005) 
                    
        except Exception as e:
            self.log_message(f"ERROR: {e}")
            self.root.after(0, self.stop_listening)
            
        finally:
            self.gamepad.reset()
            self.gamepad.update()
            
            self.axis_state = {"LX": 0.0, "LY": 0.0, "RX": 0.0, "RY": 0.0}
            self.mouse_state = {"X": 0.0, "Y": 0.0, "SCROLL": 0.0}
            self.mouse_remainders = {"X": 0.0, "Y": 0.0, "SCROLL": 0.0}
            self.btn_state_visual.clear()
            self.active_runs.clear()
            self.active_turbos.clear()
            self.last_cc_values.clear()
            
            for key in self.pressed_keys:
                self.kb.release(key)
            self.pressed_keys.clear()
            
            for btn in [MouseButton.left, MouseButton.right, MouseButton.middle]:
                self.mouse.release(btn)

    def on_closing(self):
        self.is_running = False
        if self.tester_win and self.tester_win.winfo_exists():
            self.tester_win.destroy()
        if self.editor_win and self.editor_win.winfo_exists():
            self.editor_win.destroy()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = MidiMapperApp(root)
    root.mainloop()