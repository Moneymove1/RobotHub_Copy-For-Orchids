//+------------------------------------------------------------------+
//|                                          RobotTraderHub_EA.mq5   |
//|                                              RobotTraderHub      |
//|                                   https://robottraderhub.com     |
//+------------------------------------------------------------------+
#property copyright "RobotTraderHub"
#property link      "https://robottraderhub.com"
#property version   "2.00"
#property description "RobotTraderHub Cloud Robot - Full Featured EA"

#include <Trade\Trade.mqh>
#include <Trade\PositionInfo.mqh>
#include <Trade\SymbolInfo.mqh>
#include <RobotTraderHub\SocketClient.mqh>

//--- Input parameters (from Hub)
input group "=== RobotTraderHub Configuration ==="
input string   InpRobotId = "";              // Robot ID
input string   InpUserId = "";               // User ID
input string   InpConfigHash = "";           // Config Hash
input string   InpConfigSignature = "";      // Config Signature
input string   InpLicenseKey = "";           // License Key
input string   InpServerHost = "127.0.0.1";  // Hub Server IP
input int      InpServerPort = 5000;         // Hub Server Port

input group "=== Trading Parameters ==="
input ENUM_TIMEFRAMES InpTimeframe = PERIOD_H1;  // Timeframe
input double   InpRiskPerTrade = 1.0;            // Risk per trade (%)
input double   InpMaxSpread = 3.0;               // Max spread (pips)
input int      InpMaxTrades = 5;                 // Max open trades
input double   InpMaxDailyLoss = 5.0;            // Max daily loss (%)
input double   InpMaxDrawdown = 20.0;            // Max drawdown (%)

input group "=== RSI Settings ==="
input bool     InpUseRSI = true;                 // Use RSI
input int      InpRSIPeriod = 14;                // RSI Period
input double   InpRSIOverbought = 70;            // RSI Overbought level
input double   InpRSIOversold = 30;              // RSI Oversold level

input group "=== EMA Settings (Addon) ==="
input bool     InpUseEMA = false;                // Use EMA (requires addon)
input int      InpEMAFastPeriod = 8;             // EMA Fast Period
input int      InpEMASlowPeriod = 21;            // EMA Slow Period

input group "=== MACD Settings (Addon) ==="
input bool     InpUseMACD = false;               // Use MACD (requires addon)
input int      InpMACDFast = 12;                 // MACD Fast Period
input int      InpMACDSlow = 26;                 // MACD Slow Period
input int      InpMACDSignal = 9;                // MACD Signal Period

input group "=== Bollinger Bands (Addon) ==="
input bool     InpUseBB = false;                 // Use Bollinger Bands (requires addon)
input int      InpBBPeriod = 20;                 // BB Period
input double   InpBBDeviation = 2.0;             // BB Deviation

input group "=== ADX Settings (Addon) ==="
input bool     InpUseADX = false;                // Use ADX (requires addon)
input int      InpADXPeriod = 14;                // ADX Period
input double   InpADXThreshold = 25;             // ADX Trend Threshold

input group "=== Risk Management ==="
input double   InpStopLossPips = 50;             // Stop Loss (pips)
input double   InpTakeProfitPips = 100;          // Take Profit (pips)
input bool     InpUseTrailingStop = true;        // Use Trailing Stop
input double   InpTrailingStart = 30;            // Trailing Start (pips)
input double   InpTrailingStep = 10;             // Trailing Step (pips)

input group "=== Trading Hours ==="
input bool     InpUseTradingHours = true;        // Restrict trading hours
input int      InpTradingHoursStart = 8;         // Trading start hour (server time)
input int      InpTradingHoursEnd = 20;          // Trading end hour (server time)
input bool     InpTradeOnFriday = true;          // Trade on Fridays
input int      InpFridayCloseHour = 18;          // Friday close hour

//--- Global variables
CRobotHubClient hubClient;
CTrade          trade;
CPositionInfo   posInfo;
CSymbolInfo     symbolInfo;

// Indicator handles
int             rsiHandle;
int             emaFastHandle;
int             emaSlowHandle;
int             macdHandle;
int             bbHandle;
int             adxHandle;

// Indicator buffers
double          rsiBuffer[];
double          emaFastBuffer[];
double          emaSlowBuffer[];
double          macdMainBuffer[];
double          macdSignalBuffer[];
double          bbUpperBuffer[];
double          bbMiddleBuffer[];
double          bbLowerBuffer[];
double          adxBuffer[];
double          adxPlusBuffer[];
double          adxMinusBuffer[];

// Trading state
int             magicNumber;
datetime        lastHeartbeat;
datetime        lastConfigSync;
bool            isAuthenticated;
bool            isLicenseValid;
bool            isPaused;
double          dailyStartBalance;
double          maxEquity;
datetime        lastTradeTime;

