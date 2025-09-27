from betting_assistant import ComClass
from data_structures import BAMarket
from venue_processor import VenueProcessor
from event_dispatcher import MainDispatcher
from typing import Dict
from datetime import date,datetime
import time
import re

venues = {}

def find_uk_markets(ba):
    sports = ba.getSports()
    for sport in sports:
        if sport.sport != "Horse Racing": continue
        day_month = today_str()
        print(f"Searching for UK horse markets for {day_month}")
        return recurse_markets(ba, sport.sportId, "", day_month)

def recurse_markets(ba, event_id, path, day_month):
    global venues
    markets = ba.getEvents(event_id)
    for market in markets:
        if not market.isMarket: 
            recurse_markets(ba, market.eventId, path + "/" + market.eventName, day_month)
            continue
        if not day_month in path or not "/GB" in path: continue
        if "/ANTEPOST" in path or "/Forecast" in path: continue
        if not name_is_win_market(market.eventName): continue
        start_time = market.startTime.ToString("ddMMyy_HH:mm")
        ba_market = BAMarket(market.eventName, market.eventId, net_date_to_datetime(market.startTime))
        venue = extract_venue_from_path(path)
        if venue not in venues:
            venues[venue] = {}
        venues[venue][market.eventId] = ba_market
        print (f"Found market {venue} {ba_market.market_name} {ba_market.market_id} {ba_market.start_time}")

# make a tab page available for each venue
def prepare_tab_pages(ba):
    while ba.tabPageCount < len(venues): ba.addTabPage()
    while ba.tabPageCount > len(venues): ba.deleteTabPage(ba.tabPageCount - 1)

# return a string for today's date in format "11th Sep"
def today_str():
    day = date.today().day
    if 4 <= day <= 20 or 24 <= day <= 30:
        suffix = "th"
    else:
        suffix = ["st", "nd", "rd"][day % 10 - 1]
    return str(day) + suffix + " " + date.today().strftime("%b")

def name_is_win_market(s):
    return bool(re.match(r'^\d+[fm]', s))

def net_date_to_datetime(net_date):
    return datetime(
        net_date.Year,
        net_date.Month,
        net_date.Day,
        net_date.Hour,
        net_date.Minute,
        net_date.Second,
        int(net_date.Millisecond * 1000)  # Python expects microseconds
    )

def extract_venue_from_path(path):
    parts = path.split('/')
    venue = parts[len(parts)-1]
    return venue

disp = MainDispatcher()
# connect to BA
ba = ComClass()

# find markets
find_uk_markets(ba)

# make a tab page available for each venue
prepare_tab_pages(ba)

# cycle through markets
tabIndex = 0
for venue, win_markets in venues.items():
    print(f"Processing markets for venue {venue}")
    sorted_markets = sorted(win_markets.values(), key=lambda m: m.start_time)
    venue_processor = VenueProcessor()
    venue_processor.process_markets(venue, sorted_markets, tabIndex, disp)
    tabIndex += 1

# main event loop
try:
    disp.run_forever()  # blocks; Ctrl+C to stop
except KeyboardInterrupt:
    disp.stop()
# clean up
ba = None
print("Application exit.")
