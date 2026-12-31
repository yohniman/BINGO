# Bingo Hall, free live version
    python -m pip install -r requirements.txt
    HOST=0.0.0.0 python app.py
Windows PowerShell:

    $env:HOST="0.0.0.0"; python app.py
Phones on the same trusted Wi-Fi open http://YOUR-COMPUTER-IP:5000
Rooms are lost when the app restarts. Run one server process only.

## Telegram bot
1. In Telegram, message @BotFather, send /newbot and copy the token. Keep it secret.
2. Put app.py online with an HTTPS address. Set WEB_URL and SECRET_KEY there.
3. Run the bot (Windows PowerShell):

    $env:BOT_TOKEN="your-token"; $env:WEB_URL="https://your-address"; python bot.py

   Mac/Linux:

    BOT_TOKEN=your-token WEB_URL=https://your-address python3 bot.py

Optional: SUPPORT=@your_username. The bot works only while bot.py is running.