// Config from Hub (can be updated remotely)
struct HubConfig {
   double riskPerTrade;
   double maxSpread;
   int maxTrades;
   double maxDailyLoss;
   double maxDrawdown;
   double stopLossPips;
   double takeProfitPips;
   bool useTrailingStop;
   double trailingStart;
   double trailingStep;
   bool indicators[];  // Which indicators are enabled
};
HubConfig hubConfig;

//+------------------------------------------------------------------+
//| Expert initialization function                                     |
//+------------------------------------------------------------------+
int OnInit()
{
   //--- Validate configuration
   if(InpRobotId == "" || InpUserId == "") {
      Print("[RobotHub] ERROR: Robot ID and User ID are required");
      return INIT_FAILED;
   }
   
   //--- Initialize symbol info
   if(!symbolInfo.Name(_Symbol)) {
      Print("[RobotHub] ERROR: Failed to initialize symbol info");
      return INIT_FAILED;
   }
   
   //--- Generate magic number from robot ID
   magicNumber = (int)StringToInteger(StringSubstr(InpRobotId, 0, 8));
   if(magicNumber == 0) magicNumber = 123456;
   
   //--- Initialize trade object
   trade.SetExpertMagicNumber(magicNumber);
   trade.SetDeviationInPoints(10);
   trade.SetTypeFilling(ORDER_FILLING_IOC);
   
   //--- Initialize indicators
   if(!InitializeIndicators()) {
      return INIT_FAILED;
   }
   
   //--- Initialize hub config with input defaults
   InitializeHubConfig();
   
   //--- Connect to Hub and validate license
   isAuthenticated = false;
   isLicenseValid = false;
   isPaused = false;
   
   if(!ConnectToHub()) {
      Print("[RobotHub] WARNING: Could not connect to Hub. Running in offline mode.");
   }
   
   //--- Validate license
   if(!ValidateLicense()) {
      Print("[RobotHub] ERROR: Invalid or expired license");
      return INIT_FAILED;
   }
   
   //--- Initialize daily tracking
   dailyStartBalance = AccountInfoDouble(ACCOUNT_BALANCE);
   maxEquity = AccountInfoDouble(ACCOUNT_EQUITY);
   lastTradeTime = 0;
   lastConfigSync = 0;
   
   //--- Set timer for heartbeat (10 seconds)
   EventSetTimer(10);
   lastHeartbeat = 0;
   
   Print("[RobotHub] EA initialized successfully v2.0");
   Print("[RobotHub] Robot ID: ", InpRobotId);
   Print("[RobotHub] Magic Number: ", magicNumber);
   Print("[RobotHub] Symbol: ", _Symbol);
   Print("[RobotHub] Timeframe: ", EnumToString(InpTimeframe));
   
   return INIT_SUCCEEDED;
}

//+------------------------------------------------------------------+
//| Initialize all indicator handles                                   |
//+------------------------------------------------------------------+
bool InitializeIndicators()
{
   //--- RSI (always available)
   if(InpUseRSI) {
      rsiHandle = iRSI(_Symbol, InpTimeframe, InpRSIPeriod, PRICE_CLOSE);
      if(rsiHandle == INVALID_HANDLE) {
         Print("[RobotHub] ERROR: Failed to create RSI indicator");
         return false;
      }
      ArraySetAsSeries(rsiBuffer, true);
      Print("[RobotHub] RSI indicator initialized");
   }
   
   //--- EMA (addon required)
   if(InpUseEMA) {
      emaFastHandle = iMA(_Symbol, InpTimeframe, InpEMAFastPeriod, 0, MODE_EMA, PRICE_CLOSE);
      emaSlowHandle = iMA(_Symbol, InpTimeframe, InpEMASlowPeriod, 0, MODE_EMA, PRICE_CLOSE);
      if(emaFastHandle == INVALID_HANDLE || emaSlowHandle == INVALID_HANDLE) {
         Print("[RobotHub] ERROR: Failed to create EMA indicators");
         return false;
      }
      ArraySetAsSeries(emaFastBuffer, true);
      ArraySetAsSeries(emaSlowBuffer, true);
      Print("[RobotHub] EMA indicators initialized");
   }
   
   //--- MACD (addon required)
   if(InpUseMACD) {
      macdHandle = iMACD(_Symbol, InpTimeframe, InpMACDFast, InpMACDSlow, InpMACDSignal, PRICE_CLOSE);
      if(macdHandle == INVALID_HANDLE) {
         Print("[RobotHub] ERROR: Failed to create MACD indicator");
         return false;
      }
      ArraySetAsSeries(macdMainBuffer, true);
      ArraySetAsSeries(macdSignalBuffer, true);
      Print("[RobotHub] MACD indicator initialized");
   }
   
   //--- Bollinger Bands (addon required)
   if(InpUseBB) {
      bbHandle = iBands(_Symbol, InpTimeframe, InpBBPeriod, 0, InpBBDeviation, PRICE_CLOSE);
      if(bbHandle == INVALID_HANDLE) {
         Print("[RobotHub] ERROR: Failed to create Bollinger Bands indicator");
         return false;
      }
      ArraySetAsSeries(bbUpperBuffer, true);
      ArraySetAsSeries(bbMiddleBuffer, true);
      ArraySetAsSeries(bbLowerBuffer, true);
      Print("[RobotHub] Bollinger Bands indicator initialized");
   }
   
   //--- ADX (addon required)
   if(InpUseADX) {
      adxHandle = iADX(_Symbol, InpTimeframe, InpADXPeriod);
      if(adxHandle == INVALID_HANDLE) {
         Print("[RobotHub] ERROR: Failed to create ADX indicator");
         return false;
      }
      ArraySetAsSeries(adxBuffer, true);
      ArraySetAsSeries(adxPlusBuffer, true);
      ArraySetAsSeries(adxMinusBuffer, true);
      Print("[RobotHub] ADX indicator initialized");
   }
   
   return true;
}

