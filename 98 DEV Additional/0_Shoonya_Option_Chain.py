from datetime import datetime
import sys
import yaml
import time
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
from NorenRestApiPy.NorenApi import NorenApi

class ShoonyaApi(NorenApi):
    def __init__(self):
        super().__init__(
            host='https://api.shoonya.com/NorenWClientTP/',
            websocket='wss://api.shoonya.com/NorenWSTP/'
        )

def load_session(path="0Login/set_session.yml"):
    import os
    base_dir = os.path.dirname(os.path.abspath(__file__))
    abs_path = os.path.join(base_dir, path)
    with open(abs_path, 'r') as f:
        return yaml.safe_load(f)

def restore_session(api):
    start = time.time()
    data = load_session()
    ret = api.set_session(
        userid=data['userid'],
        password=data['password'],
        usertoken=data['usertoken']
    )
    if ret is None:
        print("❌ Session restore failed")
        sys.exit(1)
    print(f"✅ Session restored for {api._NorenApi__accountid} in {time.time() - start:.2f}s")

def get_spot(api, symbol="26000", exchange="NSE"):
    start = time.time()
    q = api.get_quotes(exchange=exchange, token=symbol)
    if not q:
        raise RuntimeError("Spot not available")
    spot = float(q['lp'])
    print(f"NIFTY Spot: {spot} (fetched in {time.time() - start:.2f}s)")
    return spot

def round_nifty_strike(spot: float) -> int:
    spot = int(round(spot))
    lv_mode = spot % 100
    lv_spot_strike = int(round(spot / 100) * 100)
    if lv_mode < 25 or lv_mode > 74:
        return lv_spot_strike
    elif lv_mode < 50:
        return lv_spot_strike + 50
    else:
        return lv_spot_strike - 50

def resolve_tradingsymbol(api, index_name, strike, opt_type="CE", exchange="NFO"):
    start = time.time()
    search_text = f"{index_name} {strike} {opt_type}"
    res = api.searchscrip(exchange=exchange, searchtext=search_text)
    if not res or 'values' not in res:
        raise RuntimeError("searchscrip failed")
    row = pd.DataFrame(res['values']).iloc[0]
    tsym = row['tsym']
    token = row.get('token', '')
    # Try to fetch security info from the given exchange, fallback to NSE if not available
    sec_info = api.get_security_info(exchange=exchange, token=token)
    if not sec_info:
        sec_info = api.get_security_info(exchange='NSE', token=token)
    if sec_info and isinstance(sec_info, dict):
        print(f"frzqty: {sec_info.get('frzqty', 'N/A')}")
    print(f"Resolved tradingsymbol: {tsym} (in {time.time() - start:.2f}s)")
    return tsym

def fetch_option_chain(api, exchange, tsym, strike, count):
    start = time.time()
    chain = api.get_option_chain(
        exchange=exchange,
        tradingsymbol=tsym,
        strikeprice=strike,
        count=count
    )
    if not chain or 'values' not in chain:
        raise RuntimeError("Option chain fetch failed")
    print(f"Fetched option chain with {len(chain['values'])} entries in {time.time() - start:.2f}s")
    return chain['values']

def enrich_chain_with_quotes(api, exchange, chain_items):
    start = time.time()

    def enrich(item):
        token = item['token']
        q = api.get_quotes(exchange=exchange, token=token)
        return {
            'exch': q.get('exch') or item.get('exch'),
            'ls': q.get('ls') or item.get('ls'),
            'opt': q.get('optt') or item.get('optt'),
            'token': q.get('token') or item.get('token'),
            'tsym': q.get('tsym') or item.get('tsym'),
            'cname': q.get('cname'),
            'symname': q.get('symname'),
            'exd': q.get('exd'),
            'lp': q.get('lp')
        }

    results = []
    with ThreadPoolExecutor(max_workers=30) as executor:
        futures = [executor.submit(enrich, item) for item in chain_items]
        for future in as_completed(futures):
            results.append(future.result())

    print(f"Enriched option chain with quotes in {time.time() - start:.2f}s")
    return pd.DataFrame(results)

def get_open_positions_today(api):
    """Fetch and print open positions executed today using Shoonya API, with execution time."""
    import time
    start = time.time()
    positions = api.get_positions()
    if not positions or not isinstance(positions, list):
        print("No positions found or API error.")
        print(f"(Fetched in {time.time() - start:.2f}s)")
        return

    open_positions = []
    for pos in positions:
        if not isinstance(pos, dict):
            continue
        netqty = pos.get('netqty')
        if netqty and str(netqty) != '0':
            open_positions.append({
                'tsym': pos.get('tsym', ''),
                'lp': pos.get('lp', ''),
                'netqty': pos.get('netqty', '')
            })

    elapsed = time.time() - start
    if not open_positions:
        print(f"No open positions. (Fetched in {elapsed:.2f}s)")
    else:
        print(f"\nOpen positions (Fetched in {elapsed:.2f}s):\n")
        df = pd.DataFrame(open_positions)
        print(df.to_string(index=False))

def main():
    api = ShoonyaApi()
    restore_session(api)

    spot = get_spot(api)
    atm = round_nifty_strike(spot)
    print(f"ATM Strike: {atm}")

    index_name = "NIFTY"
    exchange = "NFO"
    count = 25

    tsym = resolve_tradingsymbol(api, index_name, atm, "CE", exchange)
    chain_items = fetch_option_chain(api, exchange, tsym, atm, count)
    df = enrich_chain_with_quotes(api, exchange, chain_items)

    #print("\n📊 Option Chain Table (±25 strikes around ATM):\n")
    #print(df.to_string(index=False))

    # Show open positions executed today
    get_open_positions_today(api)

    input("\n🔚 Press any key to close the console...")


if __name__ == "__main__":
    main()