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

    def extract_market_depth(self):
        market_depth = self.ba.getMarketDepth()
        depth = {}

        if market_depth is None:
            return depth

        for selection_depth in market_depth:
            back_prices = []
            lay_prices = []

            for price in selection_depth.prices:
                if price.backAmountAvailable > 0:
                    back_prices.append({
                        "odds": price.odds,
                        "amount": price.backAmountAvailable
                    })

                if price.layAmountAvailable > 0:
                    lay_prices.append({
                        "odds": price.odds,
                        "amount": price.layAmountAvailable
                    })

            back_prices.sort(
                key=lambda item: item["odds"],
                reverse=True
            )

            lay_prices.sort(
                key=lambda item: item["odds"]
            )

            while len(back_prices) < 10:
                back_prices.append({"odds": 0, "amount": 0})

            while len(lay_prices) < 10:
                lay_prices.append({"odds": 0, "amount": 0})

            depth[selection_depth.selection] = {
                "B": back_prices[:10],
                "L": lay_prices[:10]
            }

        return depth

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
        market_depth = self.extract_market_depth()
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
            runner_depth_back = market_depth[runner.selection]["B"]
            runner_depth_lay = market_depth[runner.selection]["L"]
            self.market_depth_writer.writerow([self.ba_market.market_id,runner.selectionId,runner_depth_back[9]["odds"], runner_depth_back[8]["odds"], runner_depth_back[7]["odds"], runner_depth_back[6]["odds"], runner_depth_back[5]["odds"],
                runner_depth_back[4]["odds"], runner_depth_back[3]["odds"], runner_depth_back[2]["odds"], runner_depth_back[1]["odds"], runner_depth_back[0]["odds"],
                runner_depth_lay[0]["odds"], runner_depth_lay[1]["odds"], runner_depth_lay[2]["odds"], runner_depth_lay[3]["odds"], runner_depth_lay[4]["odds"],
                runner_depth_lay[5]["odds"], runner_depth_lay[6]["odds"], runner_depth_lay[7]["odds"], runner_depth_lay[8]["odds"], runner_depth_lay[9]["odds"]])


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
                self.market_depth_csv_file_name=f"C:\\betfair_csv\\{self.venue}_{ba_market.start_time.strftime('%Y%m%d_%H%M')}_market_depth.csv"
                self.market_depth_csv_file = open(self.market_depth_csv_file_name, 'w', newline='')
                self.market_depth_writer = csv.writer(self.market_depth_csv_file)
                self.writer.writerow(['Time', 'Venue', 'Market Id', 'Market Name', 'Market Start Time', 
                    'Runner Name', 'Selection Id', 'Back Odds', 'Lay Odds',
                    'Distance To Go In Metres', 'Fastest Speed', 'Leader Direction', 'Leader Distance', 'Leader Speed',
                    'Running Time In Seconds', 'Slowest Speed', 'Timestamp', 'Total Distance In Metres', 'Saddle Cloth',
                    'Active', 'Cadence Error', 'Metres Back From Leader', 'Progress', 'Running Order',
                    'Speed', 'Speed Course Par', 'Speed Ranking', 'Stride Frequency', 'Stride Frequency Course Par',
                    'Velocity Error', 'Velocity Fluctuation', 'Longitude', 'Latitude'])
                self.market_depth_writer.writerow(['Market Id', 'Selection Id', 'B10', 'B9', 'B8', 'B7', 'B6', 'B5', 'B4', 'B3', 'B2', 'B1',
                    'L1', 'L2', 'L3', 'L4', 'L5', 'L6', 'L7', 'L8', 'L9', 'L10'])
                self.counter = 0
                self.ba.openMarket(ba_market.market_id, 1)
                success = self.ba.connectTpd()
                if not success:
                    print("Failed to connect to TPD")
                is_tpd_connected = self.ba.tpdConnected
                print(f"TPD connected: {is_tpd_connected}")
                break

        if not all_opened:
            t = threading.Timer(1.0, self.timer_call_back)
            t.start()
