# Antigravity Trading System Configuration

# System
SNAPSHOT_INTERVAL = 0.1  # Seconds (Fast for dev)
WINDOW_SIZE = 30         # Seconds for rolling window (State Manager)
LABEL_DELAY = 300        # Seconds (5 minutes for real labeling)
TICK_RATE = 0.05         # Seconds (Fast simulation)

# Decision Engine
BUY_THRESHOLD = 0.7      # Probability threshold for Buy signal
RULE_THRESHOLD = 65      # Score threshold for Rule Engine

# Symbols to Track
ACTIVE_SYMBOLS = ["BBCA", "BBRI", "BMRI", "TLKM", "ASII"]

# Stockbit Configuration
STOCKBIT_TOKEN = "eyJhbGciOiJSUzI1NiIsImtpZCI6IjU3MDc0NjI3LTg4MWItNDQzZC04OTcyLTdmMmMzOTNlMzYyOSIsInR5cCI6IkpXVCJ9.eyJkYXRhIjp7InVzZSI6IkZhZGhpbHJhaG1hbjEyIiwiZW1hIjoiZmFkaWxyYWhtYW5oYWtpbTJAZ21haWwuY29tIiwiZnVsIjoiRmFkaGlsUmFobWFobmFraW0iLCJzZXMiOiJRZU56VERpY1ZEMHhETVhwIiwiZHZjIjoiZDQ1Y2YwZTdiYmM3NDg1YmVjOGUxMGY3Mjk4Y2Q0NjAiLCJ1aWQiOjE1MzE4NDMsImNvdSI6IklEIn0sImV4cCI6MTc2NjEwNDE4NSwiaWF0IjoxNzY2MDE3Nzg1LCJpc3MiOiJTVE9DS0JJVCIsImp0aSI6IjBjMmM4Yjg1LTQzMmMtNDMyMy05YjFjLTEwNTFiMDkxNDU2ZCIsIm5iZiI6MTc2NjAxNzc4NSwidmVyIjoidjEifQ.fkeVaBcfLWilyvARH1fUB7VRFDNvNJQUy2ZzaxngQ1RZSeg_wAo74ItozU8pgZWTueSIaWQliBMKp3M1ovDj5idAyknx1X8agl7rU-iC9vUXEwGiMUGf-Moh0YoD2S7-4EoNohRc1iJ4NQ8blBx_Hy5KgLJbtbiMmEWPQUsZoJcbw4ymUc3kJqWVXdaYcPSy9GLEtXgp0nTMlADUPccK7ZwFle6dv73objQykuq_oHH3Y6296O7RQawTXTLK4b6CCx3OFrqde410OAcJlS9p5GOsIb3Jo2iTSk1yM1jZhHmcxVVg9Zy5abx1-RrBWg3PcVQWzm8x6miljDSMNSxjxQ"
STOCKBIT_API_BASE = "https://exodus.stockbit.com"

# Feature Extraction
# (Add specific feature config here if needed)
