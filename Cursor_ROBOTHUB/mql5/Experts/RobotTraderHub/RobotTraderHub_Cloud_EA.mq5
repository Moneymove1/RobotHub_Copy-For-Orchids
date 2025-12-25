//+------------------------------------------------------------------+
//|                                     RobotTraderHub_Cloud_EA.mq5  |
//|                                              RobotTraderHub      |
//|                                   https://robottraderhub.com     |
//+------------------------------------------------------------------+
#property copyright "RobotTraderHub"
#property link      "https://robottraderhub.com"
#property version   "1.00"
#property description "RobotTraderHub Cloud EA - Stateless Executor"
#property description "All strategy logic runs on the server"
#property description "This EA only executes orders from the server"

#include <Trade\Trade.mqh>
#include <Trade\PositionInfo.mqh>
#include <Trade\SymbolInfo.mqh>

//--- Input parameters
input group "=== RobotTraderHub Cloud Configuration ==="
input string   InpApiUrl = "https://api.robottraderhub.com";  // API Base URL
input string   InpApiKey = "";                                 // API Key
input string   InpRobotId = "";                                // Robot ID
input int      InpPollInterval = 2000;                         // Poll interval (ms)
input int      InpHeartbeatInterval = 5000;                    // Heartbeat interval (ms)

input group "=== Trading Parameters ==="
input ENUM_TIMEFRAMES InpTimeframe = PERIOD_H1;               // Timeframe
input int      InpMaxCandles = 200;                            // Candles to send
input int      InpMagicNumber = 123456;                        // Magic Number
input int      InpSlippage = 10;                               // Slippage (points)

//--- Global variables
CTrade         trade;
CPositionInfo  posInfo;
CSymbolInfo    symbolInfo;

// State tracking
datetime       lastPollTime = 0;
datetime       lastHeartbeatTime = 0;
string         lastSignalHash = "";
bool           isConnected = false;
int            errorCount = 0;
double         dailyStartBalance = 0;
double         maxEquity = 0;
int            dailyTradeCount = 0;

//+------------------------------------------------------------------+
//| Expert initialization function                                     |
//+------------------------------------------------------------------+
int OnInit()
{
   //--- Validate configuration
   if(InpApiKey == "" || InpRobotId == "") {
      Print("[CloudEA] ERROR: API Key and Robot ID are required");
      return INIT_FAILED;
   }
   
   //--- Initialize symbol info
   if(!symbolInfo.Name(_Symbol)) {
      Print("[CloudEA] ERROR: Failed to initialize symbol info");
      return INIT_FAILED;
   }
   
   //--- Initialize trade object
   trade.SetExpertMagicNumber(InpMagicNumber);
   trade.SetDeviationInPoints(InpSlippage);
   trade.SetTypeFilling(ORDER_FILLING_IOC);
   
   //--- Initialize tracking
   dailyStartBalance = AccountInfoDouble(ACCOUNT_BALANCE);
   maxEquity = AccountInfoDouble(ACCOUNT_EQUITY);
   
   //--- Set timer for polling (1 second granularity)
   EventSetMillisecondTimer(1000);
   
   //--- Initial connection test
   isConnected = TestConnection();
   
   Print("[CloudEA] Initialized - Robot ID: ", InpRobotId);
   Print("[CloudEA] Symbol: ", _Symbol, " Timeframe: ", EnumToString(InpTimeframe));
   Print("[CloudEA] Connection status: ", isConnected ? "Connected" : "Disconnected");
   
   return INIT_SUCCEEDED;
}

//+------------------------------------------------------------------+
//| Expert deinitialization function                                   |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   EventKillTimer();
   
   //--- Notify server of shutdown
   if(isConnected) {
      SendHeartbeat("stopped");
   }
   
   Print("[CloudEA] Deinitialized. Reason: ", reason);
}

//+------------------------------------------------------------------+
//| Timer function                                                     |
//+------------------------------------------------------------------+
void OnTimer()
{
   uint currentTime = GetTickCount();
   
   //--- Poll for signals
   if(currentTime - lastPollTime >= (uint)InpPollInterval) {
      PollForSignals();
      lastPollTime = currentTime;
   }
   
   //--- Send heartbeat
   if(currentTime - lastHeartbeatTime >= (uint)InpHeartbeatInterval) {
      SendHeartbeat("running");
      lastHeartbeatTime = currentTime;
   }
}

//+------------------------------------------------------------------+
//| Tick function                                                      |
//+------------------------------------------------------------------+
void OnTick()
{
   //--- Update max equity
   double currentEquity = AccountInfoDouble(ACCOUNT_EQUITY);
   if(currentEquity > maxEquity) {
      maxEquity = currentEquity;
   }
   
   //--- Check for daily reset
   CheckDailyReset();
}