//+------------------------------------------------------------------+
//| Initialize hub config with input defaults                          |
//+------------------------------------------------------------------+
void InitializeHubConfig()
{
   hubConfig.riskPerTrade = InpRiskPerTrade;
   hubConfig.maxSpread = InpMaxSpread;
   hubConfig.maxTrades = InpMaxTrades;
   hubConfig.maxDailyLoss = InpMaxDailyLoss;
   hubConfig.maxDrawdown = InpMaxDrawdown;
   hubConfig.stopLossPips = InpStopLossPips;
   hubConfig.takeProfitPips = InpTakeProfitPips;
   hubConfig.useTrailingStop = InpUseTrailingStop;
   hubConfig.trailingStart = InpTrailingStart;
   hubConfig.trailingStep = InpTrailingStep;
}

//+------------------------------------------------------------------+
//| Expert deinitialization function                                   |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   //--- Send shutdown notification
   if(hubClient.IsConnected()) {
      hubClient.SendStatus("stopped", AccountInfoDouble(ACCOUNT_EQUITY), 
                           AccountInfoDouble(ACCOUNT_BALANCE), CountOpenTrades());
      hubClient.Disconnect();
   }
   
   //--- Release indicators
   if(rsiHandle != INVALID_HANDLE) IndicatorRelease(rsiHandle);
   if(emaFastHandle != INVALID_HANDLE) IndicatorRelease(emaFastHandle);
   if(emaSlowHandle != INVALID_HANDLE) IndicatorRelease(emaSlowHandle);
   if(macdHandle != INVALID_HANDLE) IndicatorRelease(macdHandle);
   if(bbHandle != INVALID_HANDLE) IndicatorRelease(bbHandle);
   if(adxHandle != INVALID_HANDLE) IndicatorRelease(adxHandle);
   
   EventKillTimer();
   Print("[RobotHub] EA deinitialized. Reason: ", GetDeinitReasonText(reason));
}

//+------------------------------------------------------------------+
//| Timer function for heartbeat and config sync                       |
//+------------------------------------------------------------------+
void OnTimer()
{
   datetime currentTime = TimeCurrent();
   
   //--- Reconnect if disconnected
   if(!hubClient.IsConnected()) {
      ConnectToHub();
   }
   
   //--- Send heartbeat every 10 seconds
   if(hubClient.IsConnected() && currentTime - lastHeartbeat >= 10) {
      SendHeartbeatToHub();
      lastHeartbeat = currentTime;
   }
   
   //--- Sync config every 60 seconds
   if(hubClient.IsConnected() && currentTime - lastConfigSync >= 60) {
      SyncConfigFromHub();
      lastConfigSync = currentTime;
   }
   
   //--- Process incoming commands from Hub
   ProcessHubCommands();
   
   //--- Check daily reset
   CheckDailyReset();
}

//+------------------------------------------------------------------+
//| Expert tick function                                               |
//+------------------------------------------------------------------+
void OnTick()
{
   //--- Update max equity for drawdown calculation
   double currentEquity = AccountInfoDouble(ACCOUNT_EQUITY);
   if(currentEquity > maxEquity) {
      maxEquity = currentEquity;
   }
   
   //--- Check if paused
   if(isPaused) return;
   
   //--- Check trading hours
   if(InpUseTradingHours && !IsTradingTime()) return;
   
   //--- Check daily loss limit
   if(!CheckDailyLossLimit()) {
      if(CountOpenTrades() == 0) return;
   }
   
   //--- Check max drawdown
   if(!CheckMaxDrawdown()) {
      if(CountOpenTrades() == 0) return;
   }
   
   //--- Refresh symbol info
   symbolInfo.RefreshRates();
   
   //--- Check spread
   double spread = symbolInfo.Spread() * symbolInfo.Point() / _Point;
   if(spread > hubConfig.maxSpread) return;
   
   //--- Check max trades
   if(CountOpenTrades() >= hubConfig.maxTrades) {
      // Only manage existing trades
      if(hubConfig.useTrailingStop) ManageTrailingStops();
      return;
   }
   
   //--- Get trading signals
   int signal = GetTradingSignal();
   
   //--- Execute trade based on signal
   if(signal == 1) {
      OpenTrade(ORDER_TYPE_BUY);
   }
   else if(signal == -1) {
      OpenTrade(ORDER_TYPE_SELL);
   }
   
   //--- Manage trailing stops
   if(hubConfig.useTrailingStop) {
      ManageTrailingStops();
   }
}

