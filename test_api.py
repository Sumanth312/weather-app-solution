import pytest
from unittest.mock import patch, mock_open
from app import app as main_app, db, WeatherRecord, Statistic
from ingest import read_wx_data, generate_statistics


@pytest.fixture
def client():
    main_app.config["TESTING"] = True
    main_app.config["SQLALCHEMY_DATABASE_URI"] = (
        "postgresql+psycopg2://postgres:password@db:5432/test_db"
    )
    with main_app.app_context():
        db.drop_all()
        db.create_all()

        # Add sample weather data
        weather_data = [
            WeatherRecord(
                station="USC00257715",
                date="19850101",
                maximum_temperature=1,
                minimum_temperature=1,
                precipitation=10,
            ),
            WeatherRecord(
                station="USC00257715",
                date="19850102",
                maximum_temperature=5,
                minimum_temperature=-2,
                precipitation=0,
            ),
            WeatherRecord(
                station="USC00110072",
                date="19850101",
                maximum_temperature=10,
                minimum_temperature=3,
                precipitation=25,
            ),
        ]

        db.session.bulk_save_objects(weather_data)

        # Add sample statistics data
        stats_data = [
            Statistic(
                station="USC00257715",
                date="1985",
                final_maximum_temperature=3,
                final_minimum_temperature=-1,
                final_precipitation=10,
            ),
            Statistic(
                station="USC00110072",
                date="1985",
                final_maximum_temperature=10,
                final_minimum_temperature=3,
                final_precipitation=25,
            ),
        ]

        db.session.bulk_save_objects(stats_data)
        db.session.commit()

    with main_app.test_client() as client:
        yield client


class TestWeatherAPI:
    """Test cases for weather API endpoints."""

    def test_weather_reports_basic(self, client):
        """Test basic weather endpoint returns all records."""
        response = client.get("/api/weather/")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) >= 3  # Should have at least 3 records from fixture
        assert data[0]["station"] in ["USC00257715", "USC00110072"]

    def test_weather_reports_filter_by_date(self, client):
        """Test filtering weather records by date."""
        response = client.get("/api/weather/?date=19850101")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 2
        for record in data:
            assert record["date"] == "19850101"

    def test_weather_reports_filter_by_station(self, client):
        """Test filtering weather records by station."""
        response = client.get("/api/weather/?station=USC00257715")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 2
        for record in data:
            assert record["station"] == "USC00257715"

    def test_weather_reports_filter_by_date_and_station(self, client):
        """Test filtering weather records by both date and station."""
        response = client.get("/api/weather/?date=19850101&station=USC00257715")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 1
        assert data[0]["date"] == "19850101"
        assert data[0]["station"] == "USC00257715"
        assert data[0]["maximum_temperature"] == 1
        assert data[0]["minimum_temperature"] == 1
        assert data[0]["precipitation"] == 10

    def test_weather_reports_pagination(self, client):
        """Test pagination for weather records."""
        response = client.get("/api/weather/?page=1")
        assert response.status_code == 200
        data = response.get_json()
        assert isinstance(data, list)

    def test_weather_reports_no_results(self, client):
        """Test weather endpoint with filters that return no results."""
        response = client.get("/api/weather/?date=20001231")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 0

    def test_stats_basic(self, client):
        """Test basic statistics endpoint returns all records."""
        response = client.get("/api/weather/stats/")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 2
        assert data[0]["station"] in ["USC00257715", "USC00110072"]

    def test_stats_filter_by_date(self, client):
        """Test filtering statistics by date."""
        response = client.get("/api/weather/stats/?date=1985")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 2
        for record in data:
            assert record["date"] == "1985"

    def test_stats_filter_by_station(self, client):
        """Test filtering statistics by station."""
        response = client.get("/api/weather/stats/?station=USC00257715")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 1
        assert data[0]["station"] == "USC00257715"
        assert data[0]["final_maximum_temperature"] == 3
        assert data[0]["final_minimum_temperature"] == -1
        assert data[0]["final_precipitation"] == 10

    def test_stats_no_results(self, client):
        """Test statistics endpoint with filters that return no results."""
        response = client.get("/api/weather/stats/?date=2000")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 0


class TestWeatherRecord:
    """Test cases for WeatherRecord model."""

    def test_weather_record_serialize(self):
        """Test WeatherRecord serialization."""
        with main_app.app_context():
            record = WeatherRecord(
                station="TEST123",
                date="20230101",
                maximum_temperature=25,
                minimum_temperature=10,
                precipitation=5,
            )
            serialized = record.serialize
            expected = {
                "station": "TEST123",
                "date": "20230101",
                "maximum_temperature": 25,
                "minimum_temperature": 10,
                "precipitation": 5,
            }
            assert serialized == expected