//+------------------------------------------------------------------+
//| Poll server for signals                                            |
//+------------------------------------------------------------------+
void PollForSignals()
{
   //--- Build market snapshot
   string snapshot = BuildMarketSnapshot();
   
   //--- Send to server and get decision
   string response = SendToServer("/v1/strategy/evaluate?robot_id=" + InpRobotId, snapshot, "POST");
   
   if(response == "") {
      errorCount++;
      if(errorCount >= 10) {
         isConnected = false;
         Print("[CloudEA] Connection lost after ", errorCount, " errors");
      }
      return;
   }
   
   errorCount = 0;
   isConnected = true;
   
   //--- Parse and execute decision
   ProcessServerDecision(response);
}

//+------------------------------------------------------------------+
//| Build market snapshot JSON                                         |
//+------------------------------------------------------------------+
string BuildMarketSnapshot()
{
   symbolInfo.RefreshRates();
   
   //--- Get OHLCV data
   MqlRates rates[];
   int copied = CopyRates(_Symbol, InpTimeframe, 0, InpMaxCandles, rates);
   
   if(copied <= 0) {
      Print("[CloudEA] Failed to copy rates");
      return "";
   }
   
   //--- Build arrays
   string openStr = "[";
   string highStr = "[";
   string lowStr = "[";
   string closeStr = "[";
   string volumeStr = "[";
   
   for(int i = 0; i < copied; i++) {
      if(i > 0) {
         openStr += ",";
         highStr += ",";
         lowStr += ",";
         closeStr += ",";
         volumeStr += ",";
      }
      openStr += DoubleToString(rates[i].open, (int)symbolInfo.Digits());
      highStr += DoubleToString(rates[i].high, (int)symbolInfo.Digits());
      lowStr += DoubleToString(rates[i].low, (int)symbolInfo.Digits());
      closeStr += DoubleToString(rates[i].close, (int)symbolInfo.Digits());
      volumeStr += IntegerToString(rates[i].tick_volume);
   }
   
   openStr += "]";
   highStr += "]";
   lowStr += "]";
   closeStr += "]";
   volumeStr += "]";
   
   //--- Calculate daily P&L
   double currentBalance = AccountInfoDouble(ACCOUNT_BALANCE);
   double dailyPnl = 0;
   if(dailyStartBalance > 0) {
      dailyPnl = ((currentBalance - dailyStartBalance) / dailyStartBalance) * 100;
   }
   
   //--- Build JSON
   string json = "{";
   json += "\"symbol\":\"" + _Symbol + "\",";
   json += "\"timeframe\":\"" + EnumToString(InpTimeframe) + "\",";
   json += "\"ohlcv\":{";
   json += "\"open\":" + openStr + ",";
   json += "\"high\":" + highStr + ",";
   json += "\"low\":" + lowStr + ",";
   json += "\"close\":" + closeStr + ",";
   json += "\"volume\":" + volumeStr;
   json += "},";
   json += "\"bid\":" + DoubleToString(symbolInfo.Bid(), (int)symbolInfo.Digits()) + ",";
   json += "\"ask\":" + DoubleToString(symbolInfo.Ask(), (int)symbolInfo.Digits()) + ",";
   json += "\"spread\":" + DoubleToString(symbolInfo.Spread() * symbolInfo.Point() / 0.0001, 1) + ",";
   json += "\"balance\":" + DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE), 2) + ",";
   json += "\"equity\":" + DoubleToString(AccountInfoDouble(ACCOUNT_EQUITY), 2) + ",";
   json += "\"margin_free\":" + DoubleToString(AccountInfoDouble(ACCOUNT_MARGIN_FREE), 2) + ",";
   json += "\"open_trades\":" + IntegerToString(CountOpenTrades()) + ",";
   json += "\"daily_trades\":" + IntegerToString(dailyTradeCount) + ",";
   json += "\"daily_pnl\":" + DoubleToString(dailyPnl, 2) + ",";
   json += "\"max_equity\":" + DoubleToString(maxEquity, 2) + ",";
   json += "\"tick_value\":" + DoubleToString(symbolInfo.TickValue(), 4) + ",";
   json += "\"point\":" + DoubleToString(symbolInfo.Point(), (int)symbolInfo.Digits()) + ",";
   json += "\"digits\":" + IntegerToString((int)symbolInfo.Digits());
   json += "}";
   
   return json;
}