//+------------------------------------------------------------------+
//| Get combined trading signal from all active indicators             |
//+------------------------------------------------------------------+
int GetTradingSignal()
{
   int buySignals = 0;
   int sellSignals = 0;
   int totalIndicators = 0;
   
   //--- RSI Signal
   if(InpUseRSI && CopyBuffer(rsiHandle, 0, 0, 3, rsiBuffer) >= 3) {
      totalIndicators++;
      double rsi = rsiBuffer[0];
      double rsiPrev = rsiBuffer[1];
      
      if(rsiPrev <= InpRSIOversold && rsi > InpRSIOversold) {
         buySignals++;
      }
      else if(rsiPrev >= InpRSIOverbought && rsi < InpRSIOverbought) {
         sellSignals++;
      }
   }
   
   //--- EMA Crossover Signal
   if(InpUseEMA) {
      if(CopyBuffer(emaFastHandle, 0, 0, 3, emaFastBuffer) >= 3 &&
         CopyBuffer(emaSlowHandle, 0, 0, 3, emaSlowBuffer) >= 3) {
         totalIndicators++;
         
         if(emaFastBuffer[1] <= emaSlowBuffer[1] && emaFastBuffer[0] > emaSlowBuffer[0]) {
            buySignals++;
         }
         else if(emaFastBuffer[1] >= emaSlowBuffer[1] && emaFastBuffer[0] < emaSlowBuffer[0]) {
            sellSignals++;
         }
      }
   }
   
   //--- MACD Signal
   if(InpUseMACD) {
      if(CopyBuffer(macdHandle, 0, 0, 3, macdMainBuffer) >= 3 &&
         CopyBuffer(macdHandle, 1, 0, 3, macdSignalBuffer) >= 3) {
         totalIndicators++;
         
         if(macdMainBuffer[1] <= macdSignalBuffer[1] && macdMainBuffer[0] > macdSignalBuffer[0]) {
            buySignals++;
         }
         else if(macdMainBuffer[1] >= macdSignalBuffer[1] && macdMainBuffer[0] < macdSignalBuffer[0]) {
            sellSignals++;
         }
      }
   }
   
   //--- Bollinger Bands Signal
   if(InpUseBB) {
      if(CopyBuffer(bbHandle, 0, 0, 3, bbMiddleBuffer) >= 3 &&
         CopyBuffer(bbHandle, 1, 0, 3, bbUpperBuffer) >= 3 &&
         CopyBuffer(bbHandle, 2, 0, 3, bbLowerBuffer) >= 3) {
         totalIndicators++;
         
         double close = iClose(_Symbol, InpTimeframe, 0);
         double closePrev = iClose(_Symbol, InpTimeframe, 1);
         
         // Buy when price touches lower band
         if(closePrev <= bbLowerBuffer[1] && close > bbLowerBuffer[0]) {
            buySignals++;
         }
         // Sell when price touches upper band
         else if(closePrev >= bbUpperBuffer[1] && close < bbUpperBuffer[0]) {
            sellSignals++;
         }
      }
   }
   
   //--- ADX Filter (trend strength)
   bool strongTrend = true;
   if(InpUseADX) {
      if(CopyBuffer(adxHandle, 0, 0, 2, adxBuffer) >= 2 &&
         CopyBuffer(adxHandle, 1, 0, 2, adxPlusBuffer) >= 2 &&
         CopyBuffer(adxHandle, 2, 0, 2, adxMinusBuffer) >= 2) {
         strongTrend = adxBuffer[0] >= InpADXThreshold;
         
         // ADX can also provide direction
         if(strongTrend) {
            if(adxPlusBuffer[0] > adxMinusBuffer[0]) {
               buySignals++;
            } else {
               sellSignals++;
            }
            totalIndicators++;
         }
      }
   }
   
   //--- Determine final signal
   if(totalIndicators == 0) return 0;
   
   // Require majority of indicators to agree
   double threshold = totalIndicators / 2.0;
   
   if(buySignals > threshold && strongTrend) {
      return 1;  // BUY
   }
   else if(sellSignals > threshold && strongTrend) {
      return -1;  // SELL
   }
   
   return 0;  // No signal
}

