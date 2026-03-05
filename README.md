# Market Heatmap Analyzer

## Introduction

Market Heatmap Analyzer is a Python-based quantitative analysis tool with a graphical user interface (GUI). It helps traders and analysts visualize historical trading volume and price volatility across various market hours and days. By identifying the most active and volatile periods, users can optimize their trading strategies.

## Features

*   **Multi-Market Support**: Analyzes Cryptocurrencies, US Stocks, Taiwan Stocks, Futures, and Forex.
*   **Modern GUI**: A clean and responsive interface built with CustomTkinter.
*   **7x24 Heatmaps**: Visualizes average trading volume and price volatility for every hour of the week.
*   **Seasonality Bar Charts**: Displays average metrics grouped by day of the week and month of the year.
*   **Statistical Guide**: Automatically calculates and highlights peak trading hours and daily maximums.
*   **Asynchronous Processing**: Ensures the UI remains responsive while downloading data from Binance and Yahoo Finance.

## Installation

1. Ensure you have Python 3.8 or a newer version installed on your system.
2. Clone or download this repository to your local machine.
3. Open a terminal in the project directory and install the required dependencies:

```bash
pip install -r requirements.txt
```

## Usage

Start the graphical interface by running the main application script:

```bash
python gui_app.py
```

1.  **Select Market Category**: Choose from the dropdown menu (e.g., Crypto, US Stocks, Taiwan Stocks, Futures, Forex).
2.  **Select or Enter Symbol**: Choose a pre-defined ticker symbol from the list or type in your own (e.g., BTC/USDT, AAPL, ^TWII).
3.  **Analyze**: Click the start analysis button. The application will fetch historical data and process it.
4.  **View Results**: Switch between the Heatmaps, Bar Charts, and Statistics tabs on the right panel to explore the data.

## Project Structure

*   `gui_app.py`: The main entry point containing the CustomTkinter graphical interface.
*   `data_fetcher.py`: Handles data retrieval from Binance (via ccxt) and Yahoo Finance (via yfinance).
*   `data_processor.py`: Cleans data, converts timezones (to Asia/Taipei), and calculates volatility and aggregates.
*   `visualizer.py`: Generates the matplotlib and seaborn charts and formats the data labels.
*   `main.py`: (Optional) The original command-line interface version of the application.

## Data Sources

*   **Cryptocurrency**: Historical 1-hour OHLCV data from Binance.
*   **Traditional Markets**: Historical 1-hour data from Yahoo Finance. Note that historical intraday data availability may vary by asset on Yahoo Finance.
