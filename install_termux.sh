#!/data/data/com.termux/files/usr/bin/bash
# TradeEasy one-shot installer for Termux (Android).
# Usage:  bash install_termux.sh   then:  python server.py
set -e

echo "==> Updating Termux packages..."
pkg update -y && pkg upgrade -y

echo "==> Installing Python and prebuilt scientific packages..."
pkg install -y python python-numpy python-pandas python-lxml git

echo "==> Installing TradeEasy dependencies..."
pip install --upgrade pip
pip install flask requests multitasking peewee frozendict beautifulsoup4 html5lib platformdirs pytz protobuf
# yfinance without curl_cffi (curl_cffi needs glibc wheels that Android lacks);
# yfinance falls back to plain requests automatically.
pip install yfinance --no-deps

echo ""
echo "==> Done! Start the app with:"
echo "      python server.py"
echo "    then open  http://localhost:8000  in Chrome and"
echo "    menu (⋮) > 'Add to Home screen' to install it like an app."
echo ""
echo "    To keep it running when the screen is off:  termux-wake-lock"