//+------------------------------------------------------------------+
//| Open a trade                                                       |
//+------------------------------------------------------------------+
bool OpenTrade(ENUM_ORDER_TYPE orderType)
{
   //--- Prevent rapid trading
   if(TimeCurrent() - lastTradeTime < 60) return false;
   
   symbolInfo.RefreshRates();
   
   double price = (orderType == ORDER_TYPE_BUY) ? symbolInfo.Ask() : symbolInfo.Bid();
   double point = symbolInfo.Point();
   int digits = (int)symbolInfo.Digits();
   
   double sl, tp;
   if(orderType == ORDER_TYPE_BUY) {
      sl = NormalizeDouble(price - hubConfig.stopLossPips * point * 10, digits);
      tp = NormalizeDouble(price + hubConfig.takeProfitPips * point * 10, digits);
   } else {
      sl = NormalizeDouble(price + hubConfig.stopLossPips * point * 10, digits);
      tp = NormalizeDouble(price - hubConfig.takeProfitPips * point * 10, digits);
   }
   
   //--- Calculate lot size based on risk
   double lotSize = CalculateLotSize(hubConfig.stopLossPips);
   
   //--- Execute trade
   string comment = StringFormat("RH_%s", StringSubstr(InpRobotId, 0, 8));
   
   bool result = trade.PositionOpen(_Symbol, orderType, lotSize, price, sl, tp, comment);
   
   if(result) {
      lastTradeTime = TimeCurrent();
      Print("[RobotHub] Trade opened: ", EnumToString(orderType), " ", lotSize, " lots at ", price);
      
      //--- Notify Hub
      if(hubClient.IsConnected()) {
         string action = (orderType == ORDER_TYPE_BUY) ? "buy" : "sell";
         hubClient.SendTradeUpdate(action, _Symbol, lotSize, price, sl, tp, (int)trade.ResultOrder());
      }
   } else {
      Print("[RobotHub] Trade failed: ", trade.ResultRetcodeDescription());
      if(hubClient.IsConnected()) {
         hubClient.SendError("Trade failed: " + trade.ResultRetcodeDescription());
      }
   }
   
   return result;
}

//+------------------------------------------------------------------+
//| Calculate lot size based on risk percentage                        |
//+------------------------------------------------------------------+
double CalculateLotSize(double slPips)
{
   double accountBalance = AccountInfoDouble(ACCOUNT_BALANCE);
   double riskAmount = accountBalance * (hubConfig.riskPerTrade / 100);
   
   double tickValue = symbolInfo.TickValue();
   double tickSize = symbolInfo.TickSize();
   double point = symbolInfo.Point();
   
   double slPoints = slPips * 10;
   double valuePerLot = (slPoints * point / tickSize) * tickValue;
   
   if(valuePerLot == 0) return symbolInfo.LotsMin();
   
   double lotSize = riskAmount / valuePerLot;
   
   //--- Normalize to broker limits
   double minLot = symbolInfo.LotsMin();
   double maxLot = symbolInfo.LotsMax();
   double lotStep = symbolInfo.LotsStep();
   
   lotSize = MathMax(minLot, MathMin(maxLot, lotSize));
   lotSize = NormalizeDouble(MathFloor(lotSize / lotStep) * lotStep, 2);
   
   return lotSize;
}

//+------------------------------------------------------------------+
//| Count open trades for this EA                                      |
//+------------------------------------------------------------------+
int CountOpenTrades()
{
   int count = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--) {
      if(posInfo.SelectByIndex(i)) {
         if(posInfo.Magic() == magicNumber && posInfo.Symbol() == _Symbol) {
            count++;
         }
      }
   }
   return count;
}

//+------------------------------------------------------------------+
//| Manage trailing stops                                              |
//+------------------------------------------------------------------+
void ManageTrailingStops()
{
   double point = symbolInfo.Point();
   
   for(int i = PositionsTotal() - 1; i >= 0; i--) {
      if(!posInfo.SelectByIndex(i)) continue;
      if(posInfo.Magic() != magicNumber) continue;
      if(posInfo.Symbol() != _Symbol) continue;
      
      ulong ticket = posInfo.Ticket();
      double posPrice = posInfo.PriceOpen();
      double posSL = posInfo.StopLoss();
      double posTP = posInfo.TakeProfit();
      ENUM_POSITION_TYPE posType = posInfo.PositionType();
      
      symbolInfo.RefreshRates();
      double currentPrice = (posType == POSITION_TYPE_BUY) ? 
                            symbolInfo.Bid() : symbolInfo.Ask();
      
      double trailStart = hubConfig.trailingStart * point * 10;
      double trailStep = hubConfig.trailingStep * point * 10;
      
      if(posType == POSITION_TYPE_BUY) {
         if(currentPrice - posPrice >= trailStart) {
            double newSL = currentPrice - trailStep;
            if(newSL > posSL + point) {
               trade.PositionModify(ticket, newSL, posTP);
            }
         }
      } else {
         if(posPrice - currentPrice >= trailStart) {
            double newSL = currentPrice + trailStep;
            if(newSL < posSL - point || posSL == 0) {
               trade.PositionModify(ticket, newSL, posTP);
            }
         }
      }
   }
}

