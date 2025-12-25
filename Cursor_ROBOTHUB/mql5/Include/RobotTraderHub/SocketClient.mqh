//+------------------------------------------------------------------+
//|                                              SocketClient.mqh    |
//|                                    RobotTraderHub Socket Client  |
//|                            Based on SocketLibrary.mqh by JC      |
//+------------------------------------------------------------------+
#property copyright "RobotTraderHub"
#property link      "https://robottraderhub.com"
#property strict

// Socket constants
#define SOCKET_HANDLE32       uint
#define SOCKET_HANDLE64       ulong
#define AF_INET               2
#define SOCK_STREAM           1
#define IPPROTO_TCP           6
#define INVALID_SOCKET32      0xFFFFFFFF
#define INVALID_SOCKET64      0xFFFFFFFFFFFFFFFF
#define SOCKET_ERROR          -1
#define INADDR_NONE           0xFFFFFFFF
#define FIONBIO               0x8004667E
#define WSAWOULDBLOCK         10035

struct sockaddr {
   short family;
   ushort port;
   uint address;
   ulong ignore;
};

// DLL imports
#import "ws2_32.dll"
   SOCKET_HANDLE32 socket(int, int, int);
   SOCKET_HANDLE64 socket(int, int, uint);
   int connect(SOCKET_HANDLE32, sockaddr&, int);
   int connect(SOCKET_HANDLE64, sockaddr&, int);
   int closesocket(SOCKET_HANDLE32);
   int closesocket(SOCKET_HANDLE64);
   int send(SOCKET_HANDLE32, uchar&[], int, int);
   int send(SOCKET_HANDLE64, uchar&[], int, int);
   int recv(SOCKET_HANDLE32, uchar&[], int, int);
   int recv(SOCKET_HANDLE64, uchar&[], int, int);
   int ioctlsocket(SOCKET_HANDLE32, uint, uint&);
   int ioctlsocket(SOCKET_HANDLE64, uint, uint&);
   uint inet_addr(uchar&[]);
   int WSAGetLastError();
   ushort htons(ushort);
#import

#import "kernel32.dll"
   void RtlMoveMemory(uint&, uint, int);
   void RtlMoveMemory(ulong&, ulong, int);
#import

//+------------------------------------------------------------------+
//| RobotTraderHub Socket Client                                      |
//+------------------------------------------------------------------+
class CRobotHubClient
{
private:
   SOCKET_HANDLE32 m_socket32;
   SOCKET_HANDLE64 m_socket64;
   bool m_connected;
   int m_lastError;
   string m_serverHost;
   ushort m_serverPort;
   string m_pendingData;
   int m_receiveBufferSize;
   
   string m_robotId;
   string m_userId;
   string m_configHash;
   string m_configSignature;
   
public:
   CRobotHubClient() {
      m_connected = false;
      m_lastError = 0;
      m_receiveBufferSize = 10000;
      m_socket32 = 0;
      m_socket64 = 0;
   }
   
   ~CRobotHubClient() {
      Disconnect();
   }
   
   //--- Connection methods
   bool Connect(string host, ushort port) {
      m_serverHost = host;
      m_serverPort = port;
      
      // Create socket
      if(TerminalInfoInteger(TERMINAL_X64)) {
         uint proto = IPPROTO_TCP;
         m_socket64 = socket(AF_INET, SOCK_STREAM, proto);
         if(m_socket64 == INVALID_SOCKET64) {
            m_lastError = WSAGetLastError();
            Print("[RobotHub] Socket creation failed (64-bit), error: ", m_lastError);
            return false;
         }
      } else {
         int proto = IPPROTO_TCP;
         m_socket32 = socket(AF_INET, SOCK_STREAM, proto);
         if(m_socket32 == INVALID_SOCKET32) {
            m_lastError = WSAGetLastError();
            Print("[RobotHub] Socket creation failed (32-bit), error: ", m_lastError);
            return false;
         }
      }
      
      // Resolve address
      uchar arrHost[];
      StringToCharArray(host, arrHost);
      ArrayResize(arrHost, ArraySize(arrHost) + 1);
      uint addr = inet_addr(arrHost);
      
      if(addr == INADDR_NONE) {
         Print("[RobotHub] Invalid host address: ", host);
         return false;
      }
      
      // Connect
      sockaddr server;
      server.family = AF_INET;
      server.port = htons(port);
      server.address = addr;
      
      int res;
      if(TerminalInfoInteger(TERMINAL_X64)) {
         res = connect(m_socket64, server, sizeof(sockaddr));
      } else {
         res = connect(m_socket32, server, sizeof(sockaddr));
      }
      
      if(res == SOCKET_ERROR) {
         m_lastError = WSAGetLastError();
         Print("[RobotHub] Connection failed to ", host, ":", port, ", error: ", m_lastError);
         return false;
      }
      
      m_connected = true;
      Print("[RobotHub] Connected to ", host, ":", port);
      return true;
   }
   
