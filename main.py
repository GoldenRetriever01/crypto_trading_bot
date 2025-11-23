import requests
import json
import time
import yaml
from urllib.parse import parse_qs
from Crypto.Cipher import AES

def get_crypto_symbols():

    try:
        response = requests.get("https://cryptocurrency-api-server.onrender.com/coins/list")
        content_type = response.headers.get("Content-Type", "")

        if content_type.startswith("application/json"):
            return response.json()

        elif content_type.startswith("application/x-www-form-urlencoded"):
            return parse_qs(response.text)

        elif "yaml" in content_type or content_type.startswith("text/yaml"):
            print("Warning: API returned YAML. Attempting fallback to CoinGecko list for safety.")
            try:
                cg = requests.get("https://api.coingecko.com/api/v3/coins/list", timeout=10)
                if cg.status_code == 200:
                    return cg.json()
                else:
                    print(f"CoinGecko fallback returned status {cg.status_code}")
                    return {}
            except requests.exceptions.RequestException as e:
                print(f"CoinGecko fallback failed: {e}")
                return {}

        # Fallback: try JSON parse
        try:
            return response.json()
        except ValueError:
            return {}

    except requests.exceptions.RequestException as e:
        print(f"Error fetching symbols: {e}")
        return {}


def get_crypto_price(crypto_id):

    try:
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={crypto_id}&vs_currencies=usd"
        response = requests.get(url)

        data = response.json()
        return data.get(crypto_id, {}).get("usd")
        
    except requests.exceptions.RequestException as e:
        print(f"Error fetching {crypto_id} price: {e}")
        return None

def trade_action(crypto_symbol, price, threshold):
    if price < threshold:
        print(f"{crypto_symbol} price is ${price:.2f}. Buying!")
    elif price > threshold:
        print(f"{crypto_symbol} price is ${price:.2f}. Selling!")
    else:
        print(f"{crypto_symbol} price is ${price:.2f}. Holding!")

def main():
    print("Fetching list of available cryptocurrencies...")

    crypto_response = get_crypto_symbols()
    print("Coin List from API : ", crypto_response)

    if not crypto_response:
        print("Failed to fetch available cryptocurrencies. Exiting.")
        return

    # If the API returned a wrapper dict with 'data', unwrap it
    if isinstance(crypto_response, dict) and 'data' in crypto_response:
        data = crypto_response['data']
    else:
        data = crypto_response

    # Normalize to dict mapping id -> symbol
    if isinstance(data, list):
        try:
            crypto_symbols = {coin['id']: coin.get('symbol', coin['id']) for coin in data}
            print("Data parsed as JSON format with coins list.")
        except Exception:
            print("Unexpected list format in data. Exiting.")
            return

    elif isinstance(data, dict):
        # URL-encoded format: {'id': [...], 'symbol': [...]}
        if 'id' in data and 'symbol' in data and isinstance(data['id'], list) and isinstance(data['symbol'], list):
            ids = data['id']
            symbols = data['symbol']
            crypto_symbols = {ids[i]: symbols[i] for i in range(min(len(ids), len(symbols)))}
            print("Data parsed as URL-encoded format.")
        else:
            # If it's already a mapping id->symbol
            crypto_symbols = data

    else:
        print("Unknown data format received.")
        return

    print("\nAvailable Cryptocurrencies:")
    for idx, (crypto_id, symbol) in enumerate(crypto_symbols.items(), start=1):
        print(f"{idx}. {symbol.upper()}")

    try:
        selection = input("\nEnter the numbers of the cryptocurrencies you want to track (comma-separated): ")
        selected_indices = [int(s.strip()) for s in selection.split(',') if s.strip()]

        items = list(crypto_symbols.items())
        # Validate indices
        for i in selected_indices:
            if i < 1 or i > len(items):
                raise ValueError("Selection index out of range")

        selected_cryptos = [items[i-1] for i in selected_indices]

        thresholds = {}
        for crypto_id, symbol in selected_cryptos:
            thresholds[symbol] = float(input(f"\nEnter {symbol.upper()} buy/sell threshold: $"))

        while True:
            for crypto_id, symbol in selected_cryptos:
                print(f"\nFetching {symbol.upper()} price...")
                price = get_crypto_price(crypto_id)

                if price:
                    print(f"Current {symbol.upper()} price: ${price:.2f}")
                    trade_action(symbol, price, thresholds[symbol])
                else:
                    print(f"Failed to fetch {symbol.upper()} price.")

            time.sleep(10)

    except ValueError:
        print("Invalid input! Please enter valid numbers.")
        return

if __name__ == "__main__":
    main()