class TestStatistic:
    """Test cases for Statistic model."""

    def test_statistic_serialize(self):
        """Test Statistic serialization."""
        with main_app.app_context():
            stat = Statistic(
                station="TEST123",
                date="2023",
                final_maximum_temperature=25,
                final_minimum_temperature=10,
                final_precipitation=100,
            )
            serialized = stat.serialize
            expected = {
                "station": "TEST123",
                "date": "2023",
                "final_maximum_temperature": 25,
                "final_minimum_temperature": 10,
                "final_precipitation": 100,
            }
            assert serialized == expected


class TestIngestModule:
    """Test cases for data ingestion functions."""

    @patch("os.listdir")
    @patch("os.path.join")
    @patch("builtins.open", new_callable=mock_open)
    def test_read_wx_data(self, mock_file, mock_join, mock_listdir):
        """Test reading weather data from files."""
        # Mock file system
        mock_listdir.return_value = ["station1.txt", "station2.txt"]
        mock_join.side_effect = lambda *args: "/".join(args)

        # Mock file content
        mock_file_content = "19850101\t10\t5\t0\n19850102\t15\t8\t25"
        mock_file.return_value.readlines.return_value = mock_file_content.split("\n")
        mock_file.return_value.__iter__ = lambda self: iter(
            mock_file_content.split("\n")
        )

        with main_app.app_context():
            # Mock the file reading to return our test data
            with patch("builtins.open", mock_open(read_data=mock_file_content)):
                weather_data = read_wx_data()

                assert len(weather_data) == 4  # 2 files × 2 lines each
                assert weather_data[0].station == "station1"
                assert weather_data[0].date == 19850101
                assert weather_data[0].maximum_temperature == 10

    def test_generate_statistics_success(self):
        """Test successful statistics generation."""
        with patch.object(db.session, "execute") as mock_execute:
            with patch.object(db.session, "commit") as mock_commit:
                with main_app.app_context():
                    generate_statistics()
                    mock_execute.assert_called_once()
                    mock_commit.assert_called_once()

    def test_generate_statistics_failure(self):
        """Test statistics generation with database error."""
        from sqlalchemy.exc import SQLAlchemyError

        with patch.object(
            db.session, "execute", side_effect=SQLAlchemyError("Database error")
        ):
            with patch.object(db.session, "rollback") as mock_rollback:
                with main_app.app_context():
                    generate_statistics()
                    mock_rollback.assert_called_once()


class TestErrorHandling:
    """Test cases for error handling and edge cases."""

    def test_invalid_page_parameter(self, client):
        """Test handling of invalid page parameters."""
        response = client.get("/api/weather/?page=invalid")
        assert response.status_code == 200  # Flask converts invalid int to 1

    def test_empty_database_weather(self, client):
        """Test weather endpoint with empty database."""
        with main_app.app_context():
            # Clear all data but keep tables
            db.session.query(WeatherRecord).delete()
            db.session.query(Statistic).delete()
            db.session.commit()

        response = client.get("/api/weather/")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 0

    def test_empty_database_stats(self, client):
        """Test stats endpoint with empty database."""
        with main_app.app_context():
            # Clear all data but keep tables
            db.session.query(WeatherRecord).delete()
            db.session.query(Statistic).delete()
            db.session.commit()

        response = client.get("/api/weather/stats/")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data) == 0


class TestIntegration:
    """Integration tests for the complete workflow."""

    def test_complete_workflow(self, client):
        """Test the complete workflow from data ingestion to API retrieval."""
        with main_app.app_context():
            # Add test data directly (tables already created in fixture)
            weather_record = WeatherRecord(
                station="INTEGRATION",
                date="20230101",
                maximum_temperature=30,
                minimum_temperature=15,
                precipitation=5,
            )
            db.session.add(weather_record)
            db.session.commit()

            # Test API retrieval
            response = client.get("/api/weather/?station=INTEGRATION")
            assert response.status_code == 200
            data = response.get_json()
            # Should have the integration record plus the existing test data
            integration_records = [r for r in data if r["station"] == "INTEGRATION"]
            assert len(integration_records) == 1
            assert integration_records[0]["station"] == "INTEGRATION"
            assert integration_records[0]["maximum_temperature"] == 30


@pytest.fixture(scope="session")
def test_database():
    """Create and cleanup test database for the entire test session."""
    import psycopg2
    from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

    # Database connection parameters
    db_params = {"host": "db", "user": "postgres", "password": "password", "port": 5432}

    # Create test database
    conn = psycopg2.connect(**db_params)
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cursor = conn.cursor()

    # Drop test_db if it exists and create new one
    cursor.execute("DROP DATABASE IF EXISTS test_db")
    cursor.execute("CREATE DATABASE test_db")

    cursor.close()
    conn.close()

    yield

    # Cleanup: Drop test database after all tests
    conn = psycopg2.connect(**db_params)
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cursor = conn.cursor()
    cursor.execute("DROP DATABASE IF EXISTS test_db")
    cursor.close()
    conn.close()