//+------------------------------------------------------------------+
//| Check if within trading hours                                      |
//+------------------------------------------------------------------+
bool IsTradingTime()
{
   MqlDateTime dt;
   TimeToStruct(TimeCurrent(), dt);
   
   //--- Friday special handling
   if(dt.day_of_week == 5) {
      if(!InpTradeOnFriday) return false;
      if(dt.hour >= InpFridayCloseHour) return false;
   }
   
   //--- Weekend
   if(dt.day_of_week == 0 || dt.day_of_week == 6) return false;
   
   //--- Regular hours
   if(dt.hour >= InpTradingHoursStart && dt.hour < InpTradingHoursEnd) {
      return true;
   }
   
   return false;
}

//+------------------------------------------------------------------+
//| Check daily loss limit                                             |
//+------------------------------------------------------------------+
bool CheckDailyLossLimit()
{
   double currentBalance = AccountInfoDouble(ACCOUNT_BALANCE);
   double dailyLoss = dailyStartBalance - currentBalance;
   double dailyLossPercent = (dailyLoss / dailyStartBalance) * 100;
   
   if(dailyLossPercent >= hubConfig.maxDailyLoss) {
      Print("[RobotHub] Daily loss limit reached: ", dailyLossPercent, "%");
      if(hubClient.IsConnected()) {
         hubClient.SendError(StringFormat("Daily loss limit reached: %.2f%%", dailyLossPercent));
      }
      return false;
   }
   
   return true;
}

//+------------------------------------------------------------------+
//| Check max drawdown                                                 |
//+------------------------------------------------------------------+
bool CheckMaxDrawdown()
{
   double currentEquity = AccountInfoDouble(ACCOUNT_EQUITY);
   double drawdown = ((maxEquity - currentEquity) / maxEquity) * 100;
   
   if(drawdown >= hubConfig.maxDrawdown) {
      Print("[RobotHub] Max drawdown reached: ", drawdown, "%");
      if(hubClient.IsConnected()) {
         hubClient.SendError(StringFormat("Max drawdown reached: %.2f%%", drawdown));
      }
      return false;
   }
   
   return true;
}

//+------------------------------------------------------------------+
//| Check and reset daily tracking                                     |
//+------------------------------------------------------------------+
void CheckDailyReset()
{
   static int lastDay = 0;
   MqlDateTime dt;
   TimeToStruct(TimeCurrent(), dt);
   
   if(dt.day != lastDay) {
      lastDay = dt.day;
      dailyStartBalance = AccountInfoDouble(ACCOUNT_BALANCE);
      maxEquity = AccountInfoDouble(ACCOUNT_EQUITY);
      Print("[RobotHub] Daily reset - New balance: ", dailyStartBalance);
   }
}

//+------------------------------------------------------------------+
//| Connect to RobotTraderHub                                          |
//+------------------------------------------------------------------+
bool ConnectToHub()
{
   if(InpServerHost == "" || InpServerPort <= 0) {
      return false;
   }
   
   hubClient.SetRobotInfo(InpRobotId, InpUserId, InpConfigHash, InpConfigSignature);
   
   if(hubClient.Connect(InpServerHost, (ushort)InpServerPort)) {
      if(hubClient.Authenticate()) {
         isAuthenticated = true;
         Print("[RobotHub] Authenticated with Hub");
         hubClient.SendStatus("started", AccountInfoDouble(ACCOUNT_EQUITY),
                              AccountInfoDouble(ACCOUNT_BALANCE), CountOpenTrades());
         return true;
      }
   }
   
   return false;
}

//+------------------------------------------------------------------+
//| Validate license key                                               |
//+------------------------------------------------------------------+
bool ValidateLicense()
{
   if(InpLicenseKey == "") {
      // Allow running without license in demo mode
      Print("[RobotHub] Running in DEMO mode (no license)");
      isLicenseValid = true;
      return true;
   }
   
   //--- Request license validation from Hub
   if(hubClient.IsConnected()) {
      string licenseRequest = StringFormat(
         "{\"type\":\"validate_license\",\"robot_id\":\"%s\",\"license_key\":\"%s\",\"account\":\"%d\"}\n",
         InpRobotId, InpLicenseKey, (int)AccountInfoInteger(ACCOUNT_LOGIN)
      );
      
      if(hubClient.Send(licenseRequest)) {
         // Wait for response (timeout 5 seconds)
         uint startTime = GetTickCount();
         while(GetTickCount() - startTime < 5000) {
            string response = hubClient.Receive("\n");
            if(StringFind(response, "\"valid\":true") >= 0) {
               isLicenseValid = true;
               Print("[RobotHub] License validated successfully");
               return true;
            }
            else if(StringFind(response, "\"valid\":false") >= 0) {
               Print("[RobotHub] License validation failed");
               return false;
            }
            Sleep(100);
         }
      }
   }
   
   // Fallback: allow offline mode with valid looking key
   if(StringLen(InpLicenseKey) >= 16) {
      isLicenseValid = true;
      Print("[RobotHub] License accepted (offline mode)");
      return true;
   }
   
   return false;
}

