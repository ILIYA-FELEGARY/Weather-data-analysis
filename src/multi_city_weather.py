
import json
import re
import unicodedata
import requests
import pandas as pd

from pathlib import Path
from datetime import date, datetime, timedelta


# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = BASE_DIR / "data" / "raw" / "cities"
PROCESSED_DIR = BASE_DIR / "data" / "processed" / "cities"
REPORT_DIR = BASE_DIR / "reports" / "cities"

for folder in [RAW_DIR, PROCESSED_DIR, REPORT_DIR]:
    folder.mkdir(parents=True, exist_ok=True)


GEOCODING_URL = (
    "https://geocoding-api.open-meteo.com/v1/search"
)

WEATHER_URL = (
    "https://archive-api.open-meteo.com/v1/archive"
)

DAILY_VARIABLES = [
    "temperature_2m_max",
    "temperature_2m_min",
    "temperature_2m_mean",
    "relative_humidity_2m_mean",
    "precipitation_sum",
    "wind_speed_10m_max",
    "sunshine_duration"
]


# ==========================================
# 2. CITY SEARCH
# ==========================================

def search_city(city_name):

    if not city_name or not city_name.strip():
        raise ValueError("Please enter a city name.")

    params = {
        "name": city_name.strip(),
        "count": 10,
        "language": "en",
        "format": "json"
    }

    response = requests.get(
        GEOCODING_URL,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    results = response.json().get("results", [])

    if not results:
        return []

    cities = []

    for item in results:

        cities.append({
            "name": item.get("name"),
            "country": item.get("country", "Unknown"),
            "admin1": item.get("admin1", ""),
            "latitude": item["latitude"],
            "longitude": item["longitude"],
            "timezone": item.get(
                "timezone",
                "UTC"
            ),
            "country_code": item.get(
                "country_code",
                ""
            )
        })

    return cities


# ==========================================
# 3. CREATE UNIQUE CITY ID
# ==========================================

def create_city_id(city):

    name = unicodedata.normalize(
        "NFKD",
        city["name"]
    ).encode(
        "ascii",
        "ignore"
    ).decode("ascii")

    country = unicodedata.normalize(
        "NFKD",
        city["country"]
    ).encode(
        "ascii",
        "ignore"
    ).decode("ascii")

    name_slug = re.sub(
        r"[^a-zA-Z0-9]+",
        "_",
        name
    ).strip("_").lower()

    country_slug = re.sub(
        r"[^a-zA-Z0-9]+",
        "_",
        country
    ).strip("_").lower()

    lat = str(round(city["latitude"], 3)).replace(".", "_")
    lon = str(round(city["longitude"], 3)).replace(".", "_")

    return f"{name_slug}_{country_slug}_{lat}_{lon}"


# ==========================================
# 4. DATA CLEANING
# ==========================================

def clean_weather_data(df):

    df = df.copy()

    df["time"] = pd.to_datetime(
        df["time"],
        errors="coerce"
    )

    df = df.dropna(
        subset=["time"]
    )

    numeric_columns = [
        "temperature_2m_max",
        "temperature_2m_min",
        "temperature_2m_mean",
        "relative_humidity_2m_mean",
        "precipitation_sum",
        "wind_speed_10m_max",
        "sunshine_duration"
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    # Validate humidity
    df.loc[
        (df["relative_humidity_2m_mean"] < 0) |
        (df["relative_humidity_2m_mean"] > 100),
        "relative_humidity_2m_mean"
    ] = float("nan")

    # Validate precipitation
    df.loc[
        df["precipitation_sum"] < 0,
        "precipitation_sum"
    ] = float("nan")

    # Validate wind
    df.loc[
        df["wind_speed_10m_max"] < 0,
        "wind_speed_10m_max"
    ] = float("nan")

    # Validate sunshine
    df.loc[
        (df["sunshine_duration"] < 0) |
        (df["sunshine_duration"] > 86400),
        "sunshine_duration"
    ] = float("nan")

    # Validate temperature
    invalid_temperature = (
        (df["temperature_2m_max"] < df["temperature_2m_min"]) |
        (df["temperature_2m_mean"] > df["temperature_2m_max"]) |
        (df["temperature_2m_mean"] < df["temperature_2m_min"])
    )

    df.loc[
        invalid_temperature,
        [
            "temperature_2m_max",
            "temperature_2m_min",
            "temperature_2m_mean"
        ]
    ] = float("nan")

    df = df.drop_duplicates(
        subset=["time"],
        keep="last"
    )

    return df.sort_values(
        "time"
    ).reset_index(drop=True)


# ==========================================
# 5. FETCH AND UPDATE CITY WEATHER
# ==========================================

def update_city_weather(city):

    city_id = create_city_id(city)

    raw_file = RAW_DIR / f"{city_id}.csv"

    processed_file = (
        PROCESSED_DIR / f"{city_id}_cleaned.csv"
    )

    status_file = REPORT_DIR / f"{city_id}_status.json"

    history_file = REPORT_DIR / f"{city_id}_history.csv"

    end_date = date.today() - timedelta(days=6)

    # Load previous data
    if raw_file.exists():

        existing_df = pd.read_csv(raw_file)

    elif processed_file.exists():

        existing_df = pd.read_csv(processed_file)

    else:

        existing_df = pd.DataFrame()

    if not existing_df.empty:

        existing_df["time"] = pd.to_datetime(
            existing_df["time"],
            errors="coerce"
        )

        existing_df = existing_df.dropna(
            subset=["time"]
        )

        last_date = existing_df["time"].max().date()

        start_date = last_date + timedelta(days=1)

    else:

        start_date = end_date - timedelta(days=364)

    # Download only new records
    new_df = pd.DataFrame()

    if start_date <= end_date:

        params = {
            "latitude": city["latitude"],
            "longitude": city["longitude"],
            "start_date": str(start_date),
            "end_date": str(end_date),
            "daily": DAILY_VARIABLES,
            "timezone": city["timezone"],
            "models": "era5"
        }

        response = requests.get(
            WEATHER_URL,
            params=params,
            timeout=60
        )

        response.raise_for_status()

        api_data = response.json()

        daily_data = api_data.get("daily", {})

        if daily_data.get("time"):

            new_df = pd.DataFrame(daily_data)

            new_df["time"] = pd.to_datetime(
                new_df["time"]
            )

            new_df["city"] = city["name"]
            new_df["country"] = city["country"]

            new_df["latitude"] = city["latitude"]
            new_df["longitude"] = city["longitude"]

            new_df["timezone"] = city["timezone"]

    # Combine old and new records
    if existing_df.empty:

        combined_df = new_df.copy()

    elif not new_df.empty:

        combined_df = pd.concat(
            [existing_df, new_df],
            ignore_index=True
        )

    else:

        combined_df = existing_df.copy()

    if combined_df.empty:

        raise ValueError(
            "No weather records are available for this city."
        )

    combined_df = combined_df.drop_duplicates(
        subset=["time"],
        keep="last"
    )

    combined_df = combined_df.sort_values(
        "time"
    ).reset_index(drop=True)

    # Save raw data
    combined_df.to_csv(
        raw_file,
        index=False
    )

    # Clean and save processed data
    cleaned_df = clean_weather_data(
        combined_df
    )

    cleaned_df.to_csv(
        processed_file,
        index=False
    )

    # Update status
    now = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    status = {
        "city": city["name"],
        "country": city["country"],
        "last_successful_update": now,
        "latest_data_date": str(
            cleaned_df["time"].max().date()
        ),
        "new_records": int(len(new_df)),
        "total_records": int(len(cleaned_df)),
        "city_id": city_id
    }

    with open(
        status_file,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            status,
            file,
            indent=4,
            ensure_ascii=False
        )

    # Update history
    history_record = pd.DataFrame([{
        "update_time": now,
        "city": city["name"],
        "country": city["country"],
        "new_records": len(new_df),
        "total_records": len(cleaned_df),
        "latest_data_date": status["latest_data_date"]
    }])

    if history_file.exists():

        old_history = pd.read_csv(history_file)

        history_record = pd.concat(
            [old_history, history_record],
            ignore_index=True
        )

    history_record.to_csv(
        history_file,
        index=False
    )

    return {
        "city_id": city_id,
        "data": cleaned_df,
        "status": status,
        "file": str(processed_file)
    }


# ==========================================
# TEST MULTI-CITY SYSTEM
# ==========================================

if __name__ == "__main__":

    results = search_city("London")

    if results:

        print("\nAvailable cities:")

        for index, city in enumerate(results):

            print(
                index,
                city["name"],
                "-",
                city["country"]
            )

        selected_city = results[0]

        print("\nSelected city:")
        print(selected_city)

        result = update_city_weather(
            selected_city
        )

        print("\nWeather update completed!")

        print("City:", selected_city["name"])

        print("Total records:", result["status"]["total_records"])

        print("Latest date:", result["status"]["latest_data_date"])

        print("Saved file:", result["file"])

    else:

        print("City not found.")
