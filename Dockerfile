FROM python:3.10-slim

# Install Firefox, Geckodriver & dependencies
RUN apt-get update && apt-get install -y \
    firefox-esr \
    wget \
    libgtk-3-0 \
    libdbus-glib-1-2 \
    libxt6 \
    && wget https://github.com/mozilla/geckodriver/releases/download/v0.33.0/geckodriver-v0.33.0-linux64.tar.gz \
    && tar -xvzf geckodriver-v0.33.0-linux64.tar.gz -C /usr/local/bin/ \
    && chmod +x /usr/local/bin/geckodriver \
    && rm geckodriver-v0.33.0-linux64.tar.gz

WORKDIR /app
COPY . .

# Install Python libraries
RUN pip install pyTelegramBotAPI selenium

# Run the bot
CMD ["python", "bot.py"]