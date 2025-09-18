"""
Closing Module for Desktop AI
This module provides comprehensive closing capabilities for applications and websites
"""

import psutil
import os
import time
import subprocess

class AppCloser:
    def __init__(self):
        self.opened_apps = {}  # Track opened applications
        self.opened_websites = {}  # Track opened websites
    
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
        """Close processes by name with gentle/force options"""
        closed_count = 0
        processes = self.get_process_by_name(process_name)
        
        for proc in processes:
            try:
                if gentle:
                    proc.terminate()  # Gentle close
                    proc.wait(timeout=3)  # Wait up to 3 seconds
                else:
                    proc.kill()  # Force close
                closed_count += 1
                print(f"✅ Closed {proc.info['name']} (PID: {proc.info['pid']})")
            except (psutil.NoSuchProcess, psutil.TimeoutExpired, psutil.AccessDenied):
                if not gentle:
                    try:
                        proc.kill()
                        closed_count += 1
                    except:
                        pass
        
        return closed_count
    
    def close_app_by_name(self, process_name, gentle=True):
        """Alias for close_process_by_name for compatibility with gui_main.py"""
        return self.close_process_by_name(process_name, gentle=gentle)
    
    def close_browser_tabs(self, website_name=None):
        """Close browser windows or specific tabs"""
        browser_names = ['chrome', 'firefox', 'edge', 'opera', 'brave', 'msedge']
        closed_any = False
        
        for browser in browser_names:
            count = self.close_process_by_name(browser)
            if count > 0:
                closed_any = True
                print(f"🌐 Closed {count} {browser} process(es)")
        
        if closed_any:
            if website_name and website_name in self.opened_websites:
                del self.opened_websites[website_name]
            else:
                self.opened_websites.clear()
        
        return closed_any
    
    def close_application(self, app_name):
        """Close a specific application"""
        app_processes = {
            "notepad": "notepad",
            "calculator": "calculatorapp",  # Windows 10/11 calculator
            "calc": "calculatorapp",
            "vs code": "code",
            "word": "winword",
            "excel": "excel", 
            "powerpoint": "powerpnt",
            "task manager": "taskmgr",
            "cmd": "cmd",
            "command prompt": "cmd",
            "chrome": "chrome",
            "firefox": "firefox",
            "edge": "msedge",
            "music": "music"
        }
        
        # Try exact match first
        process_name = app_processes.get(app_name.lower(), app_name)
        count = self.close_process_by_name(process_name)
        
        # If no exact match, try alternative calculator name
        if count == 0 and app_name.lower() in ["calculator", "calc"]:
            count = self.close_process_by_name("calculator")
        
        if count > 0:
            if app_name in self.opened_apps:
                del self.opened_apps[app_name]
            print(f"✅ Successfully closed {app_name}")
            return True
        else:
            print(f"❌ Could not find or close {app_name}")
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
                message += f" and browser windows"
            print(f"🧹 {message}")
            return True
        else:
            print("🧹 No applications to close")
            return False
    
    def handle_close_command(self, command, say_func=None):
        """Handle various close commands"""
        def say(text):
            if say_func:
                say_func(text)
            else:
                print(f"🔊 {text}")
        
        command = command.lower().strip()
        
        # Close all applications
        if "close all" in command or "close everything" in command:
            self.close_all_applications()
            say("Closed all applications")
            return True
        
        # Close browser/websites
        if any(word in command for word in ["close browser", "close chrome", "close firefox", "close edge"]):
            if self.close_browser_tabs():
                say("Closed browser windows")
            else:
                say("No browser windows found")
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
                if self.close_browser_tabs(site):
                    say(f"Closed {site}")
                else:
                    say(f"No browser windows found")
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
            "chrome": ["close chrome"],
            "firefox": ["close firefox"],
            "edge": ["close edge"]
        }
        
        for app, patterns in app_patterns.items():
            if any(pattern in command for pattern in patterns):
                if self.close_application(app):
                    say(f"Closed {app}")
                else:
                    say(f"{app} is not currently running")
                return True
        
        # Generic close command
        if command.startswith("close "):
            app_name = command.replace("close ", "").strip()
            if self.close_application(app_name):
                say(f"Closed {app_name}")
            else:
                say(f"Could not find or close {app_name}")
            return True
        
        # If no specific close command matched
        say("Please specify what you want to close")
        return False

# Example usage and testing
if __name__ == "__main__":
    closer = AppCloser()
    
    print("🧪 Testing AppCloser module...")
    
    # Test commands
    test_commands = [
        "close notepad",
        "close calculator", 
        "close browser",
        "close chrome",
        "close all",
        "close google",
        "close vs code"
    ]
    
    print("\n📋 Supported close commands:")
    for cmd in test_commands:
        print(f"  • {cmd}")
    
    print("\n💡 To integrate with your main.py:")
    print("1. Import: from closing_module import AppCloser")
    print("2. Initialize: closer = AppCloser()")
    print("3. Use: closer.handle_close_command(command, say_function)")
    
    # Interactive test
    print("\n🎮 Interactive Test Mode (type 'quit' to exit):")
    while True:
        try:
            user_input = input("\nEnter a close command: ").strip()
            if user_input.lower() in ['quit', 'exit', 'q']:
                break
            if user_input:
                closer.handle_close_command(user_input)
        except KeyboardInterrupt:
            break
    
    print("\n👋 AppCloser test complete!")