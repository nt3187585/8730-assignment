# SmartCentres REIT Power BI Dashboard

## Dashboard File

`SRU_REIT_Dashboard.pbix`

The dashboard contains four visualizations:

- SmartCentres distribution yield vs. 10-year government bond yield
- SmartCentres distribution yield vs. peers
- SmartCentres FFO per unit by quarter
- SmartCentres occupancy vs. peers

## Data Source

- Database: MySQL
- Server: localhost:3306
- Database name: reit_analytics

## Setup and Refresh Instructions

1. Set up the MySQL database using the SQL scripts provided in the repository.
2. Configure the `.env` file with your local MySQL credentials.
3. Run `python pipeline.py` to populate the database.
4. Ensure MySQL Connector/NET is installed.
5. Open `SRU_REIT_Dashboard.pbix` in Power BI Desktop.
6. Enter your MySQL database credentials when prompted.
7. Click Refresh under the Home tab to update the dashboard.

## Refresh Validation

The dashboard was successfully connected to the local MySQL database and refreshed. All four visualizations were populated with data.