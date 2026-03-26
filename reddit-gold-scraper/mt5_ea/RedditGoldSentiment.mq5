//+------------------------------------------------------------------+
//| RedditGoldSentiment.mq5                                          |
//| Reads Reddit sentiment signal file and displays on chart.        |
//| Optionally provides trade bias alerts.                           |
//|                                                                  |
//| SETUP:                                                           |
//| 1. Place this EA on your XAUUSD chart in MT5                     |
//| 2. Set SignalFilePath to the path of mt5_signal.json             |
//|    (the file written by the Python scraper)                      |
//| 3. Allow DLL imports and file reading in MT5 settings            |
//+------------------------------------------------------------------+
#property copyright "Reddit Gold Scraper"
#property version   "1.00"
#property strict

input string SignalFilePath = "mt5_signal.json";  // Path to signal file (in MQL5/Files/)
input int    PollIntervalSeconds = 30;             // How often to check signal file
input int    MagicNumber = 234000;                 // Magic number for orders
input bool   ShowAlerts = true;                    // Show popup alerts on bias change
input bool   EnableAutoTrade = false;              // WARNING: enables auto trading

// Global state
string g_lastBias = "";
int    g_lastSignal = 0;
datetime g_lastFileTime = 0;
datetime g_lastCheck = 0;

//+------------------------------------------------------------------+
int OnInit()
{
   EventSetTimer(PollIntervalSeconds);
   Comment("Reddit Gold Sentiment EA loaded. Polling every ",
           PollIntervalSeconds, "s");
   ReadSignalFile();
   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   EventKillTimer();
   Comment("");
}

//+------------------------------------------------------------------+
void OnTimer()
{
   ReadSignalFile();
}

//+------------------------------------------------------------------+
void OnTick()
{
   // Optional: use g_lastSignal for trade logic on each tick
   if(EnableAutoTrade && g_lastSignal != 0)
   {
      // Placeholder - implement your own risk management here
      // g_lastSignal: +2=strong buy, +1=lean buy, -1=lean sell, -2=strong sell
   }
}

//+------------------------------------------------------------------+
void ReadSignalFile()
{
   if(!FileIsExist(SignalFilePath))
   {
      Comment("Signal file not found: ", SignalFilePath);
      return;
   }

   int handle = FileOpen(SignalFilePath, FILE_READ|FILE_TXT|FILE_ANSI);
   if(handle == INVALID_HANDLE)
   {
      Print("Failed to open signal file");
      return;
   }

   string content = "";
   while(!FileIsEnding(handle))
   {
      content += FileReadString(handle) + "\n";
   }
   FileClose(handle);

   // Parse key fields from JSON (simple string parsing - no JSON lib needed)
   string bias = ExtractJsonString(content, "overall_bias");
   string confidence = ExtractJsonString(content, "confidence");
   string bullPct = ExtractJsonString(content, "bull_pct");
   string bearPct = ExtractJsonString(content, "bear_pct");
   string signalCount = ExtractJsonString(content, "signal_count");
   string tradeSignal = ExtractJsonString(content, "trade_signal");
   string timestamp = ExtractJsonString(content, "timestamp");

   g_lastSignal = (int)StringToInteger(tradeSignal);

   // Update chart comment
   string display = "=== Reddit Gold Sentiment ===\n";
   display += "Bias: " + bias + "\n";
   display += "Confidence: " + confidence + "%\n";
   display += "Bull/Bear: " + bullPct + "% / " + bearPct + "%\n";
   display += "Signals: " + signalCount + "\n";
   display += "Trade Signal: " + tradeSignal + "\n";
   display += "Updated: " + timestamp + "\n";
   Comment(display);

   // Alert on bias change
   if(ShowAlerts && bias != g_lastBias && g_lastBias != "")
   {
      Alert("Gold Sentiment changed: ", g_lastBias, " -> ", bias,
            " (confidence: ", confidence, "%)");
   }
   g_lastBias = bias;
}

//+------------------------------------------------------------------+
string ExtractJsonString(string json, string key)
{
   string searchKey = "\"" + key + "\"";
   int pos = StringFind(json, searchKey);
   if(pos < 0) return "";

   int colonPos = StringFind(json, ":", pos + StringLen(searchKey));
   if(colonPos < 0) return "";

   int startPos = colonPos + 1;

   // Skip whitespace
   while(startPos < StringLen(json) &&
         (StringGetCharacter(json, startPos) == ' ' ||
          StringGetCharacter(json, startPos) == '\t'))
   {
      startPos++;
   }

   // Check if value is quoted string
   if(StringGetCharacter(json, startPos) == '"')
   {
      startPos++;
      int endPos = StringFind(json, "\"", startPos);
      if(endPos < 0) return "";
      return StringSubstr(json, startPos, endPos - startPos);
   }
   else
   {
      // Numeric or other value - read until comma, newline, or }
      int endPos = startPos;
      while(endPos < StringLen(json))
      {
         ushort ch = StringGetCharacter(json, endPos);
         if(ch == ',' || ch == '\n' || ch == '\r' || ch == '}')
            break;
         endPos++;
      }
      return StringSubstr(json, startPos, endPos - startPos);
   }
}
//+------------------------------------------------------------------+