//+------------------------------------------------------------------+
//| Send heartbeat to Hub                                              |
//+------------------------------------------------------------------+
void SendHeartbeatToHub()
{
   hubClient.SendHeartbeat();
   
   // Also send performance metrics
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   double balance = AccountInfoDouble(ACCOUNT_BALANCE);
   int openTrades = CountOpenTrades();
   double profit = equity - balance;
   double drawdown = maxEquity > 0 ? ((maxEquity - equity) / maxEquity) * 100 : 0;
   
   string perfMsg = StringFormat(
      "{\"type\":\"performance\",\"robot_id\":\"%s\",\"equity\":%.2f,\"balance\":%.2f,\"profit\":%.2f,\"drawdown\":%.2f,\"open_trades\":%d}\n",
      InpRobotId, equity, balance, profit, drawdown, openTrades
   );
   
   hubClient.Send(perfMsg);
}

//+------------------------------------------------------------------+
//| Sync configuration from Hub                                        |
//+------------------------------------------------------------------+
void SyncConfigFromHub()
{
   if(!hubClient.IsConnected()) return;
   
   string request = StringFormat(
      "{\"type\":\"get_config\",\"robot_id\":\"%s\",\"config_hash\":\"%s\"}\n",
      InpRobotId, InpConfigHash
   );
   
   hubClient.Send(request);
   
   // Config will be processed in ProcessHubCommands
}

//+------------------------------------------------------------------+
//| Process commands from Hub                                          |
//+------------------------------------------------------------------+
void ProcessHubCommands()
{
   if(!hubClient.IsConnected()) return;
   
   string message = hubClient.Receive("\n");
   
   while(message != "") {
      Print("[RobotHub] Received: ", StringSubstr(message, 0, 100), "...");
      
      //--- Parse JSON command
      if(StringFind(message, "\"command\":\"stop\"") >= 0) {
         Print("[RobotHub] Received STOP command from Hub");
         hubClient.SendStatus("stopping", AccountInfoDouble(ACCOUNT_EQUITY),
                              AccountInfoDouble(ACCOUNT_BALANCE), CountOpenTrades());
         ExpertRemove();
      }
      else if(StringFind(message, "\"command\":\"pause\"") >= 0) {
         Print("[RobotHub] Received PAUSE command from Hub");
         isPaused = true;
         hubClient.SendStatus("paused", AccountInfoDouble(ACCOUNT_EQUITY),
                              AccountInfoDouble(ACCOUNT_BALANCE), CountOpenTrades());
      }
      else if(StringFind(message, "\"command\":\"resume\"") >= 0) {
         Print("[RobotHub] Received RESUME command from Hub");
         isPaused = false;
         hubClient.SendStatus("running", AccountInfoDouble(ACCOUNT_EQUITY),
                              AccountInfoDouble(ACCOUNT_BALANCE), CountOpenTrades());
      }
      else if(StringFind(message, "\"command\":\"close_all\"") >= 0) {
         Print("[RobotHub] Received CLOSE_ALL command from Hub");
         CloseAllTrades();
      }
      else if(StringFind(message, "\"type\":\"config_update\"") >= 0) {
         Print("[RobotHub] Received CONFIG UPDATE from Hub");
         ParseAndApplyConfig(message);
      }
      
      message = hubClient.Receive("\n");
   }
}

