import datetime
import os
import logging

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.sql import text

logging.basicConfig(level=logging.INFO)


def read_wx_data():
    logging.info("Reading wx Data...")
    weather = []
    path = os.path.join(os.getcwd(), "data/wx_data")
    from app import WeatherRecord

    for file in os.listdir(path):
        if file.endswith(".txt"):
            logging.info("Reading file: %s", file)
            fpath = os.path.join(path, file)
            with open(fpath, "r") as data:
                lines = [line.rstrip() for line in data]
                for line in lines:
                    temp = line.split("\t")
                    w = WeatherRecord(
                        station=file[:-4],
                        date=int(temp[0]),
                        maximum_temperature=int(temp[1]),
                        minimum_temperature=int(temp[2]),
                        precipitation=int(temp[3]),
                    )
                    weather.append(w)

    logging.info(
        "Weather File read complete: found %s records",
        len(weather),
    )
    return weather


def ingest_wx_data():
    from app import db

    initial_time = datetime.datetime.now()

    try:
        weather = read_wx_data()
        db.session.bulk_save_objects(weather)
        db.session.commit()
        logging.info("Weather data loaded successfully.")
    except SQLAlchemyError as e:
        db.session.rollback()
        logging.error("Error inserting weather data: %s", e)
    finally:
        completion_time = datetime.datetime.now()
        logging.info(
            "Weather Data inserted in : %s secs. Total rows: %s",
            (completion_time - initial_time).total_seconds(),
            len(weather),
        )


def generate_statistics():
    from app import db

    query = """
    INSERT INTO statistic(
        station,
        date,
        final_maximum_temperature,
        final_minimum_temperature,
        final_precipitation
    )
    SELECT
        station,
        SUBSTRING(date, 1, 4) AS date,
        AVG(maximum_temperature),
        AVG(minimum_temperature),
        SUM(precipitation)
    FROM weather_record
    WHERE maximum_temperature != -9999
      AND minimum_temperature != -9999
      AND precipitation != -9999
    GROUP BY station, date
    """

    try:
        db.session.execute(text(query))
        db.session.commit()
        logging.info("Statistics data loaded successfully.")
    except SQLAlchemyError as e:
        db.session.rollback()
        logging.error("Error generating statistics: %s", e)
