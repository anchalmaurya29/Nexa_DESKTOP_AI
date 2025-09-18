import speech_recognition as sr
import pyttsx3
import webbrowser
import subprocess
import datetime
import os
import ctypes
import pyautogui
import psutil
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
import queue
import json
from pathlib import Path
import configparser
import time
import re
from closing_module import AppCloser
class DesktopAIGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Desktop Nexa AI Assistant")  # Changed name
        self.root.geometry("950x750")
        self.root.configure(bg='#2c3e50')
        self.app_closer = AppCloser()
        
        # Initialize components
        self.engine = pyttsx3.init()
        self.voices = self.engine.getProperty('voices')
        self.is_listening = False
        self.is_active = False
        self.command_queue = queue.Queue()
        
        # Track opened applications and windows
        self.opened_apps = {}  # {app_name: [process_ids]}
        self.opened_websites = {}  # {website_name: browser_process_info}
        self.browser_processes = []  # Track browser processes
        
        # Enhanced listening variables
        self.failed_attempts = 0
        self.max_failed_attempts = 3
        self.last_command_time = time.time()
        
        # Load configuration
        self.load_config()
        
        # Setup GUI
        self.setup_gui()
        
        # Start listening thread
        self.listening_thread = None

    def load_config(self):
        """Load user configuration from file, always ensuring required sections/keys exist"""
        self.config = configparser.ConfigParser()
        config_file = 'ai_config.ini'

        # Default configuration
        defaults = {
            'VOICE': {
                'rate': '140',
                'volume': '1.0',
                'voice_index': '0'
            },
            'PATHS': {
                'downloads': r'C:\Users\Anchal\Downloads',
                'documents': r'C:\Users\Anchal\Documents',
                'music': r'C:\Users\Anchal\Music'
            },
            'WAKE_WORD': {
                'word': 'Nexa'  # Changed wake word
            },
            'LISTENING': {
                'timeout': '20',
                'phrase_limit': '10',
                'max_failures': '3'
            }
        }

        # Read existing config if present
        if os.path.exists(config_file):
            self.config.read(config_file)
        # Ensure all sections/keys exist
        changed = False
        for section, keys in defaults.items():
            if not self.config.has_section(section):
                self.config.add_section(section)
                changed = True
            for key, value in keys.items():
                if not self.config.has_option(section, key):
                    self.config.set(section, key, value)
                    changed = True
        if changed:
            self.save_config()      
    
    def save_config(self):
        """Save configuration to file"""
        with open('ai_config.ini', 'w') as configfile:
            self.config.write(configfile)
    
    def setup_gui(self):
        """Setup the main GUI interface"""
        # Title
        title_frame = tk.Frame(self.root, bg='#2c3e50')
        title_frame.pack(fill='x', padx=20, pady=10)
        
        title_label = tk.Label(title_frame, text="🤖 Desktop Nexa AI Assistant",  # Changed name
                              font=('Arial', 24, 'bold'), 
                              fg='#ecf0f1', bg='#2c3e50')
        title_label.pack()
        
        # Status Frame
        self.setup_status_frame()
        
        # Control Frame
        self.setup_control_frame()
        
        # Opened Apps Display
        self.setup_opened_apps_display()
        
        # Console Frame
        self.setup_console_frame()
        
        # Settings Frame
        self.setup_settings_frame()
        
    def setup_status_frame(self):
        """Setup status indicators"""
        status_frame = tk.Frame(self.root, bg='#34495e', relief='raised', bd=2)
        status_frame.pack(fill='x', padx=20, pady=5)
        
        # Status indicators
        self.status_label = tk.Label(status_frame, text="● IDLE", 
                                   font=('Arial', 12, 'bold'), 
                                   fg='#e74c3c', bg='#34495e')
        self.status_label.pack(side='left', padx=10, pady=5)
        
        self.listening_label = tk.Label(status_frame, text="🎤 Not Listening", 
                                      font=('Arial', 10), 
                                      fg='#95a5a6', bg='#34495e')
        self.listening_label.pack(side='left', padx=10, pady=5)
        
        # Failed attempts counter
        self.attempts_label = tk.Label(status_frame, text="Attempts: 0/3", 
                                     font=('Arial', 9), 
                                     fg='#3498db', bg='#34495e')
        self.attempts_label.pack(side='left', padx=10, pady=5)
        
        # Time display
        self.time_label = tk.Label(status_frame, text="", 
                                 font=('Arial', 10), 
                                 fg='#3498db', bg='#34495e')
        self.time_label.pack(side='right', padx=10, pady=5)
        self.update_time()
    
    def setup_control_frame(self):
        """Setup control buttons"""
        control_frame = tk.Frame(self.root, bg='#2c3e50')
        control_frame.pack(fill='x', padx=20, pady=10)
        
        # Start/Stop buttons
        self.start_btn = tk.Button(control_frame, text="🎯 Activate AI", 
                                  command=self.start_ai,
                                  font=('Arial', 12, 'bold'),
                                  bg='#27ae60', fg='white',
                                  relief='raised', bd=3,
                                  padx=20, pady=5)
        self.start_btn.pack(side='left', padx=5)
        
        self.stop_btn = tk.Button(control_frame, text="⏹️ Stop AI", 
                                 command=self.stop_ai,
                                 font=('Arial', 12, 'bold'),
                                 bg='#e74c3c', fg='white',
                                 relief='raised', bd=3,
                                 padx=20, pady=5,
                                 state='disabled')
        self.stop_btn.pack(side='left', padx=5)
        
        # Reset button for failed attempts
        self.reset_btn = tk.Button(control_frame, text="🔄 Reset", 
                                  command=self.reset_attempts,
                                  font=('Arial', 10),
                                  bg='#f39c12', fg='white',
                                  relief='raised', bd=2,
                                  padx=15, pady=3)
        self.reset_btn.pack(side='left', padx=5)

        # Add Close button
        self.close_btn = tk.Button(control_frame, text="❎ Close", 
                                  command=self.root.quit,
                                  font=('Arial', 10),
                                  bg='#e74c3c', fg='white',
                                  relief='raised', bd=2,
                                  padx=15, pady=3)
        self.close_btn.pack(side='left', padx=5)
        
        # Quick action buttons
        quick_frame = tk.Frame(control_frame, bg='#2c3e50')
        quick_frame.pack(side='right')
        
        quick_actions = [
            ("📝 Notepad", lambda: self.open_app("notepad")),
            ("🧮 Calculator", lambda: self.open_app("calculator")),
            ("🌐 Google", lambda: self.open_website("google", "https://www.google.com")),
            ("🎵 Music", lambda: self.open_file_or_folder(self.config['PATHS']['music'])),
            ("❌ Close Last", lambda: self.close_last_opened())
        ]
        
        for text, command in quick_actions:
            btn = tk.Button(quick_frame, text=text, command=command,
                           font=('Arial', 8), bg='#3498db', fg='white',
                           relief='raised', bd=2, padx=8, pady=2)
            btn.pack(side='left', padx=2)
    
    def setup_opened_apps_display(self):
        """Setup display for currently opened apps"""
        apps_frame = tk.LabelFrame(self.root, text="Opened Applications & Websites", 
                                 font=('Arial', 10, 'bold'),
                                 fg='#ecf0f1', bg='#2c3e50',
                                 relief='raised', bd=2)
        apps_frame.pack(fill='x', padx=20, pady=5)
        
        # Create scrollable text widget
        self.apps_display = tk.Text(apps_frame, height=3, 
                                   font=('Arial', 9),
                                   bg='#34495e', fg='#ecf0f1',
                                   relief='sunken', bd=1,
                                   wrap=tk.WORD)
        self.apps_display.pack(fill='x', padx=5, pady=2)
        
        # Add scrollbar
        scrollbar = tk.Scrollbar(self.apps_display)
        scrollbar.pack(side='right', fill='y')
        self.apps_display.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.apps_display.yview)
        
        self.apps_display.insert('1.0', "No applications opened yet...")
        self.apps_display.config(state='disabled')
    
    def setup_console_frame(self):
        """Setup console output"""
        console_frame = tk.LabelFrame(self.root, text="Console Output & Activity Log", 
                                    font=('Arial', 12, 'bold'),
                                    fg='#ecf0f1', bg='#2c3e50',
                                    relief='raised', bd=2)
        console_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        self.console = scrolledtext.ScrolledText(console_frame, 
                                               font=('Consolas', 10),
                                               bg='#1a1a1a', fg='#00ff00',
                                               height=15,
                                               relief='sunken', bd=2)
        self.console.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Add initial messages
        self.log("🤖 Desktop Nexa AI Assistant - Initialized")  # Changed name
        self.log("💡 Click 'Activate AI' to start voice recognition")
        self.log("📋 Features: Better listening, app tracking, closing capabilities")
        self.log("🎯 Supported wake words: 'Nexa', 'Hey Nexa'")  # Changed wake word
        self.log("🔧 Available commands: open/close apps, websites, volume, time, system controls")
    
    def setup_settings_frame(self):
        """Setup settings panel"""
        settings_frame = tk.LabelFrame(self.root, text="Settings & Configuration", 
                                     font=('Arial', 12, 'bold'),
                                     fg='#ecf0f1', bg='#2c3e50',
                                     relief='raised', bd=2)
        settings_frame.pack(fill='x', padx=20, pady=5)
        
        # Voice settings row
        voice_frame = tk.Frame(settings_frame, bg='#2c3e50')
        voice_frame.pack(fill='x', padx=5, pady=5)
        
        tk.Label(voice_frame, text="Voice:", font=('Arial', 10), 
                fg='#ecf0f1', bg='#2c3e50').pack(side='left')
        
        self.voice_var = tk.StringVar()
        voice_combo = ttk.Combobox(voice_frame, textvariable=self.voice_var,
                                  values=[f"Voice {i}" for i in range(len(self.voices))],
                                  state='readonly', width=12)
        voice_combo.pack(side='left', padx=5)
        voice_combo.set(f"Voice {self.config['VOICE']['voice_index']}")
        
        # Speed control
        tk.Label(voice_frame, text="Speed:", font=('Arial', 10), 
                fg='#ecf0f1', bg='#2c3e50').pack(side='left', padx=(15,5))
        
        self.speed_var = tk.IntVar(value=int(self.config['VOICE']['rate']))
        speed_scale = tk.Scale(voice_frame, from_=80, to=250, orient='horizontal',
                              variable=self.speed_var, length=100,
                              bg='#34495e', fg='#ecf0f1')
        speed_scale.pack(side='left', padx=5)
        
        # Listening settings row
        listening_frame = tk.Frame(settings_frame, bg='#2c3e50')
        listening_frame.pack(fill='x', padx=5, pady=5)
        
        tk.Label(listening_frame, text="Timeout:", font=('Arial', 10), 
                fg='#ecf0f1', bg='#2c3e50').pack(side='left')
        
        self.timeout_var = tk.IntVar(value=int(self.config['LISTENING']['timeout']))
        timeout_scale = tk.Scale(listening_frame, from_=10, to=30, orient='horizontal',
                               variable=self.timeout_var, length=80,
                               bg='#34495e', fg='#ecf0f1')
        timeout_scale.pack(side='left', padx=5)
        
        tk.Label(listening_frame, text="Max Failures:", font=('Arial', 10), 
                fg='#ecf0f1', bg='#2c3e50').pack(side='left', padx=(15,5))
        
        self.max_failures_var = tk.IntVar(value=int(self.config['LISTENING']['max_failures']))
        failures_scale = tk.Scale(listening_frame, from_=2, to=8, orient='horizontal',
                                variable=self.max_failures_var, length=80,
                                bg='#34495e', fg='#ecf0f1')
        failures_scale.pack(side='left', padx=5)
        
        # Wake word setting
        tk.Label(listening_frame, text="Wake Word:", font=('Arial', 10), 
                fg='#ecf0f1', bg='#2c3e50').pack(side='left', padx=(15,5))
        
        self.wake_word_var = tk.StringVar(value=self.config['WAKE_WORD']['word'])
        wake_word_entry = tk.Entry(listening_frame, textvariable=self.wake_word_var,
                                 font=('Arial', 10), width=10,
                                 bg='#34495e', fg='#ecf0f1')
        wake_word_entry.pack(side='left', padx=5)
        
        # Save settings button
        save_btn = tk.Button(listening_frame, text="💾 Save Settings", 
                           command=self.save_settings,
                           font=('Arial', 9), bg='#f39c12', fg='white',
                           relief='raised', bd=2)
        save_btn.pack(side='right', padx=5)
    
    def log(self, message):
        """Log message to console with color coding"""
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        
        # Color coding based on message type
        if message.startswith("❌") or "ERROR" in message.upper():
            color_tag = "error"
        elif message.startswith("✅") or "SUCCESS" in message.upper():
            color_tag = "success"
        elif message.startswith("⚠️") or "WARNING" in message.upper():
            color_tag = "warning"
        elif message.startswith("🎤") or "LISTENING" in message.upper():
            color_tag = "listening"
        else:
            color_tag = "info"
        
        # Configure text tags for colors
        self.console.tag_configure("error", foreground="#e74c3c")
        self.console.tag_configure("success", foreground="#27ae60")
        self.console.tag_configure("warning", foreground="#f39c12")
        self.console.tag_configure("listening", foreground="#3498db")
        self.console.tag_configure("info", foreground="#00ff00")
        
        full_message = f"[{timestamp}] {message}\n"
        self.console.insert(tk.END, full_message, color_tag)
        self.console.see(tk.END)
        self.root.update_idletasks()
    
    def update_time(self):
        """Update time display"""
        current_time = datetime.datetime.now().strftime("%H:%M:%S")
        self.time_label.config(text=f"🕐 {current_time}")
        self.root.after(1000, self.update_time)
    
    def update_attempts_display(self):
        """Update failed attempts display"""
        self.attempts_label.config(text=f"Attempts: {self.failed_attempts}/{self.max_failed_attempts}")
        if self.failed_attempts >= self.max_failed_attempts - 1:
            self.attempts_label.config(fg='#e74c3c')
        elif self.failed_attempts >= self.max_failed_attempts // 2:
            self.attempts_label.config(fg='#f39c12')
        else:
            self.attempts_label.config(fg='#27ae60')
    
    def reset_attempts(self):
        """Reset failed attempts counter"""
        self.failed_attempts = 0
        self.max_failed_attempts = self.max_failures_var.get()
        self.update_attempts_display()
        self.log("🔄 Failed attempts counter reset")
        if self.is_active:
            self.say("I've reset my listening attempts. What can I do for you?")
    
    def save_settings(self):
        """Save current settings"""
        self.config['VOICE']['rate'] = str(self.speed_var.get())
        self.config['VOICE']['voice_index'] = str(self.voice_var.get().split()[-1])
        self.config['LISTENING']['timeout'] = str(self.timeout_var.get())
        self.config['LISTENING']['max_failures'] = str(self.max_failures_var.get())
        self.config['WAKE_WORD']['word'] = self.wake_word_var.get().lower()
        self.save_config()
        self.max_failed_attempts = self.max_failures_var.get()
        self.log("⚙️ Settings saved successfully")
        messagebox.showinfo("Settings", "Settings saved successfully!")
    
    def update_apps_display(self):
        """Update the opened applications display"""
        self.apps_display.config(state='normal')
        self.apps_display.delete('1.0', 'end')
        
        display_lines = []
        
        # Show opened apps
        if self.opened_apps:
            app_items = []
            for app, pids in self.opened_apps.items():
                if pids:  # Only show if there are active PIDs
                    app_items.append(f"{app}({len(pids)})")
            if app_items:
                display_lines.append(f"📱 Apps: {', '.join(app_items)}")
        
        # Show opened websites
        if self.opened_websites:
            site_list = list(self.opened_websites.keys())
            display_lines.append(f"🌐 Websites: {', '.join(site_list)}")
        
        if not display_lines:
            display_text = "No applications opened yet..."
        else:
            display_text = '\n'.join(display_lines)
        
        self.apps_display.insert('1.0', display_text)
        self.apps_display.config(state='disabled')
    
    def open_website(self, site_name, url):
        """Open website and track it"""
        webbrowser.open(url)
        self.opened_websites[site_name] = {
            'url': url,
            'opened_at': datetime.datetime.now()
        }
        self.log(f"🌐 Opened {site_name}")
        self.update_apps_display()
    
    def say(self, text, rate=None, volume=1.0):
        """Text-to-speech with GUI integration"""
        if rate is None:
            rate = int(self.config['VOICE']['rate'])
        
        self.engine.setProperty('rate', rate)
        self.engine.setProperty('volume', volume)
        
        try:
            voice_index = int(self.config['VOICE']['voice_index'])
            if 0 <= voice_index < len(self.voices):
                self.engine.setProperty('voice', self.voices[voice_index].id)
        except:
            pass
        
        self.log(f"🔊 AI: {text}")
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except:
            self.log("❌ Text-to-speech error")
    
    def listen(self, timeout=None, phrase_time_limit=None):
        """Enhanced listen function with better error handling"""
        if timeout is None:
            timeout = self.timeout_var.get()
        if phrase_time_limit is None:
            phrase_time_limit = min(timeout - 2, 10)
        
        r = sr.Recognizer()
        r.energy_threshold = 4000
        r.dynamic_energy_threshold = True
        
        with sr.Microphone() as source:
            self.listening_label.config(text="🎤 Listening...", fg='#e67e22')
            self.root.update_idletasks()
            
            try:
                r.adjust_for_ambient_noise(source, duration=1)
                audio = r.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            except sr.WaitTimeoutError:
                self.listening_label.config(text="🎤 Timeout", fg='#e74c3c')
                return ""
        
        self.listening_label.config(text="🎤 Processing...", fg='#f39c12')
        self.root.update_idletasks()
        
        try:
            query = r.recognize_google(audio, language='en-US')
            self.log(f"👤 User: {query}")
            self.listening_label.config(text="🎤 Ready", fg='#27ae60')
            return query.lower()
        except sr.UnknownValueError:
            self.listening_label.config(text="🎤 Not understood", fg='#e74c3c')
            return ""
        except sr.RequestError as e:
            self.log(f"❌ Speech recognition error: {str(e)}")
            self.listening_label.config(text="🎤 Error", fg='#e74c3c')
            return ""
    
    def wake_word_detected(self, query):
        """Check for wake word"""
        wake_word = self.wake_word_var.get().lower()
        wake_words = [wake_word, f"hey {wake_word}", f"{wake_word} ai"]
        return any(wake in query.lower() for wake in wake_words)
    
    def get_process_by_name(self, name):
        """Get all processes matching the given name"""
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'exe']):
            try:
                if name.lower() in proc.info['name'].lower():
                    processes.append(proc)
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        return processes
    
    def close_process_by_name(self, process_name, gentle=True):
        """Close processes by name using AppCloser"""
        closed_count = self.app_closer.close_app_by_name(process_name, gentle=gentle)
        if closed_count > 0:
            self.log(f"✅ Closed {process_name} ({closed_count} instance(s))")
        return closed_count

    def close_application(self, app_name):
        """Close a specific application using AppCloser"""
        app_processes = {
            "notepad": "notepad",
            "calculator": "calculatorapp", 
            "calc": "calculatorapp",
            "vs code": "code",
            "word": "winword",
            "excel": "excel", 
            "powerpoint": "powerpnt",
            "task manager": "taskmgr",
            "cmd": "cmd",
            "command prompt": "cmd"
        }
        process_name = app_processes.get(app_name.lower(), app_name)
        count = self.app_closer.close_app_by_name(process_name)
        # Try alternative calculator name
        if count == 0 and app_name.lower() in ["calculator", "calc"]:
            count = self.app_closer.close_app_by_name("calculator")
        if count > 0:
            if app_name in self.opened_apps:
                del self.opened_apps[app_name]
            self.log(f"✅ Successfully closed {app_name}")
            return True
        else:
            self.log(f"❌ Could not find or close {app_name}")
            return False
    
    def close_all_applications(self):
        """Close all applications opened by the AI"""
        closed_apps = []
        closed_websites = []
        
        # Close tracked applications
        for app_name in list(self.opened_apps.keys()):
            if self.close_application(app_name):
                closed_apps.append(app_name)
        
        # Close browser/websites
        if self.close_browser_tabs():
            closed_websites = list(self.opened_websites.keys())
            self.opened_websites.clear()
        
        total_closed = len(closed_apps) + len(closed_websites)
        
        if total_closed > 0:
            message = f"Closed {len(closed_apps)} applications"
            if closed_websites:
                message += f" and {len(closed_websites)} browser windows"
            self.say(message)
            self.log(f"🧹 {message}")
        else:
            self.say("No applications were found to close")
            self.log("🧹 No applications to close")
        
        self.update_apps_display()
    
    def open_app(self, app_name):
        """Open applications with tracking"""
        apps = {
            "notepad": "notepad.exe",
            "calculator": "calc.exe",
            "vs code": "code",
            "word": "winword",
            "excel": "excel",
            "powerpoint": "powerpnt"
        }
        if app_name in apps:
            try:
                # Store current process count before opening
                old_processes = self.get_process_by_name(apps[app_name].split('.')[0])
                old_pids = [p.pid for p in old_processes]
                
                # Open the application
                os.system(apps[app_name])
                time.sleep(2)  # Wait for app to start
                
                # Get new processes
                new_processes = self.get_process_by_name(apps[app_name].split('.')[0])
                new_pids = [p.pid for p in new_processes if p.pid not in old_pids]
                
                # Track the opened app
                if app_name not in self.opened_apps:
                    self.opened_apps[app_name] = []
                self.opened_apps[app_name].extend(new_pids)
                
                self.say(f"Opening {app_name}")
                self.log(f"✅ Opened {app_name}")
                self.update_apps_display()
            except Exception as e:
                self.log(f"❌ Failed to open {app_name}: {str(e)}")
        else:
            self.say("App not found in my list.")
            self.log(f"❌ App '{app_name}' not found")
    
    def system_control(self, command):
        """System control with confirmations"""
        if "shutdown" in command:
            if messagebox.askyesno("Confirm", "Are you sure you want to shutdown?"):
                self.say("Shutting down your system.")
                os.system("shutdown /s /t 5")
        elif "restart" in command:
            if messagebox.askyesno("Confirm", "Are you sure you want to restart?"):
                self.say("Restarting your system.")
                os.system("shutdown /r /t 5")
        elif "log off" in command or "sign out" in command:
            if messagebox.askyesno("Confirm", "Are you sure you want to sign out?"):
                self.say("Signing out.")
                os.system("shutdown /l")
        elif "lock" in command:
            self.say("Locking your computer.")
            ctypes.windll.user32.LockWorkStation()
        elif "sleep" in command:
            self.say("Putting system to sleep.")
            os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
    
    def volume_control(self, command):
        """Volume control with feedback"""
        if "increase volume" in command or "volume up" in command:
            pyautogui.press("volumeup")
            self.say("Volume increased")
            self.log("🔊 Volume increased")
        elif "decrease volume" in command or "volume down" in command:
            pyautogui.press("volumedown")
            self.say("Volume decreased")
            self.log("🔉 Volume decreased")
        elif "mute" in command:
            pyautogui.press("volumemute")
            self.say("Volume muted")
            self.log("🔇 Volume muted")
    
    def open_windows_tools(self, command):
        """Open Windows tools with tracking"""
        try:
            tool_name = ""
            if "task manager" in command:
                os.system("taskmgr")
                tool_name = "task manager"
            elif "control panel" in command:
                os.system("control")
                tool_name = "control panel"
            elif "command prompt" in command or "cmd" in command:
                os.system("start cmd")
                tool_name = "cmd"
            elif "settings" in command:
                os.system("start ms-settings:")
                tool_name = "settings"
            
            if tool_name:
                # Track opened tool
                if tool_name not in self.opened_apps:
                    self.opened_apps[tool_name] = []
                
                self.log(f"✅ Opened {tool_name}")
                self.update_apps_display()
        except Exception as e:
            self.log(f"❌ Error opening tool: {str(e)}")
    
    def open_file_or_folder(self, path):
        """Open files or folders"""
        if os.path.exists(path):
            os.startfile(path)
            self.say("Opened successfully")
            self.log(f"✅ Opened: {path}")
        else:
            self.say("Sorry, I could not find that file or folder.")
            self.log(f"❌ Path not found: {path}")
        """Handle various close commands"""
    def handle_close_command(self, command):
        command = command.lower().strip()
        
        # Close all applications
        if "close all" in command or "close everything" in command:
            self.close_all_applications()
            return True
        
        # Close browser/websites
        if any(word in command for word in ["close browser", "close chrome", "close firefox", "close edge"]):
            # Actually close browser processes
            closed_any = False
            for browser in ["chrome", "firefox", "msedge", "opera", "brave"]:
                count = self.close_process_by_name(browser)
                if count > 0:
                    closed_any = True
                    self.log(f"🌐 Closed {count} {browser} process(es)")
            if closed_any:
                self.opened_websites.clear()
                self.browser_processes.clear()
                self.say("Closed browser windows")
            else:
                self.say("No browser windows found")
            self.update_apps_display()
            return True
        
        # Close specific websites
        website_patterns = {
            "google": ["close google"],
            "youtube": ["close youtube"],
            "spotify": ["close spotify"],
            "chatgpt": ["close chatgpt", "close chat gpt"],
            "github": ["close github"],
            "stackoverflow": ["close stackoverflow", "close stack overflow"]
        }
        
        for site, patterns in website_patterns.items():
            if any(pattern in command for pattern in patterns):
                if site in self.opened_websites:
                    # Try to close the browser process as well
                    for browser in ["chrome", "firefox", "msedge", "opera", "brave"]:
                        self.close_process_by_name(browser)
                    del self.opened_websites[site]
                    self.say(f"Closed {site}")
                else:
                    self.say(f"{site} is not currently open")
                self.update_apps_display()
                return True
        
        # Close specific applications
        app_patterns = {
            "notepad": ["close notepad", "close note"],
            "calculator": ["close calculator", "close calc"],
            "vs code": ["close vs code", "close visual studio code", "close code"],
            "word": ["close word"],
            "excel": ["close excel"],
            "powerpoint": ["close powerpoint", "close power point"],
            "task manager": ["close task manager"],
            "cmd": ["close cmd", "close command prompt"],
            "settings": ["close settings"]
        }
        
        for app, patterns in app_patterns.items():
            if any(pattern in command for pattern in patterns):
                if self.close_application(app):
                    self.say(f"Closed {app}")
                else:
                    self.say(f"{app} is not currently running")
                self.update_apps_display()
                return True
        
        # Generic close command
        if command.startswith("close "):
            app_name = command.replace("close ", "").strip()
            # Try to close as application first
            if self.close_application(app_name):
                self.say(f"Closed {app_name}")
            else:
                # Try to close as browser tab
                for browser in ["chrome", "firefox", "msedge", "opera", "brave"]:
                    self.close_process_by_name(browser)
                if app_name in self.opened_websites:
                    del self.opened_websites[app_name]
                    self.say(f"Closed {app_name}")
                else:
                    self.say(f"Could not find or close {app_name}")
            self.update_apps_display()
            return True
        
        return False
    
    def process_command(self, command):
        """Process voice commands with enhanced functionality and better staying active"""
        if command == "":
            self.failed_attempts += 1
            self.update_attempts_display()
            self.log(f"⚠️ No command heard (attempt {self.failed_attempts}/{self.max_failed_attempts})")
            
            if self.failed_attempts >= self.max_failed_attempts:
                self.say("I haven't heard any commands for a while. Going back to wake word mode. Say the wake word to reactivate me.")
                return False
            else:
                responses = [
                    "I'm still here. What would you like me to do?",
                    "I'm listening. Please give me a command.",
                    "Still active. How can I help you?",
                    "I'm ready for your command."
                ]
                self.say(responses[self.failed_attempts % len(responses)])
                return True
        
        # Reset failed attempts on successful command
        self.failed_attempts = 0
        self.update_attempts_display()
        self.last_command_time = time.time()
        
        self.log(f"🔍 Processing: {command}")
        
        # Exit commands
        if any(word in command for word in ["stop", "exit", "bye", "goodbye", "sleep mode"]):
            self.say("Going back to wake word mode. Say the wake word whenever you need me.")
            return False
        
        # Stay active commands
        elif any(phrase in command for phrase in ["stay active", "keep listening", "don't sleep"]):
            self.say("I'll keep listening for more commands. What can I do for you?")
            self.failed_attempts = 0  # Reset counter
            return True
        
        elif any(phrase in command for phrase in ["are you there", "hello", "hi"]):
            self.say("Yes, I'm here and ready to help!")
            return True
        
        elif "help" in command:
            self.say("I can open and close apps, browse websites, control volume, tell time, manage your system, and much more. What would you like me to do?")
            return True
        
        elif "what can you do" in command or "your capabilities" in command:
            self.say("I can open applications like notepad and calculator, browse websites, control your system volume, tell you the time and date, close applications, and manage system functions. Just ask me!")
            return True
        
        # Close commands
        elif "close" in command:
            if self.handle_close_command(command):
                self.say("What else can I help you with?")
            return True
        
        # Websites
        elif any(site in command for site in ["youtube", "google", "spotify", "coding ninjas", "chatgpt", "github", "stackoverflow"]):
            websites = {
                "youtube": "https://www.youtube.com",
                "google": "https://www.google.com",
                "spotify": "https://www.spotify.com",
                "coding ninjas": "https://www.codingninjas.com",
                "chatgpt": "https://chat.openai.com",
                "github": "https://github.com",
                "stackoverflow": "https://stackoverflow.com"
            }
            
            for site, url in websites.items():
                if site in command:
                    self.open_website(site, url)
                    self.say(f"Opening {site}. What else can I do for you?")
                    break
            return True
        
        # Music
        elif "music" in command:
            music_path = self.config['PATHS']['music']
            if os.path.exists(music_path):
                self.open_file_or_folder(music_path)
                self.say("Opening music folder. Anything else?")
            else:
                self.say("Music folder not found. Would you like me to help you with something else?")
            return True
        
        # Time and Date
        elif "time" in command:
            current_time = datetime.datetime.now().strftime("%H:%M:%S")
            self.say(f"The time is {current_time}. What else can I help you with?")
            return True
        
        elif "date" in command:
            current_date = datetime.datetime.now().strftime("%A, %B %d, %Y")
            self.say(f"Today is {current_date}. Anything else?")
            return True
        
        # Applications
        elif any(word in command for word in ["notepad", "note"]):
            self.open_app("notepad")
            self.say("What else can I do for you?")
            return True
        elif any(word in command for word in ["calculator", "calc"]):
            self.open_app("calculator")
            self.say("Anything else I can help with?")
            return True
        elif "vs code" in command or "visual studio code" in command:
            self.open_app("vs code")
            self.say("What's next?")
            return True
        elif "word" in command and "password" not in command:
            self.open_app("word")
            self.say("What else can I help you with?")
            return True
        elif "excel" in command:
            self.open_app("excel")
            self.say("Anything else?")
            return True
        elif "powerpoint" in command:
            self.open_app("powerpoint")
            self.say("What else can I do for you?")
            return True
        
        # System controls
        elif any(x in command for x in ["shutdown", "restart", "log off", "lock", "sleep"]):
            self.system_control(command)
            return True
        
        # Volume controls
        elif any(x in command for x in ["volume up", "volume down", "increase volume", "decrease volume", "mute"]):
            self.volume_control(command)
            self.say("What else can I help you with?")
            return True
        
        # Windows tools
        elif any(x in command for x in ["task manager", "control panel", "command prompt", "cmd", "settings"]):
            self.open_windows_tools(command)
            self.say("Anything else I can do for you?")
            return True
        
        # File/Folder access
        elif "downloads" in command:
            self.open_file_or_folder(self.config['PATHS']['downloads'])
            self.say("What else can I help you with?")
            return True
        elif "documents" in command:
            self.open_file_or_folder(self.config['PATHS']['documents'])
            self.say("Anything else?")
            return True
        
        # System information
        elif "battery" in command:
            try:
                battery = psutil.sensors_battery()
                if battery:
                    percent = battery.percent
                    plugged = "plugged in" if battery.power_plugged else "not plugged in"
                    self.say(f"Battery is at {percent} percent and {plugged}. What else can I help you with?")
                    self.log(f"🔋 Battery: {percent}% ({plugged})")
                else:
                    self.say("Battery information not available. Anything else I can do?")
            except:
                self.say("Could not get battery information. What else can I help you with?")
            return True
        
        # Unknown command
        else:
            responses = [
                "I didn't understand that command. Try saying 'help' to see what I can do, or give me another command.",
                "Sorry, I don't recognize that command. Would you like to try something else?",
                "I'm not sure what you mean. Try asking for help or give me a different command.",
                "That command isn't clear to me. What else can I help you with?"
            ]
            self.say(responses[len(command) % len(responses)])
            self.log("❓ Unknown command")
            return True
    
    def listening_loop(self):
        """Enhanced listening loop with better idle management"""
        self.say("Hello, I am your enhanced Desktop Nexa AI Assistant. Listening for wake word.")  # Changed name
        
        while self.is_listening:
            if not self.is_active:
                # Wait for wake word
                self.log("🎯 Waiting for wake word...")
                query = self.listen(timeout=30, phrase_time_limit=10)
                
                if query and self.wake_word_detected(query):
                    self.is_active = True
                    self.failed_attempts = 0
                    self.update_attempts_display()
                    self.status_label.config(text="● ACTIVE", fg='#27ae60')
                    self.say("Yes, I am listening. You can give me commands now.")
                    self.log("🎯 AI Activated - Ready for commands")
                elif query != "":
                    self.log(f"🔍 Heard '{query}' but waiting for wake word")
            else:
                # Process commands
                self.log("🎤 Ready for command...")
                command = self.listen()
                continue_listening = self.process_command(command)
                
                if not continue_listening:
                    self.is_active = False
                    self.failed_attempts = 0
                    self.update_attempts_display()
                    self.status_label.config(text="● IDLE", fg='#e74c3c')
                    self.log("😴 AI went to idle mode")
            
            # Small delay to prevent excessive CPU usage
            time.sleep(0.1)
    
    def start_ai(self):
        """Start the AI assistant"""
        if not self.is_listening:
            self.is_listening = True
            self.failed_attempts = 0
            self.max_failed_attempts = self.max_failures_var.get()
            self.update_attempts_display()
            
            self.start_btn.config(state='disabled')
            self.stop_btn.config(state='normal')
            self.status_label.config(text="● IDLE", fg='#f39c12')
            self.listening_label.config(text="🎤 Ready", fg='#27ae60')
            
            self.listening_thread = threading.Thread(target=self.listening_loop, daemon=True)
            self.listening_thread.start()
            
            self.log("🚀 Desktop Nexa AI Assistant Started with Enhanced Features")  # Changed name
            self.log(f"⚙️ Settings: Timeout={self.timeout_var.get()}s, Max Failures={self.max_failed_attempts}, Wake Word='{self.wake_word_var.get()}'")
    
    def stop_ai(self):
        """Stop the AI assistant"""
        self.is_listening = False
        self.is_active = False
        self.failed_attempts = 0
        self.update_attempts_display()
        
        self.start_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        self.status_label.config(text="● STOPPED", fg='#e74c3c')
        self.listening_label.config(text="🎤 Stopped", fg='#95a5a6')
        self.log("⏹️ Desktop AI Assistant Stopped")
    
    def close_last_opened(self):
        """Close the last opened application or website"""
        if self.opened_websites:
            last_website = list(self.opened_websites.keys())[-1]
            self.close_browser_tabs(last_website)
            self.say(f"Closed {last_website}")
        elif self.opened_apps:
            last_app = list(self.opened_apps.keys())[-1]
            self.close_application(last_app)
            self.say(f"Closed {last_app}")
        else:
            self.say("No applications to close")
        self.update_apps_display()

def main():
    root = tk.Tk()
    app = DesktopAIGUI(root)
    
    # Handle window closing
    def on_closing():
        app.stop_ai()
        root.destroy()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    
    # Center window on screen
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')
    
    root.mainloop()

if __name__ == "__main__":
    main()