from data_structures import BAMarket
from betting_assistant import ComClass
import time
import threading
from datetime import datetime, timedelta
import csv

class VenueProcessor:

    def __init__(self):
        self.ba = ComClass()

    def timer_call_back(self):
        # Marshal to main thread
        self.dispatcher.post(self.check_start_times, self.venue, self.dispatcher)

    def prices_updated_handler(self):
        # Called on BA thread; marshal to main thread
        self.dispatcher.post(self.on_prices_updated)

    def on_prices_updated(self):
        timeStr = datetime.now().strftime("%H:%M:%S")
        #print(f"Prices updated event in venue {self.venue} at {timeStr}")
        if self.ba_market is None or self.ba_market.closed: return
        ba_prices = self.ba.getPrices()
        if ba_prices is None or len(ba_prices) == 0:
            # check if start time is more than 5 minutes ago
            if datetime.now() > self.ba_market.start_time + timedelta(minutes=5):
                print(f"Market {self.ba_market.market_name} {self.ba_market.start_time} has no prices, closing file.")
                self.ba_market.closed = True
                self.csv_file.close()
            return
        if ba_prices[0].closed:
            print(f"Market {self.ba_market.market_name} {self.ba_market.start_time} is closed, closing file.")
            self.ba_market.closed = True
            self.csv_file.close()
            return
        if ba_prices[0].suspended or int(ba_prices[0].marketId) != self.ba_market.market_id: return
        tpd = self.ba.getTpd()
        if tpd is None: return
        tpd_selec = {}
        for tpd_runner in tpd:
            if not hasattr(tpd_runner, 'selectionId'):
                return
            tpd_selec[int(tpd_runner.selectionId)] = tpd_runner
        for runner in ba_prices:
            if runner.selectionId in tpd_selec:
                t = tpd_selec[runner.selectionId]
            else:
                continue  # Skip this runner if no TPD data available
            timeStr = datetime.now().strftime("%H:%M:%S.%f")[:-3]  # Removes last 3 digits to get milliseconds
            self.writer.writerow([timeStr, self.venue, self.ba_market.market_id, self.ba_market.market_name, self.ba_market.start_time, 
                runner.selection, runner.selectionId, runner.backOdds1, runner.layOdds1,
                t.distanceToGoInMetres, t.fastestSpeed, t.leaderDirection, t.leaderDistance, t.leaderSpeed,
                t.runningTimeInSeconds, t.slowestSpeed, t.timestamp, t.totalDistanceInMetres, t.saddleCloth,
                t.active, t.cadenceError, t.metresBackFromLeader, t.progress, t.runningOrder,
                t.speed, t.speedCoursePar, t.speedRanking, t.strideFrequency, t.strideFrequencyCoursePar,
                t.velocityError, t.velocityFluctuation, t.longitude, t.latitude])

    def process_markets(self, venue, win_markets, tab_index, dispatcher):
        self.ba.tabIndex = tab_index
        # add event handlers
        self.prices_handler_ref = self.prices_updated_handler
        self.ba.pricesUpdated += self.prices_handler_ref
        self.venue = venue
        self.ba_market = None
        self.win_markets = win_markets
        self.dispatcher = dispatcher
        t = threading.Timer(1.0, self.timer_call_back)
        t.start()

    def check_start_times(self, venue, dispatcher):
        #print(f"Checking start times for venue: {self.venue}")
        all_opened = True
        for ba_market in self.win_markets:
            if ba_market.opened or ba_market.closed: continue
            all_opened = False
            # check if ba_market.start_time is a minute or less in the future
            now = datetime.now()
            if now > ba_market.start_time + timedelta(minutes=5):
                print(f"Market {ba_market.market_name} {ba_market.start_time} was not opened and is 5 minutes passed scheduled start time, marking as closed.")
                ba_market.closed = True
            if now < ba_market.start_time <= now + timedelta(minutes=1):
                print(f"Opening market {ba_market.market_name} {ba_market.start_time}")
                ba_market.opened = True
                self.ba_market = ba_market
                csv_file_name=f"C:\\betfair_csv\\{self.venue}_{ba_market.start_time.strftime('%Y%m%d_%H%M')}.csv"
                self.csv_file = open(csv_file_name, 'w', newline='')
                self.writer = csv.writer(self.csv_file)
                self.writer.writerow(['Time', 'Venue', 'Market Id', 'Market Name', 'Market Start Time', 
                    'Runner Name', 'Selection Id', 'Back Odds', 'Lay Odds',
                    'Distance To Go In Metres', 'Fastest Speed', 'Leader Direction', 'Leader Distance', 'Leader Speed',
                    'Running Time In Seconds', 'Slowest Speed', 'Timestamp', 'Total Distance In Metres', 'Saddle Cloth',
                    'Active', 'Cadence Error', 'Metres Back From Leader', 'Progress', 'Running Order',
                    'Speed', 'Speed Course Par', 'Speed Ranking', 'Stride Frequency', 'Stride Frequency Course Par',
                    'Velocity Error', 'Velocity Fluctuation', 'Longitude', 'Latitude'])
                self.counter = 0
                self.ba.openMarket(ba_market.market_id, 1)
                success = self.ba.connectTpd()
                if not success:
                    print("Failed to connect to TPD")
                is_tpd_connected = self.ba.tpdConnected()
                print(f"TPD connected: {is_tpd_connected}")
                break

        if not all_opened:
            t = threading.Timer(1.0, self.timer_call_back)
            t.start()