//+------------------------------------------------------------------+
//| Parse and apply config from Hub                                    |
//+------------------------------------------------------------------+
void ParseAndApplyConfig(string &configJson)
{
   // Parse JSON config and apply to hubConfig
   // This is a simplified parser - in production use proper JSON library
   
   double newRisk = ExtractDoubleFromJson(configJson, "riskPerTrade");
   if(newRisk > 0) hubConfig.riskPerTrade = newRisk;
   
   double newMaxSpread = ExtractDoubleFromJson(configJson, "maxSpread");
   if(newMaxSpread > 0) hubConfig.maxSpread = newMaxSpread;
   
   int newMaxTrades = (int)ExtractDoubleFromJson(configJson, "maxTrades");
   if(newMaxTrades > 0) hubConfig.maxTrades = newMaxTrades;
   
   double newDailyLoss = ExtractDoubleFromJson(configJson, "maxDailyLoss");
   if(newDailyLoss > 0) hubConfig.maxDailyLoss = newDailyLoss;
   
   double newDrawdown = ExtractDoubleFromJson(configJson, "maxDrawdown");
   if(newDrawdown > 0) hubConfig.maxDrawdown = newDrawdown;
   
   double newSL = ExtractDoubleFromJson(configJson, "stopLossPips");
   if(newSL > 0) hubConfig.stopLossPips = newSL;
   
   double newTP = ExtractDoubleFromJson(configJson, "takeProfitPips");
   if(newTP > 0) hubConfig.takeProfitPips = newTP;
   
   Print("[RobotHub] Config updated from Hub");
   hubClient.SendStatus("config_applied", AccountInfoDouble(ACCOUNT_EQUITY),
                        AccountInfoDouble(ACCOUNT_BALANCE), CountOpenTrades());
}

//+------------------------------------------------------------------+
//| Extract double value from JSON string                              |
//+------------------------------------------------------------------+
double ExtractDoubleFromJson(string &json, string key)
{
   string searchKey = "\"" + key + "\":";
   int pos = StringFind(json, searchKey);
   if(pos < 0) return 0;
   
   pos += StringLen(searchKey);
   int endPos = pos;
   
   // Find end of number
   while(endPos < StringLen(json)) {
      string ch = StringSubstr(json, endPos, 1);
      if(ch == "," || ch == "}" || ch == " " || ch == "\n") break;
      endPos++;
   }
   
   string valueStr = StringSubstr(json, pos, endPos - pos);
   return StringToDouble(valueStr);
}

//+------------------------------------------------------------------+
//| Close all trades                                                   |
//+------------------------------------------------------------------+
void CloseAllTrades()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--) {
      if(!posInfo.SelectByIndex(i)) continue;
      if(posInfo.Magic() != magicNumber) continue;
      if(posInfo.Symbol() != _Symbol) continue;
      
      trade.PositionClose(posInfo.Ticket());
   }
   
   Print("[RobotHub] All trades closed");
   
   if(hubClient.IsConnected()) {
      hubClient.SendStatus("trades_closed", AccountInfoDouble(ACCOUNT_EQUITY),
                           AccountInfoDouble(ACCOUNT_BALANCE), 0);
   }
}

//+------------------------------------------------------------------+
//| Trade transaction handler                                          |
//+------------------------------------------------------------------+
void OnTradeTransaction(
   const MqlTradeTransaction& trans,
   const MqlTradeRequest& request,
   const MqlTradeResult& result)
{
   //--- Notify Hub about trade changes
   if(trans.type == TRADE_TRANSACTION_DEAL_ADD && hubClient.IsConnected()) {
      if(trans.deal_type == DEAL_TYPE_BUY || trans.deal_type == DEAL_TYPE_SELL) {
         string action = (trans.deal_type == DEAL_TYPE_BUY) ? "buy_executed" : "sell_executed";
         hubClient.SendTradeUpdate(action, trans.symbol, trans.volume, trans.price, 0, 0, (int)trans.deal);
      }
   }
   
   //--- Trade closed
   if(trans.type == TRADE_TRANSACTION_HISTORY_ADD && hubClient.IsConnected()) {
      HistoryDealSelect(trans.deal);
      double profit = HistoryDealGetDouble(trans.deal, DEAL_PROFIT);
      double commission = HistoryDealGetDouble(trans.deal, DEAL_COMMISSION);
      double swap = HistoryDealGetDouble(trans.deal, DEAL_SWAP);
      
      string closeMsg = StringFormat(
         "{\"type\":\"trade_closed\",\"robot_id\":\"%s\",\"deal\":%d,\"profit\":%.2f,\"commission\":%.2f,\"swap\":%.2f}\n",
         InpRobotId, trans.deal, profit, commission, swap
      );
      hubClient.Send(closeMsg);
   }
}

//+------------------------------------------------------------------+
//| Get deinit reason text                                             |
//+------------------------------------------------------------------+
string GetDeinitReasonText(int reason)
{
   switch(reason) {
      case REASON_PROGRAM:     return "Program removed";
      case REASON_REMOVE:      return "EA removed from chart";
      case REASON_RECOMPILE:   return "Recompiled";
      case REASON_CHARTCHANGE: return "Symbol or timeframe changed";
      case REASON_CHARTCLOSE:  return "Chart closed";
      case REASON_PARAMETERS:  return "Parameters changed";
      case REASON_ACCOUNT:     return "Account changed";
      case REASON_TEMPLATE:    return "Template changed";
      case REASON_INITFAILED:  return "Init failed";
      case REASON_CLOSE:       return "Terminal closed";
      default:                 return "Unknown";
   }
}
//+------------------------------------------------------------------+