   void Disconnect() {
      if(TerminalInfoInteger(TERMINAL_X64)) {
         if(m_socket64 != 0) {
            closesocket(m_socket64);
            m_socket64 = 0;
         }
      } else {
         if(m_socket32 != 0) {
            closesocket(m_socket32);
            m_socket32 = 0;
         }
      }
      m_connected = false;
   }
   
   bool IsConnected() { return m_connected; }
   int GetLastError() { return m_lastError; }
   
   //--- Send/Receive
   bool Send(string message) {
      if(!m_connected) return false;
      
      uchar arr[];
      StringToCharArray(message, arr);
      int size = ArraySize(arr) - 1;  // Remove null terminator
      
      int res;
      if(TerminalInfoInteger(TERMINAL_X64)) {
         res = send(m_socket64, arr, size, 0);
      } else {
         res = send(m_socket32, arr, size, 0);
      }
      
      if(res == SOCKET_ERROR) {
         m_lastError = WSAGetLastError();
         if(m_lastError != WSAWOULDBLOCK) {
            m_connected = false;
            Print("[RobotHub] Send failed, error: ", m_lastError);
         }
         return false;
      }
      
      return true;
   }
   
   string Receive(string separator = "\n") {
      if(!m_connected) return "";
      
      uchar buffer[];
      ArrayResize(buffer, m_receiveBufferSize);
      
      // Set non-blocking
      uint nonblock = 1;
      if(TerminalInfoInteger(TERMINAL_X64)) {
         ioctlsocket(m_socket64, FIONBIO, nonblock);
      } else {
         ioctlsocket(m_socket32, FIONBIO, nonblock);
      }
      
      int res = 1;
      while(res > 0) {
         if(TerminalInfoInteger(TERMINAL_X64)) {
            res = recv(m_socket64, buffer, m_receiveBufferSize, 0);
         } else {
            res = recv(m_socket32, buffer, m_receiveBufferSize, 0);
         }
         
         if(res > 0) {
            m_pendingData += CharArrayToString(buffer, 0, res);
         } else if(res == 0) {
            m_connected = false;
         } else {
            m_lastError = WSAGetLastError();
            if(m_lastError != WSAWOULDBLOCK) {
               m_connected = false;
            }
         }
      }
      
      // Check for complete message
      if(separator != "" && m_pendingData != "") {
         int idx = StringFind(m_pendingData, separator);
         if(idx >= 0) {
            string result = StringSubstr(m_pendingData, 0, idx);
            m_pendingData = StringSubstr(m_pendingData, idx + StringLen(separator));
            return result;
         }
      }
      
      return "";
   }
   
   //--- RobotTraderHub specific methods
   void SetRobotInfo(string robotId, string userId, string configHash, string signature) {
      m_robotId = robotId;
      m_userId = userId;
      m_configHash = configHash;
      m_configSignature = signature;
   }
   
   bool Authenticate() {
      if(!m_connected) return false;
      
      string authMsg = StringFormat(
         "{\"type\":\"auth\",\"robot_id\":\"%s\",\"user_id\":\"%s\",\"hash\":\"%s\",\"sig\":\"%s\"}\n",
         m_robotId, m_userId, m_configHash, m_configSignature
      );
      
      return Send(authMsg);
   }
   
   bool SendHeartbeat() {
      if(!m_connected) return false;
      
      string msg = StringFormat(
         "{\"type\":\"heartbeat\",\"robot_id\":\"%s\",\"timestamp\":\"%s\"}\n",
         m_robotId, TimeToString(TimeCurrent(), TIME_DATE|TIME_SECONDS)
      );
      
      return Send(msg);
   }
   
   bool SendTradeUpdate(string action, string symbol, double volume, double price, double sl, double tp, int ticket) {
      if(!m_connected) return false;
      
      string msg = StringFormat(
         "{\"type\":\"trade\",\"robot_id\":\"%s\",\"action\":\"%s\",\"symbol\":\"%s\",\"volume\":%.2f,\"price\":%.5f,\"sl\":%.5f,\"tp\":%.5f,\"ticket\":%d}\n",
         m_robotId, action, symbol, volume, price, sl, tp, ticket
      );
      
      return Send(msg);
   }
   
   bool SendStatus(string status, double equity, double balance, int openTrades) {
      if(!m_connected) return false;
      
      string msg = StringFormat(
         "{\"type\":\"status\",\"robot_id\":\"%s\",\"status\":\"%s\",\"equity\":%.2f,\"balance\":%.2f,\"open_trades\":%d}\n",
         m_robotId, status, equity, balance, openTrades
      );
      
      return Send(msg);
   }
   
   bool SendError(string errorMsg) {
      if(!m_connected) return false;
      
      string msg = StringFormat(
         "{\"type\":\"error\",\"robot_id\":\"%s\",\"error\":\"%s\"}\n",
         m_robotId, errorMsg
      );
      
      return Send(msg);
   }
};

