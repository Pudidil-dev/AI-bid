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
ACTIVE_SYMBOLS = ["BUMI", "GOTO", "DEWA", "AMMN", "BREN", "BRMS", "INCO", "BRPT", "BBYB", "CDIA", "PANI",]

# Stockbit Configuration
STOCKBIT_TOKEN = "eyJhbGciOiJSUzI1NiIsImtpZCI6IjU3MDc0NjI3LTg4MWItNDQzZC04OTcyLTdmMmMzOTNlMzYyOSIsInR5cCI6IkpXVCJ9.eyJkYXRhIjp7InVzZSI6IkZhZGhpbHJhaG1hbjEyIiwiZW1hIjoiZmFkaWxyYWhtYW5oYWtpbTJAZ21haWwuY29tIiwiZnVsIjoiRmFkaGlsUmFobWFobmFraW0iLCJzZXMiOiJRZU56VERpY1ZEMHhETVhwIiwiZHZjIjoiZDQ1Y2YwZTdiYmM3NDg1YmVjOGUxMGY3Mjk4Y2Q0NjAiLCJ1aWQiOjE1MzE4NDMsImNvdSI6IklEIn0sImV4cCI6MTc2NjE5NjYxMCwiaWF0IjoxNzY2MTEwMjEwLCJpc3MiOiJTVE9DS0JJVCIsImp0aSI6IjJjOTc0ZjhmLWFkMTQtNDc4OS04YzNhLWU5NDZmMDBkN2E1MyIsIm5iZiI6MTc2NjExMDIxMCwidmVyIjoidjEifQ.rGcttXO4Poqj_tLdP-kaG5i5wYAtvfRZ06TXZzUfzqPiTBy0RDB-Ki2qU9-n9bnUH9dEEoICDkap5ugpWhK1d6KwCSvm_KI2iM62_ikKbEPApJ5_iBvOPVWo8cvHK4_9qjHJoHHPVTu5PSW6f3-2fX_rxjLSXOADdQSRXi2SdcKaTg0VB9KXOoxg57LhGm6nEPoxq3BHV7-W4ReV2ayI3XlXdwmJcqyau0Tip60rXGH-O8QCCjie5yprAzGYmL4ZOBYlOZmtJZ29ZgtqY9gF1VtfxkDeyZOg2K-zXSC4lw7H7Nm9tDzWfKk1csJVjbqYSKW6TLC3XVTwluOhjQD2uw"
STOCKBIT_API_BASE = "https://exodus.stockbit.com"

# Feature Extraction
# (Add specific feature config here if needed)
