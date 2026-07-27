# M2X (MIDI to X) 🎛️ ➡️ 🎮
Ivor@ivorcreative.com 2026

M2X is a lightweight, powerful Windows utility designed to translate MIDI hardware signals into virtual Xbox 360 controller inputs, keyboard strokes, mouse movements, and native system commands. 

Originally designed to bridge the gap between MIDI keyboards/drum pads and rhythm games (Pop'n Music, Pianista, Sound Voltex, OSU!, EZ2ON). M2X has evolved into a hardware mapping suite for games, productivity and streaming applications

## ✨ Features

*   **Virtual Xbox 360 Emulation:** Full support for digital buttons, analog sticks, and variable triggers.
*   **Keyboard & Mouse Control:** Map standard keystrokes, modifiers, and mouse tracking to analog knobs.
*   **System Integration:** Control Windows volume, media playback, and monitor brightness directly from your MIDI dials.
*   **Advanced Logic:** 
    *   **Macros:** Fire multiple commands from a single pad tap.
    *   **Turbo (Rapid Fire):** Programmable keys-per-second intervals.
    *   **App Launching:** Open specific games, scripts, or files directly from your MIDI controller.
    *   **Delta Tracking:** Rotary dial support for endless scrolling or volume ticking.
*   **Built-in Tools:** Features a live Gamepad Tester visualizer, a Syntax-Validating Profile Editor, and a built-in MIDI Learn function.
*   **Arcade-Ready:** Includes "Launch with Windows" registry injection and "Minimize to Tray" functionality for headless arcade cabinet builds.

---

## 📥 Installation (For End-Users)

If you just want to run the app, you do not need to install Python. 

1. Download the latest `m2x.exe` from the **[Releases](#)** page.
2. **Crucial Requirement:** M2X requires the **[ViGEmBus Driver](https://github.com/nefarius/ViGEmBus/releases/latest)** to emulate an Xbox controller. Download and install it first.
3. Run `m2x.exe`.

---

## 💻 Developer Setup (Building from Source)

If you want to run the raw `.py` script or compile your own executable, you will need **Python 3.8+** and Windows 10/11.

1. Clone this repository:
   ```bash
   git clone [https://github.com/ivorcreative/M2X.git](https://github.com/ivorcreative/M2X.git)
   cd M2X