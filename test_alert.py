from dotenv import load_dotenv
load_dotenv()

from src.alerts import send_telegram_message

message = """🔥 <b>Buzz Scanner Alert</b>

<b>Top buzzing stocks right now:</b>

1. <b>RELIANCE</b>
   Buzz Score: 3.2
   Price: 2456.75 (📈 +1.2%)
   Sentiment: Positive
   Mentions: 14

2. <b>TCS</b>
   Buzz Score: 2.8
   Price: 3891.50 (📉 -0.4%)
   Sentiment: Negative
   Mentions: 9

3. <b>AAPL</b>
   Buzz Score: 2.1
   Price: 189.30 (📈 +0.8%)
   Sentiment: Positive
   Mentions: 7

⏱ Updated: 05:45 PM IST"""

print("Sending test alert to Telegram...")
send_telegram_message(message)
print("Done! Check your Telegram now.")