#!/usr/bin/env python3
# setup.py - Automated setup script for Smart Travel Planner
# Run with: python setup.py

import os
import sys
import subprocess
import shutil

GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
BLUE   = "\033[94m"
RESET  = "\033[0m"
BOLD   = "\033[1m"

def ok(msg):   print(f"  {GREEN}✅{RESET} {msg}")
def fail(msg): print(f"  {RED}❌{RESET} {msg}")
def info(msg): print(f"  {BLUE}ℹ️ {RESET} {msg}")
def warn(msg): print(f"  {YELLOW}⚠️ {RESET} {msg}")

def header(title):
    print(f"\n{BOLD}{BLUE}{'─'*55}{RESET}")
    print(f"{BOLD}{BLUE}  {title}{RESET}")
    print(f"{BOLD}{BLUE}{'─'*55}{RESET}")


def check_python():
    header("Checking Python Version")
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 9):
        fail(f"Python 3.9+ required. Found: {sys.version}")
        sys.exit(1)
    ok(f"Python {version.major}.{version.minor}.{version.micro} ✓")


def install_dependencies():
    header("Installing Dependencies")
    info("Installing from requirements.txt...")
    try:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt", "-q"],
            stdout=subprocess.DEVNULL
        )
        ok("All dependencies installed successfully")
    except subprocess.CalledProcessError as e:
        fail(f"Failed to install dependencies: {e}")
        info("Try manually: pip install -r requirements.txt")
        sys.exit(1)


def check_env_file():
    header("Checking Environment Configuration")

    if not os.path.exists(".env"):
        warn(".env file not found. Creating from .env.example...")
        if os.path.exists(".env.example"):
            shutil.copy(".env.example", ".env")
            ok(".env file created from .env.example")
        else:
            # Create minimal .env
            with open(".env", "w") as f:
                f.write("OPENAI_API_KEY=your_openai_api_key_here\n")
                f.write("OPENWEATHER_API_KEY=your_openweather_api_key_here\n")
            ok(".env file created")
    else:
        ok(".env file exists")

    # Check if keys are configured
    from dotenv import load_dotenv
    load_dotenv()

    openai_key = os.getenv("OPENAI_API_KEY", "")
    weather_key = os.getenv("OPENWEATHER_API_KEY", "")

    if not openai_key or openai_key == "your_openai_api_key_here":
        warn("OPENAI_API_KEY not configured in .env")
        warn("The RAG pipeline requires a valid OpenAI API key.")
        warn("Get one at: https://platform.openai.com/api-keys")
    else:
        ok("OPENAI_API_KEY is configured")

    if not weather_key or weather_key == "your_openweather_api_key_here":
        warn("OPENWEATHER_API_KEY not configured in .env")
        warn("Live weather will be unavailable without this key.")
        warn("Get one at: https://openweathermap.org/api")
    else:
        ok("OPENWEATHER_API_KEY is configured")


def check_knowledge_base():
    header("Checking Knowledge Base")

    required_files = [
        "knowledge_base/routes.txt",
        "knowledge_base/travel_tips.txt",
        "knowledge_base/weather.txt"
    ]

    all_ok = True
    for f in required_files:
        if os.path.exists(f):
            size = os.path.getsize(f)
            ok(f"{f} ({size:,} bytes)")
        else:
            fail(f"Missing: {f}")
            all_ok = False

    if not all_ok:
        warn("Some knowledge base files are missing.")
        warn("The RAG pipeline may not work correctly.")


def check_templates():
    header("Checking Templates")
    if os.path.exists("templates/index.html"):
        ok("templates/index.html exists")
    else:
        fail("templates/index.html not found!")


def print_next_steps():
    header("🚀 Setup Complete — Next Steps")

    print(f"""
  {BOLD}1. Configure API Keys:{RESET}
     Edit the .env file and add your keys:
     
     {YELLOW}OPENAI_API_KEY=sk-...your-key...{RESET}
     {YELLOW}OPENWEATHER_API_KEY=...your-key...{RESET}

  {BOLD}2. Start the Server:{RESET}
     {GREEN}python main.py{RESET}
     
     Or with uvicorn directly:
     {GREEN}uvicorn main:app --host 127.0.0.1 --port 8000 --reload{RESET}

  {BOLD}3. Open the App:{RESET}
     Visit: {BLUE}http://localhost:8000{RESET}

  {BOLD}4. Run Security Tests:{RESET}
     (Start server first, then in another terminal:)
     {GREEN}python security_test.py{RESET}

  {BOLD}5. API Documentation:{RESET}
     Swagger UI: {BLUE}http://localhost:8000/docs{RESET}
     ReDoc:      {BLUE}http://localhost:8000/redoc{RESET}

  {BOLD}6. Rebuild Knowledge Base Index:{RESET}
     After editing .txt files, call:
     {GREEN}POST http://localhost:8000/rebuild-index{RESET}
""")


if __name__ == "__main__":
    print(f"\n{BOLD}{'='*55}{RESET}")
    print(f"{BOLD}  🗺️  Smart Travel Planner — Setup{RESET}")
    print(f"{BOLD}{'='*55}{RESET}")

    check_python()
    install_dependencies()
    check_env_file()
    check_knowledge_base()
    check_templates()
    print_next_steps()
