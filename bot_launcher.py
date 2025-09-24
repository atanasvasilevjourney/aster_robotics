"""
Bot Launcher for Aster Exchange
Manages multiple trading bots for maximum RH points generation
"""

import sys
import os
import time
import subprocess
import threading
from datetime import datetime
from termcolor import colored
import colorama
from colorama import Fore, Back, Style

# Initialize colorama
colorama.init(autoreset=True)

class BotLauncher:
    def __init__(self):
        self.bots = {
            'zscore': {
                'file': 'zscore_mean_reversion_bot.py',
                'name': 'Z-Score Mean Reversion',
                'description': 'Mean reversion strategy based on Z-Score analysis',
                'enabled': True
            },
            'volume': {
                'file': 'volume_farming_bot.py',
                'name': 'Volume Farming',
                'description': 'High-frequency volume generation for RH points',
                'enabled': True
            },
            'multi': {
                'file': 'multi_strategy_bot.py',
                'name': 'Multi-Strategy',
                'description': 'Combined Z-Score and Volume strategies',
                'enabled': True
            },
            'generator': {
                'file': 'aster_volume_generator.py',
                'name': 'Volume Generator',
                'description': 'High-frequency buy-sell cycles for maximum volume',
                'enabled': True
            },
            'hft': {
                'file': 'aster_high_frequency_bot.py',
                'name': 'High-Frequency Trading',
                'description': 'Ultra-fast volume generation with threading',
                'enabled': True
            }
        }
        
        self.running_bots = {}
        self.bot_threads = {}
        
        print(f"{Fore.CYAN}🚀 Aster Exchange Bot Launcher")
        print(f"{Fore.CYAN}{'='*60}")
    
    def display_menu(self):
        """Display the main menu"""
        print(f"\n{Fore.CYAN}📋 Available Bots:")
        print(f"{Fore.CYAN}{'='*40}")
        
        for bot_id, bot_info in self.bots.items():
            status = "🟢 RUNNING" if bot_id in self.running_bots else "🔴 STOPPED"
            print(f"{Fore.YELLOW}{bot_id.upper()}: {bot_info['name']}")
            print(f"{Fore.CYAN}   {bot_info['description']}")
            print(f"{Fore.CYAN}   Status: {status}")
            print(f"{Fore.CYAN}   File: {bot_info['file']}")
            print()
    
    def start_bot(self, bot_id):
        """Start a specific bot"""
        if bot_id not in self.bots:
            print(f"{Fore.RED}❌ Unknown bot: {bot_id}")
            return False
        
        if bot_id in self.running_bots:
            print(f"{Fore.YELLOW}⚠️ Bot {bot_id} is already running")
            return False
        
        try:
            bot_info = self.bots[bot_id]
            print(f"{Fore.GREEN}🚀 Starting {bot_info['name']}...")
            
            # Start bot in a separate process
            process = subprocess.Popen(
                [sys.executable, bot_info['file']],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            self.running_bots[bot_id] = process
            print(f"{Fore.GREEN}✅ {bot_info['name']} started successfully")
            return True
            
        except Exception as e:
            print(f"{Fore.RED}❌ Error starting bot {bot_id}: {e}")
            return False
    
    def stop_bot(self, bot_id):
        """Stop a specific bot"""
        if bot_id not in self.running_bots:
            print(f"{Fore.YELLOW}⚠️ Bot {bot_id} is not running")
            return False
        
        try:
            process = self.running_bots[bot_id]
            process.terminate()
            process.wait(timeout=5)
            
            del self.running_bots[bot_id]
            print(f"{Fore.GREEN}✅ Bot {bot_id} stopped successfully")
            return True
            
        except Exception as e:
            print(f"{Fore.RED}❌ Error stopping bot {bot_id}: {e}")
            return False
    
    def stop_all_bots(self):
        """Stop all running bots"""
        print(f"{Fore.YELLOW}🛑 Stopping all bots...")
        
        for bot_id in list(self.running_bots.keys()):
            self.stop_bot(bot_id)
        
        print(f"{Fore.GREEN}✅ All bots stopped")
    
    def check_bot_status(self):
        """Check status of all bots"""
        print(f"\n{Fore.CYAN}📊 Bot Status Check:")
        print(f"{Fore.CYAN}{'='*40}")
        
        for bot_id, process in self.running_bots.items():
            if process.poll() is None:
                print(f"{Fore.GREEN}✅ {bot_id}: Running (PID: {process.pid})")
            else:
                print(f"{Fore.RED}❌ {bot_id}: Stopped (Exit code: {process.returncode})")
                # Remove stopped bot from tracking
                del self.running_bots[bot_id]
    
    def restart_bot(self, bot_id):
        """Restart a specific bot"""
        print(f"{Fore.YELLOW}🔄 Restarting bot {bot_id}...")
        
        if bot_id in self.running_bots:
            self.stop_bot(bot_id)
            time.sleep(2)
        
        self.start_bot(bot_id)
    
    def show_logs(self, bot_id):
        """Show logs for a specific bot"""
        if bot_id not in self.running_bots:
            print(f"{Fore.YELLOW}⚠️ Bot {bot_id} is not running")
            return
        
        process = self.running_bots[bot_id]
        print(f"{Fore.CYAN}📋 Logs for {bot_id}:")
        print(f"{Fore.CYAN}{'='*40}")
        
        try:
            # Read recent output
            stdout, stderr = process.communicate(timeout=1)
            if stdout:
                print(stdout)
            if stderr:
                print(f"{Fore.RED}Errors: {stderr}")
        except subprocess.TimeoutExpired:
            print(f"{Fore.YELLOW}No recent output")
        except Exception as e:
            print(f"{Fore.RED}❌ Error reading logs: {e}")
    
    def run_interactive_mode(self):
        """Run the launcher in interactive mode"""
        while True:
            try:
                print(f"\n{Fore.CYAN}🎮 Bot Launcher Menu:")
                print(f"{Fore.CYAN}{'='*40}")
                print(f"{Fore.YELLOW}1. Start Bot")
                print(f"{Fore.YELLOW}2. Stop Bot")
                print(f"{Fore.YELLOW}3. Restart Bot")
                print(f"{Fore.YELLOW}4. Check Status")
                print(f"{Fore.YELLOW}5. Show Logs")
                print(f"{Fore.YELLOW}6. Start All Bots")
                print(f"{Fore.YELLOW}7. Stop All Bots")
                print(f"{Fore.YELLOW}8. Display Menu")
                print(f"{Fore.YELLOW}9. Exit")
                
                choice = input(f"\n{Fore.CYAN}Enter your choice (1-9): ").strip()
                
                if choice == '1':
                    self.display_menu()
                    bot_id = input(f"{Fore.CYAN}Enter bot ID to start: ").strip().lower()
                    self.start_bot(bot_id)
                
                elif choice == '2':
                    if self.running_bots:
                        print(f"{Fore.CYAN}Running bots: {', '.join(self.running_bots.keys())}")
                        bot_id = input(f"{Fore.CYAN}Enter bot ID to stop: ").strip().lower()
                        self.stop_bot(bot_id)
                    else:
                        print(f"{Fore.YELLOW}⚠️ No bots are running")
                
                elif choice == '3':
                    if self.running_bots:
                        print(f"{Fore.CYAN}Running bots: {', '.join(self.running_bots.keys())}")
                        bot_id = input(f"{Fore.CYAN}Enter bot ID to restart: ").strip().lower()
                        self.restart_bot(bot_id)
                    else:
                        print(f"{Fore.YELLOW}⚠️ No bots are running")
                
                elif choice == '4':
                    self.check_bot_status()
                
                elif choice == '5':
                    if self.running_bots:
                        print(f"{Fore.CYAN}Running bots: {', '.join(self.running_bots.keys())}")
                        bot_id = input(f"{Fore.CYAN}Enter bot ID for logs: ").strip().lower()
                        self.show_logs(bot_id)
                    else:
                        print(f"{Fore.YELLOW}⚠️ No bots are running")
                
                elif choice == '6':
                    print(f"{Fore.GREEN}🚀 Starting all bots...")
                    for bot_id in self.bots.keys():
                        if self.bots[bot_id]['enabled']:
                            self.start_bot(bot_id)
                            time.sleep(2)
                
                elif choice == '7':
                    self.stop_all_bots()
                
                elif choice == '8':
                    self.display_menu()
                
                elif choice == '9':
                    print(f"{Fore.YELLOW}🛑 Stopping all bots and exiting...")
                    self.stop_all_bots()
                    break
                
                else:
                    print(f"{Fore.RED}❌ Invalid choice. Please enter 1-9.")
                
            except KeyboardInterrupt:
                print(f"\n{Fore.YELLOW}⏹️ Interrupted by user")
                self.stop_all_bots()
                break
            except Exception as e:
                print(f"{Fore.RED}❌ Error: {e}")
    
    def run_auto_mode(self):
        """Run all bots automatically"""
        print(f"{Fore.GREEN}🚀 Auto Mode: Starting all enabled bots...")
        
        for bot_id, bot_info in self.bots.items():
            if bot_info['enabled']:
                self.start_bot(bot_id)
                time.sleep(3)  # Stagger bot starts
        
        print(f"{Fore.GREEN}✅ All bots started. Press Ctrl+C to stop.")
        
        try:
            while True:
                self.check_bot_status()
                time.sleep(30)  # Check status every 30 seconds
        except KeyboardInterrupt:
            print(f"\n{Fore.YELLOW}⏹️ Stopping all bots...")
            self.stop_all_bots()

def main():
    """Main function"""
    launcher = BotLauncher()
    
    print(f"{Fore.CYAN}🎯 Aster Exchange Bot Launcher")
    print(f"{Fore.CYAN}📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{Fore.CYAN}{'='*60}")
    
    if len(sys.argv) > 1 and sys.argv[1] == '--auto':
        launcher.run_auto_mode()
    else:
        launcher.run_interactive_mode()

if __name__ == "__main__":
    main()