//+------------------------------------------------------------------+
//| Process server decision                                            |
//+------------------------------------------------------------------+
void ProcessServerDecision(string &response)
{
   //--- Parse JSON response
   bool shouldTrade = ExtractBoolFromJson(response, "should_trade");
   string direction = ExtractStringFromJson(response, "direction");
   
   if(!shouldTrade || direction == "hold") {
      return;  // No action needed
   }
   
   //--- Check for emergency close
   if(direction == "emergency_close") {
      Print("[CloudEA] EMERGENCY CLOSE received from server");
      CloseAllTrades();
      return;
   }
   
   //--- Extract trade parameters
   double lotSize = ExtractDoubleFromJson(response, "lot_size");
   double entryPrice = ExtractDoubleFromJson(response, "entry_price");
   double stopLoss = ExtractDoubleFromJson(response, "stop_loss");
   double takeProfit = ExtractDoubleFromJson(response, "take_profit");
   double confidence = ExtractDoubleFromJson(response, "confidence");
   
   //--- Validate parameters
   if(lotSize <= 0 || stopLoss <= 0) {
      Print("[CloudEA] Invalid trade parameters received");
      return;
   }
   
   //--- Generate signal hash to prevent duplicate execution
   string signalHash = StringFormat("%.5f_%.5f_%.2f", entryPrice, stopLoss, lotSize);
   if(signalHash == lastSignalHash) {
      return;  // Already processed this signal
   }
   
   //--- Execute trade
   bool success = false;
   
   if(direction == "buy") {
      success = ExecuteBuy(lotSize, stopLoss, takeProfit);
   }
   else if(direction == "sell") {
      success = ExecuteSell(lotSize, stopLoss, takeProfit);
   }
   
   if(success) {
      lastSignalHash = signalHash;
      dailyTradeCount++;
      Print("[CloudEA] Trade executed: ", direction, " ", lotSize, " lots (confidence: ", confidence, "%)");
      
      //--- Report execution to server
      ReportExecution(direction, lotSize, entryPrice, stopLoss, takeProfit, true, "");
   }
}

//+------------------------------------------------------------------+
//| Execute BUY trade                                                  |
//+------------------------------------------------------------------+
bool ExecuteBuy(double lotSize, double sl, double tp)
{
   symbolInfo.RefreshRates();
   
   double price = symbolInfo.Ask();
   int digits = (int)symbolInfo.Digits();
   
   sl = NormalizeDouble(sl, digits);
   tp = NormalizeDouble(tp, digits);
   
   string comment = StringFormat("RH_Cloud_%s", StringSubstr(InpRobotId, 0, 8));
   
   bool result = trade.PositionOpen(_Symbol, ORDER_TYPE_BUY, lotSize, price, sl, tp, comment);
   
   if(!result) {
      Print("[CloudEA] BUY failed: ", trade.ResultRetcodeDescription());
      ReportExecution("buy", lotSize, price, sl, tp, false, trade.ResultRetcodeDescription());
   }
   
   return result;
}

//+------------------------------------------------------------------+
//| Execute SELL trade                                                 |
//+------------------------------------------------------------------+
bool ExecuteSell(double lotSize, double sl, double tp)
{
   symbolInfo.RefreshRates();
   
   double price = symbolInfo.Bid();
   int digits = (int)symbolInfo.Digits();
   
   sl = NormalizeDouble(sl, digits);
   tp = NormalizeDouble(tp, digits);
   
   string comment = StringFormat("RH_Cloud_%s", StringSubstr(InpRobotId, 0, 8));
   
   bool result = trade.PositionOpen(_Symbol, ORDER_TYPE_SELL, lotSize, price, sl, tp, comment);
   
   if(!result) {
      Print("[CloudEA] SELL failed: ", trade.ResultRetcodeDescription());
      ReportExecution("sell", lotSize, price, sl, tp, false, trade.ResultRetcodeDescription());
   }
   
   return result;
}

//+------------------------------------------------------------------+
//| Close all trades                                                   |
//+------------------------------------------------------------------+
void CloseAllTrades()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--) {
      if(posInfo.SelectByIndex(i)) {
         if(posInfo.Magic() == InpMagicNumber && posInfo.Symbol() == _Symbol) {
            trade.PositionClose(posInfo.Ticket());
         }
      }
   }
   
   Print("[CloudEA] All trades closed");
}

//+------------------------------------------------------------------+
//| Count open trades                                                  |
//+------------------------------------------------------------------+
int CountOpenTrades()
{
   int count = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--) {
      if(posInfo.SelectByIndex(i)) {
         if(posInfo.Magic() == InpMagicNumber && posInfo.Symbol() == _Symbol) {
            count++;
         }
      }
   }
   return count;
}

//+------------------------------------------------------------------+
//| Send heartbeat to server                                           |
//+------------------------------------------------------------------+
void SendHeartbeat(string status)
{
   string json = "{";
   json += "\"robot_id\":\"" + InpRobotId + "\",";
   json += "\"status\":\"" + status + "\",";
   json += "\"symbol\":\"" + _Symbol + "\",";
   json += "\"equity\":" + DoubleToString(AccountInfoDouble(ACCOUNT_EQUITY), 2) + ",";
   json += "\"balance\":" + DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE), 2) + ",";
   json += "\"open_trades\":" + IntegerToString(CountOpenTrades()) + ",";
   json += "\"timestamp\":" + IntegerToString(TimeCurrent());
   json += "}";
   
   SendToServer("/v1/heartbeat", json, "POST");
}

