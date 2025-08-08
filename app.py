import click
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from flask_swagger_ui import get_swaggerui_blueprint

# from .ingest import ingest_wx_data, generate_statistics
from ingest import ingest_wx_data, generate_statistics


# Create the Flask application object
app = Flask(__name__)

# Configure the SQLAlchemy database connection for PostgreSQL
app.config["SQLALCHEMY_DATABASE_URI"] = (
    "postgresql+psycopg2://postgres:password@db:5432/weather_db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Set up Swagger UI for API documentation browsing
SWAGGER_URL = "/swagger"  # Swagger UI endpoint
API_URL = "/static/swagger.json"  # Location of Swagger spec file
SWAGGERUI_BLUEPRINT = get_swaggerui_blueprint(
    SWAGGER_URL,
    API_URL,
    config={
        "app_name": "Todo List API",  # Name displayed in Swagger UI
    },
)

# Registering the Swagger UI blueprint with Flask app
app.register_blueprint(SWAGGERUI_BLUEPRINT, url_prefix=SWAGGER_URL)

# Initializing the SQLAlchemy ORM extension with the Flask app
db = SQLAlchemy(app)


class WeatherRecord(db.Model):
    """Model for weather records table in the database."""

    id = db.Column(db.Integer, primary_key=True)
    station = db.Column(db.String(15))
    date = db.Column(db.String(8))  # Format: YYYYMMDD
    maximum_temperature = db.Column(db.Integer)
    minimum_temperature = db.Column(db.Integer)
    precipitation = db.Column(db.Integer)

    @property
    def serialize(self):
        """Serialize DB record to dictionary for JSON output."""
        return {
            "station": self.station,
            "date": self.date,
            "maximum_temperature": self.maximum_temperature,
            "minimum_temperature": self.minimum_temperature,
            "precipitation": self.precipitation,
        }


class Statistic(db.Model):
    """Model for weather statistics table in the database."""

    id = db.Column(db.Integer, primary_key=True)
    station = db.Column(db.String(15))
    date = db.Column(db.String(8))
    final_maximum_temperature = db.Column(db.Integer)
    final_minimum_temperature = db.Column(db.Integer)
    final_precipitation = db.Column(db.Integer)

    @property
    def serialize(self):
        """Serialize DB statistic to dictionary for JSON output."""
        return {
            "station": self.station,
            "date": self.date,
            "final_maximum_temperature": self.final_maximum_temperature,
            "final_minimum_temperature": self.final_minimum_temperature,
            "final_precipitation": self.final_precipitation,
        }


with app.app_context():
    db.create_all()


@click.command(name="create")
def create():
    """Drop and recreate tables, then ingest data and generate statistics."""
    with app.app_context():
        db.drop_all()
        db.create_all()
        ingest_wx_data()
        generate_statistics()


@app.route("/api/weather/", methods=["GET"])
def weather_home():
    """Fetch paginated weather records with optional filters."""
    page = request.args.get("page", 1, type=int)
    date = request.args.get("date")
    station = request.args.get("station")
    result = WeatherRecord.query

    if date:
        result = result.filter(WeatherRecord.date == date)
    if station:
        result = result.filter(WeatherRecord.station == station)

    records = result.paginate(page=page, per_page=100, error_out=False).items
    return jsonify([r.serialize for r in records])


@app.route("/api/weather/stats/", methods=["GET"])
def stats():
    """Fetch paginated weather statistics with optional filters."""
    page = request.args.get("page", 1, type=int)
    date = request.args.get("date")
    station = request.args.get("station")
    result = Statistic.query

    if date:
        result = result.filter(Statistic.date == date)
    if station:
        result = result.filter(Statistic.station == station)

    records = result.paginate(page=page, per_page=100, error_out=False).items
    return jsonify([r.serialize for r in records])


if __name__ == "__main__":
    app.run(debug=True)


# Registering the create CLI command
app.cli.add_command(create)