//+------------------------------------------------------------------+
//| Report execution to server                                         |
//+------------------------------------------------------------------+
void ReportExecution(string direction, double lots, double price, double sl, double tp, bool success, string error)
{
   string json = "{";
   json += "\"robot_id\":\"" + InpRobotId + "\",";
   json += "\"symbol\":\"" + _Symbol + "\",";
   json += "\"direction\":\"" + direction + "\",";
   json += "\"lots\":" + DoubleToString(lots, 2) + ",";
   json += "\"price\":" + DoubleToString(price, (int)symbolInfo.Digits()) + ",";
   json += "\"sl\":" + DoubleToString(sl, (int)symbolInfo.Digits()) + ",";
   json += "\"tp\":" + DoubleToString(tp, (int)symbolInfo.Digits()) + ",";
   json += "\"success\":" + (success ? "true" : "false") + ",";
   json += "\"error\":\"" + error + "\",";
   json += "\"ticket\":" + IntegerToString((int)trade.ResultOrder()) + ",";
   json += "\"timestamp\":" + IntegerToString(TimeCurrent());
   json += "}";
   
   SendToServer("/v1/mt5/push", json, "POST");
}

//+------------------------------------------------------------------+
//| Test connection to server                                          |
//+------------------------------------------------------------------+
bool TestConnection()
{
   string response = SendToServer("/v1/health", "", "GET");
   return (response != "" && StringFind(response, "error") < 0);
}

//+------------------------------------------------------------------+
//| Send HTTP request to server                                        |
//+------------------------------------------------------------------+
string SendToServer(string endpoint, string payload, string method)
{
   string url = InpApiUrl + endpoint;
   string headers = "Content-Type: application/json\r\n";
   headers += "Authorization: Bearer " + InpApiKey + "\r\n";
   headers += "X-Robot-ID: " + InpRobotId + "\r\n";
   
   char postData[];
   char resultData[];
   string resultHeaders;
   
   if(payload != "") {
      StringToCharArray(payload, postData, 0, WHOLE_ARRAY, CP_UTF8);
   }
   
   int timeout = 5000;  // 5 seconds
   
   int res = WebRequest(method, url, headers, timeout, postData, resultData, resultHeaders);
   
   if(res == -1) {
      int error = GetLastError();
      if(error == 4014) {
         Print("[CloudEA] Add this URL to allowed list: ", InpApiUrl);
      }
      return "";
   }
   
   if(res != 200 && res != 201) {
      Print("[CloudEA] HTTP Error: ", res);
      return "";
   }
   
   return CharArrayToString(resultData, 0, WHOLE_ARRAY, CP_UTF8);
}

//+------------------------------------------------------------------+
//| Check for daily reset                                              |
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
      dailyTradeCount = 0;
      lastSignalHash = "";
      Print("[CloudEA] Daily reset - New balance: ", dailyStartBalance);
   }
}

//+------------------------------------------------------------------+
//| Extract string from JSON                                           |
//+------------------------------------------------------------------+
string ExtractStringFromJson(string &json, string key)
{
   string searchKey = "\"" + key + "\":\"";
   int pos = StringFind(json, searchKey);
   if(pos < 0) return "";
   
   pos += StringLen(searchKey);
   int endPos = StringFind(json, "\"", pos);
   if(endPos < 0) return "";
   
   return StringSubstr(json, pos, endPos - pos);
}

//+------------------------------------------------------------------+
//| Extract double from JSON                                           |
//+------------------------------------------------------------------+
double ExtractDoubleFromJson(string &json, string key)
{
   string searchKey = "\"" + key + "\":";
   int pos = StringFind(json, searchKey);
   if(pos < 0) return 0;
   
   pos += StringLen(searchKey);
   int endPos = pos;
   
   while(endPos < StringLen(json)) {
      string ch = StringSubstr(json, endPos, 1);
      if(ch == "," || ch == "}" || ch == " " || ch == "\n") break;
      endPos++;
   }
   
   string valueStr = StringSubstr(json, pos, endPos - pos);
   return StringToDouble(valueStr);
}

//+------------------------------------------------------------------+
//| Extract bool from JSON                                             |
//+------------------------------------------------------------------+
bool ExtractBoolFromJson(string &json, string key)
{
   string searchKey = "\"" + key + "\":";
   int pos = StringFind(json, searchKey);
   if(pos < 0) return false;
   
   pos += StringLen(searchKey);
   string valueStr = StringSubstr(json, pos, 5);
   
   return (StringFind(valueStr, "true") >= 0);
}
//+------------------------------------------------------------------+

